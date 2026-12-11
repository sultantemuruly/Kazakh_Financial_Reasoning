"""Shared test data for track_a (a unique module name: track_b also has a conftest)."""

# Made-up Kazakh sentences for fixtures (not from any source document).
S = [
    "Банктің өтімділігі қысқа мерзімді міндеттемелерді уақытында өтеу қабілетін көрсетеді.",
    "Өтімділік коэффициенті ағымдағы активтердің ағымдағы міндеттемелерге қатынасы ретінде есептеледі.",
    "Меншікті капиталдың рентабельділігі таза пайданың орташа меншікті капиталға қатынасын білдіреді.",
    "Базалық мөлшерлеме өзгергенде депозиттер мен несиелер бойынша пайыздық мөлшерлемелер де өзгереді.",
    "Зейнетақы активтерінің кірістілігі жылдық инфляция деңгейімен салыстырылады.",
    "Облигацияның купондық кірісі эмитент төлейтін тұрақты сыйақы болып табылады.",
]


def para(*idx, repeat=6):
    return "\n\n".join(" ".join(S[i] for i in idx) for _ in range(repeat))


def make_passages():
    rows = []

    def add(pid, source, topic, text, lang="kk", section="s0001", title="Өтімділік"):
        rows.append({
            "passage_id": pid, "source_id": source, "lang": lang, "topic": topic, "license": "quote_with_citation",
            "section_id": f"{source}.{lang}.{section}", "section_title": title, "page_start": 3, "page_end": 4,
            "text": text, "char_count": len(text), "en_ref": None,
        })

    add("halyk_ar_2023.kk.p00001", "halyk_ar_2023", "banking", para(0, 1))
    add("halyk_ar_2023.kk.p00002", "halyk_ar_2023", "banking", para(2, 3), section="s0002", title="Рентабельділік")
    add("halyk_ar_2023.kk.p00003", "halyk_ar_2023", "banking", para(3, 0), section="s0002", title="Мөлшерлемелер")
    add("enpf_ar_2025.kk.p00001", "enpf_ar_2025", "pensions", para(4, 2))
    add("kase_ar_2025.kk.p00001", "kase_ar_2025", "capital_markets", para(5, 3))
    add("kase_ar_2025.kk.p00002", "kase_ar_2025", "capital_markets", "Қысқа мәтін.")  # too short
    add("tax_code_2026.kk.p00001", "tax_code_2026", "tax", para(0, 1))  # not in the pool
    add("halyk_ar_2023.en.p00001", "halyk_ar_2023", "banking",
        "Liquidity is the bank's ability to meet short-term obligations when due.", lang="en", title="Liquidity")
    return rows


def concept(pid="halyk_ar_2023.kk.p00001", n=1, subtype="term_implication", term="өтімділік", topic="banking",
            source="halyk_ar_2023"):
    from schemas import Concept

    return Concept(
        concept_id=f"{pid}.c{n}", term_kk=term, term_stem=term, concept_en="liquidity", passage_id=pid,
        source_id=source, topic=topic, subtype=subtype, evidence_quote=S[0],
    )
