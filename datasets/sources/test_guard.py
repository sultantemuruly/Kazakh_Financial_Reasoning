"""Tests for guard.py and for the committed training source list. Run from datasets/: uv run pytest"""

from pathlib import Path

import guard

BENCH = [
    {"id": "halyk_ar_2023", "files": {"kk": "https://kase.kz/files/emitters/HSBK/hsbkp_2023_kaz.pdf"}},
    {"id": "kdif_ar_2023", "files": {"kk": "https://kdif.kz/upload/iblock/1a1/KDIF_2023_kaz.pdf"}},
    {"id": "kase_ar_2025", "files": {"kk": "https://kase.kz/files/reports/Annual_report_2025_KZ.pdf"}},
]
BLOCKED = {"halyk_ar_2023", "kase_ar_2025"}


def entry(sid, url, publisher="Someone"):
    return {"id": sid, "publisher": publisher, "files": {"kk": url}}


def test_clean_entry_passes():
    assert guard.check([entry("kegoc_fs_2023", "https://kase.kz/files/emitters/KEGC/kegcf6_2023_cons_kaz.pdf")], BENCH, BLOCKED) == []


def test_reused_benchmark_id_is_blocked():
    assert guard.check([entry("kdif_ar_2023", "https://kdif.kz/other.pdf")], BENCH, BLOCKED)


def test_blocklisted_url_is_blocked_even_on_another_host_prefix():
    found = guard.check([entry("x", "https://old.kase.kz/files/reports/Annual_report_2025_KZ.pdf")], BENCH, BLOCKED)
    assert any("blocklisted" in p for p in found)


def test_other_years_of_track_b_companies_are_blocked():
    for url, pub in [
        ("https://kase.kz/files/emitters/HSBK/hsbkp_2024_kaz.pdf", "Halyk Bank"),
        ("https://hcsbk.kz/about-the-bank/reporting/go-2024/kz/index.html", "Otbasy Bank"),
        ("https://kase.kz/files/emitters/KZTO/kztop_2024_kaz.pdf", "KazTransOil"),
        ("https://www.enpf.kz/upload/iblock/x/report.pdf", "ENPF"),
    ]:
        assert guard.check([entry("x", url, pub)], BENCH, BLOCKED), url


def test_other_issues_of_benchmark_series_are_blocked():
    assert guard.check([entry("x", "https://kase.kz/files/reports/Annual_report_2024_KZ.pdf")], BENCH, BLOCKED)
    assert guard.check([entry("x", "https://kase.kz/uploads/KASE_itogi_2024_kaz_cf7e659343.pdf")], BENCH, BLOCKED)


def test_committed_training_list_is_clean():
    assert guard.check_files(Path(guard.__file__).resolve().parent / "sources.yaml") == []


def test_downloader_reuses_benchmark_code_with_datasets_paths():
    import download

    dl = download._load_benchmark_downloader()
    dl.configure(download.HERE, "datasets/sources/download.py")
    sources = dl.load_sources(dl.SOURCES_YAML)  # same validation as the benchmark list
    assert sources
    assert dl.RAW_DIR == download.HERE / "raw"
    assert dl.MANIFEST == download.HERE / "manifest.json"
    assert all(f.ext for s in sources for f in s.files), "every file needs a known extension"


def test_downloads_verify_certificates_with_the_os_store():
    import ssl

    import download

    ctx = download._load_benchmark_downloader().tls_verify()
    assert isinstance(ctx, ssl.SSLContext)  # truststore is a datasets dependency
    assert ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname
