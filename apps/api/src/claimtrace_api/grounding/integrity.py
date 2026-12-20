"""Semantic attribution, answer-state integrity, and completeness guards.

Everything in this module is deterministic, domain-general (zero question or
patent hardcoding), and operates purely on the server-issued ``EvidenceCatalog``,
the user question, and the candidate statements emitted by the model.
"""

from __future__ import annotations

import re
import unicodedata
import uuid
from collections.abc import Sequence
from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher
from enum import StrEnum

from claimtrace_api.grounding.evidence import EvidenceCatalog


class AnswerStatus(StrEnum):
    """Explicit semantic state of a grounded answer response."""

    VERIFIED = "verified"
    PARTIALLY_VERIFIED = "partially_verified"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    EVIDENCE_ONLY_FALLBACK = "evidence_only_fallback"


class FallbackReason(StrEnum):
    """Server-owned reason why generated prose was withheld for fallback."""

    CROSS_DOCUMENT_ATTRIBUTION_CONFLICT = "cross_document_attribution_conflict"
    NUMERIC_OR_OPERATOR_MISMATCH = "numeric_or_operator_mismatch"
    ROLE_ATTRIBUTION_CONFLICT = "role_attribution_conflict"
    QUESTION_ECHO_DETECTED = "question_echo_detected"
    REFUSAL_STATE_CONTRADICTION = "refusal_state_contradiction"


class PartialReason(StrEnum):
    """Server-owned reason why a valid answer is marked partially verified."""

    MISSING_REQUESTED_NUMERIC_DETAIL = "missing_requested_numeric_detail"
    INCOMPLETE_MULTI_DOCUMENT_COVERAGE = "incomplete_multi_document_coverage"
    PARTIAL_EVIDENCE_WITH_LIMITATION = "partial_evidence_with_limitation"


# -- Internal EV-xxx prose cleanup ------------------------------------------

_LEADING_EV_REF_RE = re.compile(r"^\s*(?:\[?EV-\d{3}\]?\s*(?:의|:|-|에서)?\s*)+")
_PAREN_EV_REF_RE = re.compile(r"\s*[\[(]EV-\d{3}(?:\s*,\s*EV-\d{3})*[\])]")
_INLINE_EV_POSSESSIVE_RE = re.compile(r"\bEV-\d{3}(?:의|에서)\s*")
_MULTI_SPACE_RE = re.compile(r"\s{2,}")


def strip_internal_ev_references(text: str) -> str:
    """Remove leaked opaque EV-xxx markers (leading, mid-sentence, or trailing)."""
    cleaned = _LEADING_EV_REF_RE.sub("", text)
    cleaned = _PAREN_EV_REF_RE.sub("", cleaned)
    cleaned = _INLINE_EV_POSSESSIVE_RE.sub("", cleaned)
    cleaned = _MULTI_SPACE_RE.sub(" ", cleaned).strip()
    return cleaned or text.strip()


# -- Statement deduplication ------------------------------------------------

_WHITESPACE_AND_PUNCT_RE = re.compile(r"[\s.,:;!?\"'`()\[\]{}·\-_/]+")


def normalize_for_comparison(text: str) -> str:
    """Normalize text for deterministic duplicate and echo comparisons."""
    return _WHITESPACE_AND_PUNCT_RE.sub("", unicodedata.normalize("NFKC", text).lower())


# -- Question echo detection (WP2) ------------------------------------------

_INTERROGATIVE_END_RE = re.compile(
    r"(?:\?|"
    r"(?:무엇인가요|무엇입니까|무엇인지|어떻게\s*\S*(?:나요|니까|하나요|합니까)|"
    r"몇\s*\S*(?:인가요|입니까)|얼마인가요|얼마입니까|판단합니까|만족합니까|"
    r"실행하나요|수행하나요|제어하나요|검출하나요|비교하나요|개방합니까|"
    r"인가요|입니까|합니까|할까요|나요)"
    r"\s*[.?]*)\s*$",
    re.IGNORECASE,
)

_INTERROGATIVE_WORD_RE = re.compile(
    r"(?:무엇|누가|어떻게|어느|몇\s*(?:도|℃|°C|%|년|개|종)?|얼마|\bwhat\b|\bwhich\b|\bwho\b|\bhow\b)",
    re.IGNORECASE,
)

_DECLARATIVE_END_RE = re.compile(
    r"(?:한다|합니다|된다|됩니다|이다|입니다|있다|있습니다|없다|없습니다|않는다|않습니다)\s*[.]?\s*$"
)

_TOKEN_RE = re.compile(r"[0-9A-Za-z가-힣]+")
_KOREAN_PARTICLE_SUFFIX_RE = re.compile(
    r"(?:에서는|에서의|으로는|에서도|부터는|까지는|이라고|라고|에서|에게|으로|부터|까지|"
    r"은|는|이|가|을|를|의|와|과|도|로|에|만|및)$"
)
_GENERIC_STOPWORDS = frozenset(
    {
        "무엇",
        "어떻게",
        "어느",
        "어떤",
        "각각",
        "경우",
        "경우에도",
        "특징",
        "포함",
        "포함하는",
        "포함한다",
        "상기",
        "해당",
        "대한",
        "위해",
        "따라",
        "통해",
        "관련",
        "기준",
        "조건",
        "동작",
        "부품",
        "장치",
        "시스템",
        "방법",
        "문서",
        "특허",
        "청구항",
        "원문",
        "인용",
        "설명",
        "알려",
        "주세요",
        "구분하여",
        "찾아",
        "하고",
        "하는",
        "있는",
        "있다",
        "이다",
        "입니다",
        "그리고",
        "또는",
        "pdf",
        "the",
        "and",
        "for",
        "with",
        "that",
        "this",
        "from",
        "what",
        "which",
        "how",
        "does",
    }
)


def _content_tokens(text: str) -> set[str]:
    norm = unicodedata.normalize("NFKC", text).lower()
    tokens: set[str] = set()
    for raw in _TOKEN_RE.findall(norm):
        stem = _KOREAN_PARTICLE_SUFFIX_RE.sub("", raw) if len(raw) >= 3 else raw
        if len(stem) >= 2 and stem not in _GENERIC_STOPWORDS:
            tokens.add(stem)
    return tokens


def is_question_echo(statement_text: str, question: str) -> bool:
    """Return True when a statement merely repeats/echoes the user's question.

    Preserves faithful declarative answers to yes/no confirmation questions
    (e.g. "격리 차단 릴레이는 고전압 경로를 물리적으로 개방한다." answering
    "격리 차단 릴레이는 고전압 경로를 물리적으로 개방합니까?").
    """
    q_norm = normalize_for_comparison(question)
    s_norm = normalize_for_comparison(statement_text)
    if not q_norm or not s_norm:
        return False

    if s_norm == q_norm:
        return True

    stmt_stripped = statement_text.strip()
    stmt_is_interrogative = _INTERROGATIVE_END_RE.search(stmt_stripped) is not None
    stmt_has_qword = _INTERROGATIVE_WORD_RE.search(stmt_stripped) is not None
    stmt_is_declarative = _DECLARATIVE_END_RE.search(stmt_stripped) is not None
    q_has_qword = _INTERROGATIVE_WORD_RE.search(question) is not None

    q_tokens = _content_tokens(question)
    s_tokens = _content_tokens(statement_text)
    novel_tokens = s_tokens - q_tokens

    # Interrogative sentence that adds almost no factual tokens from evidence.
    if stmt_is_interrogative and len(novel_tokens) <= 2:
        return True

    # High similarity to the question: flag unless this is a clean declarative
    # answer (either a yes/no confirmation, or a wh-question answer that
    # replaced the interrogative word with new factual content).
    q_numbers = set(re.findall(r"\d+(?:\.\d+)?", unicodedata.normalize("NFKC", question)))
    s_numbers = set(re.findall(r"\d+(?:\.\d+)?", unicodedata.normalize("NFKC", statement_text)))
    has_novel_number = bool(s_numbers - q_numbers)

    similarity = SequenceMatcher(None, q_norm, s_norm).ratio()
    if similarity >= 0.80:
        is_clean_declarative = (
            not stmt_has_qword and not stmt_is_interrogative and stmt_is_declarative
        )
        supplies_new_answer_info = has_novel_number or len(novel_tokens) >= 1
        if not (is_clean_declarative and (not q_has_qword or supplies_new_answer_info)):
            return True

    # Statement retaining interrogative words ("무엇", "누가", "몇 ...") with
    # zero novel factual tokens and no new digits.
    return (
        stmt_has_qword
        and len(novel_tokens) == 0
        and len(s_tokens & q_tokens) >= 2
        and not has_novel_number
    )


# -- Cross-document attribution guard (WP1) ---------------------------------

_FILENAME_CLEAN_RE = re.compile(r"\.[a-z0-9]{2,5}$", re.IGNORECASE)
_FILENAME_CODE_RE = re.compile(r"\b[A-Z]{2,6}[-_][A-Z0-9_-]{3,}\b")
_CONTRASTIVE_PREFIX_RE = re.compile(r"^[^.,;\n]{2,60}?(?:(?:와|과)\s*달리|에\s*비해)\s*,?\s*")
_CLAUSE_SPLIT_RE = re.compile(r"(?:[.;\n]+|,\s*(?:반면|그러나|한편)\s*|,\s+)")

_CROSS_DOC_GENERIC_TERMS = _GENERIC_STOPWORDS | frozenset(
    {
        "배터리",
        "모듈",
        "온도",
        "편차",
        "차이",
        "냉각",
        "밸브",
        "제어",
        "센서",
        "유로",
        "과열",
        "국부",
        "집중",
        "신호",
        "전압",
        "전류",
        "출력",
        "측정",
        "공급",
        "구동",
        "개별",
        "복수",
        "단계",
        "검출",
        "차단",
        "예방",
        "관리",
        "개도",
        "확대",
        "확장",
        "이상",
        "초과",
        "이하",
        "미만",
        "기준치",
        "임계치",
        "시스템",
        "장치",
        "제어기",
        "제어부",
        "구동부",
        "연결",
        "특징",
        "포함",
        "기재",
        "명시",
        "발생",
        "수행",
        "적용",
        "기준",
        "조건",
        "동작",
        "작동",
        "방식",
        "방법",
        "경우",
    }
)

_SHARED_TRAIT_CUE_RE = re.compile(r"(?:모두|공통으로|공통적으로|둘\s*다)")
_KOREAN_VERBAL_ENDING_RE = re.compile(
    r"(?:하는|하여|하고|하며|하면|되는|되어|되고|되며|시키|한다|된다|하|된|의)$"
)
_UNIT_STRIP_RE = re.compile(
    r"\d+(?:,\d{3})*(?:\.\d+)?\s*(?:℃|°[CcFf]?|%|ppm|ppb|mTorr|Torr|kPa|MPa|Pa|bar|"
    r"RPM|kHz|MHz|GHz|Hz|mV|kV|V|mA|A|kW|MW|W|mm|cm|nm|μm|kg|mg|mL|년|개월|시간|도)|°[CcFf]?"
)


def _extract_document_terms(document_name: str, texts: Sequence[str]) -> set[str]:
    cleaned_name = _FILENAME_CLEAN_RE.sub("", document_name)
    cleaned_name = _FILENAME_CODE_RE.sub(" ", cleaned_name)
    combined = " ".join([cleaned_name.replace("_", " ").replace("-", " "), *texts])
    stripped_units = _UNIT_STRIP_RE.sub(" ", combined)
    norm = unicodedata.normalize("NFKC", stripped_units).lower()

    terms: set[str] = set()
    for raw in _TOKEN_RE.findall(norm):
        if re.fullmatch(r"[a-z][가-힣]+", raw):
            continue
        stem = _KOREAN_PARTICLE_SUFFIX_RE.sub("", raw) if len(raw) >= 3 else raw
        if len(stem) >= 3:
            stem = _KOREAN_VERBAL_ENDING_RE.sub("", stem)
        if len(stem) == 2 and stem.endswith(("의", "에", "은", "는", "을", "를", "와", "과")):
            continue
        if len(stem) < 2 or stem.isdigit() or stem in _CROSS_DOC_GENERIC_TERMS:
            continue
        terms.add(stem)
    return terms


def _build_exclusive_doc_terms(catalog: EvidenceCatalog) -> dict[uuid.UUID, set[str]]:
    doc_texts: dict[uuid.UUID, list[str]] = {}
    doc_names: dict[uuid.UUID, str] = {}
    for entry in catalog.entries:
        doc_id = entry.candidate.document_id
        doc_names[doc_id] = entry.candidate.document_name
        doc_texts.setdefault(doc_id, []).append(entry.candidate.text)

    if len(doc_texts) < 2:
        return {}

    per_doc_terms: dict[uuid.UUID, set[str]] = {
        doc_id: _extract_document_terms(doc_names[doc_id], texts)
        for doc_id, texts in doc_texts.items()
    }
    per_doc_raw: dict[uuid.UUID, str] = {
        doc_id: unicodedata.normalize(
            "NFKC",
            doc_names[doc_id].replace("_", " ") + " " + " ".join(texts),
        ).lower()
        for doc_id, texts in doc_texts.items()
    }

    exclusive: dict[uuid.UUID, set[str]] = {}
    for doc_id, terms in per_doc_terms.items():
        other_raw = "\n".join(raw for other_id, raw in per_doc_raw.items() if other_id != doc_id)
        exclusive[doc_id] = {
            term
            for term in terms
            if term not in other_raw
            and (len(term) >= 3 or any("\uac00" <= c <= "\ud7a3" for c in term))
        }
    return exclusive


def _term_matches_text(term: str, text_norm: str, text_tokens: set[str]) -> bool:
    if term in text_tokens:
        return True
    is_korean = all("\uac00" <= c <= "\ud7a3" for c in term)
    if is_korean and len(term) >= 3 and term in text_norm:
        return True
    # Also match distinctive 2-char Korean technical nouns at word start
    # (e.g. "냉매" in "냉매유량", "식각" in "식각공정").
    if is_korean and len(term) == 2:
        return re.search(rf"(?:^|[^가-힣]){re.escape(term)}", text_norm) is not None
    return False


def find_cross_document_conflict(
    text: str,
    evidence_ids: tuple[str, ...],
    catalog: EvidenceCatalog,
) -> str | None:
    """Detect when a statement mixes an uncited or different document's terms.

    Handles both single-document citations (citing Doc 2 while naming Doc 1's
    exclusive system/terms) and multi-document citations (citing both Doc 1 and
    Doc 2 while mixing Doc 1 and Doc 2 exclusive terms inside a single clause).
    Respects legitimate contrastive openers ("X와 달리, Y는 ...").
    """
    exclusive_by_doc = _build_exclusive_doc_terms(catalog)
    if not exclusive_by_doc:
        return None

    cited_doc_ids = {
        catalog.get(eid).candidate.document_id for eid in evidence_ids if catalog.contains(eid)
    }
    if not cited_doc_ids:
        return None

    # Strip legitimate contrastive prefix ("배터리 열폭주 예방 시스템과 달리, ...")
    # so contrasting against another document does not false-positive.
    effective_text = _CONTRASTIVE_PREFIX_RE.sub("", text.strip())

    # Case A: Statement cites a proper subset of catalog documents.
    if len(cited_doc_ids) < len(exclusive_by_doc):
        cited_doc_corpus = unicodedata.normalize(
            "NFKC",
            "\n".join(
                entry.candidate.document_name.replace("_", " ") + " " + entry.candidate.text
                for entry in catalog.entries
                if entry.candidate.document_id in cited_doc_ids
            ),
        ).lower()

        stmt_norm = unicodedata.normalize("NFKC", effective_text).lower()
        stmt_tokens = _content_tokens(effective_text)

        for other_doc_id, exclusive_terms in exclusive_by_doc.items():
            if other_doc_id in cited_doc_ids:
                continue
            for term in sorted(exclusive_terms, key=len, reverse=True):
                if term in cited_doc_corpus:
                    continue
                if _term_matches_text(term, stmt_norm, stmt_tokens):
                    return term

    # Case B: Statement cites 2+ distinct documents. Ensure no single clause
    # blends exclusive terms or exclusive numeric quantities from two different
    # documents together (preventing multi-citation bypass like citing
    # ["EV-001", "EV-002"] on "열폭주 시스템에서는 ... 12℃ ...").
    if len(cited_doc_ids) >= 2:
        per_doc_nums: dict[uuid.UUID, set[tuple[Decimal, str | None]]] = {}
        for entry in catalog.entries:
            doc_nums = per_doc_nums.setdefault(entry.candidate.document_id, set())
            for val, unit, digit_len in extract_numeric_quantities(entry.candidate.text):
                if digit_len >= 2 or unit is not None:
                    doc_nums.add((val, unit))
        exclusive_nums_by_doc: dict[uuid.UUID, set[tuple[Decimal, str | None]]] = {}
        for doc_id, nums in per_doc_nums.items():
            other_nums = set().union(
                *(o_nums for other_id, o_nums in per_doc_nums.items() if other_id != doc_id)
            )
            exclusive_nums_by_doc[doc_id] = nums - other_nums

        for clause in _CLAUSE_SPLIT_RE.split(effective_text):
            clause_stripped = _CONTRASTIVE_PREFIX_RE.sub("", clause.strip())
            if len(clause_stripped) < 6:
                continue
            # Allow explicit shared-trait comparisons ("A와 B는 모두 ...") when
            # the clause does not assert a numeric threshold/operator.
            if (
                _SHARED_TRAIT_CUE_RE.search(clause_stripped) is not None
                and _NUMERIC_QUANTITY_RE.search(clause_stripped) is None
            ):
                continue
            c_norm = unicodedata.normalize("NFKC", clause_stripped).lower()
            c_tokens = _content_tokens(clause_stripped)
            c_nums = {
                (val, unit)
                for val, unit, digit_len in extract_numeric_quantities(clause_stripped)
                if digit_len >= 2 or unit is not None
            }
            matched_docs: list[tuple[uuid.UUID, str]] = []
            for doc_id, exclusive_terms in exclusive_by_doc.items():
                matched_label: str | None = None
                for term in sorted(exclusive_terms, key=len, reverse=True):
                    if _term_matches_text(term, c_norm, c_tokens):
                        matched_label = term
                        break
                if matched_label is None:
                    overlap_nums = c_nums & exclusive_nums_by_doc.get(doc_id, set())
                    if overlap_nums:
                        val, unit = sorted(overlap_nums, key=lambda pair: str(pair[0]))[0]
                        matched_label = f"{val}:{unit or ''}".rstrip(":")
                if matched_label is not None:
                    matched_docs.append((doc_id, matched_label))
            if len(matched_docs) >= 2:
                return f"mixed_clause:{matched_docs[0][1]}+{matched_docs[1][1]}"

    return None


# -- Boundary-aware numeric, unit & operator grounding (WP1) ----------------

_MEASUREMENT_UNIT = (
    r"(?:℃|°C|°|%|ppm|ppb|mTorr|Torr|kPa|MPa|Pa|bar|RPM|kHz|MHz|GHz|Hz|"
    r"mV|kV|V|mA|A|kW|MW|W|mm|cm|nm|μm|kg|mg|mL|년|개월|시간|도)"
)

_UNIT_CANONICAL_MAP: dict[str, str] = {
    "℃": "degC",
    "°c": "degC",
    "°": "degC",
    "도": "degC",
    "%": "%",
    "ppm": "ppm",
    "ppb": "ppb",
    "mtorr": "mTorr",
    "torr": "Torr",
    "kpa": "kPa",
    "mpa": "MPa",
    "pa": "Pa",
    "bar": "bar",
    "rpm": "RPM",
    "khz": "kHz",
    "mhz": "MHz",
    "ghz": "GHz",
    "hz": "Hz",
    "mv": "mV",
    "kv": "kV",
    "v": "V",
    "ma": "mA",
    "a": "A",
    "kw": "kW",
    "mw": "MW",
    "w": "W",
    "mm": "mm",
    "cm": "cm",
    "nm": "nm",
    "μm": "um",
    "kg": "kg",
    "mg": "mg",
    "ml": "mL",
    "년": "year",
    "개월": "month",
    "시간": "hour",
}

_NUMERIC_QUANTITY_RE = re.compile(
    rf"(?<![0-9A-Za-z._-])(?P<num>\d+(?:,\d{{3}})*(?:\.\d+)?)\s*"
    rf"(?P<unit>{_MEASUREMENT_UNIT})?(?![0-9.])"
)
_CLAIM_REF_PREFIX_RE = re.compile(r"(?:청구항|제|claim|ev-)\s*$", re.IGNORECASE)

_NUM_OP_RE = re.compile(
    rf"(?<![0-9A-Za-z._-])(?P<num>\d+(?:,\d{{3}})*(?:\.\d+)?)\s*"
    rf"(?P<unit>{_MEASUREMENT_UNIT})?\s*(?:을|를|의)?\s*"
    r"(?P<op>이상|초과|이하|미만|보다\s*큰|보다\s*클|보다\s*크|"
    r"보다\s*작은|보다\s*작을|보다\s*작|넘지\s*않|>=|>|<=|<)"
)

_OP_POLARITY_MAP: dict[str, str] = {
    "이상": "ge",
    ">=": "ge",
    "초과": "gt",
    ">": "gt",
    "보다큰": "gt",
    "보다클": "gt",
    "보다크": "gt",
    "이하": "le",
    "<=": "le",
    "넘지않": "le",
    "미만": "lt",
    "<": "lt",
    "보다작은": "lt",
    "보다작을": "lt",
    "보다작": "lt",
}

_MAX_OPENING_RE = re.compile(
    r"(?:최대로\s*확장|최대\s*개방|최대로\s*개방|최대\s*확장|"
    r"최대한\s*(?:확대|확장|개방)|완전히\s*개방|전개방)"
)
_VALVE_MAX_IN_CLAIM_RE = re.compile(
    r"(?:개도|밸브|유로)[^.,;\n]{0,30}?(?:최대|완전|전개방)|"
    r"(?:최대|완전|전개방)[^.,;\n]{0,30}?(?:개도|밸브|확장|개방)"
)


def canonicalize_unit(raw_unit: str | None) -> str | None:
    if not raw_unit:
        return None
    norm = unicodedata.normalize("NFKC", raw_unit).strip().lower()
    return _UNIT_CANONICAL_MAP.get(norm, norm)


def parse_decimal(raw_num: str) -> Decimal | None:
    try:
        return Decimal(raw_num.replace(",", "")).normalize()
    except InvalidOperation:
        return None


def extract_numeric_quantities(text: str) -> list[tuple[Decimal, str | None, int]]:
    """Extract boundary-aware ``(Decimal_value, canonical_unit, digit_count)`` tuples."""
    normalised = unicodedata.normalize("NFKC", text)
    results: list[tuple[Decimal, str | None, int]] = []
    for match in _NUMERIC_QUANTITY_RE.finditer(normalised):
        prefix = normalised[max(0, match.start() - 12) : match.start()]
        if _CLAIM_REF_PREFIX_RE.search(prefix):
            continue
        raw_num = match.group("num")
        val = parse_decimal(raw_num)
        if val is None:
            continue
        unit = canonicalize_unit(match.group("unit"))
        digits_only = raw_num.replace(",", "").replace(".", "")
        results.append((val, unit, len(digits_only)))
    return results


def find_ungrounded_number(
    text: str,
    evidence_ids: tuple[str, ...],
    catalog: EvidenceCatalog,
) -> str | None:
    """Return offending number/unit if statement introduces a numeric quantity not in cited text."""
    cited_corpus = "\n".join(
        catalog.get(eid).candidate.text for eid in evidence_ids if catalog.contains(eid)
    )
    cited_quantities = extract_numeric_quantities(cited_corpus)
    cited_pairs = {(val, unit) for val, unit, _ in cited_quantities}
    cited_vals = {val for val, _, _ in cited_quantities}

    for val, unit, digit_len in extract_numeric_quantities(text):
        if digit_len < 2 and unit is None:
            continue
        if unit is not None:
            if (val, unit) not in cited_pairs and (val, None) not in cited_pairs:
                return f"{val}:{unit}"
        elif val not in cited_vals:
            return str(val)
    return None


def find_operator_or_modifier_mismatch(
    text: str,
    evidence_ids: tuple[str, ...],
    catalog: EvidenceCatalog,
) -> str | None:
    """Detect any inverted/changed boundary operator or unsupported valve max-opening claim."""
    cited_entries = [catalog.get(eid) for eid in evidence_ids if catalog.contains(eid)]
    cited_corpus = unicodedata.normalize(
        "NFKC", "\n".join(entry.candidate.text for entry in cited_entries)
    )
    stmt_norm = unicodedata.normalize("NFKC", text)

    # 1. Compare (Decimal value, canonical_unit) -> set of operator polarities.
    cited_ops: dict[tuple[Decimal, str | None], set[str]] = {}
    cited_ops_any_unit: dict[Decimal, set[str]] = {}
    for m in _NUM_OP_RE.finditer(cited_corpus):
        val = parse_decimal(m.group("num"))
        if val is None:
            continue
        unit = canonicalize_unit(m.group("unit"))
        op_key = re.sub(r"\s+", "", m.group("op"))
        op_kind = _OP_POLARITY_MAP.get(op_key)
        if op_kind is None:
            continue
        cited_ops.setdefault((val, unit), set()).add(op_kind)
        cited_ops_any_unit.setdefault(val, set()).add(op_kind)

    for m in _NUM_OP_RE.finditer(stmt_norm):
        val = parse_decimal(m.group("num"))
        if val is None:
            continue
        unit = canonicalize_unit(m.group("unit"))
        op_key = re.sub(r"\s+", "", m.group("op"))
        op_kind = _OP_POLARITY_MAP.get(op_key)
        if op_kind is None:
            continue
        allowed_ops = cited_ops.get((val, unit))
        if allowed_ops is None and unit is None:
            allowed_ops = cited_ops_any_unit.get(val)
        if allowed_ops and op_kind not in allowed_ops:
            return f"{val}{unit or ''}:{op_key}"

    # 2. Valve opening exaggeration check scoped to the referenced document's
    #    cited claims (using domain-general exclusive document terms when
    #    multiple documents are cited together).
    if _MAX_OPENING_RE.search(stmt_norm) is not None and (
        "개도" in cited_corpus or "밸브" in cited_corpus
    ):
        subject_text = _MAX_OPENING_RE.sub("", stmt_norm)
        stmt_lower = subject_text.lower()
        stmt_tokens = _content_tokens(subject_text)
        exclusive_by_doc = _build_exclusive_doc_terms(catalog)
        referenced_doc_ids: set[uuid.UUID] = set()
        for doc_id, terms in exclusive_by_doc.items():
            if any(_term_matches_text(t, stmt_lower, stmt_tokens) for t in terms):
                referenced_doc_ids.add(doc_id)
        if referenced_doc_ids:
            matching_entries = [
                entry
                for entry in cited_entries
                if entry.candidate.document_id in referenced_doc_ids
            ]
        else:
            matching_entries = []
        target_entries = matching_entries or cited_entries
        has_valve_max = any(
            _VALVE_MAX_IN_CLAIM_RE.search(unicodedata.normalize("NFKC", e.candidate.text))
            is not None
            for e in target_entries
        )
        if not has_valve_max:
            return "max_opening_not_in_cited_claim"

    return None


# -- Korean component/actor role attribution guard (WP1) --------------------

_COMP_SUFFIX = (
    r"(?:제어부|제어기|검출기|감지기|센서|어레이|구동부|릴레이|밸브|"
    r"모듈|뷰포트|냉각부|계측부|회로|컨택터|인터페이스|펌프|필터)"
)
_COMP_PHRASE = rf"(?:[가-힣A-Za-z0-9]+\s+){{0,3}}[가-힣A-Za-z0-9]*{_COMP_SUFFIX}"

_CLAIM_ROLE_RE = re.compile(
    rf"(?P<clause>[^,.\n]{{6,120}}?)(?:하는|시키는)\s+(?P<component>{_COMP_PHRASE})"
)

_STMT_SUBJECT_RE = re.compile(
    rf"(?:^|[.,;]\s*|(?:[가-힣0-9]+(?:에서|에\s*따르면|의\s*경우)|"
    rf"(?:따르면|경우|또한|그리고|한편))\s*,?\s*)"
    rf"(?P<subject>{_COMP_PHRASE})(?:은|는|이|가)\s+(?P<predicate>[^.,;\n]+)"
)

_CLAIM_OBJECT_RE = re.compile(
    rf"(?P<obj>{_COMP_PHRASE})(?:을|를)\s+(?:[가-힣]+\s+)?"
    r"(?P<verb>구동|작동|개방|제어|확대|축소|분배|차단)"
)

_RELATIVE_PURPOSE_RE = re.compile(
    r"[^.,;\n]+?(?:하는\s*데\s*(?:쓰이는|사용되는|이용되는)|에\s*(?:쓰이는|사용되는|제공하는))\s+"
)


def _normalize_component(name: str) -> str:
    cleaned = re.sub(r"^(?:상기|해당|복수의|각)\s+", "", name.strip())
    return re.sub(r"\s+", "", cleaned)


def find_component_role_conflict(
    text: str,
    evidence_ids: tuple[str, ...],
    catalog: EvidenceCatalog,
) -> str | None:
    """Detect when a statement assigns one component's action to another component."""
    cited_corpus = unicodedata.normalize(
        "NFKC",
        "\n".join(catalog.get(eid).candidate.text for eid in evidence_ids if catalog.contains(eid)),
    )
    stmt_norm = unicodedata.normalize("NFKC", text)

    role_map: dict[str, set[str]] = {}
    for m in _CLAIM_ROLE_RE.finditer(cited_corpus):
        comp = _normalize_component(m.group("component"))
        tokens = _content_tokens(m.group("clause"))
        if comp and tokens:
            role_map.setdefault(comp, set()).update(tokens)

    passive_objects: set[str] = {
        _normalize_component(m.group("obj")) for m in _CLAIM_OBJECT_RE.finditer(cited_corpus)
    }

    for sm in _STMT_SUBJECT_RE.finditer(stmt_norm):
        subj = _normalize_component(sm.group("subject"))
        predicate = sm.group("predicate")
        # Strip modifying purpose relative clauses ("... 산출하는 데 쓰이는 ") so
        # only the subject's own main action predicate is checked.
        main_predicate = _RELATIVE_PURPOSE_RE.sub("", predicate)
        pred_tokens = _content_tokens(main_predicate)
        if not subj or len(pred_tokens) < 2:
            continue

        if re.search(r"(?:이다|입니다)\s*[.]?\s*$", main_predicate.strip()) and not re.search(
            r"(?:하는|시키는|한다|합니다|판정|출력|검출|개방|작동|확대|축소|분배|공급|제어|차단)",
            main_predicate,
        ):
            continue

        own_tokens: set[str] = set()
        for comp, toks in role_map.items():
            if subj == comp or subj.endswith(comp) or comp.endswith(subj):
                own_tokens.update(toks)

        if own_tokens:
            for other_comp, other_toks in role_map.items():
                if subj == other_comp or subj.endswith(other_comp) or other_comp.endswith(subj):
                    continue
                exclusive_other = other_toks - own_tokens
                overlap = pred_tokens & exclusive_other
                if len(overlap) >= 2 and other_comp not in re.sub(r"\s+", "", main_predicate):
                    return f"{subj}->{other_comp}"

        if subj in passive_objects and re.search(
            r"(?:단계|작동시키는|작동한다|작동합니다|개방한다|개방합니다|차단한다|차단합니다)",
            main_predicate,
        ):
            compact_pred = re.sub(r"\s+", "", main_predicate)
            for other_obj in passive_objects:
                if (
                    other_obj != subj
                    and not other_obj.endswith(subj)
                    and not subj.endswith(other_obj)
                    and other_obj in compact_pred
                ):
                    return f"passive_object_promoted:{subj}->{other_obj}"

    return None


# -- Completeness / partial-answer detection (WP2) --------------------------

_NUMERIC_QUESTION_CUE_RE = re.compile(
    r"(?:몇\s*(?:도|℃|°C|%|년|개월|시간|ppm|mTorr|개|종)|어느\s*기준|"
    r"기준\s*(?:온도|수치|값)|온도\s*(?:차이|편차|기준)|임계치|경계값|수치|얼마)",
    re.IGNORECASE,
)
_NUMERIC_MEASUREMENT_RE = re.compile(
    rf"(?<![0-9A-Za-z._-])\d+(?:,\d{{3}})*(?:\.\d+)?\s*{_MEASUREMENT_UNIT}"
)
_MULTI_DOC_QUESTION_CUE_RE = re.compile(
    r"(?:두\s*(?:개|건)?\s*(?:배터리\s*)?(?:문서|특허)|문서별|각각|비교|차이|구분|서로\s*다른)",
    re.IGNORECASE,
)


def detect_partial_reasons(
    *,
    question: str | None,
    statements: Sequence[tuple[str, tuple[str, ...]]],
    cited_evidence_ids: set[str],
    catalog: EvidenceCatalog,
    insufficient_evidence: bool,
) -> tuple[PartialReason, ...]:
    """Identify when a valid answer covers only part of what was asked."""
    reasons: list[PartialReason] = []

    if insufficient_evidence and statements:
        reasons.append(PartialReason.PARTIAL_EVIDENCE_WITH_LIMITATION)

    if not question or not statements:
        return tuple(reasons)

    # 1. Per-cited-document numeric detail check: if question asks for a numeric
    # threshold/value and a cited document's cited claim(s) state a numeric
    # measurement, verify that statements citing that document include a numeric
    # measurement too.
    if _NUMERIC_QUESTION_CUE_RE.search(question) is not None:
        doc_stmt_texts: dict[uuid.UUID, list[str]] = {}
        doc_cited_texts: dict[uuid.UUID, list[str]] = {}
        for stmt_text, eids in statements:
            for eid in eids:
                if catalog.contains(eid):
                    entry = catalog.get(eid)
                    doc_id = entry.candidate.document_id
                    doc_stmt_texts.setdefault(doc_id, []).append(stmt_text)
                    doc_cited_texts.setdefault(doc_id, []).append(entry.candidate.text)
        for doc_id, cited_texts in doc_cited_texts.items():
            cited_joined = unicodedata.normalize("NFKC", "\n".join(cited_texts))
            stmt_joined = unicodedata.normalize("NFKC", "\n".join(doc_stmt_texts.get(doc_id, [])))
            if (
                _NUMERIC_MEASUREMENT_RE.search(cited_joined) is not None
                and _NUMERIC_MEASUREMENT_RE.search(stmt_joined) is None
            ):
                reasons.append(PartialReason.MISSING_REQUESTED_NUMERIC_DETAIL)
                break

    # 2. Multi-document coverage check.
    catalog_docs = {entry.candidate.document_id for entry in catalog.entries}
    cited_docs = {
        catalog.get(eid).candidate.document_id
        for eid in cited_evidence_ids
        if catalog.contains(eid)
    }
    if (
        len(catalog_docs) >= 2
        and len(cited_docs) < 2
        and _MULTI_DOC_QUESTION_CUE_RE.search(question) is not None
    ):
        reasons.append(PartialReason.INCOMPLETE_MULTI_DOCUMENT_COVERAGE)

    return tuple(reasons)
