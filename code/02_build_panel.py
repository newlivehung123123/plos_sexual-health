"""Build the country-year panel from the raw downloads, with no imputation.

Rules applied here, and nowhere else
  1. No value is interpolated, carried forward or back, or filled with a
     country mean. A country-year with no published value stays missing.
  2. WHO publishes some values as bounds ("<0.1", "<500", ">98"). These are
     flagged in a `<var>_cens` column ("<" or ">") and their value is set to
     missing, never to the bound. The bound itself is kept in panel_long.csv.
  3. The HIV outcome is taken from the unrounded UNAIDS 2026 estimates. Only
     rows whose Source is "UNAIDS_Estimates_" (the 2026 round) are used. The
     same file also holds some 2025-round and country-reported rows for PMTCT,
     which are dropped.
  4. One sex group is chosen explicitly for every series (both sexes, or all
     ages), and each country-year must then have exactly one row; the script
     stops if it does not.
  5. Countries are matched on ISO3 codes only.

Inputs   data/raw/who_gho/*.csv, data/raw/worldbank/*.csv, data/raw/unaids/*.zip
Outputs  data/panel_long.csv   one row per country, year and variable, with the
                               published text, bounds, source and indicator code
         data/panel_wide.csv   one row per country and year, all years and
                               countries, analysis sample not yet chosen

Run from the repository root:  python code/02_build_panel.py
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data"
YEARS = (2000, 2025)

# name: (WHO indicator, Dim1 filter or None, label)
WHO = {
    "inc_who":        ("SDGHIV", "SEX_BTSX", "New HIV infections per 1000 uninfected population, all ages, rounded (WHO)"),
    "newinf_who":     ("HIV_0000000026", None, "Number of new HIV infections, rounded (WHO)"),
    "plhiv_who":      ("HIV_0000000001", None, "People living with HIV, all ages (WHO)"),
    "prev1549_who":   ("MDG_0000000029", None, "HIV prevalence, adults 15-49 (%) (WHO)"),
    "che_gdp":        ("GHED_CHEGDP_SHA2011", None, "Current health expenditure, % of GDP"),
    "oop_che":        ("GHED_OOPSCHE_SHA2011", None, "Out-of-pocket expenditure, % of current health expenditure"),
    "gghe_gdp":       ("GHED_GGHE-DGDP_SHA2011", None, "Domestic general government health expenditure, % of GDP"),
    "gghe_che":       ("GHED_GGHE-DCHE_SHA2011", None, "Domestic general government health expenditure, % of current health expenditure"),
    "ext_che":        ("GHED_EXTCHE_SHA2011", None, "External health expenditure, % of current health expenditure"),
    "che_pc_usd":     ("GHED_CHE_pc_US_SHA2011", None, "Current health expenditure per capita, US$"),
    "gghe_pc_usd":    ("GHED_GGHE-D_pc_US_SHA2011", None, "Domestic general government health expenditure per capita, US$"),
    "uhc_sci":        ("UHC_INDEX_REPORTED", None, "UHC service coverage index (SDG 3.8.1)"),
    "uhc_infect":     ("UHC_SCI_INFECT", None, "UHC service coverage sub-index, infectious diseases"),
    "uhc_rmnch":      ("UHC_SCI_RMNCH", None, "UHC service coverage sub-index, reproductive, maternal, newborn and child health"),
    "art_cov_who":    ("HIV_ARTCOVERAGE", None, "ART coverage among people living with HIV (%), rounded (WHO)"),
    "tb_tx_cov":      ("TB_1", None, "Tuberculosis treatment coverage (%)"),
    "sanit_basic":    ("WSH_SANITATION_BASIC", "RESIDENCEAREATYPE_TOTL", "Population using at least basic sanitation (%)"),
    "itn_use":        ("MALARIA_ITN_USE", None, "Population in malaria-endemic areas sleeping under an ITN (%)"),
    "anc4":           ("WHS4_154", None, "Antenatal care coverage, at least four visits (%)"),
    "anc1":           ("ANC_ATLEAST1VISIT_PERCENT", None, "Antenatal care coverage, at least one visit (%)"),
    "anc_syph_test":  ("PerctestedANC", None, "Antenatal care attendees tested for syphilis (%)"),
    "dens_hosp":      ("DEVICES00", None, "Hospitals per 100 000 population (all)"),
    "dens_hpost":     ("DEVICES01", None, "Health posts per 100 000 population"),
    "dens_hcentre":   ("DEVICES02", None, "Health centres per 100 000 population"),
    "dens_hosp_dist": ("DEVICES03", None, "District or rural hospitals per 100 000 population"),
    "dens_hosp_prov": ("DEVICES04", None, "Provincial hospitals per 100 000 population"),
    "dens_hosp_spec": ("DEVICES05", None, "Specialised hospitals per 100 000 population"),
}

# name: (World Bank indicator, label)
WB = {
    "pop":           ("SP.POP.TOTL", "Population, total"),
    "pop1564":       ("SP.POP.1564.TO", "Population ages 15-64"),
    "gdp_pc_ppp":    ("NY.GDP.PCAP.PP.KD", "GDP per capita, PPP, constant 2021 international $"),
    "che_pc_ppp":    ("SH.XPD.CHEX.PP.CD", "Current health expenditure per capita, PPP, current international $"),
    "gghe_pc_ppp":   ("SH.XPD.GHED.PP.CD", "Domestic general government health expenditure per capita, PPP, current international $"),
    "inc_wb":        ("SH.HIV.INCD.TL.P3", "HIV incidence per 1000 uninfected, all ages, as republished by the World Bank"),
    "inc1549_wb":    ("SH.HIV.INCD.ZS", "HIV incidence per 1000 uninfected, ages 15-49, as republished by the World Bank"),
    "art_cov_wb":    ("SH.HIV.ARTC.ZS", "ART coverage (% of people living with HIV), as republished by the World Bank"),
    "pmtct_cov_wb":  ("SH.HIV.PMTC.ZS", "ART coverage for PMTCT (% of pregnant women living with HIV), as republished by the World Bank"),
}

# name: (UNAIDS indicator, subgroup stem, label). The estimates file gives the
# point estimate under "<stem> estimate" (or "<stem>" alone for programme
# counts) and the bounds under "<stem> lower estimate" / "<stem> upper estimate".
UNAIDS_EST = {
    "inc":           ("HIV_INCIDENCE", "All ages", "New HIV infections per 1000 uninfected population, all ages, unrounded (UNAIDS)"),
    "inc1549":       ("HIV_INCIDENCE", "Adults (15-49)", "New HIV infections per 1000 uninfected population, ages 15-49, unrounded (UNAIDS)"),
    "inc_f1549":     ("HIV_INCIDENCE", "Females Adults (15-49)", "As inc1549, women"),
    "inc_m1549":     ("HIV_INCIDENCE", "Males Adults (15-49)", "As inc1549, men"),
    "newinf":        ("NEW_INFECTIONS", "All ages", "Number of new HIV infections, all ages, unrounded (UNAIDS)"),
    "plhiv":         ("PLWH", "All ages", "People living with HIV, all ages (UNAIDS)"),
    "on_art":        ("PEOPLE_RECEIVING_ART", "All ages", "People receiving ART, all ages (UNAIDS)"),
    "know_status":   ("PLHIV_KNOWLEDGE_OF_STATUS", "All ages", "% of people living with HIV who know their status (UNAIDS)"),
    "know_on_art":   ("PERCENT_KNOW_STATUS_ON_ART", "All ages", "% of people who know their status who are on ART (UNAIDS)"),
    "vls_on_art":    ("PERCENT_ON_ART_VL_SUPPRESSED", "All ages", "% of people on ART with suppressed viral load (UNAIDS)"),
    "pmtct_cov":     ("COVERAGE_MOTHERS_RECEIVING_ARV", "", "% of pregnant women living with HIV receiving ARVs for PMTCT (UNAIDS)"),
    "mtct_rate":     ("MTCT_RATE", "", "Mother-to-child transmission rate (%) (UNAIDS)"),
    "anc_hiv_test":  ("ANC_TESTING", "Total", "HIV testing in pregnant women (%) (UNAIDS)"),
}

# name: (GAM indicator, subgroup, label). Country-reported, irregular years.
GAM = {
    "prep_users":        ("PEOPLE_ON_PREP", "Total", "People receiving PrEP (number, country-reported)"),
    "hiv_tests":         ("HIV_TESTS_VOL", "Total", "HIV tests performed (number, country-reported)"),
    "hiv_spend_total":   ("DOMESTIC_SPENDING_FUND_SOURCE", "Total", "HIV expenditure, all sources, US$ (country-reported)"),
    "hiv_spend_dompub":  ("DOMESTIC_SPENDING_FUND_SOURCE", "Domestic Public", "HIV expenditure, domestic public, US$ (country-reported)"),
    "hiv_spend_intl":    ("DOMESTIC_SPENDING_FUND_SOURCE", "International", "HIV expenditure, international sources, US$ (country-reported)"),
    "condom_use":        ("CONDOM_USE", "All sexes Adults (15-49)", "Condom use at last high-risk sex, adults 15-49 (%), country-reported"),
}

LONG_COLS = ["iso3", "year", "variable", "value", "lower", "upper", "censored",
             "value_text", "source", "indicator", "subgroup", "ref_period",
             "selected", "note"]


def check_unique(df: pd.DataFrame, what: str) -> None:
    dup = df.duplicated(["iso3", "year", "variable"], keep=False)
    if dup.any():
        raise ValueError(f"{what}: {dup.sum()} duplicated country-years, e.g.\n{df[dup].head()}")


def who_long() -> pd.DataFrame:
    parts = []
    for name, (code, dim1, _) in WHO.items():
        d = pd.read_csv(RAW / "who_gho" / f"{code}.csv", low_memory=False)
        d = d[d.SpatialDimType == "COUNTRY"]
        if dim1 is not None:
            d = d[d.Dim1 == dim1]
        elif d.Dim1.notna().any():
            raise ValueError(f"{code} has a Dim1 breakdown; choose one")
        text = d.Value.astype(str).str.strip()
        cens = text.str.extract(r"^([<>])")[0].fillna("")
        val = pd.to_numeric(d.NumericValue, errors="coerce").where(cens == "")
        ds = d.DataSourceDim.fillna("").str.replace("DATASOURCE_", "", regex=False)
        parts.append(pd.DataFrame({
            "iso3": d.SpatialDim, "year": d.TimeDim.astype(int), "variable": name,
            "value": val, "lower": pd.to_numeric(d.Low, errors="coerce"),
            "upper": pd.to_numeric(d.High, errors="coerce"), "censored": cens,
            "value_text": text,
            "source": ("WHO GHO " + d.Date.astype(str).str[:10] + np.where(ds != "", " / " + ds, "")),
            "indicator": code, "subgroup": d.Dim1.fillna(""),
            "ref_period": d.TimeDimensionValue.astype(str),
            "note": d.Comments.fillna("").astype(str).str.strip(),
        }))
    out = select_one(pd.concat(parts))
    check_unique(out[out.selected], "WHO")
    return out


def select_one(d: pd.DataFrame) -> pd.DataFrame:
    """Two WHO antenatal series (WHS4_154, PerctestedANC) publish more than one
    record for some country-years, from different surveys or reporting
    channels. The record used is the one whose reference period is the single
    calendar year, and not a multi-year survey recall window. If that
    still leaves a tie, a record reported through Global AIDS Monitoring is
    preferred to one from a WHO regional office. If a tie remains after both
    rules, no record is used and the country-year stays missing. All records
    are kept in panel_long.csv with selected = False for the ones not used."""
    single = d.ref_period == d.year.astype(str)
    gam = d.source.str.contains(" / GAM", regex=False)
    score = 2 * single.astype(int) + gam.astype(int)
    key = [d.iso3, d.year, d.variable]
    best = score.groupby(key).transform("max")
    n_best = (score == best).groupby(key).transform("sum")
    d = d.assign(selected=(score == best) & (n_best == 1))
    return d


def wb_long() -> pd.DataFrame:
    parts = []
    for name, (code, _) in WB.items():
        d = pd.read_csv(RAW / "worldbank" / f"{code}.csv")
        d = d[d.iso3.notna() & d.value.notna()]
        parts.append(pd.DataFrame({
            "iso3": d.iso3, "year": d.year.astype(int), "variable": name,
            "value": d.value.astype(float), "lower": np.nan, "upper": np.nan,
            "censored": "", "value_text": d.value.astype(str),
            "source": "World Bank WDI " + d.last_updated.astype(str), "indicator": code,
            "subgroup": "", "ref_period": d.year.astype(str), "selected": True, "note": "",
        }))
    out = pd.concat(parts)
    check_unique(out, "World Bank")
    return out


def read_unaids(name: str) -> pd.DataFrame:
    with zipfile.ZipFile(RAW / "unaids" / name) as z:
        with z.open(name.replace(".zip", ".csv")) as f:
            d = pd.read_csv(f, dtype=str)
    return d[d["Area Level"] == "2"]  # countries only


def unaids_long() -> pd.DataFrame:
    e = read_unaids("Estimates_2026_en.zip")
    e = e[e.Source == "UNAIDS_Estimates_"]
    parts = []
    for name, (code, stem, _) in UNAIDS_EST.items():
        d = e[e.Indicator_GId == code]
        pre = f"{stem} " if stem else ""
        point_labels = {f"{pre}estimate", stem} - {""}
        pt = d[d.Subgroup.isin(point_labels)]
        lo = d[d.Subgroup == f"{pre}lower estimate"].set_index(["Area ID", "Time Period"])["Data value"]
        hi = d[d.Subgroup == f"{pre}upper estimate"].set_index(["Area ID", "Time Period"])["Data value"]
        if pt.empty:
            raise ValueError(f"UNAIDS {code} / {stem}: no point estimates")
        key = pd.MultiIndex.from_frame(pt[["Area ID", "Time Period"]])
        parts.append(pd.DataFrame({
            "iso3": pt["Area ID"].values, "year": pt["Time Period"].astype(int).values,
            "variable": name, "value": pd.to_numeric(pt["Data value"], errors="raise").values,
            "lower": pd.to_numeric(lo.reindex(key), errors="raise").values,
            "upper": pd.to_numeric(hi.reindex(key), errors="raise").values,
            "censored": "", "value_text": pt["Data value"].values,
            "source": "UNAIDS estimates 2026 (unrounded)", "indicator": code,
            "subgroup": pt.Subgroup.values, "ref_period": pt["Time Period"].values,
            "selected": True, "note": pt.Footnote.fillna("").values,
        }))
    g = read_unaids("GAM_2026_en.zip")
    for name, (code, sub, _) in GAM.items():
        d = g[g.Indicator_GId == code]
        if sub is not None:
            d = d[d.Subgroup == sub]
        elif d.Subgroup.nunique() > 1:
            raise ValueError(f"GAM {code} has subgroups {d.Subgroup.unique()}; choose one")
        # PEOPLE_ON_PREP holds some country-years twice, once as reported
        # through GAM and once from ECDC or a national report. The GAM-reported
        # row is used; the other is kept in panel_long.csv, not selected.
        own = d.Source.str.startswith("UNAIDS_")
        has_own = own.groupby([d["Area ID"], d["Time Period"]]).transform("any")
        parts.append(pd.DataFrame({
            "iso3": d["Area ID"].values, "year": d["Time Period"].astype(int).values,
            "variable": name, "value": pd.to_numeric(d["Data value"], errors="raise").values,
            "lower": np.nan, "upper": np.nan, "censored": "",
            "value_text": d["Data value"].values, "source": "UNAIDS GAM 2026 / " + d.Source.str[:120].values,
            "indicator": code, "subgroup": d.Subgroup.values, "ref_period": d["Time Period"].values,
            "selected": (own | ~has_own).values, "note": d.Footnote.fillna("").values,
        }))
    out = pd.concat(parts)
    out = out[out.value.notna()]
    check_unique(out[out.selected], "UNAIDS")
    return out


def derived(long: pd.DataFrame) -> pd.DataFrame:
    """ART coverage from UNAIDS counts: people on ART / people living with HIV."""
    w = long[long.variable.isin(["on_art", "plhiv"]) & long.selected].pivot(index=["iso3", "year"], columns="variable", values="value")
    w = w.dropna()
    w = w[w.plhiv > 0]
    v = 100 * w.on_art / w.plhiv
    return pd.DataFrame({
        "iso3": v.index.get_level_values(0), "year": v.index.get_level_values(1),
        "variable": "art_cov", "value": v.values, "lower": np.nan, "upper": np.nan,
        "censored": "", "value_text": "", "source": "derived: 100 * on_art / plhiv",
        "indicator": "PEOPLE_RECEIVING_ART / PLWH", "subgroup": "All ages",
        "ref_period": v.index.get_level_values(1).astype(str), "selected": True, "note": "",
    })


def country_frame() -> pd.DataFrame:
    wb = pd.read_csv(RAW / "worldbank" / "countries.csv", keep_default_na=False)
    wb = wb[wb.region != "Aggregates"][["iso3", "name", "region", "income_group"]]
    wb = wb.rename(columns={"name": "country", "region": "wb_region"})
    who = pd.read_csv(RAW / "who_gho" / "UHC_INDEX_REPORTED.csv")
    who = who[who.SpatialDimType == "COUNTRY"][["SpatialDim", "ParentLocation"]].drop_duplicates()
    who = who.rename(columns={"SpatialDim": "iso3", "ParentLocation": "who_region"})
    return wb.merge(who, on="iso3", how="outer")


def main() -> None:
    long = pd.concat([who_long(), wb_long(), unaids_long()])
    long = pd.concat([long, derived(long)])
    long = long[long.year.between(*YEARS)].sort_values(["iso3", "variable", "year"])
    long = long[LONG_COLS]

    countries = country_frame()
    long = long[long.iso3.isin(countries.iso3)]  # drop regional aggregates
    long.to_csv(OUT / "panel_long.csv", index=False)

    used = long[long.selected]
    wide = used.pivot(index=["iso3", "year"], columns="variable", values="value")
    cens = used[used.censored != ""].pivot(index=["iso3", "year"], columns="variable", values="censored")
    cens.columns = [f"{c}_cens" for c in cens.columns]
    bounds = used[used.variable.isin(["inc", "inc1549", "newinf"])].pivot(
        index=["iso3", "year"], columns="variable", values=["lower", "upper"])
    bounds.columns = [f"{v}_{'lo' if b == 'lower' else 'hi'}" for b, v in bounds.columns]

    grid = pd.MultiIndex.from_product([countries.iso3.sort_values(), range(YEARS[0], YEARS[1] + 1)],
                                      names=["iso3", "year"])
    wide = wide.join(bounds).join(cens).reindex(grid).reset_index()
    wide = countries.merge(wide, on="iso3", how="right")
    order = ["iso3", "country", "who_region", "wb_region", "income_group", "year"]
    wide = wide[order + sorted(c for c in wide.columns if c not in order)]
    wide.to_csv(OUT / "panel_wide.csv", index=False)

    book = codebook(long, wide)
    book.to_csv(OUT / "codebook.csv", index=False)

    print(f"panel_long.csv  {len(long):,} rows, {long.variable.nunique()} variables")
    print(f"panel_wide.csv  {len(wide):,} rows, {wide.iso3.nunique()} countries, "
          f"{YEARS[0]}-{YEARS[1]}")
    print(f"codebook.csv    {len(book)} columns described")


def codebook(long: pd.DataFrame, wide: pd.DataFrame) -> pd.DataFrame:
    """One row per column of panel_wide.csv, with counts taken from the data."""
    labels = {k: v[2] for k, v in WHO.items()}
    labels |= {k: v[1] for k, v in WB.items()}
    labels |= {k: v[2] for k, v in UNAIDS_EST.items()}
    labels |= {k: v[2] for k, v in GAM.items()}
    labels["art_cov"] = "ART coverage (%), 100 x people receiving ART / people living with HIV, both UNAIDS 2026 estimates, unrounded"
    ids = {
        "iso3": "ISO 3166-1 alpha-3 country code (merge key for every source)",
        "country": "Country name as given by the World Bank",
        "who_region": "WHO region (ParentLocation in the GHO)",
        "wb_region": "World Bank region",
        "income_group": "World Bank income group, current classification at download (not year-specific)",
        "year": "Calendar year",
    }
    used = long[long.selected]
    rows = []
    for col in wide.columns:
        if col in ids:
            rows.append({"column": col, "label": ids[col]})
            continue
        base, kind = col, "value"
        for suf, k in (("_cens", "censor flag"), ("_lo", "lower bound"), ("_hi", "upper bound")):
            if col.endswith(suf) and col[: -len(suf)] in labels:
                base, kind = col[: -len(suf)], k
        u = used[used.variable == base]
        x = wide[col]
        has = x.notna()
        row = {
            "column": col,
            "label": labels[base] if kind == "value" else f"{kind} of {base}",
            "indicator": "; ".join(sorted(u.indicator.unique())),
            "subgroup_used": "; ".join(sorted(s for s in u.subgroup.unique() if s)),
            "source": "; ".join(sorted(u.source.str.replace(r" / .*", "", regex=True).unique())),
            "country_years": int(has.sum()),
            "countries": int(wide.loc[has, "iso3"].nunique()),
            "first_year": int(wide.loc[has, "year"].min()) if has.any() else None,
            "last_year": int(wide.loc[has, "year"].max()) if has.any() else None,
        }
        if kind == "value":
            row["censored_set_missing"] = int((u.censored != "").sum())
            row["records_not_selected"] = int((~long.selected & (long.variable == base)).sum())
            row["min"], row["max"] = x.min(), x.max()
        rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    main()
