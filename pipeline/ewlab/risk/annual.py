"""Country-year panel for the annual targets (PI-COUP, IS-WAR, EC-DIST, EL-BACK).

Row (iso3, y) holds what is known on 1 January of y+1: events up to the end of year y, World Bank and
V-Dem values for year y-1 and earlier (year y is not yet published on that date)."""

from __future__ import annotations

import numpy as np
import pandas as pd

CAP = 75  # "years since" when there was no event since 1950


def _wide(long: pd.DataFrame | None, codes: dict[str, str]) -> pd.DataFrame:
    if long is None or long.empty:
        return pd.DataFrame(columns=["iso3", "year", *codes.values()]).astype({c: float for c in codes.values()})
    d = long[long["indicator"].isin(codes)].pivot_table(index=["iso3", "year"], columns="indicator",
                                                         values="value", aggfunc="last")
    return d.rename(columns=codes).reset_index()


def _years_since(flag: pd.Series, by: pd.Series, years: pd.Series) -> pd.Series:
    last = years.where(flag > 0).groupby(by).ffill()
    return (years - last).fillna(CAP).clip(upper=CAP)


def _roll(s: pd.Series, by: pd.Series, w: int) -> pd.Series:
    return s.groupby(by).transform(lambda x: x.rolling(w, min_periods=1).sum())


def build(isos: list[str], events: pd.DataFrame | None, coups: pd.DataFrame | None, acd: pd.DataFrame | None,
          wb: pd.DataFrame | None, vdem: pd.DataFrame | None, *, first: int = 1950, last: int,
          coups_complete: int, acd_complete: int, wb_complete: int, vdem_complete: int,
          leaders: pd.DataFrame | None = None, regimes: pd.DataFrame | None = None,
          votes: pd.DataFrame | None = None, votes_last: int = 0, freefair: pd.DataFrame | None = None,
          regions: dict[str, str] | None = None) -> pd.DataFrame:
    grid = pd.MultiIndex.from_product([sorted(isos), range(first, last + 1)], names=["iso3", "year"])
    p = pd.DataFrame(index=grid).reset_index()
    by, yr = p["iso3"], p["year"]

    # Coups (events to the end of year y).
    c = (coups.groupby(["iso3", "year"]).agg(n=("success", "size"), s=("success", "sum"))
         if coups is not None and len(coups) else pd.DataFrame(columns=["n", "s"]))
    key = pd.MultiIndex.from_arrays([by, yr])
    p["coup_n"] = c["n"].reindex(key).fillna(0).values if len(c) else 0.0
    p["coup_s"] = c["s"].reindex(key).fillna(0).values if len(c) else 0.0
    p["coup_any_1y"] = (p["coup_n"] > 0).astype(int)
    p["coup_n_5y"] = _roll(p["coup_n"], by, 5)
    p["coup_n_10y"] = _roll(p["coup_n"], by, 10)
    p["coup_success_10y"] = _roll(p["coup_s"], by, 10)
    p["coup_years_since"] = _years_since(p["coup_n"], by, yr)

    # Armed conflict (UCDP GED state-based events in year y; ACD participation).
    if events is not None and len(events):
        sb = events[events["type_of_violence"] == 1]
        n = sb.groupby([sb["iso3"], sb["date_start"].dt.year]).size()
        p["sb_n_y"] = n.reindex(key).fillna(0).values
    else:
        p["sb_n_y"] = 0.0
    p["sb_any_y"] = (p["sb_n_y"] > 0).astype(int)
    p["sb_log_events_y"] = np.log1p(p["sb_n_y"])
    a = acd.set_index(["iso3", "year"]) if acd is not None and len(acd) else None
    p["inter"] = a["inter"].reindex(key).fillna(0).values if a is not None else 0
    p["intra"] = a["intra"].reindex(key).fillna(0).values if a is not None else 0
    p["inter_any_y"] = p["inter"].astype(int)
    p["intra_any_y"] = p["intra"].astype(int)
    p["inter_n_10y"] = _roll(p["inter"], by, 10)
    p["inter_years_since"] = _years_since(p["inter"], by, yr)

    # World Bank (lagged one year: value for y-1).
    w = _wide(wb, {"SP.POP.TOTL": "pop", "NY.GDP.PCAP.KD": "gdppc", "NY.GDP.MKTP.KD.ZG": "growth",
                   "FP.CPI.TOTL.ZG": "infl", "FI.RES.TOTL.MO": "reserves", "BN.CAB.XOKA.GD.ZS": "ca",
                   "MS.MIL.XPND.GD.ZS": "milex"})
    w = w.set_index(["iso3", "year"])
    lag1 = pd.MultiIndex.from_arrays([by, yr - 1])
    lag2 = pd.MultiIndex.from_arrays([by, yr - 2])

    def col(name, k=lag1):
        return w[name].reindex(k).values if name in w else np.nan

    p["wb_log_pop"] = np.log(np.clip(col("pop"), 1, None))
    p["wb_log_gdppc"] = np.log(np.clip(col("gdppc"), 1, None))
    p["wb_gdp_growth"] = col("growth")
    p["wb_gdp_growth_d"] = col("growth") - col("growth", lag2)
    infl = col("infl")
    p["wb_log_infl"] = np.sign(infl) * np.log1p(np.abs(infl))
    p["wb_reserves_months"] = col("reserves")
    p["wb_current_account"] = col("ca")
    p["wb_milex"] = col("milex")

    # Macroeconomic distress by year (NaN where both series are missing).
    def distress(k):
        g, i = col("growth", k), col("infl", k)
        d = ((g < -2) | (i > 20)).astype(float)
        d[np.isnan(g) & np.isnan(i)] = np.nan
        return d

    dist = {k: distress(pd.MultiIndex.from_arrays([by, yr - k])) for k in range(1, 6)}
    p["dist_l1"] = dist[1]
    p["dist_n_5"] = np.nansum(np.vstack([dist[k] for k in range(1, 6)]), axis=0)

    # V-Dem (lagged one year).
    v = _wide(vdem, {"v2x_polyarchy": "poly", "v2x_libdem": "lib"}).set_index(["iso3", "year"])

    def poly(k):
        return v["poly"].reindex(pd.MultiIndex.from_arrays([by, yr - k])).values if "poly" in v else np.nan

    p["vdem_polyarchy"] = poly(1)
    p["vdem_polyarchy_sq"] = p["vdem_polyarchy"] ** 2
    p["vdem_polyarchy_d1"] = poly(1) - poly(2)
    p["vdem_polyarchy_d3"] = poly(1) - poly(4)
    p["vdem_polyarchy_d5"] = poly(1) - poly(6)
    p["vdem_libdem"] = v["lib"].reindex(lag1).values if "lib" in v else np.nan
    p["back_l"] = ((poly(1) - poly(3)) <= -0.05).astype(float)

    # ---- protocol v1.1 features (all known on 1 January of y+1) ----
    def _join(df, cols):
        if df is None or df.empty:
            for c in cols:
                p[c] = np.nan
            return
        j = df.set_index(["iso3", "year"])
        for c in cols:
            p[c] = j[c].reindex(key).values if c in j else np.nan

    _join(leaders, ["leader_tenure", "leader_military"])
    gwf = ["gwf_military", "gwf_personal", "gwf_party", "gwf_monarchy", "gwf_democracy"]
    _join(regimes, gwf)
    if votes is not None and len(votes):
        held = pd.Series(1.0, index=pd.MultiIndex.from_frame(votes[["iso3", "year"]].drop_duplicates()))
        p["_vote"] = held.reindex(key).fillna(0).values
        p["years_since_election"] = _years_since(p["_vote"], by, yr)
        p.loc[yr > votes_last, "years_since_election"] = np.nan
        p = p.drop(columns="_vote")
    else:
        p["years_since_election"] = np.nan
    ff = _wide(freefair, {"v2xel_frefair": "ff"}).set_index(["iso3", "year"])

    def ffv(k):
        return ff["ff"].reindex(pd.MultiIndex.from_arrays([by, yr - k])).values if "ff" in ff else np.nan

    p["vdem_freefair"] = ffv(1)
    p["vdem_freefair_d3"] = ffv(1) - ffv(4)
    if regions:
        reg = by.map(regions)
        p["_reg"] = reg
        tot = p.groupby(["_reg", "year"])["coup_n"].transform("sum")
        prev = p.assign(_t=tot).groupby("iso3")["_t"].shift(1).fillna(0)
        own = p["coup_n"] + p.groupby("iso3")["coup_n"].shift(1).fillna(0)
        p["region_coups_2y"] = tot + prev - own
        bsum = p.groupby(["_reg", "year"])["back_l"].transform("sum")
        bn = p.groupby(["_reg", "year"])["back_l"].transform("count")
        p["region_back_share"] = (bsum - p["back_l"].fillna(0)) / (bn - p["back_l"].notna()).clip(lower=1)
        p = p.drop(columns="_reg")
    else:
        p["region_coups_2y"] = np.nan
        p["region_back_share"] = np.nan

    # Targets (outcome year y+1), NaN where the outcome year is not fully observed.
    nxt = pd.MultiIndex.from_arrays([by, yr + 1])
    t = {}
    t["PI-COUP"] = pd.Series(p["coup_n"].values, index=key).reindex(nxt).values
    t["PI-COUP"] = np.where(yr + 1 <= coups_complete, (np.nan_to_num(t["PI-COUP"]) > 0).astype(float), np.nan)
    t["IS-WAR"] = np.where(yr + 1 <= acd_complete,
                           (a["inter"].reindex(nxt).fillna(0).values > 0).astype(float) if a is not None else 0.0,
                           np.nan)
    g1, i1 = (w["growth"].reindex(nxt).values if "growth" in w else np.nan,
              w["infl"].reindex(nxt).values if "infl" in w else np.nan)
    d1 = ((g1 < -2) | (i1 > 20)).astype(float)
    d1[np.isnan(g1) & np.isnan(i1)] = np.nan
    t["EC-DIST"] = np.where(yr + 1 <= wb_complete, d1, np.nan)
    dp = (v["poly"].reindex(nxt).values if "poly" in v else np.nan) - poly(1)
    t["EL-BACK"] = np.where((yr + 1 <= vdem_complete) & ~np.isnan(dp), (dp <= -0.05).astype(float), np.nan)
    for k, arr in t.items():
        p[f"y_{k}"] = arr
    p["period"] = p["year"].astype(str)
    # Keep country-years where the state existed in the data (population known for y-1).
    return p[p["wb_log_pop"].notna()].reset_index(drop=True)
