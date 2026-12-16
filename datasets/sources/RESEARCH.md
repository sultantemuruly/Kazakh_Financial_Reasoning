# Training-pool source research (2026-12-16)

How the documents in [sources.yaml](sources.yaml) were found and checked, and which candidates were rejected. Nothing was downloaded during this research: each file was read in a browser to check its status, size, page count and whether it has a Kazakh text layer. The downloader's own language check (`kk_ratio`, see the benchmark sources README) runs again on download.

## How each candidate was checked

1. **Found** through the KASE issuer disclosure API (`kase.kz/api/companies/documents?language=kz&org_code=<ticker>`, reporting category, 2022 onwards), the publishers' own report pages (KDIF, Eurasia Insurance, VTB Kazakhstan, NBK, ARDFM on gov.kz), the adilet.zan.kz document API, and web search.
2. **Opened** each URL: HTTP status, size and content type.
3. **Text layer.** The PDF's page objects, embedded fonts, images and ToUnicode maps were counted. A file with Kazakh-specific letters (ә ғ қ ң ө ұ ү һ і) in its font maps has a real Kazakh text layer. A file with no fonts and one image per page is a scan. Encrypted files could not be read this way and are marked `needs_manual_check`.
4. **Laws.** The adilet API gives the act's status (`yts` means it has lost force), the date of the last update and the full text, from which word count and the Kazakh letter ratio were measured (0.13 to 0.16 for every listed law).
5. **Blocklist.** `guard.py` compares every entry with the benchmark source list and blocklist (see README). All 42 entries pass.

## Accepted: 42 documents

| Group | Entries | Size |
|---|---|---|
| Laws (adilet) | banks (2026 law), insurance activity, securities market, payments, microfinance, National Bank, investment funds, collection, credit bureaus, deposit insurance, accounting, Social Code (pensions) | ~420k words |
| Deposit insurance fund (KDIF) | annual reports 2021, 2022, 2024 and 2025 (2023 is already in the pool), financial statements 2024 | ~260 pages |
| Banks | Bank CenterCredit AR 2022-2024 and FS 2024; Alatau City Bank (ex-Jusan) FS 2024-2025; Eurasian Bank AR 2022 and 2025; VTB Kazakhstan FS 2024 | ~1,050 pages plus Eurasian Bank 2025 (encrypted, not counted) |
| Development and quasi-state | Baiterek AR 2023-2025, Kazakhstan Housing Company AR 2025, Samruk-Kazyna AR 2025, KazMunayGas AR 2023 and 2025, KEGOC FS 2023, Kazakhtelecom AR 2022, Air Astana AR 2025 and H1 2026 statements | ~1,500 pages |
| Insurance | Eurasia Insurance consolidated FS 2024 and 2025 | ~170 pages |
| Regulators | NBK Financial Stability Report 2025, NBK annual report 2025, ARDFM paper on AI in the financial sector (Dec 2026) | ~270 pages |

Page counts per file are in each entry's `note`.

## Doubtful, kept with a flag

| Entry | Why |
|---|---|
| `nbk_fsr_2025`, `nbk_ar_2025` | Same publisher as two benchmark documents (Monetary Policy Reports). A different series, so the guard allows it, but macro sections may reuse MPR sentences. The n-gram check decides which passages survive. |
| `eurasian_bank_ar_2025`, `eurasia_insurance_fs_2025` | Encrypted PDFs. The first download confirmed a Kazakh text layer (kk_ratio 0.14), so the manual-check flag was removed. |
| `kdif_ar_2021` | 423 images in 52 pages; some pages may be image-only. |
| `khc_ar_2025` | Mortgage programmes, the same topic area as the excluded Otbasy Bank, from a different company. |

## Rejected

| Candidate | Reason |
|---|---|
| Otbasy, Halyk, KazTransOil, ENPF (any year), including Halyk Life | Track B companies (PLAN.md) |
| Other KASE annual reports, KASE quarterly results, KASE ESG and meeting reports | Same publisher and series as two benchmark documents |
| Other NBK Monetary Policy Reports | Same series as two benchmark documents |
| Law on the Insurance Payments Guarantee Fund (Z030000423_) | Its subject is the same as the blocklisted ARDFM guarantee-fund explainer used by a final Track A item |
| Law on Banks Z950002444_ (1995) | Replaced by the 2026 law, which is listed |
| Pension law Z1300000105, Budget Code K080000095_ | Lost force (adilet status `yts`) |
| Tax Code on adilet (K2500000214) | Already in the pool as `tax_code_2026` |
| KEGOC `kegcp_2021_kaz.pdf` | Named Kazakh, but its fonts have no Kazakh letters |
| KMG AR 2024 on KASE (`kmgzp_2024_kaz_pdf.pdf`) | Same document as `kmg_ar_2024`, already in the pool |
| BCC FS 2025, BCC H1 2026, KDIF FS 2022 and 2025 | Scanned images, no text layer |
| KMG FS 2023 | 989 images for 99 pages, mostly scanned |
| Air Astana FS 2023, Eurasian Bank AR 2023 | Encrypted and smaller than other years of the same issuer, so not worth a manual check |
| lifeinsurance.kz audited FS 2024 | Publisher unclear (an information site, not the insurer) |
| gov.kz "life situation" pages | 140 to 260 words each, too thin |
| ADB Kazakhstan fact sheet | 3 pages |
| Atameken-Agro AR 2025 | Agricultural company, 95 MB, little finance text |

## Gaps

- **Insurance** has one insurer (Eurasia) plus the insurance law. Other insurers on KASE did not publish Kazakh reports in the API.
- **Pensions** rest on the Social Code alone, since ENPF is excluded.
- **Consumer finance** explainers (fingramota.kz, ARDFM news) are short pages; they could be added later as a batch.

## Licenses

Laws and ARDFM papers are official texts (`official_public`, Copyright Law Art. 8). Company and NBK reports are `quote_with_citation`: they are used to train and to draw terms and figures from, and no passage is redistributed verbatim. KASE's site footer requires written permission to copy KASE's own materials; the issuer reports it hosts belong to the issuers.

## Download result (2026-12-16)

All 42 files downloaded on a local machine. The language check reads every one as Kazakh (kk_ratio 0.13 to 0.16), with no mismatches.
