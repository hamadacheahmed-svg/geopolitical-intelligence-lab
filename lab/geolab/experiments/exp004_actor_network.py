"""EXP004: actor network of recent UCDP events.

Always writes a GEXF file for Gephi. If a local Neo4j database is running and NEO4J_PASSWORD is
set in lab/.env, also loads the network into Neo4j (in its own :LabActor label, so it can be
deleted cleanly) and runs a check query.
"""

from __future__ import annotations

import json
from pathlib import Path

import networkx as nx

from .. import evidence, provenance
from ..config import REPO_DIR, Config
from .exp003_spatial_hotspots import events_scope
from ..engines.base import EngineUnavailable
from ..engines.gephi import actor_graph, write_gexf
from ..engines.neo4j_http import Neo4jHTTP
from ..runlog import Run
from ..sources.snapshot import Snapshot
from ..validation import validate_events

NAME = "exp004-actor-network"
MODEL_VERSION = "lab-actor-network-0.1.0"


def load_neo4j(g: nx.Graph, neo: Neo4jHTTP, run_id: str) -> dict:
    neo.query("CREATE CONSTRAINT lab_actor_name IF NOT EXISTS FOR (a:LabActor) REQUIRE a.name IS UNIQUE")
    nodes = [{"name": n, "events": d["events"], "fatalities": d["fatalities"]} for n, d in g.nodes(data=True)]
    edges = [{"a": a, "b": b, "weight": d["weight"], "fatalities": d["fatalities"], "countries": d["countries"]}
             for a, b, d in g.edges(data=True)]
    neo.query("UNWIND $rows AS r MERGE (a:LabActor {name: r.name}) "
              "SET a.events = r.events, a.fatalities = r.fatalities, a.run_id = $run", {"rows": nodes, "run": run_id})
    neo.query("UNWIND $rows AS r MATCH (a:LabActor {name: r.a}), (b:LabActor {name: r.b}) "
              "MERGE (a)-[e:FOUGHT]-(b) SET e.weight = r.weight, e.fatalities = r.fatalities, "
              "e.countries = r.countries, e.run_id = $run", {"rows": edges, "run": run_id})
    counts = neo.query("MATCH (a:LabActor) WITH count(a) AS nodes "
                       "MATCH (:LabActor)-[e:FOUGHT]-(:LabActor) RETURN nodes, count(e)/2 AS edges")
    return counts[0] if counts else {}


def run(cfg: Config) -> Path:
    run_ = Run.start(cfg.workspace, "exp004")
    snap = Snapshot(cfg.snapshot_dir)
    m = provenance.Manifest(run_id=run_.run_id, experiment=NAME, lab_model_version=MODEL_VERSION)
    try:
        ev = snap.events()
        validate_events(ev).raise_if_failed()
        g = actor_graph(ev)
        write_gexf(g, run_.folder / "actor_network.gexf")
        deg = sorted(g.degree(weight="weight"), key=lambda x: -x[1])[:15]
        result = {"nodes": g.number_of_nodes(), "edges": g.number_of_edges(),
                  "components": nx.number_connected_components(g),
                  "top_actors_by_weighted_degree": [{"actor": a, "events": int(d)} for a, d in deg]}
        run_.step("gexf for gephi", "ok", nodes=result["nodes"], edges=result["edges"])
        try:
            neo = Neo4jHTTP(cfg.engine("neo4j"), cfg.secret("NEO4J_PASSWORD"))
            info = neo.ping()
            result["neo4j"] = {"server": info.get("neo4j_version"), **load_neo4j(g, neo, run_.run_id)}
            neo.close()
            run_.step("neo4j load", "ok", **result["neo4j"])
        except EngineUnavailable as exc:
            result["neo4j"] = {"skipped": str(exc)}
            run_.step("neo4j load", "skipped", reason=str(exc))

        meta = snap.meta()
        m.sources = [snap.source_record("events-recent.json")]
        m.collection_date = f"V2 snapshot generated {meta.get('generated_at')}; events {ev['date_start'].min()} to {ev['date_start'].max()}"
        m.processing = "Actors = UCDP side_a / side_b; an edge joins two actors that appear in the same event; weight = number of events."
        m.software = {**provenance.python_versions(["pandas", "networkx", "httpx"]),
                      "Neo4j": result["neo4j"].get("server", "not used")}
        m.geographic_scope = f"Global; {ev['iso3'].nunique()} countries with events"
        m.assumptions = ["UCDP actor names identify the same actor consistently across events.",
                         "'Civilians' in one-sided violence is one node, which inflates its centrality."]
        m.confidence_and_limitations = ["Covers only the recent months in the snapshot.",
                                        "Co-occurrence in violence is not alliance or command structure."]
        m.results = result
        m.git_commit = provenance.git_commit(cfg.engine("git").get("executable"), REPO_DIR)
        (run_.folder / "REPORT.md").write_text(
            f"# EXP004 actor network — {run_.run_id}\n\n**Status:** {m.status}\n\n```json\n"
            f"{json.dumps(result, indent=2)}\n```\n\nOpen `actor_network.gexf` in Gephi (File > Open).\n",
            encoding="utf-8")
        evidence.finalise(cfg, run_, m, [snap.folder / "events-recent.json", snap.folder / "meta.json"],
                          ("low", "Descriptive co-occurrence network from a few months of events; actor names are "
                                  "not harmonised and edges do not measure alliance or command."),
                          events_scope(ev))
        run_.step("finish", "ok")
    except Exception as exc:
        run_.fail("exp004", exc)
        (run_.folder / "FAILED.txt").write_text(f"{type(exc).__name__}: {exc}\n", encoding="utf-8")
        raise
    finally:
        run_.close()
    return run_.folder
