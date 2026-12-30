"""LangGraph pipeline that proposes calculator-format `steps` for dataset2 v2 templates.

Reuses Track A's OpenRouter client, logging, replay cache, strict JSON schema helper and prompt
loader by path (never edited or copied, as in dataset1). Only templates missing from
templates_v2_kk.yaml (and not held out) enter the queue; existing dataset entries are never modified
by this package.
"""
