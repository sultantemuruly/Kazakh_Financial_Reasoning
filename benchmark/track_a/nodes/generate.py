"""`generate`: the writer agent (DESIGN §2). A plain tool-calling loop over the openai SDK:
up to `max_tool_calls` lookup tools, then `submit_draft` (forced if needed). Assistant messages
are kept unchanged, including OpenRouter's `reasoning_details`, so Gemini gets its reasoning
back on the next turn."""

from __future__ import annotations

import json

from llm import CallMeta
from prompts import fill
from runtime import Runtime
from schemas import Concept, MCQDraft, RevisionRequest, strict_schema
from tools import coverage, terms
from tools.alignment import get_en_reference
from tools.passages import split_sentences, truncate

SUBMIT = "submit_draft"

TOOL_SPECS = [
    {
        "type": "function",
        "function": {
            "name": "get_neighbors",
            "description": "Read the passages just before and after a passage in the same document.",
            "parameters": {
                "type": "object",
                "properties": {
                    "passage_id": {"type": "string"},
                    "before": {"type": "integer", "description": "0-2"},
                    "after": {"type": "integer", "description": "0-2"},
                },
                "required": ["passage_id", "before", "after"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_passages",
            "description": "BM25 search over Kazakh passages of the benchmark's sources, to see how a term is used.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Kazakh words"},
                    "topic": {"type": ["string", "null"], "description": "limit to one topic, or null"},
                    "k": {"type": "integer", "description": "1-5"},
                },
                "required": ["query", "topic", "k"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "lookup_term",
            "description": "Style-guide §2 entries (preferred and acceptable Kazakh terms) matching a term.",
            "parameters": {
                "type": "object",
                "properties": {"term": {"type": "string"}},
                "required": ["term"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_en_reference",
            "description": "The aligned English section of a Kazakh passage. REFERENCE ONLY: to check meaning, never to copy or translate.",
            "parameters": {
                "type": "object",
                "properties": {"passage_id": {"type": "string"}},
                "required": ["passage_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_covered_concepts",
            "description": "Items already accepted in this run (to avoid near-duplicates).",
            "parameters": {
                "type": "object",
                "properties": {"topic": {"type": ["string", "null"]}},
                "required": ["topic"],
                "additionalProperties": False,
            },
        },
    },
]


def submit_spec() -> dict:
    return {
        "type": "function",
        "function": {
            "name": SUBMIT,
            "description": "Submit the finished multiple-choice draft. Call exactly once.",
            "parameters": strict_schema(MCQDraft),
        },
    }


def all_tools() -> list[dict]:
    return TOOL_SPECS + [submit_spec()]


def _passage_view(p: dict) -> dict:
    return {
        "passage_id": p["passage_id"],
        "section_title": p.get("section_title"),
        "pages": [p.get("page_start"), p.get("page_end")],
        "text": p["text"],
    }


def run_tool(rt: Runtime, name: str, args: dict, topic: str) -> str:
    """Execute one lookup tool; the result is text truncated to ~1,500 tokens."""
    limit = rt.cfg["tool_result_chars"]
    try:
        if name == "get_neighbors":
            before = max(0, min(2, int(args.get("before", 1))))
            after = max(0, min(2, int(args.get("after", 1))))
            out = [_passage_view(p) for p in rt.index.get_neighbors(args["passage_id"], before, after)]
        elif name == "search_passages":
            k = max(1, min(5, int(args.get("k") or 3)))
            hits = rt.index.search_passages(args["query"], args.get("topic"), k)
            out = [_passage_view(p) for p in hits]
        elif name == "lookup_term":
            out = terms.lookup_term(rt.style_guide, args["term"])
        elif name == "get_en_reference":
            p = rt.index.get_passage(args["passage_id"])
            out = get_en_reference(p, rt.alignment, rt.en_sections) or "No aligned English section."
        elif name == "list_covered_concepts":
            out = coverage.list_covered_concepts(rt.run_dir, args.get("topic"))
        else:
            return f"Unknown tool {name!r}."
    except KeyError as e:
        return f"Not found: {e}"
    text = out if isinstance(out, str) else json.dumps(out, ensure_ascii=False, indent=1)
    return truncate(text, limit)


def examples_block(rt: Runtime) -> str:
    return rt.prompt("gen")["examples"]


def system_message(rt: Runtime) -> dict:
    """Static prefix: identical for every concept, ends with a cache_control breakpoint."""
    sg = rt.style_guide
    text = fill(
        rt.prompt("gen")["system"],
        style_guide_section_3_1_script=terms.prompt_section(sg, "3.1"),
        style_guide_section_3_6_question_endings=terms.prompt_section(sg, "3.6"),
        style_guide_section_8_track_a_critic_block=terms.named_section(sg, "Track A critic prompt block"),
        examples=examples_block(rt),
    )
    return {"role": "system", "content": [{"type": "text", "text": text, "cache_control": {"type": "ephemeral"}}]}


def first_user_message(rt: Runtime, concept: Concept, passage: dict) -> dict:
    sents = split_sentences(passage["text"])
    text = fill(
        rt.prompt("gen")["user"],
        term_kk=concept.term_kk,
        concept_en=concept.concept_en,
        concept_id=concept.concept_id,
        subtype=concept.subtype,
        topic=concept.topic,
        style_guide_section_2_terms=terms.terms_block(rt.style_guide, rt.cfg["topic_terms"][concept.topic]),
        passage_id=passage["passage_id"],
        section_title=passage.get("section_title") or "",
        page_start=passage.get("page_start"),
        page_end=passage.get("page_end"),
        text=passage["text"],
        numbered_sentences="\n".join(f"[{i}] {s}" for i, s in enumerate(sents)),
        evidence_quote=concept.evidence_quote,
        confusable_terms=", ".join(f"«{t}»" for t in concept.confusable_terms_kk) or "(none given)",  # gen_v2+
    )
    if concept.writer_hint:  # only for re-run concepts; `user_hint` block of gen_v5
        text += "\n\n" + fill(rt.prompt("gen")["user_hint"], writer_hint=concept.writer_hint)
    return {"role": "user", "content": text}


def _issue_lines(issues: list) -> str:
    if not issues:
        return "- (none)"
    return "\n".join(
        f"- [{i.code}] at {i.location}: {i.explanation}" + (f" Suggested: {i.suggested_fix}" if i.suggested_fix else "")
        for i in issues
    )


def revision_message(rt: Runtime, rr: RevisionRequest, prev_draft: dict | None) -> dict:
    must = _issue_lines(rr.must_fix)
    if rr.validation_errors:
        must = "\n".join(f"- [CODE CHECK] {e}" for e in rr.validation_errors) + ("\n" + must if rr.must_fix else "")
    blind = "; ".join(f"{b.answer} ({b.reason})" for b in rr.blind_answers) or "(not run: the code checks failed first)"
    text = fill(
        rt.prompt("gen")["user_revision"],
        prev_attempt=rr.attempt - 1,
        must_fix=must,
        consider=_issue_lines(rr.consider),
        blind_answers=blind,
        gold_text=(prev_draft or {}).get("correct_option_kk", "(no draft)"),
    )
    return {"role": "user", "content": text}


def clean_assistant(msg: dict) -> dict:
    """Keep what must go back to the model: content, tool calls and reasoning_details unchanged."""
    out = {"role": "assistant", "content": msg.get("content")}
    if msg.get("tool_calls"):
        out["tool_calls"] = [
            {"id": c["id"], "type": c.get("type", "function"), "function": {"name": c["function"]["name"], "arguments": c["function"]["arguments"]}}
            for c in msg["tool_calls"]
        ]
    if msg.get("reasoning_details"):
        out["reasoning_details"] = msg["reasoning_details"]
    return out


def writer_loop(rt: Runtime, messages: list[dict], concept: Concept, attempt: int) -> tuple[dict | None, list[dict], str | None]:
    """Run the writer until it submits a valid draft. Returns (draft, messages, error)."""
    max_tools = rt.cfg["max_tool_calls"]
    tools = all_tools()
    used = 0
    force = False
    nudged = False
    bad_submit = False
    meta = CallMeta(
        node="generate", concept_id=concept.concept_id, attempt=attempt, prompt_version=rt.prompt_version("gen"),
        extra={"concept": concept.model_dump(), "passage_text": rt.index.get_passage(concept.passage_id)["text"]},
    )
    for _ in range(max_tools + 4):
        choice = {"type": "function", "function": {"name": SUBMIT}} if force else "auto"
        res = rt.client.chat("writer", messages, meta, tools=tools, tool_choice=choice)
        msg = clean_assistant(res.message)
        messages = messages + [msg]
        calls = msg.get("tool_calls") or []
        if not calls:
            if nudged:
                return None, messages, "the writer did not call submit_draft"
            messages = messages + [{"role": "user", "content": "Call submit_draft now with your complete draft."}]
            nudged = force = True
            continue
        draft, submit_error = None, None
        for c in calls:
            name = c["function"]["name"]
            try:
                args = json.loads(c["function"]["arguments"] or "{}")
            except json.JSONDecodeError as e:
                args, parse_err = None, str(e)
            else:
                parse_err = None
            if name == SUBMIT:
                if args is None:
                    submit_error = f"arguments are not valid JSON: {parse_err}"
                else:
                    args["concept_id"], args["subtype"] = concept.concept_id, concept.subtype
                    try:
                        draft = MCQDraft.model_validate(args)
                    except Exception as e:
                        submit_error = str(e)[:1500]
                content = "Draft received." if draft else f"submit_draft failed validation: {submit_error}. Call submit_draft again with corrected arguments."
            else:
                used += 1
                content = run_tool(rt, name, args or {}, concept.topic) if args is not None else f"Bad JSON arguments: {parse_err}"
            messages = messages + [{"role": "tool", "tool_call_id": c["id"], "content": content}]
        if draft:
            return draft.model_dump(), messages, None
        if submit_error:
            if bad_submit:
                return None, messages, f"submit_draft arguments invalid twice: {submit_error}"
            bad_submit = True
            force = True
        if used >= max_tools:
            force = True
    return None, messages, "the writer exceeded the step limit"


def generate(state: dict, rt: Runtime) -> dict:
    concept = Concept.model_validate(state["concept"])
    passage = rt.index.get_passage(concept.passage_id)
    rr = RevisionRequest.model_validate(state["revision_request"]) if state.get("revision_request") else None
    attempt = rr.attempt if rr else 1
    if rr and state.get("gen_messages"):
        messages = list(state["gen_messages"]) + [revision_message(rt, rr, state.get("draft"))]
    else:
        messages = [system_message(rt), first_user_message(rt, concept, passage)]
        if rr:  # resumed without a conversation: start fresh but still show the issues
            messages.append(revision_message(rt, rr, state.get("draft")))
    draft, messages, err = writer_loop(rt, messages, concept, attempt)
    return {
        "attempt": attempt,
        "draft": draft,
        "writer_error": err,
        "gen_messages": messages,
        "item": None,
        "validation": None,
        "revision_request": None,
    }
