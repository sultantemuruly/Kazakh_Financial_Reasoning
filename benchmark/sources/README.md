# Sources

Raw source documents for the Kazakh financial reasoning benchmark.

- `sources.yaml`: the document list (committed)
- `download.py`: fetches the files and checks their language
- `manifest.json`: one record per downloaded file (committed)
- `raw/<id>/<lang>.<ext>`: the files themselves (gitignored, never committed)

The download makes no LLM calls and no web searches. It only requests the exact URLs in `sources.yaml`.

## Rerun the download

From `benchmark/`:

```bash
uv sync
uv run python sources/download.py                       # fetch files that are not on disk yet
uv run python sources/download.py --force               # re-fetch everything
uv run python sources/download.py --only kase_ar_2025   # one or more ids
uv run python sources/download.py --include-unverified  # also try needs_manual_check entries
uv run python sources/download.py --recheck             # no network: re-hash and re-check files on disk
```

Other options: `--timeout` (seconds per request, default 60), `--retries` (default 3) and `--backoff` (base seconds, doubled after each retry). Retries happen only after network errors or HTTP 408/425/429/5xx. A 404 fails at once.

At the end the script prints what was downloaded, skipped and failed, which entries need a manual check, and which files' languages do not match their labels. The exit code is 1 if any file failed.

To add a source, add an entry to `sources.yaml`. Use the final, direct file URL (no redirects) that you have opened yourself. If you can't confirm one, set `needs_manual_check: true` and explain why in `note`.

Tests for the language check: `uv run pytest sources`.

## `sources.yaml` fields

| Field | Meaning |
|---|---|
| `id` | Unique key, `[a-z0-9_]+`. Also the folder name under `raw/`. |
| `publisher` | Organisation that publishes the document. |
| `topic` | One of `banking`, `capital_markets`, `monetary_policy`, `tax`, `pensions`, `insurance`, `mortgages`, `accounting`. |
| `license` | `official_public`: official state text or statistics. Official texts are not copyrighted under Copyright Law Art. 8, and NBK statistics carry their own data-usage terms. `quote_with_citation`: corporate or press text. Quote short passages with a citation and never redistribute the full file. |
| `year` | Year the document covers or was issued. |
| `files` | Maps a language to a URL. Only `kk` (benchmark text) and `en` (reference for checking meaning) are allowed. Use `{url, ext, license}` when the URL has no file extension (e.g. NBK `/file/download/<id>`) or when one file's license differs from the entry's (e.g. an unofficial English translation of an official text). |
| `needs_manual_check` | `true` if the URL could not be confirmed. Skipped unless `--include-unverified` is passed. |
| `note` | Provenance, caveats and the reason for a manual check. |

## `manifest.json` fields

`files.<id>.<lang>` holds:

| Field | Meaning |
|---|---|
| `url` | URL from `sources.yaml`. |
| `final_url` | URL after redirects. |
| `redirected` | `true` if `final_url` differs from `url`. Check that it still points to the same document. |
| `path` | Saved file, relative to `sources/`. |
| `downloaded_at` | UTC time of the download (ISO 8601). |
| `http_status` | HTTP status of the final response. |
| `size_bytes` | File size in bytes. |
| `sha256` | SHA-256 of the file. Compare it after a rerun to see whether the publisher changed the file. |
| `content_type` | `Content-Type` header returned by the server. |
| `license` | License of this file (the per-file override if there is one, otherwise the entry's). |
| `declared_lang` | Language from `sources.yaml`. |
| `detected_lang` | `kk`, `ru`, `en` or `unknown` (too little extractable text, e.g. a scanned PDF). |
| `cyrillic_letters`, `latin_letters`, `kk_specific_letters` | Letter counts in the sampled text. |
| `kk_ratio` | Kazakh-specific letters (ә ғ қ ң ө ұ ү һ і) divided by all Cyrillic letters. |
| `lang_mismatch` | `true` if `detected_lang` is known and differs from `declared_lang`. |
| `lang_check_error` | Set only if text extraction failed. |
| `error`, `attempted_at` | Set only for a file that has never downloaded successfully. |

### How the language check works

Text comes from HTML (scripts and styles removed), XLSX and DOCX (the XML parts) or PDF (up to 15 evenly spaced pages, read with `pypdf`). The rules are:

1. If there are fewer than 200 letters, the result is `unknown`.
2. If Latin letters outnumber Cyrillic ones, the result is `en`.
3. Otherwise the result is `kk` if `kk_ratio` is at least 0.015, and `ru` if not.

On real files, Kazakh texts score about 0.14–0.16 and Russian and English texts score 0. The detector still reports `ru`, so a "Kazakh" file that is really Russian gets flagged. KASE file names are not reliable: `kegcp_2021_kaz.pdf` (KEGOC) is named Kazakh but contains English. `test_download.py` covers this case.
