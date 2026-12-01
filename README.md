# Country-year panel of new HIV infections, HIV services and health financing, 2000 to 2025

Data and code for a study of HIV service coverage, financial protection and new infections with the human immunodeficiency virus (HIV) in Southeast Asia. The repository holds a panel of 219 countries in each year from 2000 to 2025, built from the HIV estimates and Global AIDS Monitoring (GAM) data of the Joint United Nations Programme on HIV/AIDS (UNAIDS), the Global Health Observatory (GHO) of the World Health Organization (WHO) and the World Development Indicators (WDI) of the World Bank. The repository also holds the Python code that downloads these sources and writes the panel.

The study is by Jason Hung (Department of Sociology and Anthropology, Chulalongkorn University, Bangkok, Thailand) and Adrian Smith (Nuffield Department of Population Health, University of Oxford, Oxford, UK).

This panel replaces the panel of the earlier version of the study, which held four errors in the outcome, the health financing series, the coverage indices and the hospital density series. `data/CODEBOOK.md` describes each error and gives the difference between the earlier panel and this panel for incidence, the infectious disease coverage sub-index and out-of-pocket expenditure.

## Content of the panel

The panel has one row for each of the 219 countries that the World Bank or WHO lists in each year from 2000 to 2025 (5,694 rows). The countries and years of the analysis have not been chosen. The panel records 56 series, of which 27 come from WHO, 9 from the World Bank, 13 from the UNAIDS HIV estimates and 6 from UNAIDS GAM. The last series, the coverage of antiretroviral therapy (ART), is calculated from two series of the UNAIDS HIV estimates.

| Content | Columns | Source |
|---|---|---|
| New HIV infections per 1,000 uninfected population for all ages and for ages 15 to 49 (in total, for women and for men), number of new HIV infections and number of people living with HIV, unrounded | `inc`, `inc1549`, `inc_f1549`, `inc_m1549`, `newinf`, `plhiv` | UNAIDS HIV estimates |
| New HIV infections per 1,000 uninfected population, number of new HIV infections and number of people living with HIV, rounded, and HIV prevalence among adults aged 15 to 49 | `inc_who`, `newinf_who`, `plhiv_who`, `prev1549_who` | WHO |
| New HIV infections per 1,000 uninfected population for all ages and for ages 15 to 49 | `inc_wb`, `inc1549_wb` | World Bank |
| Percentage of people living with HIV who know their status, percentage of those who know their status receiving ART, number of people receiving ART and percentage of people receiving ART with a suppressed viral load | `know_status`, `know_on_art`, `on_art`, `vls_on_art` | UNAIDS HIV estimates |
| ART coverage among people living with HIV | `art_cov` (100 × `on_art` / `plhiv`), `art_cov_who`, `art_cov_wb` | UNAIDS HIV estimates, WHO, World Bank |
| Number of HIV tests, number of people receiving pre-exposure prophylaxis (PrEP) and condom use at last high-risk sex among adults aged 15 to 49 | `hiv_tests`, `prep_users`, `condom_use` | UNAIDS GAM |
| HIV spending in US dollars, in total, from domestic public sources and from international sources | `hiv_spend_total`, `hiv_spend_dompub`, `hiv_spend_intl` | UNAIDS GAM |
| ART coverage among pregnant women living with HIV for the prevention of mother-to-child transmission (PMTCT), rate of mother-to-child transmission and HIV testing of pregnant women | `pmtct_cov`, `mtct_rate`, `anc_hiv_test` | UNAIDS HIV estimates |
| ART coverage for PMTCT | `pmtct_cov_wb` | World Bank |
| Antenatal care with at least one visit and with at least four visits, and syphilis testing in antenatal care | `anc1`, `anc4`, `anc_syph_test` | WHO |
| Current health expenditure (CHE) as a percentage of gross domestic product (GDP), out-of-pocket expenditure as a percentage of CHE, domestic general government health expenditure (GGHE) as a percentage of GDP and of CHE, external health expenditure as a percentage of CHE, and CHE and GGHE per person in US dollars | `che_gdp`, `oop_che`, `gghe_gdp`, `gghe_che`, `ext_che`, `che_pc_usd`, `gghe_pc_usd` | WHO Global Health Expenditure Database |
| CHE and GGHE per person in purchasing power parity (PPP) dollars | `che_pc_ppp`, `gghe_pc_ppp` | World Bank |
| Universal health coverage (UHC) service coverage index and the sub-indices for infectious diseases and for reproductive, maternal, newborn and child health | `uhc_sci`, `uhc_infect`, `uhc_rmnch` | WHO |
| Tuberculosis treatment coverage, population using at least basic sanitation and population in malaria-endemic areas sleeping under an insecticide-treated net | `tb_tx_cov`, `sanit_basic`, `itn_use` | WHO |
| Hospitals (all, district or rural, provincial and specialised), health centres and health posts per 100,000 population, 2010 to 2014 only | `dens_hosp`, `dens_hosp_dist`, `dens_hosp_prov`, `dens_hosp_spec`, `dens_hcentre`, `dens_hpost` | WHO |
| Population, population aged 15 to 64 and GDP per person in constant 2021 PPP dollars | `pop`, `pop1564`, `gdp_pc_ppp` | World Bank |

Each row also records the ISO 3166-1 three-letter country code, the country name, the WHO region, the World Bank region and the World Bank income group. `data/codebook.csv` gives the label, indicator code, sex or age group, source, years and number of countries with a value for every column.

## Rules

No value is interpolated, copied from an earlier or later year, or replaced with a country mean. Where WHO reports only a bound, such as "<0.1", the value is missing and a column ending in `_cens` records "<" or ">". Every series which WHO or UNAIDS reports by sex, age or place of residence is restricted to one named group. Countries are matched on ISO 3166-1 three-letter codes alone. The HIV outcome is the unrounded UNAIDS 2026 estimate of new HIV infections per 1,000 uninfected population, because WHO reports the same estimate rounded to two significant figures and reports "<0.1" for 1,450 country-years, including Singapore in every year from 2013 to 2022. `data/CODEBOOK.md` sets out these rules and the decisions for particular series.

## Files

| Folder or file | Content |
|---|---|
| `data/panel_wide.csv` | The panel, one row per country and year and one column per series (5,694 rows, 73 columns) |
| `data/panel_long.csv` | Every record read for the panel, one row per country, year, series and record (156,619 rows), with the value as the source reports the value. The 41 records not used in the panel have `selected` set to False |
| `data/codebook.csv` | One row per column of `panel_wide.csv` |
| `data/CODEBOOK.md` | Sources, rules and decisions for every series, and the errors in the panel of the earlier version of the study |
| `data/raw/who_gho/` | The 38 WHO indicator files as downloaded |
| `data/raw/worldbank/` | The 12 World Bank series files and the World Bank list of countries as downloaded |
| `data/raw/manifest.json` | Address, time of download, record dates, number of rows and SHA-256 hash of every raw file, including the two UNAIDS files |
| `code/01_extract.py` | Downloads the WHO, World Bank and UNAIDS files to `data/raw/` and writes `data/raw/manifest.json` |
| `code/02_build_panel.py` | Writes `panel_wide.csv`, `panel_long.csv` and `codebook.csv` from the files in `data/raw/` |

A SHA-256 hash is a 64-character fingerprint of a file, which changes if any byte of the file changes.

## Sources and terms of use

The WHO series come from the WHO Global Health Observatory and are used under the WHO terms and conditions for datasets (https://www.who.int/about/policies/publishing/data-policy/terms-and-conditions). In the format that these terms require, the acknowledgement reads WHO, Global Health Observatory, 2026, accessed on 1 December 2026, with acknowledgement of the countries that provided the underlying data. The files in `data/raw/who_gho/` hold the WHO records without any change. In `panel_wide.csv`, values that WHO reports only as a bound are set to missing and one sex and age group is used per series. `panel_long.csv` keeps every WHO value as WHO reports the value.

The World Bank series come from the World Development Indicators, which the World Bank releases under the Creative Commons Attribution 4.0 International licence (https://datacatalog.worldbank.org/search/dataset/0037712/World-Development-Indicators). The acknowledgement reads World Bank, World Development Indicators, last updated on 11 November 2026, accessed on 1 December 2026.

The UNAIDS series come from the UNAIDS HIV estimates file and the UNAIDS GAM file at https://aidsinfo.unaids.org. The UNAIDS terms of use (https://www.unaids.org/en/terms-of-use) allow the use of the information for research with an acknowledgement of UNAIDS as the source and the address of the page, and require prior written permission from UNAIDS to reproduce substantial portions of the website. The two UNAIDS files are therefore not in this repository, and `code/01_extract.py` downloads both files again. The acknowledgement reads UNAIDS, HIV estimates 2026 and Global AIDS Monitoring 2026, https://aidsinfo.unaids.org, accessed on 1 December 2026.

WHO, the World Bank and UNAIDS have not reviewed or endorsed this repository, the panel or the study.

## Licence

The code in `code/` is under the MIT License (`LICENSE`). The data in `data/` remain under the terms of the source of each series, which are set out above.

## Environment

Python 3.13.5 with the packages in `requirements.txt` (pandas 2.2.3, numpy 2.1.3 and requests 2.31.0). Both scripts are run from the repository root with `python -I`. No R or Stata is used.

## Rebuilding the panel

The two UNAIDS files are not in this repository, so the first step downloads the two files to `data/raw/unaids/`.

```bash
python -I code/01_extract.py --sources unaids
```

```bash
python -I code/02_build_panel.py
```

When `02_build_panel.py` is run on the files in `data/raw/` and on the two UNAIDS files whose hashes are in `data/raw/manifest.json`, the script reproduces `panel_wide.csv`, `panel_long.csv` and `codebook.csv` byte for byte. UNAIDS may replace the two files at the same address. `01_extract.py` writes the hash of each downloaded file to `data/raw/manifest.json`, and `git diff data/raw/manifest.json` shows whether the hash of a new download differs from the hash of the file used here.

To download every WHO, World Bank and UNAIDS file again, `01_extract.py` is run without arguments.

```bash
python -I code/01_extract.py
```

The WHO and World Bank APIs return only the current release, so a new download may hold values revised after 1 December 2026, and the panel written from a new download may then differ from the panel in this repository.

## Status

The panel, the long file and the codebook are complete. The countries and years of the analysis have not been chosen, and the repository holds no estimates. The manuscript is not in the repository.
