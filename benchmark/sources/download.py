"""Download the benchmark source documents listed in sources.yaml.

Usage (from benchmark/):
    uv run python sources/download.py                  # fetch missing files
    uv run python sources/download.py --force          # re-fetch everything
    uv run python sources/download.py --only kase_ar_2025 halyk_ar_2023
    uv run python sources/download.py --include-unverified   # also try needs_manual_check entries
    uv run python sources/download.py --recheck        # recompute language checks for files on disk, no network

Files are saved to sources/raw/<id>/<lang>.<ext> and described in sources/manifest.json.
No LLM calls and no web search: only the exact URLs in sources.yaml are requested.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import ssl
import re
import sys
import time
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

import httpx
import yaml

HERE = Path(__file__).resolve().parent
SOURCES_YAML = HERE / "sources.yaml"
RAW_DIR = HERE / "raw"
MANIFEST = HERE / "manifest.json"
GENERATED_BY = "benchmark/sources/download.py"


def configure(base: Path, generated_by: str) -> None:
    """Point the downloader at another source folder (sources.yaml, raw/, manifest.json).

    datasets/sources/download.py uses this to reuse this module for the training pool.
    The benchmark's own defaults are unchanged.
    """
    global HERE, SOURCES_YAML, RAW_DIR, MANIFEST, GENERATED_BY
    HERE = Path(base).resolve()
    SOURCES_YAML = HERE / "sources.yaml"
    RAW_DIR = HERE / "raw"
    MANIFEST = HERE / "manifest.json"
    GENERATED_BY = generated_by

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
ACCEPT_LANGUAGE = {"kk": "kk,ru;q=0.8,en;q=0.5", "en": "en,ru;q=0.8"}

TOPICS = {"banking", "capital_markets", "monetary_policy", "tax", "pensions", "insurance", "mortgages", "accounting"}
LICENSES = {"official_public", "quote_with_citation"}
LANGS = {"kk", "en"}  # the detector can still report "ru" to catch mislabelled files
KNOWN_EXTS = {"pdf", "html", "htm", "xlsx", "xls", "docx", "doc", "csv", "json", "txt"}
CONTENT_TYPE_EXT = {
    "application/pdf": "pdf",
    "text/html": "html",
    "application/xhtml+xml": "html",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
    "application/vnd.ms-excel": "xls",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/msword": "doc",
    "text/csv": "csv",
    "application/json": "json",
    "text/plain": "txt",
}
RETRY_STATUSES = {408, 425, 429, 500, 502, 503, 504}

# Language check ------------------------------------------------------------

KK_SPECIFIC = set("әғқңөұүһіӘҒҚҢӨҰҮҺІ")
MIN_LETTERS = 200  # below this the text is too short (e.g. a scanned PDF) to judge
KK_RATIO_THRESHOLD = 0.015  # share of Kazakh-specific letters among Cyrillic letters
PDF_SAMPLE_PAGES = 15


def language_stats(text: str) -> dict:
    cyr = latin = kk = 0
    for ch in text:
        if "Ѐ" <= ch <= "ӿ":
            cyr += 1
            if ch in KK_SPECIFIC:
                kk += 1
        elif ("a" <= ch <= "z") or ("A" <= ch <= "Z"):
            latin += 1
    kk_ratio = kk / cyr if cyr else 0.0
    if cyr + latin < MIN_LETTERS:
        detected = "unknown"
    elif cyr >= latin:
        detected = "kk" if kk_ratio >= KK_RATIO_THRESHOLD else "ru"
    else:
        detected = "en"
    return {
        "detected_lang": detected,
        "cyrillic_letters": cyr,
        "latin_letters": latin,
        "kk_specific_letters": kk,
        "kk_ratio": round(kk_ratio, 4),
    }


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def _xml_text(blob: bytes) -> str:
    return re.sub(r"<[^>]+>", " ", blob.decode("utf-8", errors="ignore"))


def extract_text(path: Path) -> str:
    ext = path.suffix.lower().lstrip(".")
    data = path.read_bytes()
    if ext == "pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        n = len(reader.pages)
        # Evenly spaced, deterministic page sample: big annual reports have hundreds of pages.
        if n <= PDF_SAMPLE_PAGES:
            idx = list(range(n))
        else:
            idx = sorted({round(i * (n - 1) / (PDF_SAMPLE_PAGES - 1)) for i in range(PDF_SAMPLE_PAGES)})
        out = []
        for i in idx:
            try:
                out.append(reader.pages[i].extract_text() or "")
            except Exception:  # a single broken page should not kill the check
                continue
        return "\n".join(out)
    if ext in ("html", "htm"):
        p = _TextExtractor()
        p.feed(data.decode("utf-8", errors="ignore"))
        return " ".join(p.parts)
    if ext in ("xlsx", "docx"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names = [n for n in z.namelist() if n in ("xl/sharedStrings.xml", "word/document.xml")]
            return " ".join(_xml_text(z.read(n)) for n in names)
    if ext in ("csv", "json", "txt"):
        return data.decode("utf-8", errors="ignore")
    return ""  # xls/doc and unknown binaries: not checked


def check_language(path: Path, declared: str) -> dict:
    try:
        stats = language_stats(extract_text(path))
        error = None
    except Exception as e:  # corrupt or encrypted file
        stats = language_stats("")
        error = f"{type(e).__name__}: {e}"
    res = {"declared_lang": declared, **stats}
    res["lang_mismatch"] = stats["detected_lang"] not in (declared, "unknown")
    if error:
        res["lang_check_error"] = error
    return res


# TLS -----------------------------------------------------------------------


def tls_verify() -> ssl.SSLContext | bool:
    """Certificate verification for downloads. Verification is never turned off.

    If the optional `truststore` package is installed, use the operating system's
    certificate verifier (macOS Keychain, Windows store, system CAs on Linux). Some
    servers (adilet.zan.kz) send an incomplete chain; the OS verifier fills in the
    missing intermediate the way a browser does, while certifi's bundle cannot.
    Without truststore, httpx's default (certifi) is used.
    """
    try:
        import truststore
    except ImportError:
        return True
    return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


# Config --------------------------------------------------------------------


@dataclass
class FileSpec:
    source_id: str
    lang: str
    url: str
    ext: str | None  # None = decide from the response's content type
    license: str


@dataclass
class Source:
    id: str
    needs_manual_check: bool
    files: list[FileSpec] = field(default_factory=list)


def _ext_from_url(url: str) -> str | None:
    suffix = Path(unquote(urlparse(url).path)).suffix.lower().lstrip(".")
    return suffix if suffix in KNOWN_EXTS else None


def load_sources(path: Path) -> list[Source]:
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    entries = doc["sources"] if isinstance(doc, dict) else doc
    errors, seen, out = [], set(), []
    for i, e in enumerate(entries):
        sid = e.get("id")
        where = f"entry {i} ({sid})"
        for key in ("id", "publisher", "topic", "license", "year", "files"):
            if key not in e:
                errors.append(f"{where}: missing '{key}'")
        if sid in seen:
            errors.append(f"{where}: duplicate id")
        seen.add(sid)
        if sid and not re.fullmatch(r"[a-z0-9_]+", sid):
            errors.append(f"{where}: id must match [a-z0-9_]+")
        if e.get("topic") not in TOPICS:
            errors.append(f"{where}: topic {e.get('topic')!r} not in {sorted(TOPICS)}")
        if e.get("license") not in LICENSES:
            errors.append(f"{where}: license {e.get('license')!r} not in {sorted(LICENSES)}")
        manual = bool(e.get("needs_manual_check", False))
        if manual and not e.get("note"):
            errors.append(f"{where}: needs_manual_check entries must have a note")
        src = Source(id=sid, needs_manual_check=manual)
        for lang, spec in (e.get("files") or {}).items():
            if lang not in LANGS:
                errors.append(f"{where}: language {lang!r} not in {sorted(LANGS)}")
                continue
            if isinstance(spec, str):
                spec = {"url": spec}
            url, ext = spec.get("url"), spec.get("ext")
            lic = spec.get("license", e.get("license"))
            if not url or not url.startswith(("http://", "https://")):
                errors.append(f"{where}: bad url for {lang}: {url!r}")
                continue
            if lic not in LICENSES:
                errors.append(f"{where}: {lang} license {lic!r} not in {sorted(LICENSES)}")
            src.files.append(FileSpec(sid, lang, url, ext or _ext_from_url(url), lic))
        out.append(src)
    if errors:
        raise SystemExit("sources.yaml is invalid:\n  " + "\n  ".join(errors))
    return out


# Download ------------------------------------------------------------------


class DownloadError(Exception):
    def __init__(self, msg: str, status: int | None = None, final_url: str | None = None):
        super().__init__(msg)
        self.status = status
        self.final_url = final_url


def _existing(spec: FileSpec) -> Path | None:
    d = RAW_DIR / spec.source_id
    if spec.ext:
        p = d / f"{spec.lang}.{spec.ext}"
        return p if p.exists() else None
    hits = sorted(d.glob(f"{spec.lang}.*")) if d.exists() else []
    hits = [h for h in hits if not h.name.endswith(".part")]
    return hits[0] if hits else None


def _looks_valid(ext: str, head: bytes, content_type: str) -> str | None:
    """Return an error message if the body is clearly not the expected file."""
    if ext == "pdf" and not head.lstrip().startswith(b"%PDF"):
        return f"expected a PDF but got {content_type or 'unknown content type'}"
    if ext in ("xlsx", "docx") and not head.startswith(b"PK"):
        return f"expected {ext} (zip) but got {content_type or 'unknown content type'}"
    return None


def fetch(client: httpx.Client, spec: FileSpec, retries: int, backoff: float) -> dict:
    last_exc: DownloadError | None = None
    for attempt in range(retries + 1):
        if attempt:
            time.sleep(backoff * 2 ** (attempt - 1))
        try:
            return _fetch_once(client, spec)
        except DownloadError as e:
            last_exc = e
            if e.status is not None and e.status not in RETRY_STATUSES:
                break  # 404 etc.: retrying won't help
    assert last_exc is not None
    raise last_exc


def _fetch_once(client: httpx.Client, spec: FileSpec) -> dict:
    headers = {"Accept-Language": ACCEPT_LANGUAGE[spec.lang]}
    try:
        with client.stream("GET", spec.url, headers=headers) as r:
            final_url = str(r.url)
            if r.status_code != 200:
                raise DownloadError(f"HTTP {r.status_code}", r.status_code, final_url)
            content_type = r.headers.get("content-type", "").split(";")[0].strip().lower()
            ext = spec.ext or CONTENT_TYPE_EXT.get(content_type, "bin")
            out_dir = RAW_DIR / spec.source_id
            out_dir.mkdir(parents=True, exist_ok=True)
            dest = out_dir / f"{spec.lang}.{ext}"
            tmp = dest.with_name(dest.name + ".part")
            sha, size, head = hashlib.sha256(), 0, b""
            with tmp.open("wb") as f:
                for chunk in r.iter_bytes(64 * 1024):
                    if len(head) < 1024:
                        head += chunk[: 1024 - len(head)]
                    sha.update(chunk)
                    size += len(chunk)
                    f.write(chunk)
            problem = "empty body" if size == 0 else _looks_valid(ext, head, content_type)
            if problem:
                tmp.unlink(missing_ok=True)
                raise DownloadError(problem, None, final_url)
            # Replace any older copy saved under a different extension.
            for old in out_dir.glob(f"{spec.lang}.*"):
                if old != tmp and old != dest:
                    old.unlink()
            tmp.replace(dest)
            return {
                "url": spec.url,
                "final_url": final_url,
                "redirected": unquote(final_url) != unquote(spec.url),  # ignore percent-encoding
                "path": str(dest.relative_to(HERE)),
                "downloaded_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
                "http_status": r.status_code,
                "size_bytes": size,
                "sha256": sha.hexdigest(),
                "content_type": content_type,
                "license": spec.license,
            }
    except httpx.HTTPError as e:
        raise DownloadError(f"{type(e).__name__}: {e}") from e


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# Main ----------------------------------------------------------------------


def load_manifest() -> dict:
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {"files": {}}


def save_manifest(manifest: dict, sources: list[Source]) -> None:
    # Keep only entries still listed in sources.yaml, in a stable order.
    wanted = {(s.id, f.lang) for s in sources for f in s.files}
    files = {
        sid: {lang: rec for lang, rec in sorted(langs.items()) if (sid, lang) in wanted}
        for sid, langs in sorted(manifest.get("files", {}).items())
    }
    files = {k: v for k, v in files.items() if v}
    out = {"generated_by": GENERATED_BY, "files": files}
    tmp = MANIFEST.with_suffix(".json.part")
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(MANIFEST)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="re-download files that already exist")
    ap.add_argument("--only", nargs="+", metavar="ID", help="only process these source ids")
    ap.add_argument("--include-unverified", action="store_true", help="also try entries marked needs_manual_check")
    ap.add_argument("--recheck", action="store_true", help="no network: recompute size/sha/language for files on disk")
    ap.add_argument("--timeout", type=float, default=60.0, help="per-request timeout in seconds (default 60)")
    ap.add_argument("--retries", type=int, default=3, help="retries after the first attempt (default 3)")
    ap.add_argument("--backoff", type=float, default=2.0, help="base backoff in seconds, doubled each retry")
    args = ap.parse_args(argv)

    sources = load_sources(SOURCES_YAML)
    if args.only:
        unknown = set(args.only) - {s.id for s in sources}
        if unknown:
            raise SystemExit(f"unknown ids: {sorted(unknown)}")
    selected = [s for s in sources if not args.only or s.id in args.only]

    manifest = load_manifest()
    files_rec: dict = manifest.setdefault("files", {})
    downloaded, skipped, failed, manual = [], [], [], []

    client = httpx.Client(
        headers={"User-Agent": USER_AGENT, "Accept": "*/*"},
        follow_redirects=True,
        verify=tls_verify(),
        timeout=httpx.Timeout(args.timeout, connect=min(args.timeout, 30.0)),
    )
    try:
        for src in selected:
            if src.needs_manual_check and not args.include_unverified:
                manual.append(src.id)
                continue
            for spec in src.files:
                key = f"{spec.source_id}/{spec.lang}"
                prev = files_rec.get(spec.source_id, {}).get(spec.lang)
                existing = _existing(spec)

                if existing and (args.recheck or not args.force):
                    rec = dict(prev or {"url": spec.url})
                    if args.recheck or "sha256" not in rec or rec.get("path") != str(existing.relative_to(HERE)):
                        rec.update(
                            path=str(existing.relative_to(HERE)),
                            size_bytes=existing.stat().st_size,
                            sha256=_sha256_file(existing),
                        )
                    rec.pop("error", None)
                    rec["license"] = spec.license
                    rec.update(check_language(existing, spec.lang))
                    files_rec.setdefault(spec.source_id, {})[spec.lang] = rec
                    skipped.append(key)
                    continue
                if args.recheck:
                    failed.append((key, "not on disk (--recheck does not download)"))
                    continue

                print(f"  GET {key}  {spec.url}", flush=True)
                try:
                    rec = fetch(client, spec, args.retries, args.backoff)
                except DownloadError as e:
                    failed.append((key, str(e)))
                    if not existing:  # keep a good older record if one exists
                        files_rec.setdefault(spec.source_id, {})[spec.lang] = {
                            "url": spec.url,
                            "final_url": e.final_url,
                            "http_status": e.status,
                            "error": str(e),
                            "attempted_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
                        }
                    continue
                rec.update(check_language(HERE / rec["path"], spec.lang))
                files_rec.setdefault(spec.source_id, {})[spec.lang] = rec
                downloaded.append(key)
                save_manifest(manifest, sources)  # checkpoint after each file
    finally:
        client.close()
        save_manifest(manifest, sources)

    # Summary ----------------------------------------------------------------
    processed = {(s.id, f.lang) for s in selected for f in s.files if s.id not in manual}
    final = load_manifest()["files"]
    mismatched, undetermined, redirected = [], [], []
    for sid, lang in sorted(processed):
        rec = final.get(sid, {}).get(lang)
        if not rec or "error" in rec:
            continue
        if rec.get("lang_mismatch"):
            mismatched.append(f"{sid}/{lang}: labelled {lang}, looks {rec['detected_lang']} (kk_ratio={rec['kk_ratio']})")
        elif rec.get("detected_lang") == "unknown":
            undetermined.append(f"{sid}/{lang}: too little extractable text")
        if rec.get("redirected"):
            redirected.append(f"{sid}/{lang}: -> {rec.get('final_url')}")

    print("\n=== Summary ===")
    print(f"Downloaded: {len(downloaded)}")
    for k in downloaded:
        print(f"  + {k}")
    print(f"Already present (skipped): {len(skipped)}")
    print(f"Failed: {len(failed)}")
    for k, why in failed:
        print(f"  ! {k}: {why}")
    print(f"Needs manual check (not attempted): {len(manual)}")
    for k in manual:
        print(f"  ? {k}")
    print(f"Language mismatches: {len(mismatched)}")
    for m in mismatched:
        print(f"  ~ {m}")
    if undetermined:
        print(f"Language undetermined: {len(undetermined)}")
        for m in undetermined:
            print(f"  ? {m}")
    if redirected:
        print(f"Redirected (check the final page is the right document): {len(redirected)}")
        for m in redirected:
            print(f"  > {m}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
