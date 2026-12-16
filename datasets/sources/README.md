# Training-pool sources

Source documents for dataset1 (terminology) and dataset2 (worked reasoning). This pool is separate from the benchmark: see [../PLAN.md](../PLAN.md).

- `sources.yaml`: the document list (committed)
- `guard.py`: checks `sources.yaml` against the frozen benchmark, with no network
- `download.py`: runs the guard, then fetches the files with the benchmark's downloader
- `manifest.json`: one record per downloaded file (committed after a download)
- `raw/<id>/kk.<ext>`: the files themselves (gitignored, never committed)
- `RESEARCH.md`: how the candidates were found and checked, and what was rejected

## Run

From `datasets/`:

```bash
uv sync
uv run python sources/guard.py                         # blocklist check only
uv run python sources/download.py                      # guard, then fetch files not on disk yet
uv run python sources/download.py --only law_banks_2026
uv run python sources/download.py --include-unverified # also try needs_manual_check entries
uv run python sources/download.py --recheck            # no network: re-hash and re-check files on disk
uv run pytest                                          # guard tests + check that sources.yaml is clean
```

`download.py` takes the same options as [`benchmark/sources/download.py`](../../benchmark/sources/download.py), which it loads and points at this folder. The file format, manifest fields and language check are the same; see [the benchmark sources README](../../benchmark/sources/README.md).

## What the guard blocks

`guard.py` stops the download if any entry:

1. reuses a source id from `benchmark/sources/sources.yaml`,
2. points at a document listed in `benchmark/sources/benchmark_blocklist.yaml` (ignoring `www.`/`old.` host prefixes),
3. comes from Otbasy Bank, Halyk Bank, KazTransOil or ENPF, in any year (their websites and KASE ticker folders),
4. is another issue of a benchmark document series: the KASE annual report, KASE quarterly results or the National Bank's Monetary Policy Report.

The guard works on document identity. Text overlap is checked later, after extraction, by the n-gram check against all benchmark items.

## Adding a source

Add an entry to `sources.yaml` with the same fields as the benchmark list. Open the URL yourself first and record the page count and any caveat in `note`. Run `uv run pytest` before committing; the last test fails if the new entry trips the guard.

Laws come from the public adilet.zan.kz API (`/api/documents/by-ngr/<id>?language=kaz`). It returns JSON with the act's HTML in `document.text_content`. The extraction step needs a small reader for this format before the laws can be used.

## TLS

Certificates are always verified. `truststore` (a dependency here) makes the downloader use the operating system's verifier. adilet.zan.kz fails with certifi's bundle (`CERTIFICATE_VERIFY_FAILED: unable to get local issuer certificate`), most likely because the server does not send its full chain. Browsers and the OS verifier fill that gap; plain certifi cannot.
