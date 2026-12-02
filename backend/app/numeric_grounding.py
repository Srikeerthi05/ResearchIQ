"""
Deterministic numeric grounding for ResearchIQ answers.

Everything here runs AFTER retrieval; dense / BM25 / hybrid search is untouched.

1. find_metric_values()        pull candidate values out of a sentence and skip
                               margins such as "by more than 2.0 BLEU"
2. resolve_numeric_evidence()  decide: resolved / ambiguous / none
3. generate_grounded_numeric_answer()
                               short constrained prompt -> validate the numbers
                               in the answer -> retry once -> templated fallback
4. format_ambiguous_answer()   report conflicting candidates instead of letting
                               the LLM pick one
"""

import re

_NUMBER = r"\d+(?:\.\d+)?"

_METRICS = (
    "bleu", "accuracy", "precision", "recall", "f1",
    "rouge", "perplexity", "wer", "cer",
)


def detect_metric(question_lower):
    """First evaluation metric named in the question, else None."""
    return next(
        (m for m in _METRICS
         if re.search(rf"\b{re.escape(m)}\b", question_lower)),
        None,
    )


# Questions that ask for a quantity even when no named metric is present.
# Deliberately broad: a false positive only means the (cheap) guard runs,
# a false negative leaves the question unguarded.
_QUANTITY_INTENT = re.compile(
    r"\bhow\s+(?:many|much|long|large|big|often|fast|high|deep|wide)\b"
    r"|\b(?:value|number|size|count|length|duration|percentage|amount|total"
    r"|rate|dimension\w*|steps?|epochs?|parameters?|batch"
    r"|hours?|days?|gpus?|warmup)\b"
)


def is_numeric_question(question):
    """True if the question names a metric or asks for a quantity."""
    q = question.lower()
    return bool(detect_metric(q) or _QUANTITY_INTENT.search(q))


def squash(text):
    """
    Lowercase and drop everything except letters and digits, so matching is
    immune to PDF artefacts: 'English- to-German', 'trans- lation', line
    breaks, doubled spaces.
    """
    return re.sub(r"[^a-z0-9]", "", text.lower())

# Text right before a number that marks it as a margin/gain, not a score.
_DELTA_PREFIX = re.compile(
    r"(?:\b(?:by|than|over|above)"
    r"|\b(?:gains?|gained|improv\w*|increases?|increased)(?:\s+of)?"
    r"|[+\u00b1])\s*$"
)


def find_metric_values(sentence_lower, metric):
    """
    Return [{'value': str, 'strength': int}] for numbers reported for `metric`.

    strength 2 = explicit statement  ("BLEU score of 28.4")
    strength 1 = adjacent mention    ("28.4 BLEU")
    """
    m = re.escape(metric)

    patterns = [
        (rf"\b{m}(?:\s+score)?\s+of\s+({_NUMBER})", 2),
        (rf"({_NUMBER})\s*{m}\b", 1),
    ]

    found = []
    seen = set()

    for pattern, strength in patterns:
        for match in re.finditer(pattern, sentence_lower):

            prefix = sentence_lower[max(0, match.start(1) - 30):match.start(1)]

            if _DELTA_PREFIX.search(prefix):
                continue

            value = match.group(1)

            if value in seen:
                continue

            seen.add(value)
            found.append({"value": value, "strength": strength})

    return found


def resolve_numeric_evidence(evidence):
    """
    Classify extracted evidence.

    resolved  : the strongest evidence tier holds exactly one distinct value
    ambiguous : the strongest tier holds several distinct values
    none      : nothing extracted
    """
    if not evidence:
        return {"status": "none", "values": [], "candidates": [], "best": None}

    top = max(item.get("strength", 1) for item in evidence)
    candidates = [i for i in evidence if i.get("strength", 1) == top]
    values = sorted({i["value"] for i in candidates}, key=float)

    status = "resolved" if len(values) == 1 else "ambiguous"

    return {
        "status": status,
        "values": values,
        "candidates": candidates,
        "best": candidates[0] if status == "resolved" else None,
    }


def disagreement_note(evidence):
    """
    A note listing conflicting values, or "" if the evidence agrees.

    Used only as an addendum to an answer the LLM already gave: it reports
    that passages disagree, it never picks a side and never changes the answer.
    """
    resolution = resolve_numeric_evidence(evidence)

    if resolution["status"] != "ambiguous":
        return ""

    seen, parts = set(), []
    for c in resolution["candidates"]:
        key = (c["value"], c["page"])
        if key in seen:
            continue
        seen.add(key)
        parts.append(f"{c['value']} [Page {c['page']}]")

    metric = resolution["candidates"][0]["metric"].upper()

    return (
        f"Note: the retrieved passages give more than one {metric} value "
        f"for this task: {'; '.join(parts)}. They may refer to different "
        f"models or settings, or the paper may be inconsistent."
    )


def format_ambiguous_answer(resolution):
    """Deterministic answer listing every conflicting candidate."""
    seen = set()
    parts = []

    for c in resolution["candidates"]:
        key = (c["value"], c["page"])
        if key in seen:
            continue
        seen.add(key)
        parts.append(f"{c['value']} [Page {c['page']}]")

    metric = resolution["candidates"][0]["metric"].upper()

    return (
        f"The retrieved passages report conflicting {metric} values "
        f"for this question: {'; '.join(parts)}. The evidence does not "
        f"settle which one answers it, so please check the cited pages."
    )


def _numbers_in(text):
    """Numbers in text, ignoring [..] citations and Page/Table/Figure refs."""
    text = re.sub(r"\[[^\]]*\]", " ", text)
    text = re.sub(
        r"\b(?:pages?|tables?|figures?|sections?|chunks?)\s*\d+(?:\.\d+)?",
        " ", text, flags=re.IGNORECASE,
    )
    return {
        float(n.replace(",", ""))
        for n in re.findall(rf"\d{{1,3}}(?:,\d{{3}})+(?:\.\d+)?|{_NUMBER}", text)
    }


def validate_numeric_answer(question, answer, resolution):
    """
    Deterministic check on a generated answer:
    - every number must come from the evidence or from the question itself
    - the resolved value must actually be stated
    """
    evidence_values = {float(v) for v in resolution["values"]}
    allowed = evidence_values | _numbers_in(question)
    found = _numbers_in(answer)

    unsupported = sorted(found - allowed)
    missing = sorted(evidence_values - found)

    return {"ok": not unsupported and not missing,
            "unsupported": unsupported, "missing": missing}


def _support_snippet(text, value, radius=350):
    if len(text) <= 2 * radius:
        return text
    idx = text.find(value)
    if idx < 0:
        return text[:2 * radius]
    return text[max(0, idx - radius): idx + len(value) + radius].strip()


def build_constrained_prompt(question, best, feedback=""):
    return (
        "You are ResearchIQ. Answer the question in ONE sentence using only "
        "the evidence below.\n\n"
        f"Evidence (Page {best['page']}):\n"
        f"{_support_snippet(best['text'], best['value'])}\n\n"
        f"Question: {question}\n\n"
        "Rules:\n"
        f"- The result to report is {best['value']}. Do not report any other "
        "number as the result.\n"
        f"- Cite the page as [Page {best['page']}].\n"
        f"{feedback}\n"
        "Answer:"
    )


def _feedback(check, value):
    parts = []
    if check["unsupported"]:
        nums = ", ".join(f"{n:g}" for n in check["unsupported"])
        parts.append(
            f"- Your previous answer used numbers the evidence does not "
            f"support ({nums}). Do not use them."
        )
    if check["missing"]:
        parts.append(f"- Your previous answer did not state {value}.")
    return "\n".join(parts)


def generate_grounded_numeric_answer(question, resolution, generate_fn,
                                     max_attempts=2):
    """
    Constrained generation + deterministic validation.
    Returns (answer, validation_info). A number that is not backed by the
    evidence is never returned: after max_attempts we fall back to a
    templated answer built directly from the evidence.
    """
    best = resolution["best"]
    feedback = ""
    rejected = []

    for attempt in range(1, max_attempts + 1):

        answer = generate_fn(
            build_constrained_prompt(question, best, feedback)
        ).strip()

        check = validate_numeric_answer(question, answer, resolution)

        if check["ok"]:
            return answer, {"status": "validated", "attempts": attempt,
                            "rejected": rejected}

        rejected.append({"answer": answer, **check})
        feedback = _feedback(check, best["value"])

    fallback = (
        f"The paper reports a {best['metric'].upper()} of "
        f"{best['value']} [Page {best['page']}]."
    )

    return fallback, {"status": "fallback", "attempts": max_attempts,
                      "rejected": rejected}


CONTEXT_FALLBACK = (
    "I couldn't find a numerical value for this in the retrieved passages "
    "that I can verify against the text."
)


# ----------------------------------------------------------------------
# "How long ..." questions
# ----------------------------------------------------------------------

_HOW_LONG = re.compile(r"\bhow\s+long\b", re.IGNORECASE)
_TIME_PAIR = re.compile(
    r"(\d+(?:\.\d+)?)\s*-?\s*"
    r"(seconds?|minutes?|hours?|days?|weeks?|months?|years?)\b",
    re.IGNORECASE,
)


def _time_pairs(text):
    return {(float(n), u.lower().rstrip("s")) for n, u in _TIME_PAIR.findall(text)}


def duration_problems(question, answer, context):
    """
    A 'how long' question must be answered with a number AND a unit of time,
    and that exact pair must appear in the context ("3.5 days"). This catches
    answers that report a real but different quantity, e.g. a step count.
    """
    if not _HOW_LONG.search(question):
        return []
    pairs = _time_pairs(answer)
    if not pairs:
        return ["no_time_unit"]
    if pairs - _time_pairs(context):
        return ["unsupported_duration"]
    return []


# ----------------------------------------------------------------------
# Questions about things the paper never mentions
# ----------------------------------------------------------------------

def question_entities(question):
    """
    Distinctive terms the question is about: capitalised words, acronyms and
    tokens containing digits ('GPT-3', 'P100'). The first word is ignored
    unless it is an acronym or contains a digit. Hyphenated words are split
    ('English-to-Romanian' -> English, Romanian).
    """
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)*", question)
    terms = []

    for i, tok in enumerate(tokens):
        has_digit = any(c.isdigit() for c in tok)

        if i == 0 and not (has_digit or (tok.isupper() and len(tok) >= 2)):
            continue
        if not (tok[0].isupper() or has_digit):
            continue

        if "-" in tok and not has_digit:
            parts = [p for p in tok.split("-") if len(p) >= 4]
        else:
            parts = [tok] if (len(tok) >= 3 or has_digit) else []

        for part in parts:
            if part not in terms:
                terms.append(part)

    return terms


def find_missing_entities(question, chunks):
    """
    Question terms that appear NOWHERE in the document. Checked against the
    whole document, not just the retrieved context: a term that exists in the
    paper but was not retrieved is a retrieval gap, not a reason to decline.
    """
    doc = squash(" ".join(c["text"] for c in chunks))
    missing = []

    for term in question_entities(question):
        key = squash(term)
        if len(key) > 3 and key.endswith("s") and not any(c.isdigit() for c in key):
            key = key[:-1]                      # GPUs -> gpu
        if key and key not in doc and term not in missing:
            missing.append(term)

    return missing


def not_in_document_answer(missing):
    quoted = ", ".join(f"'{t}'" for t in missing)
    return f"I can't answer this from the paper: it never mentions {quoted}."


# ----------------------------------------------------------------------
# Guard for numeric questions with no direct evidence
# ----------------------------------------------------------------------

def _context_feedback(unsupported, duration):
    parts = []
    if unsupported:
        nums = ", ".join(f"{n:g}" for n in unsupported)
        parts.append(
            f"your previous answer contained numbers that do not appear in "
            f"the context ({nums}). Use only numbers that appear in the "
            f"context, or say the value is not stated."
        )
    if duration:
        parts.append(
            "the question asks how long something took. State the duration "
            "as a number with a unit of time (days, hours, ...) exactly as "
            "it is written in the context, not a step count or other quantity."
        )
    return "CORRECTION: " + " Also: ".join(parts) + "\n\n"


def guard_context_numbers(question, answer, context, generate_fn,
                          base_prompt, max_attempts=2):
    """
    Safety net for numeric questions where no direct evidence was extracted.

    - every number in the answer must appear in the retrieved context
    - 'how long' answers must give a number with a unit of time that appears
      in the context
    On failure: regenerate once with feedback, then fall back.

    This blocks invented numbers and wrong-quantity answers. It does NOT
    detect a real number that belongs to a different model or column.
    """
    allowed = _numbers_in(context) | _numbers_in(question)
    rejected = []

    for attempt in range(1, max_attempts + 1):

        unsupported = sorted(_numbers_in(answer) - allowed)
        duration = duration_problems(question, answer, context)

        if not unsupported and not duration:
            return answer, {"status": "context_grounded",
                            "attempts": attempt, "rejected": rejected}

        rejected.append({"answer": answer, "unsupported": unsupported,
                         "duration": duration})

        if attempt == max_attempts:
            break

        correction = _context_feedback(unsupported, duration)

        idx = base_prompt.rfind("ANSWER:")
        prompt = (
            base_prompt[:idx] + correction + "ANSWER:\n"
            if idx >= 0 else base_prompt + "\n" + correction
        )

        answer = generate_fn(prompt).strip()

    return CONTEXT_FALLBACK, {"status": "context_fallback",
                              "attempts": max_attempts,
                              "rejected": rejected}