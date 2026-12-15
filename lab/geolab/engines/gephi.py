"""Gephi has no command line, so the lab writes GEXF files that Gephi opens directly
(File > Open). Built with networkx, which is already in Anaconda."""

from __future__ import annotations

from pathlib import Path

import networkx as nx
import pandas as pd


def actor_graph(events: pd.DataFrame) -> nx.Graph:
    """Undirected actor network from UCDP events: nodes = side_a/side_b, edges = shared events."""
    g = nx.Graph()
    for (a, b), grp in events.groupby(["side_a", "side_b"]):
        if not a or not b or a == b:
            continue
        for actor in (a, b):
            if actor not in g:
                g.add_node(actor, label=actor, events=0, fatalities=0)
        g.nodes[a]["events"] += len(grp)
        g.nodes[b]["events"] += len(grp)
        fat = int(pd.to_numeric(grp["best"], errors="coerce").fillna(0).sum())
        g.nodes[a]["fatalities"] += fat
        g.nodes[b]["fatalities"] += fat
        g.add_edge(a, b, weight=len(grp), fatalities=fat,
                   violence_types=",".join(sorted({str(t) for t in grp["type_of_violence"]})),
                   countries=",".join(sorted(set(grp["iso3"]))))
    return g


def write_gexf(g: nx.Graph, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    nx.write_gexf(g, path)
    return path
