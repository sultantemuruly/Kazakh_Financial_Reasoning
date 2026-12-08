"""Tests for the language check in download.py. Run from benchmark/: uv run pytest sources"""

from pathlib import Path

from download import check_language, language_stats

KK = (
    "2023 жылы бөлшек депозиттік нарық 21%-ға өсіп, 20 трлн теңгеден асқан. "
    "Қазақстан Республикасының Ұлттық Банкі базалық мөлшерлемені өзгеріссіз қалдырды. "
) * 5
RU = (
    "В 2023 году розничный депозитный рынок вырос на 21% и превысил 20 трлн тенге. "
    "Национальный Банк Республики Казахстан сохранил базовую ставку без изменений. "
) * 5
EN = (
    "In 2023 the retail deposit market grew by 21% and exceeded KZT 20 trillion. "
    "The National Bank of Kazakhstan kept the base rate unchanged. "
) * 5


def test_detects_each_language():
    assert language_stats(KK)["detected_lang"] == "kk"
    assert language_stats(RU)["detected_lang"] == "ru"
    assert language_stats(EN)["detected_lang"] == "en"


def test_short_text_is_unknown():
    assert language_stats("Қаржы")["detected_lang"] == "unknown"


def test_flags_mislabelled_file(tmp_path: Path):
    # Like the KASE file kegcp_2021_kaz.pdf: named Kazakh, English inside.
    f = tmp_path / "kk.html"
    f.write_text(f"<html><body><script>var x='әәә';</script><p>{EN}</p></body></html>", encoding="utf-8")
    res = check_language(f, "kk")
    assert res["detected_lang"] == "en"
    assert res["lang_mismatch"] is True


def test_russian_labelled_kazakh_is_flagged(tmp_path: Path):
    f = tmp_path / "kk.txt"
    f.write_text(RU, encoding="utf-8")
    assert check_language(f, "kk")["lang_mismatch"] is True


def test_correct_label_passes(tmp_path: Path):
    f = tmp_path / "kk.txt"
    f.write_text(KK, encoding="utf-8")
    assert check_language(f, "kk")["lang_mismatch"] is False
