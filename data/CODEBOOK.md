# Codebook of the country-year panel

This file sets out where each series of the panel comes from and every rule applied to each series. `codebook.csv` lists each column of `panel_wide.csv` with the indicator code, the sex or age group used, the source with the date of the record, the number of country-years and of countries with a value, the first and last year with a value, the number of country-years set to missing because the World Health Organization (WHO) reports only a bound, and the smallest and largest value. `code/02_build_panel.py` writes `codebook.csv` and the two panel files.

The panel records new infections with the human immunodeficiency virus (HIV), HIV testing, treatment and prevention, health financing, health service coverage and population for every country that the World Bank or WHO lists, 219 countries in all, in each year from 2000 to 2025. The countries and years of the analysis have not been chosen.

## Files

| File | Content |
|---|---|
| `panel_wide.csv` | One row per country and year (219 countries × 26 years = 5,694 rows) and one column per series. A column ending in `_cens` holds "<" or ">" where WHO reports only a bound. Columns ending in `_lo` and `_hi` hold the lower and upper bounds of the 95 percent uncertainty interval of `inc`, `inc1549` and `newinf`. |
| `panel_long.csv` | One row per country, year, series and record (156,619 rows). Each row holds the value as the source reports the value (`value_text`), the uncertainty bounds, the censor flag, the source, the indicator code, the sex or age group, the reference period, the footnote of the source (`note`) and whether the record is used in `panel_wide.csv` (`selected`). |
| `codebook.csv` | One row per column of `panel_wide.csv` (73 rows). |
| `raw/who_gho/` | One comma-separated values (CSV) file per WHO indicator (38 files), with every record and every field that the WHO application programming interface (API) returned. |
| `raw/worldbank/` | One CSV file per World Bank series (12 files) and the World Bank list of countries (`countries.csv`). |
| `raw/manifest.json` | The time of download, the address, the dates of the records, the first and last year, the number of rows and the SHA-256 hash of every raw file. A SHA-256 hash is a 64-character fingerprint of a file, which changes if any byte of the file changes. |

## Sources

| Source | Address | Release used | Downloaded |
|---|---|---|---|
| WHO Global Health Observatory (GHO) | `https://ghoapi.azureedge.net/api/<indicator>` | The record date of each indicator, given in `codebook.csv`. The HIV series are dated 31 July 2026, the health financing series of the Global Health Expenditure Database (GHED) are dated from 5 December 2025 to 10 April 2026, and the universal health coverage (UHC) series are dated 5 December 2025 | 1 December 2026 |
| World Bank World Development Indicators (WDI) | `https://api.worldbank.org/v2/country/all/indicator/<code>` | Last updated on 11 November 2026 | 1 December 2026 |
| Joint United Nations Programme on HIV/AIDS (UNAIDS), HIV estimates | `https://aidsinfo.unaids.org/public/documents/Estimates_2026_en.zip` | The 2026 round of estimates, unrounded, in a file dated 23 November 2026 | 1 December 2026 |
| UNAIDS Global AIDS Monitoring (GAM) | `https://aidsinfo.unaids.org/public/documents/GAM_2026_en.zip` | The 2026 release of the data that countries report to UNAIDS, in a file dated 23 November 2026 | 1 December 2026 |

AIDS is the acquired immunodeficiency syndrome. `raw/manifest.json` gives the exact time of each download. The WHO and World Bank APIs return only the current release, so a later download may hold different values, and the hashes in `raw/manifest.json` identify the files used here. `README.md` sets out the terms of use of each source.

## Rules applied to every series

1. **No imputation.** No value is interpolated, copied from an earlier or later year, or replaced with a country mean. A country-year for which the source reports no value is missing.
2. **A bound is recorded as missing and not as the bound.** WHO reports some values only as a bound, such as "<0.1", "<500" or ">98". For these country-years the value is missing and `<var>_cens` holds "<" or ">". `panel_long.csv` keeps the text as WHO reports the text in `value_text`. The column `censored_set_missing` of `codebook.csv` gives the number of such country-years for each series.
3. **One sex and age group per series, chosen by name.** Every series which WHO or UNAIDS reports by sex, age or place of residence is restricted to one named group, such as both sexes, all ages or total residence, before the series are merged. `code/02_build_panel.py` stops with an error if any country-year then holds more than one record.
4. **Countries are matched on ISO3 codes alone.** ISO3 codes are the three-letter country codes of the ISO 3166-1 standard. Regional and income-group aggregates are dropped.
5. **The outcome is the unrounded UNAIDS estimate.** The HIV outcome is the unrounded UNAIDS estimate of new HIV infections per 1,000 uninfected population. The WHO and World Bank copies of the same estimate are kept for comparison only.

## Decisions for particular series

**New HIV infections (`inc`, `inc1549`, `inc_f1549`, `inc_m1549`, `newinf`).** These series come from the UNAIDS 2026 estimates file, using only the rows whose `Source` is `UNAIDS_Estimates_`, which are the rows of the 2026 round. In all 2,134 country-years for which WHO reports a number, the WHO value equals the UNAIDS value rounded to two significant figures, so the WHO series is a rounded copy of the UNAIDS series. WHO reports "<0.1" for 1,450 country-years worldwide, including Singapore in every year from 2013 to 2022 and Cambodia, Indonesia, Malaysia and Viet Nam in 2022. The UNAIDS file gives an unrounded value for each of these country-years. UNAIDS reports no estimates for Brunei Darussalam.

**World Bank copies of the incidence estimate (`inc_wb`, `inc1549_wb`).** The World Bank series SH.HIV.INCD.TL.P3 and SH.HIV.INCD.ZS reproduce UNAIDS estimates. In Southeast Asia from 2013 to 2022, the World Bank values differ from `inc` by up to 0.061 new infections per 1,000 uninfected population. For Singapore in 2022, the World Bank reports 0.10 and the UNAIDS 2026 estimates file reports 0.039. These two series are not used as the outcome.

**Coverage of antiretroviral therapy (ART) (`art_cov`).** `art_cov` equals 100 × the number of people receiving ART divided by the number of people living with HIV, both for all ages and both from the UNAIDS 2026 estimates. The WHO copy (`art_cov_who`) is rounded and reports ">98" for 2 country-years.

**Coverage of ART for the prevention of mother-to-child transmission (PMTCT) (`pmtct_cov`).** The UNAIDS estimates file also holds rows of the 2025 round and country-reported rows for this indicator. Only the rows of the 2026 round are used. UNAIDS gives no value for Brunei Darussalam, Singapore or Timor-Leste in any year. Values above 100 (74 country-years worldwide, none in Southeast Asia from 2013 to 2022) are kept as UNAIDS reports the values and are not capped at 100. `pmtct_cov_wb` is the World Bank copy, which has no values for Brunei Darussalam, Indonesia, Singapore or Timor-Leste.

**HIV testing of pregnant women (`anc_hiv_test`).** Only the rows of the 2026 round are used, which give a value for 903 country-years in 86 countries. The UNAIDS estimates file also holds 1,070 rows of this indicator from three other sources, 706 rows whose `Source` is "Spectrum (ANC Editor)", 356 rows whose `Source` is "Global AIDS Monitoring (GAM) Online Reporting Tool" and 8 rows whose `Source` is "HIV/AIDS surveillance in Europe". Spectrum is the modelling software that country teams use to produce the UNAIDS estimates. None of the 1,070 rows is used. In Southeast Asia, every one of these rows equals 98 for Malaysia (7 rows), Singapore (4 rows) and Thailand (9 rows), 9 of the 10 rows equal 98 for Cambodia and 2 of the 6 rows equal 98 for Viet Nam. For Indonesia, the Lao People's Democratic Republic, Myanmar and Timor-Leste, no row equals 98. In Southeast Asia from 2013 to 2022, the 2026-round series has values for Cambodia, the Lao People's Democratic Republic, Malaysia and Timor-Leste only. Worldwide, 22 values of the 2026-round series exceed 100 and are kept as UNAIDS reports the values, including Malaysia in 2022 (100.6).

**Antenatal care with at least four visits (`anc4`, WHO WHS4_154) and syphilis testing in antenatal care (`anc_syph_test`, WHO PerctestedANC).** These two are the only WHO series with more than one record for some country-years, from different surveys or reporting channels. Many WHS4_154 records refer to a survey recall period of several years, such as "2018-2023", and not to one calendar year. The record used is the record whose reference period is the calendar year of the row. If more than one record remains, a record reported through GAM is used in place of a record from a WHO regional office. If more than one record still remains, the country-year is missing. Under these rules, 24 `anc4` records and 14 `anc_syph_test` records are not used, and `panel_long.csv` keeps every one of these records with `selected` set to False.

**People receiving pre-exposure prophylaxis (PrEP) (`prep_users`).** For Georgia, Kyrgyzstan and Ukraine in 2022, the GAM file holds a value reported through GAM and a value from the European Centre for Disease Prevention and Control (ECDC). The value reported through GAM is used, and `panel_long.csv` keeps the ECDC value with `selected` set to False. The two values are equal for Georgia (958) and differ for Kyrgyzstan (246 through GAM, 491 from ECDC) and Ukraine (9,075 through GAM, 5,710 from ECDC).

**HIV spending (`hiv_spend_total`, `hiv_spend_dompub`, `hiv_spend_intl`).** These series are the GAM indicator "Country-reported HIV expenditure by funding source" (code DOMESTIC_SPENDING_FUND_SOURCE), in US dollars, in total, from domestic public sources and from international sources. Countries report in irregular years. In Southeast Asia from 2013 to 2022, the number of years with a value per country runs from 1 (Brunei Darussalam) to 8 (Indonesia).

**Health financing (`che_gdp`, `oop_che`, `gghe_gdp`, `gghe_che`, `ext_che`, `che_pc_usd`, `gghe_pc_usd`).** These series come from the WHO GHED for 2000 to 2023. The seven series are current health expenditure (CHE) as a percentage of gross domestic product (GDP), out-of-pocket expenditure as a percentage of CHE, domestic general government health expenditure (GGHE) as a percentage of GDP and of CHE, external health expenditure as a percentage of CHE, and CHE and GGHE per person in US dollars. CHE and GGHE per person in purchasing power parity (PPP) dollars (`che_pc_ppp`, `gghe_pc_ppp`) come from the World Bank, because the WHO API returned no rows for the two WHO PPP series on 1 December 2026. A PPP dollar buys the same quantity of goods and services in every country.

**UHC service coverage (`uhc_sci`, `uhc_infect`, `uhc_rmnch`).** These series are the UHC service coverage index of Sustainable Development Goal (SDG) indicator 3.8.1 and two of the sub-indices of the index, for infectious diseases and for reproductive, maternal, newborn and child health. The three series come from the WHO release dated 5 December 2025, which gives a value for each year from 2000 to 2023. The levels in this release differ from the levels in the release used for the earlier version of the study. In Southeast Asia from 2013 to 2022, the mean of the infectious disease sub-index is 82.3 in this release, against 63.6 in the earlier panel. In this release, the infectious disease sub-index of Singapore is 100 in every year.

**Tuberculosis treatment, sanitation and insecticide-treated nets (`tb_tx_cov`, `sanit_basic`, `itn_use`).** These series come from WHO. `tb_tx_cov` has 5 values above 100 (the Bahamas in 2021 and 2022, Cuba in 2022, Fiji in 2022 and Rwanda in 2023), which are kept as WHO reports the values. `sanit_basic` uses the group for total residence. `itn_use` has values for 40 countries, all in Africa, and no value for any country of Southeast Asia.

**Density of health facilities (`dens_hosp`, `dens_hpost`, `dens_hcentre`, `dens_hosp_dist`, `dens_hosp_prov`, `dens_hosp_spec`, WHO DEVICES00 to DEVICES05).** WHO reports these series for 2010 to 2014 only, with one or two years for each country. DEVICES00 is the density of all hospitals, and DEVICES04 is the density of provincial hospitals. No country has a value after 2014, so a regression over 2013 to 2022 with a fixed effect for each country cannot use these series unless the values are copied to later years, which this panel does not do.

**Income group (`income_group`).** This is the World Bank income classification in the list of countries downloaded on 1 December 2026, and every year of a country holds the same value.

## WHO series for which the API returned no rows

The WHO catalogue lists the six indicators below, but on 1 December 2026 the WHO API returned no rows for these indicators. The last column names the series used in place of each.

| WHO code | Content | Series used in place |
|---|---|---|
| GHED_CHE_pc_PPP_SHA2011 | Current health expenditure per person, PPP dollars | World Bank SH.XPD.CHEX.PP.CD |
| GHED_GGHE-D_pc_PPP_SHA2011 | Domestic general government health expenditure per person, PPP dollars | World Bank SH.XPD.GHED.PP.CD |
| TB_effective_treatment_coverage | Tuberculosis effective treatment coverage, percent | WHO TB_1, tuberculosis treatment coverage, percent |
| WHS4_99 | ART coverage among pregnant women living with HIV for PMTCT, percent | UNAIDS COVERAGE_MOTHERS_RECEIVING_ARV and World Bank SH.HIV.PMTC.ZS |
| HIV_0000000015 | Number of pregnant women living with HIV who received ART for PMTCT | UNAIDS COVERAGE_MOTHERS_RECEIVING_ARV, which gives the coverage and not the number |
| HIV_0000000028 | HIV tests performed per 1,000 population | UNAIDS GAM HIV_TESTS_VOL, which gives the number of tests from 2019 onwards |

## Raw series downloaded and not used in the panel

`code/01_extract.py` also downloads the 11 WHO HIV series below, which are kept in `raw/who_gho/` for reference. Five of the 11 series have a counterpart in the panel, taken from the same two UNAIDS files as the outcome. Six have no counterpart in the panel.

| WHO code | Content | Series used in the panel |
|---|---|---|
| HIV_STATUSKNOWNHIV | Percentage of people living with HIV who know their status | `know_status` (UNAIDS estimates) |
| HIV_STATUSKNOWNART | Percentage of people who know their status receiving ART | `know_on_art` (UNAIDS estimates) |
| HIV_0000000009 | Reported number of people receiving ART | `on_art` (UNAIDS estimates) |
| HIV_0000000027 | Number of HIV tests performed for which the result was received | `hiv_tests` (UNAIDS GAM) |
| HIV_CONDOMUSE_PERCENT | Condom use at last high-risk sex, percent | `condom_use` (UNAIDS GAM), condom use at last high-risk sex among adults aged 15 to 49 |
| HIV_VIRALLOADSUPPRESSED | Percentage of people living with HIV with a suppressed viral load | None. `vls_on_art` (UNAIDS estimates) gives suppression among people receiving ART |
| HIV_0000000020 | Estimated number of pregnant women living with HIV | None |
| HIV_0000000021 | Number of pregnant women living with HIV needing ART for PMTCT | None. `pmtct_cov` gives the coverage |
| HIV_0000000016 | Number of pregnant women living with HIV who received ART for PMTCT | None. `pmtct_cov` gives the coverage |
| HIV_NSP_COVERAGE_RATE | Needle and syringe programme coverage among people who inject drugs, per year | None |
| HIV_OAMT_COVERAGE_PERCENT | Coverage of opioid agonist maintenance therapy, percent | None |

`code/01_extract.py` also downloads three World Bank series which the panel does not use, SH.HIV.INCD (adults aged 15 to 49 newly infected with HIV), SH.HIV.INCD.TL (adults and children newly infected with HIV) and SH.DYN.AIDS.ZS (prevalence of HIV, percentage of the population aged 15 to 49). The panel uses `newinf` from UNAIDS and `prev1549_who` from WHO for these quantities.

## Errors in the panel of the earlier version, corrected here

The panel of the earlier version of the study (`merged_data_CLEAN.csv`, not in this repository) was built from the same WHO indicators and held four errors, which this panel corrects.

1. The incidence outcome (WHO SDGHIV) was downloaded without a filter on sex, and the reshaping step kept the first record of each country-year, so each country-year held the value for both sexes, for men or for women, depending on the order in which the API returned the records. Values reported as "<0.1" were stored as 0.1.
2. The two UHC sub-indices, current health expenditure and out-of-pocket expenditure were linearly interpolated, and the first and last reported values were copied to the earlier and later years.
3. The variable named `Hospitals_Density` was WHO DEVICES04, the density of provincial hospitals only, and the values for 2010 to 2014 were copied to every later year up to 2022.
4. Appendix 1 of the earlier version listed some countries under the names of other countries. The data rows were matched on ISO3 codes, so the estimates were not affected.

For 2013 to 2022 in the nine countries of the earlier version, the mean absolute difference between the earlier panel and this panel is 0.040 new infections per 1,000 uninfected population for incidence (largest difference 0.141), 19.8 points for the infectious disease UHC sub-index (largest 38.6) and 0.25 percentage points for out-of-pocket expenditure as a percentage of CHE (largest 13.3, for Cambodia in 2021, where the earlier value is 54.9 and the current WHO value is 41.7).
