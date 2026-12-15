"""Cleaning, validation, identifier mapping and duplicate prevention (synthetic inputs)."""

import io
import zipfile

import pandas as pd
import pytest

from ewlab.countries import countries_from_world_bank, fips_to_iso3, gw_to_iso3
from ewlab.sources import acled, gdelt, ucdp, vdem, views, worldbank

from .conftest import ged_row


def test_gw_codes_map_to_iso3():
    assert list(gw_to_iso3([2, 365, 770, 345, 347, 626])) == ["USA", "RUS", "PAK", "SRB", "XKX", "SSD"]


def test_fips_codes_map_to_iso3():
    out = fips_to_iso3(["SU", "UP", "IZ", "KV", "ZZ", None])
    assert list(out[:4]) == ["SDN", "UKR", "IRQ", "XKX"] and out[4:].isna().all()


def test_world_bank_aggregates_are_dropped():
    payload = [
        {"id": "AFG", "name": "Afghanistan", "region": {"id": "SAS", "value": "South Asia"},
         "incomeLevel": {"value": "Low income"}, "latitude": "34.5", "longitude": "69.2"},
        {"id": "WLD", "name": "World", "region": {"id": "NA", "value": "Aggregates"}, "incomeLevel": {}},
        {"id": "AFG", "name": "dup", "region": {"id": "SAS", "value": "South Asia"}, "incomeLevel": {}},
    ]
    df = countries_from_world_bank(payload)
    assert list(df["iso3"]) == ["AFG"]


def test_ged_cleaning_rejects_invalid_rows_and_duplicates():
    raw = pd.DataFrame([
        ged_row(1, 770, "2020-01-05"),
        ged_row(1, 770, "2020-01-05"),                 # duplicate id
        ged_row(2, 770, "not a date"),                 # bad date
        ged_row(3, 770, "2020-01-05", tov=9),          # bad violence type
        ged_row(4, 770, "2020-01-05", best=-1),        # negative deaths
        ged_row(5, 770, "2020-01-05", latitude=120),   # impossible coordinate
        ged_row(6, 99999, "2020-01-05"),               # unknown state number
        ged_row(7, 770, "2020-01-05", date_end="2019-12-31"),  # ends before it starts
        ged_row(8, 750, "2020-02-01"),
    ])
    df, st = ucdp.clean_ged(raw, kind="final", version="t")
    assert sorted(df["id"]) == [1, 8]
    assert set(df["iso3"]) == {"PAK", "IND"}
    assert st["rows_received"] == 9 and st["duplicates_removed"] == 1 and st["rows_valid"] == 2
    assert st["rows_rejected"] == 6


def test_ged_missing_columns_fail_loudly():
    with pytest.raises(ValueError, match="missing columns"):
        ucdp.clean_ged(pd.DataFrame({"id": [1]}), kind="final", version="t")


def test_candidate_events_never_overwrite_final_data():
    final, _ = ucdp.clean_ged(pd.DataFrame([ged_row(1, 770, "2020-12-30"), ged_row(2, 770, "2020-06-01")]),
                              kind="final", version="f")
    c1, _ = ucdp.clean_ged(pd.DataFrame([ged_row(2, 770, "2021-01-02"), ged_row(3, 770, "2020-12-01"),
                                         ged_row(4, 770, "2021-01-03")]), kind="candidate", version="c1")
    c2, _ = ucdp.clean_ged(pd.DataFrame([ged_row(4, 770, "2021-01-04", best=9)]), kind="candidate", version="c2")
    out, dropped = ucdp.combine(final, [c1, c2])
    assert sorted(out["id"]) == [1, 2, 4]
    assert out.loc[out["id"] == 4, "best"].item() == 9  # latest candidate version kept
    assert out.loc[out["id"] == 2, "release_kind"].item() == "final"
    assert dropped == 3


def test_read_csv_inside_zip(tmp_path):
    p = tmp_path / "g.zip"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("GEDEvent.csv", pd.DataFrame([ged_row(1, 770, "2020-01-01")]).to_csv(index=False))
    assert len(ucdp._read_csv_or_zip(p)) == 1


def test_world_bank_indicator_cleaning():
    rows = [{"countryiso3code": "AFG", "date": "2020", "value": 1.5},
            {"countryiso3code": "AFG", "date": "2020", "value": 1.5},
            {"countryiso3code": "WLD", "date": "2020", "value": 9},
            {"countryiso3code": "AFG", "date": "2021", "value": None}]
    df, st = worldbank.clean_indicator(rows, "X", {"AFG"})
    assert len(df) == 1 and st["duplicates_removed"] == 1 and st["rows_rejected"] == 1


def test_owid_vdem_cleaning_keeps_valid_index_values():
    raw = pd.DataFrame({"entity": ["A", "A", "World"], "code": ["AFG", "AFG", "OWID_WRL"],
                        "year": [2020, 2021, 2020], "electdem_vdem__estimate_best": [0.2, 1.4, 0.5]})
    df, st = vdem.clean_owid(raw, "v2x_polyarchy", {"AFG"})
    assert df.to_dict("records") == [{"iso3": "AFG", "year": 2020, "value": 0.2, "indicator": "v2x_polyarchy"}]


def test_official_vdem_cleaning():
    raw = pd.DataFrame({"country_text_id": ["AFG", "AFG"], "year": [2020, 2020], "v2x_polyarchy": [0.2, 0.2],
                        "v2x_libdem": [0.1, 0.1]})
    df, st = vdem.clean_official(raw, {"AFG"})
    assert len(df) == 2 and st["duplicates_removed"] == 2


def test_gdelt_daily_aggregation():
    cols = [""] * 58
    def row(i, quad, root, fips):
        r = list(cols)
        r[0], r[1], r[28], r[29], r[30], r[51] = str(i), "20261201", str(root), str(quad), "-5", fips
        return r
    raw = pd.DataFrame([row(1, 4, 19, "SU"), row(1, 4, 19, "SU"), row(2, 1, 4, "SU"), row(3, 4, 18, "ZZ")])
    out, st = gdelt.aggregate_daily(raw, "2026-12-01", {"SDN"})
    r = out.iloc[0]
    assert (r.iso3, r.events_total, r.material_conflict, r.violent_events) == ("SDN", 2, 1, 1)
    assert st["duplicates_removed"] == 1


def test_acled_needs_credentials(monkeypatch):
    from ewlab.runlog import CredentialsMissing
    monkeypatch.delenv("ACLED_EMAIL", raising=False)
    monkeypatch.delenv("ACLED_PASSWORD", raising=False)
    with pytest.raises(CredentialsMissing):
        acled.token()


def test_acled_aggregation_publishes_counts_only():
    rows = [{"event_id_cnty": "X1", "event_date": "2026-11-02", "event_type": "Battles", "iso": "729", "fatalities": "3"},
            {"event_id_cnty": "X1", "event_date": "2026-11-02", "event_type": "Battles", "iso": "729", "fatalities": "3"},
            {"event_id_cnty": "X2", "event_date": "2026-11-05", "event_type": "Protests", "iso": "729", "fatalities": "0"}]
    out, st = acled.aggregate(rows, {"SDN"})
    assert set(out.columns) == {"iso3", "month", "event_type", "events", "fatalities"}
    assert out["events"].sum() == 2 and st["duplicates_removed"] == 1


def test_views_latest_run_choice():
    assert views.latest_run(["fatalities002_2025_10_t01", "fatalities003_2026_09_t01",
                             "fatalities003_2026_11_t01", "predictors_fatalities003_2026_11_t01"]) == "fatalities003_2026_11_t01"


def test_supabase_error_text_keeps_role_names_out():
    import requests
    from ewlab.store import _error_text

    r = requests.Response()
    r.status_code = 403
    r._content = (b'{"code":"42501","details":null,"hint":"GRANT SELECT ON public.ew_sources TO service_role;",'
                  b'"message":"permission denied for table ew_sources"}')
    text = _error_text(r)
    assert text == "42501 permission denied for table ew_sources"
    assert "service_role" not in text
