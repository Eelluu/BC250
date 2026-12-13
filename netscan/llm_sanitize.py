#!/usr/bin/env python3
"""
llm_sanitize.py — Shared LLM output sanitization for all netscan scripts.

Phase 18: Universal Chinese text removal, think-tag stripping,
hallucination dedup, and artifact cleanup for Qwen3 on BC-250.

Usage:
    from llm_sanitize import sanitize_llm_output

    raw = call_ollama(system, user)
    clean = sanitize_llm_output(raw)
"""

import os
import re
import sys
import json
import urllib.request
import urllib.parse

from i18n import language_directive

# LLM Proxy Config (llama-swap / OpenAI format)
LLM_URL = os.environ.get("LLM_URL", "http://localhost:8080/v1")
LLM_MODEL = os.environ.get("LLM_MODEL", "gemma4-26b-q3")

def call_llm(system_prompt: str, user_prompt: str, temperature: float = 0.3,
             max_tokens: int = 3000, think: bool = True) -> str:
    """
    Call local LLM via llama-swap (OpenAI format).
    Shared by all netscan scripts.

    think=False sends chat_template_kwargs {"enable_thinking": false}, which is
    what actually stops the local gemma-4 models from spending the whole token
    budget on a chain of thought and handing back an empty `content` (measured:
    6 completion tokens instead of 102 on a trivial prompt, and ~12s per market
    instead of ~130s). The "/nothink" prefix this repo used before is a Qwen
    convention and does nothing to those models.
    """
    # Keep generated prose in BOT_LANG without every one of the ~30 job scripts
    # remembering to ask for it. Structured-extraction prompts ask for JSON and
    # are left alone: translating keys or enum values would break their parsers.
    # Skip if the caller already appended the same directive.
    if "json" not in system_prompt.lower() and \
            "regardless of the language of these instructions" not in system_prompt:
        system_prompt = system_prompt + "\n\n" + language_directive()

    body = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if not think:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    payload = json.dumps(body).encode()

    try:
        req = urllib.request.Request(
            f"{LLM_URL}/chat/completions", data=payload,
            headers={"Content-Type": "application/json"},
        )
        # High timeout for long analysis tasks
        with urllib.request.urlopen(req, timeout=900) as resp:
            result = json.loads(resp.read())
        
        content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
        # Reasoning models can leave `content` empty while still thinking and put
        # the text in `reasoning_content` instead (seen on gemma-4-12B when the
        # token budget runs out mid-thought). Returning "" there throws away an
        # answer that does exist, so fall back to it.
        if not (content or "").strip():
            message = result.get("choices", [{}])[0].get("message", {}) or {}
            reasoning = message.get("reasoning_content") or ""
            if reasoning.strip():
                content = reasoning
        # log is not defined here, using print
        # print(f"  [llm_util] LLM: {elapsed:.0f}s")
        return content
    except Exception as ex:
        # Swallowing this made every failed LLM call look like "the model
        # answered nothing": jobs wrote empty reports with no clue why.
        print(f"[llm_sanitize] call_llm failed: {type(ex).__name__}: {ex}", file=sys.stderr)
        return ""


def sanitize_llm_output(text: str, *, dedup: bool = True) -> str:
    """
    Clean raw LLM output: strip thinking tags, Chinese text,
    sample-output preambles, non-ASCII garbage, and repetitive lines.

    Args:
        text:   Raw LLM output string.
        dedup:  If True, deduplicate repetitive lines (hallucination guard).

    Returns:
        Cleaned text string, or empty string if input is None/empty.
    """
    if not text:
        return ""

    # ── 1. Strip thinking blocks ──────────────────────────────────
    # Handle </think> without opening tag (model started thinking inline)
    if "</think>" in text:
        text = text.split("</think>")[-1]
    # Remove matched <think>…</think> blocks
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    # Remove <|begin_of_thought|>…<|end_of_thought|> blocks
    text = re.sub(
        r"<\|begin_of_thought\|>.*?<\|end_of_thought\|>", "", text, flags=re.DOTALL
    )
    # Remove orphaned opening/closing tags
    text = re.sub(r"</?think>", "", text)
    text = re.sub(r"<\|(?:begin|end)_of_thought\|>", "", text)

    # ── 2. Remove Chinese / CJK characters ───────────────────────
    # CJK Unified Ideographs + CJK punctuation + fullwidth forms
    text = re.sub(r"[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]+", " ", text)
    # CJK Compatibility + Extension blocks
    text = re.sub(r"[\u3400-\u4dbf\U00020000-\U0002a6df]+", " ", text)
    # Chinese-specific punctuation that might survive
    text = re.sub(r"[：；！？【】「」『』（）、，。]+", " ", text)

    # ── 3. Remove "sample output" / "example output" preambles ───
    text = re.sub(
        r"^(?:sample output|example output|here is (?:the |my |an? )?(?:analysis|report|summary))[:\s—\-]*",
        "",
        text,
        flags=re.IGNORECASE | re.MULTILINE,
    )

    # ── 4. Strip leading non-ASCII garbage per line ───────────────
    lines = text.split("\n")
    cleaned_lines = []
    for line in lines:
        # Remove leading non-printable-ASCII junk but keep valid UTF-8 like ł, ó, ę etc.
        line = re.sub(r"^[^\x20-\x7E\n]+", "", line)
        cleaned_lines.append(line)
    text = "\n".join(cleaned_lines)

    # ── 5. Collapse excessive whitespace ──────────────────────────
    text = re.sub(r"  +", " ", text)  # multiple spaces → single
    text = re.sub(r"\n{3,}", "\n\n", text)  # 3+ newlines → 2
    text = text.strip()

    # ── 6. Deduplicate repetitive lines (hallucination guard) ─────
    if dedup and text:
        lines = text.split("\n")
        seen = {}
        deduped = []
        for line in lines:
            # Normalize for comparison
            norm = re.sub(r"[^\w\s]", "", line.strip().lower())
            norm = re.sub(r"\s+", " ", norm).strip()
            if len(norm) < 10:  # keep short lines (headers, blanks)
                deduped.append(line)
                continue
            cnt = seen.get(norm, 0) + 1
            seen[norm] = cnt
            if cnt <= 2:  # allow at most 2 occurrences
                deduped.append(line)
        text = "\n".join(deduped).strip()

    return text


def strip_to_json(text: str) -> str:
    """
    Extract JSON from LLM output that might contain thinking tags
    or preamble text before/after the JSON.

    Returns the first JSON object or array found, or empty string.
    """
    if not text:
        return ""

    # Strip thinking blocks first
    if "</think>" in text:
        text = text.split("</think>")[-1]
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)

    # Find JSON object or array
    for pattern in [r"\{[\s\S]*\}", r"\[[\s\S]*\]"]:
        match = re.search(pattern, text)
        if match:
            return match.group(0)

    return text.strip()


def _strip_think_tags(text: str) -> str:
    """Drop reasoning blocks, without touching the JSON that follows."""
    if not text:
        return ""
    if "</think>" in text:
        text = text.split("</think>")[-1]
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    text = re.sub(
        r"<\|begin_of_thought\|>.*?<\|end_of_thought\|>", "", text, flags=re.DOTALL
    )
    text = re.sub(r"</?think>", "", text)
    return re.sub(r"<\|(?:begin|end)_of_thought\|>", "", text)


def extract_json(text: str):
    """Parse the first complete JSON value in a model answer.

    json.loads on a greedy slice fails with "Extra data" when the model writes a
    value and then keeps talking, and takes the wrong thing entirely when it
    writes a scratch value first. json.JSONDecoder.raw_decode stops at the end of
    the first complete value, so this walks to the first '{' or '[' that parses.

    It deliberately does NOT go through strip_to_json: that helper prefers the
    first {...} over the first [...], so an array of objects — exactly what a
    "return a JSON array" prompt produces — gets chopped down to its first
    element and then looks like a malformed answer. Measured, not theorised: it
    broke every bare-array fixture in music-discover's selftest.

    Raises json.JSONDecodeError when there is no complete value to be found.
    """
    cleaned = _strip_think_tags(text)
    decoder = json.JSONDecoder()
    for start, char in enumerate(cleaned):
        if char not in "{[":
            continue
        try:
            value, _ = decoder.raw_decode(cleaned[start:])
            return value
        except json.JSONDecodeError:
            continue
    raise json.JSONDecodeError("no complete JSON value found", cleaned or "", 0)
