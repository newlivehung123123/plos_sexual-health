"""Download every series used in the rebuilt panel, exactly as published.

Sources
  WHO Global Health Observatory OData API  https://ghoapi.azureedge.net/api/
  World Bank Indicators API v2             https://api.worldbank.org/v2/
  UNAIDS AIDSinfo bulk files               https://aidsinfo.unaids.org/dataset

Every WHO indicator is downloaded for all countries and all years, with no
filters, so that no row is chosen at download time. Each record is saved with
all of its fields (including the display string `Value`, which shows "<0.1"
style entries, and the uncertainty bounds `Low` and `High`). Selection of sex,
age and years happens later, in 02_build_panel.py, where it can be read.

Output
  data/raw/who_gho/<INDICATOR>.csv     one file per WHO indicator, all fields
  data/raw/worldbank/<INDICATOR>.csv   one file per World Bank indicator
  data/raw/worldbank/countries.csv     ISO3 codes, region, income group
  data/raw/unaids/*.zip                UNAIDS 2026 estimates and GAM files, as
                                       published (not redistributed; UNAIDS
                                       terms allow research extracts only)
  data/raw/manifest.json               download time, row counts, SHA-256

Run from the repository root:
  python code/01_extract.py                    all sources
  python code/01_extract.py --sources unaids   one or more of who,wb,unaids
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
GHO_DIR = RAW / "who_gho"
WB_DIR = RAW / "worldbank"

UNAIDS_DIR = RAW / "unaids"

GHO_BASE = "https://ghoapi.azureedge.net/api/"
WB_BASE = "https://api.worldbank.org/v2/"
UNAIDS_BASE = "https://aidsinfo.unaids.org/public/documents/"

# UNAIDS 2026 release. The estimates file holds the unrounded Spectrum values.
# WHO's GHO shows the same estimates rounded, and shows "<0.1" for any value
# below 0.1 per 1000.
UNAIDS_FILES = {
    "Estimates_2026_en.zip": "UNAIDS HIV estimates 1990 to 2025, unrounded, 2026 round",
    "GAM_2026_en.zip": "Global AIDS Monitoring country-reported programme data, 2026 release",
}

# WHO Global Health Observatory indicators, grouped by role in the paper.
GHO_INDICATORS = {
    # Outcome and its building blocks
    "SDGHIV": "New HIV infections (per 1000 uninfected population)",
    "HIV_0000000026": "Number of new HIV infections",
    "HIV_0000000001": "Estimated number of people (all ages) living with HIV",
    "MDG_0000000029": "Prevalence of HIV among adults aged 15 to 49 (%)",
    # Health financing
    "GHED_CHEGDP_SHA2011": "Current health expenditure (CHE) as % of GDP",
    "GHED_OOPSCHE_SHA2011": "Out-of-pocket expenditure as % of CHE",
    "GHED_GGHE-DGDP_SHA2011": "Domestic general government health expenditure as % of GDP",
    "GHED_GGHE-DCHE_SHA2011": "Domestic general government health expenditure as % of CHE",
    "GHED_EXTCHE_SHA2011": "External health expenditure as % of CHE",
    "GHED_CHE_pc_US_SHA2011": "CHE per capita in US$",
    "GHED_GGHE-D_pc_US_SHA2011": "Domestic general government health expenditure per capita in US$",
    # UHC service coverage index and sub-indices
    "UHC_INDEX_REPORTED": "UHC Service Coverage Index (SDG 3.8.1)",
    "UHC_SCI_INFECT": "UHC Service Coverage sub-index on infectious diseases",
    "UHC_SCI_RMNCH": "UHC Service Coverage sub-index on reproductive, maternal, newborn and child health",
    # Tracers behind the infectious disease sub-index
    "HIV_ARTCOVERAGE": "Estimated ART coverage among people living with HIV (%)",
    "TB_1": "Tuberculosis treatment coverage (%)",
    "WSH_SANITATION_BASIC": "Population using at least basic sanitation services (%)",
    "MALARIA_ITN_USE": "Population in malaria-endemic areas who slept under an ITN (%)",
    # HIV-specific programme indicators
    "HIV_0000000020": "Estimated number of pregnant women living with HIV",
    "HIV_0000000021": "Pregnant women living with HIV needing ARVs for PMTCT (number)",
    "HIV_0000000016": "Pregnant women living with HIV who received ARVs for PMTCT (number)",
    "HIV_STATUSKNOWNHIV": "% of people living with HIV who know their status",
    "HIV_STATUSKNOWNART": "% of people who know their status receiving ART",
    "HIV_VIRALLOADSUPPRESSED": "% of people living with HIV with suppressed viral load",
    "HIV_0000000009": "Reported number of people receiving ART",
    "HIV_0000000027": "HIV tests performed where results were received (number)",
    "HIV_CONDOMUSE_PERCENT": "Condom use at last high-risk sex (%)",
    "HIV_NSP_COVERAGE_RATE": "NSP coverage among PWID per year (rate)",
    "HIV_OAMT_COVERAGE_PERCENT": "Coverage of opioid agonist maintenance therapy (%)",
    # Antenatal care
    "WHS4_154": "Antenatal care coverage, at least four visits (%)",
    "ANC_ATLEAST1VISIT_PERCENT": "Antenatal care coverage, at least one visit (%)",
    "PerctestedANC": "ANC attendees tested for syphilis (%)",
    # Facility densities. The 2025 submission used DEVICES01 and DEVICES04 and
    # labelled DEVICES04 "hospitals"; WHO defines it as provincial hospitals
    # only. DEVICES00 is the all-hospital total.
    "DEVICES00": "Hospitals per 100 000 population (all)",
    "DEVICES01": "Health posts per 100 000 population",
    "DEVICES02": "Health centres per 100 000 population",
    "DEVICES03": "District/rural hospitals per 100 000 population",
    "DEVICES04": "Provincial hospitals per 100 000 population",
    "DEVICES05": "Specialized hospitals per 100 000 population",
}

# Listed in WHO's indicator catalogue but returning no data on 2026-12-01, so
# replaced above: GHED_CHE_pc_PPP_SHA2011, GHED_GGHE-D_pc_PPP_SHA2011,
# TB_effective_treatment_coverage, WHS4_99, HIV_0000000015, HIV_0000000028.

# World Bank indicators. The SH.HIV series are UNAIDS estimates republished by
# the World Bank (source 2, World Development Indicators); they give a second,
# independently downloaded copy of the HIV outcome and PMTCT coverage, and the
# per-capita PPP spending series that WHO's API no longer serves.
WB_INDICATORS = {
    "SP.POP.TOTL": "Population, total",
    "SP.POP.1564.TO": "Population ages 15-64, total",
    "NY.GDP.PCAP.PP.KD": "GDP per capita, PPP (constant 2021 international $)",
    "SH.HIV.INCD.ZS": "Incidence of HIV, ages 15-49 (per 1,000 uninfected population ages 15-49)",
    "SH.HIV.INCD.TL.P3": "Incidence of HIV, all ages (per 1,000 uninfected population)",
    "SH.HIV.INCD": "Adults (ages 15-49) newly infected with HIV",
    "SH.HIV.INCD.TL": "Adults and children newly infected with HIV",
    "SH.DYN.AIDS.ZS": "Prevalence of HIV, total (% of population ages 15-49)",
    "SH.HIV.ARTC.ZS": "Antiretroviral therapy coverage (% of people living with HIV)",
    "SH.HIV.PMTC.ZS": "Antiretroviral therapy coverage for PMTCT (% of pregnant women living with HIV)",
    "SH.XPD.CHEX.PP.CD": "Current health expenditure per capita, PPP (current international $)",
    "SH.XPD.GHED.PP.CD": "Domestic general government health expenditure per capita, PPP (current international $)",
}

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "research-data-extraction/1.0"})
# aidsinfo.unaids.org answers HTTP 403 to non-browser user agents.
BROWSER_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")


def get_json(url: str, params: dict | None = None, tries: int = 5) -> dict | list:
    """GET a JSON document, retrying on network errors and 5xx responses."""
    for attempt in range(1, tries + 1):
        try:
            r = SESSION.get(url, params=params, timeout=180)
            if r.status_code >= 500:
                raise requests.HTTPError(f"HTTP {r.status_code}")
            r.raise_for_status()
            return r.json()
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as e:
            if attempt == tries:
                raise
            wait = 5 * attempt
            print(f"    retry {attempt} after {e!s} (waiting {wait}s)")
            time.sleep(wait)
    raise RuntimeError("unreachable")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_gho(code: str) -> pd.DataFrame:
    """All records of one GHO indicator, following OData paging links."""
    url, rows = GHO_BASE + code, []
    while url:
        doc = get_json(url)
        rows.extend(doc.get("value", []))
        url = doc.get("@odata.nextLink")
    return pd.DataFrame(rows)


def fetch_wb_countries() -> pd.DataFrame:
    doc = get_json(WB_BASE + "country", {"format": "json", "per_page": 1000})
    out = []
    for c in doc[1]:
        out.append({
            "iso3": c["id"],
            "iso2": c["iso2Code"],
            "name": c["name"],
            "region": c["region"]["value"],
            "income_group": c["incomeLevel"]["value"],
            "lending_type": c["lendingType"]["value"],
        })
    return pd.DataFrame(out)


def fetch_wb(code: str) -> pd.DataFrame:
    params = {"format": "json", "per_page": 20000, "date": "1990:2025"}
    first = get_json(f"{WB_BASE}country/all/indicator/{code}", params)
    pages, rows = first[0]["pages"], list(first[1] or [])
    for p in range(2, pages + 1):
        rows.extend(get_json(f"{WB_BASE}country/all/indicator/{code}", {**params, "page": p})[1] or [])
    return pd.DataFrame([{
        "iso3": r["countryiso3code"],
        "country": r["country"]["value"],
        "year": int(r["date"]),
        "value": r["value"],
        "indicator": code,
        "last_updated": first[0].get("lastupdated"),
    } for r in rows])


def fetch_unaids(name: str, dest: Path) -> dict:
    """Download one AIDSinfo bulk file and return its HTTP metadata."""
    with SESSION.get(UNAIDS_BASE + name, headers={"User-Agent": BROWSER_UA},
                     stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
        return {"url": UNAIDS_BASE + name, "last_modified": r.headers.get("Last-Modified")}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", default="who,wb,unaids",
                    help="comma-separated subset of who,wb,unaids")
    sources = set(ap.parse_args().sources.split(","))

    mpath = RAW / "manifest.json"
    manifest = json.loads(mpath.read_text()) if mpath.exists() else {}
    manifest.update({"gho_base": GHO_BASE, "wb_base": WB_BASE, "unaids_base": UNAIDS_BASE})
    now = lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")

    if "who" in sources:
        GHO_DIR.mkdir(parents=True, exist_ok=True)
        manifest["who_gho"] = {"downloaded_utc": now()}
        download_who(manifest["who_gho"])
    if "wb" in sources:
        WB_DIR.mkdir(parents=True, exist_ok=True)
        manifest["worldbank"] = {"downloaded_utc": now()}
        download_wb(manifest["worldbank"])
    if "unaids" in sources:
        UNAIDS_DIR.mkdir(parents=True, exist_ok=True)
        manifest["unaids"] = {"downloaded_utc": now()}
        for name, label in UNAIDS_FILES.items():
            print(f"UNAIDS {name}")
            path = UNAIDS_DIR / name
            meta = fetch_unaids(name, path)
            manifest["unaids"][name] = {"label": label, **meta,
                                        "bytes": path.stat().st_size, "sha256": sha256(path)}

    mpath.write_text(json.dumps(manifest, indent=2))
    print("done", now())


def download_who(out: dict) -> None:
    for code, label in GHO_INDICATORS.items():
        print(f"WHO {code}")
        df = fetch_gho(code)
        if df.empty:
            raise RuntimeError(f"WHO {code} returned no rows; replace it in GHO_INDICATORS")
        path = GHO_DIR / f"{code}.csv"
        df.to_csv(path, index=False)
        out[code] = {
            "label": label,
            "rows": int(len(df)),
            "record_dates": sorted(df["Date"].str[:10].dropna().unique().tolist()) if "Date" in df else [],
            "years": [int(df["TimeDim"].min()), int(df["TimeDim"].max())] if len(df) else None,
            "sha256": sha256(path),
        }
        time.sleep(0.5)


def download_wb(out: dict) -> None:
    print("World Bank country list")
    countries = fetch_wb_countries()
    path = WB_DIR / "countries.csv"
    countries.to_csv(path, index=False)
    out["countries"] = {"rows": int(len(countries)), "sha256": sha256(path)}

    for code, label in WB_INDICATORS.items():
        print(f"World Bank {code}")
        df = fetch_wb(code)
        path = WB_DIR / f"{code}.csv"
        df.to_csv(path, index=False)
        out[code] = {
            "label": label,
            "rows": int(len(df)),
            "last_updated": df["last_updated"].iloc[0] if len(df) else None,
            "sha256": sha256(path),
        }


if __name__ == "__main__":
    main()
