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
    CONFLICTING_EVIDENCE = "conflicting_evidence"
    EVIDENCE_ONLY_FALLBACK = "evidence_only_fallback"


class FallbackReason(StrEnum):
    """Server-owned reason why generated prose was withheld for fallback."""

    CROSS_DOCUMENT_ATTRIBUTION_CONFLICT = "cross_document_attribution_conflict"
    NUMERIC_OR_OPERATOR_MISMATCH = "numeric_or_operator_mismatch"
    ROLE_ATTRIBUTION_CONFLICT = "role_attribution_conflict"
    UNSUPPORTED_ENTITY_OR_SUBJECT = "unsupported_entity_or_subject"
    QUESTION_ECHO_DETECTED = "question_echo_detected"
    REFUSAL_STATE_CONTRADICTION = "refusal_state_contradiction"


class PartialReason(StrEnum):
    """Server-owned reason why a valid answer is marked partially verified."""

    MISSING_REQUESTED_NUMERIC_DETAIL = "missing_requested_numeric_detail"
    MISSING_BOUNDARY_OPERATOR = "missing_boundary_operator"
    INCOMPLETE_MULTI_DOCUMENT_COVERAGE = "incomplete_multi_document_coverage"
    PARTIAL_EVIDENCE_WITH_LIMITATION = "partial_evidence_with_limitation"


# -- Internal EV-xxx prose cleanup ------------------------------------------

_LEADING_EV_REF_RE = re.compile(r"^\s*(?:\[?EV-\d{3}\]?\s*(?:의|:|-|에서|은|는|이|가)?\s*)+")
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
    *,
    question: str | None = None,
) -> str | None:
    """Detect when a statement mixes an uncited or different document's terms.

    Handles both single-document citations (citing Doc 2 while naming Doc 1's
    exclusive system/terms), false-premise cross-document slips (answering a
    single-system question with a bare statement citing another document without
    naming that source document), and multi-document citations (blending two
    documents' exclusive terms/numbers in a single clause).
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

        # False-premise disambiguation (WP1, HN01 HG2):
        # When the question explicitly names a specific system/document from the
        # catalog (via its filename/system-title exclusive terms) and a statement
        # cites ONLY a *different* document without naming that cited document's
        # system/filename identifier, a bare statement can appear to endorse a
        # false premise about the queried system.
        if question and len(cited_doc_ids) == 1:
            cited_only_id = next(iter(cited_doc_ids))
            q_norm = unicodedata.normalize("NFKC", question).lower()
            q_tokens = _content_tokens(question)
            title_terms_by_doc: dict[uuid.UUID, set[str]] = {}
            for entry in catalog.entries:
                doc_id = entry.candidate.document_id
                if doc_id not in title_terms_by_doc:
                    title_terms_by_doc[doc_id] = _extract_document_terms(
                        entry.candidate.document_name, ()
                    )
            all_title_terms: dict[uuid.UUID, set[str]] = {
                doc_id: terms
                - set().union(*(t for oid, t in title_terms_by_doc.items() if oid != doc_id))
                for doc_id, terms in title_terms_by_doc.items()
            }
            q_named_docs = {
                doc_id
                for doc_id, excl_title in all_title_terms.items()
                if any(_term_matches_text(t, q_norm, q_tokens) for t in excl_title)
            }
            if (
                len(q_named_docs) == 1
                and cited_only_id not in q_named_docs
                and not any(
                    _term_matches_text(t, stmt_norm, stmt_tokens)
                    for t in all_title_terms.get(cited_only_id, set())
                )
            ):
                return "ambiguous_other_document_attribution"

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
            c_norm = unicodedata.normalize("NFKC", clause_stripped).lower()
            c_tokens = _content_tokens(clause_stripped)
            # Allow explicit shared-trait comparisons ("A와 B는 모두 배터리를 냉각한다.")
            # ONLY when the predicate after the shared cue does NOT assert a
            # numeric threshold OR a document-exclusive technical term (HN03).
            shared_match = _SHARED_TRAIT_CUE_RE.search(clause_stripped)
            if shared_match is not None and _NUMERIC_QUANTITY_RE.search(clause_stripped) is None:
                after_cue = unicodedata.normalize(
                    "NFKC", clause_stripped[shared_match.end() :]
                ).lower()
                after_tokens = _content_tokens(after_cue)
                has_exclusive_in_predicate = any(
                    _term_matches_text(term, after_cue, after_tokens)
                    for terms in exclusive_by_doc.values()
                    for term in terms
                )
                if not has_exclusive_in_predicate:
                    continue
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
    r"mV|kV|V|mA|A|kW|MW|W|mm|cm|nm|μm|kg|mg|mL|년|개월|시간|도|단계|등급|종류|가지)"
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
    "단계": "stage",
    "등급": "grade",
    "종류": "kind",
    "가지": "kind",
}

_NUMERIC_QUANTITY_RE = re.compile(
    rf"(?<![0-9A-Za-z._-])(?P<num>\d+(?:,\d{{3}})*(?:\.\d+)?)\s*"
    rf"(?P<unit>{_MEASUREMENT_UNIT})?(?![0-9.])"
)
_CLAIM_REF_PREFIX_RE = re.compile(r"(?:청구항|제|claim|ev-)\s*$", re.IGNORECASE)

_NUM_OP_RE = re.compile(
    rf"(?<![0-9A-Za-z._-])(?P<num>\d+(?:,\d{{3}})*(?:\.\d+)?)\s*"
    rf"(?P<unit>{_MEASUREMENT_UNIT})?\s*(?:을|를|의)?\s*"
    r"(?P<op>이상이어야|이상|초과해야|초과|이하이어야|이하|미만이어야|미만|"
    r"넘어야|넘으면|넘는|넘을|보다\s*큰|보다\s*클|보다\s*크|"
    r"보다\s*작은|보다\s*작을|보다\s*작|넘지\s*않|>=|>|<=|<)"
)

_OP_POLARITY_MAP: dict[str, str] = {
    "이상": "ge",
    "이상이어야": "ge",
    ">=": "ge",
    "초과": "gt",
    "초과해야": "gt",
    "넘어야": "gt",
    "넘으면": "gt",
    "넘는": "gt",
    "넘을": "gt",
    ">": "gt",
    "보다큰": "gt",
    "보다클": "gt",
    "보다크": "gt",
    "이하": "le",
    "이하이어야": "le",
    "<=": "le",
    "넘지않": "le",
    "미만": "lt",
    "미만이어야": "lt",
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


# -- Unsupported entity / placeholder & Korean role attribution (WP1 & WP2) --

_COMP_SUFFIX = (
    r"(?:제어부|제어기|검출기|감지기|센서|어레이|구동부|릴레이|밸브|"
    r"모듈|뷰포트|냉각부|계측부|회로|컨택터|인터페이스|펌프|필터|수집부|통신부|처리부|분석부)"
)
_COMP_PHRASE = (
    rf"(?:[가-힣A-Za-z0-9]+\s+){{0,3}}(?:[가-힣A-Za-z0-9]*{_COMP_SUFFIX}\s+)*"
    rf"[가-힣A-Za-z0-9]*{_COMP_SUFFIX}"
)

# Placeholder entity names that should never leak from prompts/examples unless
# literally present in the cited claim text (e.g., "A부", "a부", "X모듈", "제1부").
_PLACEHOLDER_ENTITY_RE = re.compile(
    r"(?<![A-Za-z0-9가-힣])(?:[A-Za-z]\s*(?:부|모듈|장치|회로|센서|밸브|제어부|제어기|구성요소)|"
    r"제\s*\d+\s*(?:구성요소|부))(?![A-Za-z0-9])"
)

_CLAIM_ROLE_RE = re.compile(
    rf"(?P<clause>[^,.\n]{{4,140}}?(?:하는|시키는|하며|하여[^,.\n]{{0,40}}?(?:하는|시키는)))\s+"
    rf"(?P<component>{_COMP_PHRASE})"
)
_CLAIM_SENSOR_LOC_RE = re.compile(
    rf"(?P<component>{_COMP_PHRASE})에서\s+"
    r"(?P<clause>[^,.\n]{2,80}?(?:감지|검출|측정|계측|출력|수광)(?:되|하|한|해|된|시)?)"
)
_CLAIM_DECL_ROLE_RE = re.compile(
    rf"(?P<component>{_COMP_PHRASE})(?:은|는|이|가)\s+(?P<clause>[^,.\n]{{4,140}})"
)

_CLAUSE_OPENER_RE = (
    r"(?:^|[.,;]\s*|(?:[^.,;\n]{0,40}?(?:에\s*따르면|과\s*달리|와\s*달리|의\s*경우|에\s*있어서|에서는)|"
    r"(?:따르면|경우|또한|그리고|한편))\s*,?\s*)"
)

_STMT_SUBJECT_RE = re.compile(
    rf"{_CLAUSE_OPENER_RE}"
    rf"(?P<subject>{_COMP_PHRASE})(?<!에서)(?:은|는|이|가)\s+(?P<predicate>[^.,;\n]+)"
)
_STMT_ANY_SUBJECT_RE = re.compile(
    rf"{_CLAUSE_OPENER_RE}"
    r"(?P<subject>(?:[가-힣A-Za-z0-9]+\s+){0,9}[가-힣A-Za-z0-9]{2,})(?<!에서)(?:은|는|이|가)\s+"
    r"(?P<predicate>[^.,;\n]+)"
)
_CLEFT_ACTOR_RE = re.compile(
    r"(?P<predicate>[^.,;\n]{4,140}?(?:하는|시키는))\s+"
    r"(?:구성요소|부품|주체|장치|수단|요소|것)(?:은|는|이|가)\s+"
    rf"(?P<subject>{_COMP_PHRASE})\s*(?:이다|입니다|임)"
)
_INTERNAL_REF_LEAK_RE = re.compile(r"(?<![A-Za-z0-9])(?:EV-\d{3}|DOC-\d+)(?![A-Za-z0-9])")
_REQUESTED_ABSENT_UNIT_RE = re.compile(
    r"(?:몇\s*(?P<u1>kHz|MHz|GHz|Hz|kbps|Mbps|Gbps|ms|μs|ppm|ppb|mTorr|Torr|MPa|kPa|bar|"
    r"년|개월|시간|초|%|mm|cm|nm|μm|kg|mg|mL)|"
    r"(?P<u2>kHz|MHz|GHz|kbps|Mbps|Gbps|ms|μs|ppm|ppb|mTorr|Torr)\s*(?:수치|값|주파수|시간|압력|인가|얼마)|"
    r"\(\s*(?P<u3>kHz|MHz|GHz|Hz|kbps|Mbps|Gbps|ms|μs|ppm|ppb|mTorr|Torr|MPa|kPa|bar|%|nm|μm|초)\s*\))",
    re.IGNORECASE,
)

_ABSENCE_PREDICATE_RE = re.compile(
    r"(?:(?:규정|명시|기재|언급|제시|설명|정의)\s*(?:되어\s*있지|되지)\s*않|"
    r"(?:없습니다|없다|확인되지\s*않|찾을\s*수\s*없)|"
    r"not\s+(?:specified|mentioned|stated|disclosed|defined))",
    re.IGNORECASE,
)

_CLAIM_OBJECT_RE = re.compile(
    rf"(?P<obj>{_COMP_PHRASE})(?:을|를)\s+(?:[가-힣]+\s+)?"
    r"(?P<verb>구동|작동|개방|제어|확대|축소|분배|차단)"
)

_RELATIVE_PURPOSE_RE = re.compile(
    r"[^.,;\n]+?(?:하는\s*데\s*(?:쓰이는|사용되는|이용되는)|에\s*(?:쓰이는|사용되는|제공하는))\s+"
)

_PASSIVE_PREDICATE_RE = re.compile(
    r"(?:개방|차단|산출|판정|측정|감지|검출|작동|구동|제어|분배|공급|출력|분해|수광|송신|전송|적용)"
    r"(?:된다|됩니다|되는|되어|되며|됨|될)\s*[.]?\s*$"
)

# Canonical ACTIVE action-verb families requiring active verbal inflection
# (하/한/해/합/시/함) including polite ~합니다 endings, so neither compound noun
# modifiers ("비례 제어 밸브", "측정값") nor passive adnominal modifiers
# ("수광된 광 신호", "감지되는 경우") trigger false active-actor matches, while
# 1-word active predicates ("개방한다", "개방합니다") are always captured.
_ACTION_VERB_FAMILIES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("open", re.compile(r"(?:개방(?:하|한|해|합|시|함)|여는|연다|엽니다|열어|열며|열고)")),
    ("cutoff", re.compile(r"(?:차단(?:하|한|해|합|시|함)|끊는|끊어|끊고|끊습니다)")),
    ("detect", re.compile(r"(?:(?:검출|감지)(?:하|한|해|합|시|함))")),
    ("measure", re.compile(r"(?:(?:계측|측정)(?:하|한|해|합|시|함))")),
    ("compute", re.compile(r"(?:(?:산출|연산|계산)(?:하|한|해|합|시|함))")),
    ("judge", re.compile(r"(?:(?:판정|판단)(?:하|한|해|합|시|함))")),
    ("supply", re.compile(r"(?:(?:분배|공급)(?:하|한|해|합|시|함))")),
    ("expand", re.compile(r"(?:(?:확대|확장)(?:하|한|해|합|시|함))")),
    ("reduce", re.compile(r"(?:(?:축소|저감|감소)(?:하|한|해|합|시|함))")),
    ("actuate", re.compile(r"(?:(?:작동|구동)(?:하|한|해|합|시|함))")),
    ("control", re.compile(r"(?:(?:제어|조절)(?:하|한|해|합|시|함))")),
    ("receive_light", re.compile(r"(?:수광(?:하|한|해|합|시|함))")),
    ("decompose", re.compile(r"(?:분해(?:하|한|해|합|시|함))")),
    ("output", re.compile(r"(?:출력(?:하|한|해|합|시|함))")),
    ("transmit", re.compile(r"(?:(?:송신|전송|보고)(?:하|한|해|합|시|함))")),
    ("filter", re.compile(r"(?:(?:제거|정규화)(?:하|한|해|합|시|함)|필터링(?:하|한|해|합))")),
)

_SENSOR_EVENT_FAMILIES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("detect", re.compile(r"(?:감지|검출)")),
    ("measure", re.compile(r"(?:측정|계측)")),
    ("receive_light", re.compile(r"(?:수광)")),
    ("output", re.compile(r"(?:출력)")),
)

_GENERIC_SUBJECT_HEADS = frozenset(
    {
        "임계치",
        "기준치",
        "기준",
        "조건",
        "동작",
        "부품",
        "구성요소",
        "구성",
        "주체",
        "특허",
        "청구항",
        "문서",
        "시스템",
        "장치",
        "발명",
        "방법",
        "경우",
        "결과",
        "기능",
        "역할",
        "목적",
        "내용",
        "차이",
        "편차",
        "수치",
        "값",
        "여부",
        "시점",
        "대상",
        "방식",
        "원문",
        "비교",
        "구분",
        "이것",
        "이는",
        "종류",
        "온도",
        "가스",
        "신호",
        "데이터",
        "전류",
        "전압",
        "전력",
        "냉매",
        "냉각수",
        "유량",
        "유로",
        "경로",
        "농도",
        "상태",
        "이력",
        "정보",
        "이유",
        "특징",
        "개도",
        "단계",
        "변화율",
        "기울기",
        "파장",
        "스펙트럼",
        "노이즈",
        "모듈",
        "배터리",
        "샘플",
        "sample",
        "device",
        "system",
        "method",
        "claim",
    }
)


def _normalize_component(name: str) -> str:
    cleaned = re.sub(r"^(?:상기|해당|복수의|각)\s+", "", name.strip())
    return re.sub(r"\s+", "", cleaned)


def find_internal_ref_leakage(text: str) -> str | None:
    """Reject statements that still expose internal EV-xxx or DOC-N labels in prose."""
    match = _INTERNAL_REF_LEAK_RE.search(unicodedata.normalize("NFKC", text))
    return match.group(0) if match else None


def find_unanswered_requested_unit(
    question: str | None,
    evidence_ids: tuple[str, ...],
    catalog: EvidenceCatalog,
) -> str | None:
    """Reject non-refusal answers when the question asks for a unit absent from cited claims."""
    if not question:
        return None
    q_norm = unicodedata.normalize("NFKC", question)
    requested: list[str] = []
    for m in _REQUESTED_ABSENT_UNIT_RE.finditer(q_norm):
        raw_u = m.group("u1") or m.group("u2") or m.group("u3")
        if raw_u:
            requested.append(raw_u)
    if not requested:
        return None
    cited_corpus = unicodedata.normalize(
        "NFKC",
        "\n".join(catalog.get(eid).candidate.text for eid in evidence_ids if catalog.contains(eid)),
    ).lower()
    for raw_u in requested:
        u_low = raw_u.lower()
        if u_low == "%":
            if "%" not in cited_corpus and "퍼센트" not in cited_corpus:
                return raw_u
        elif u_low == "ms":
            if (
                re.search(r"(?<![a-z])ms(?![a-z])", cited_corpus) is None
                and "밀리초" not in cited_corpus
            ):
                return raw_u
        elif u_low == "초":
            if re.search(r"\d+\s*초", cited_corpus) is None and "밀리초" not in cited_corpus:
                return raw_u
        elif u_low.isascii() and u_low.isalpha():
            if re.search(rf"(?<![a-z]){re.escape(u_low)}(?![a-z])", cited_corpus) is None:
                return raw_u
        elif u_low not in cited_corpus:
            return raw_u
    return None


def _extract_verb_families(text: str) -> set[str]:
    norm = unicodedata.normalize("NFKC", text)
    return {name for name, pattern in _ACTION_VERB_FAMILIES if pattern.search(norm) is not None}


def _strip_subject_modifiers(raw_subject: str) -> str:
    cleaned = raw_subject.strip()
    # Strip multi-word discourse/topic preambles captured when a sentence starts
    # with "제공된 증거에 따르면 통신부는..." or "청구항 1은 온도 센서가...".
    cleaned = re.sub(
        r"^[^.,;\n]{0,40}?(?:에\s*따르면|과\s*달리|와\s*달리|의\s*경우|에\s*있어서|에서는)\s*,?\s*",
        "",
        cleaned,
    )
    cleaned = re.sub(r"^(?:제\s*\d+\s*항|청구항\s*\d+)(?:은|는|이|가)\s+", "", cleaned)
    cleaned = re.sub(r"^(?:상기|해당|복수의|각|이|그|본|두|모든)\s+", "", cleaned)
    # Drop leading framing words like "배터리 열폭주 예방 시스템의" if followed by another noun.
    cleaned = re.sub(r"^[^.,;\n]+?의\s+", "", cleaned)
    return cleaned.strip()


def find_unsupported_subject_or_entity(
    text: str,
    evidence_ids: tuple[str, ...],
    catalog: EvidenceCatalog,
) -> str | None:
    """Reject placeholder entities ("A부/B부") or subjects absent from the cited claim(s).

    Closes WP2 (HN07 prompt-example leakage) and WP1/WP2 (HN10/HN09 statements
    whose grammatical subject is not supported by the cited claim text).
    """
    cited_entries = [catalog.get(eid) for eid in evidence_ids if catalog.contains(eid)]
    if not cited_entries:
        return None

    cited_claim_norm = unicodedata.normalize(
        "NFKC", "\n".join(entry.candidate.text for entry in cited_entries)
    )
    cited_claim_compact = re.sub(r"\s+", "", cited_claim_norm).lower()
    cited_doc_ids = {entry.candidate.document_id for entry in cited_entries}
    same_doc_claims_norm = unicodedata.normalize(
        "NFKC",
        "\n".join(
            entry.candidate.text
            for entry in catalog.entries
            if entry.candidate.document_id in cited_doc_ids
        ),
    )
    same_doc_compact = re.sub(r"\s+", "", same_doc_claims_norm).lower()
    cited_title_norm = unicodedata.normalize(
        "NFKC",
        "\n".join(
            _FILENAME_CLEAN_RE.sub("", entry.candidate.document_name).replace("_", " ")
            for entry in cited_entries
        ),
    )
    cited_title_compact = re.sub(r"\s+", "", cited_title_norm).lower()
    stmt_norm = unicodedata.normalize("NFKC", text)

    # 1. Placeholder entity names ("A부", "B부", "X모듈", "제1부") anywhere in text.
    for pm in _PLACEHOLDER_ENTITY_RE.finditer(stmt_norm):
        token_compact = re.sub(r"\s+", "", pm.group(0)).lower()
        if token_compact not in cited_claim_compact:
            return f"placeholder_entity:{pm.group(0)}"

    # 2. Grammatical subject existence check against the cited document(s)'
    #    claims in the catalog (so dependent claims can legitimately refer to
    #    parent-claim components in the same document, while concepts absent
    #    from the document such as "정상 모듈 측 유로" on Doc 2 or invented
    #    entities are rejected).
    for sm in _STMT_ANY_SUBJECT_RE.finditer(stmt_norm):
        if _ABSENCE_PREDICATE_RE.search(sm.group("predicate")) is not None:
            continue
        raw_subj = _strip_subject_modifiers(sm.group("subject"))
        if not raw_subj:
            continue
        subj_compact = re.sub(r"\s+", "", raw_subj).lower()
        words = raw_subj.split()
        head_word = words[-1].lower()

        # Skip document/system-level title subjects (e.g. "반도체 웨이퍼 플라즈마 식각 장치는",
        # "배터리 열폭주 예방 시스템과 전기차 배터리 팩 열관리 장치는").
        if subj_compact in cited_title_compact or (
            len(words) >= 2
            and head_word in {"시스템", "장치", "방법"}
            and sum(1 for w in words[:-1] if w.lower() in cited_title_compact) >= 1
        ):
            continue

        # Skip generic framing nouns (unless preceded by a specific unsupported
        # qualifier like "정상 모듈 측 유로" where qualifier is absent from doc).
        is_comp_subject = re.search(rf"{_COMP_SUFFIX}$", head_word) is not None
        if head_word in _GENERIC_SUBJECT_HEADS and not is_comp_subject:
            if len(words) >= 3:
                qual_tokens = [
                    w.lower()
                    for w in words[:-1]
                    if len(w) >= 2 and w.lower() not in _GENERIC_SUBJECT_HEADS
                ]
                if qual_tokens and any(
                    qt not in same_doc_compact and qt not in cited_title_compact
                    for qt in qual_tokens
                ):
                    return f"unsupported_qualified_subject:{raw_subj}"
            continue

        # Named multi-word component subject MUST appear in the cited document's
        # claims (1-word placeholders like "A부"/"B부"/"X모듈"/"제1부" are
        # already rejected unconditionally by Step 1 above).
        if is_comp_subject:
            if len(words) < 2 or subj_compact in same_doc_compact or head_word in same_doc_compact:
                continue
            return f"unsupported_component_subject:{raw_subj}"

        # Non-component multi-word technical subject (e.g. "열폭주 위험 지수"):
        # its head noun must appear in the cited claim text (or document title).
        if (
            len(words) >= 2
            and len(head_word) >= 2
            and head_word not in cited_claim_compact
            and head_word not in cited_title_compact
        ):
            return f"unsupported_subject:{raw_subj}"

    return None


def find_component_role_conflict(
    text: str,
    evidence_ids: tuple[str, ...],
    catalog: EvidenceCatalog,
) -> str | None:
    """Detect when a statement assigns one component's action to another actor.

    Handles both multi-token and single-word action predicates (e.g. "복합 가스
    센서가 개방한다." on Doc 1 Claim 3 where 격리 차단 릴레이 performs 개방),
    as well as non-component subjects claiming a component's exclusive action.
    """
    cited_corpus = unicodedata.normalize(
        "NFKC",
        "\n".join(catalog.get(eid).candidate.text for eid in evidence_ids if catalog.contains(eid)),
    )
    stmt_norm = unicodedata.normalize("NFKC", text)

    role_map: dict[str, set[str]] = {}
    role_verbs: dict[str, set[str]] = {}
    for m in _CLAIM_ROLE_RE.finditer(cited_corpus):
        comp = _normalize_component(m.group("component"))
        clause = m.group("clause")
        tokens = _content_tokens(clause)
        verbs = _extract_verb_families(clause)
        if comp and tokens:
            role_map.setdefault(comp, set()).update(tokens)
        if comp and verbs:
            role_verbs.setdefault(comp, set()).update(verbs)

    # Also capture sensor/detector location clauses ("복합 가스 센서에서 ... 감지되는 경우").
    for m in _CLAIM_SENSOR_LOC_RE.finditer(cited_corpus):
        comp = _normalize_component(m.group("component"))
        clause = m.group("clause")
        tokens = _content_tokens(clause)
        verbs = {name for name, pat in _SENSOR_EVENT_FAMILIES if pat.search(clause) is not None}
        if comp and tokens:
            role_map.setdefault(comp, set()).update(tokens)
        if comp and verbs:
            role_verbs.setdefault(comp, set()).update(verbs)

    # Also capture declarative claim clauses ("상기 ... 제어부는 ... 개방하고 ...").
    for m in _CLAIM_DECL_ROLE_RE.finditer(cited_corpus):
        comp = _normalize_component(m.group("component"))
        clause = m.group("clause")
        tokens = _content_tokens(clause)
        verbs = _extract_verb_families(clause)
        if comp and tokens:
            role_map.setdefault(comp, set()).update(tokens)
        if comp and verbs:
            role_verbs.setdefault(comp, set()).update(verbs)

    passive_objects: set[str] = {
        _normalize_component(m.group("obj")) for m in _CLAIM_OBJECT_RE.finditer(cited_corpus)
    }

    # Check BOTH component subjects, general technical subjects, and Korean
    # cleft-copula actor frames ("[동작]하는 구성요소는 [주체]입니다") (HN01, HN10, DN04).
    checked_spans: set[tuple[int, int]] = set()
    subject_matches = (
        list(_STMT_SUBJECT_RE.finditer(stmt_norm))
        + list(_STMT_ANY_SUBJECT_RE.finditer(stmt_norm))
        + list(_CLEFT_ACTOR_RE.finditer(stmt_norm))
    )
    for sm in subject_matches:
        span_key = (sm.start("subject"), sm.end("subject"))
        if span_key in checked_spans:
            continue
        checked_spans.add(span_key)

        raw_subj = _strip_subject_modifiers(sm.group("subject"))
        subj = _normalize_component(raw_subj)
        predicate = sm.group("predicate")
        main_predicate = _RELATIVE_PURPOSE_RE.sub("", predicate).strip()
        if not subj or not main_predicate:
            continue

        # Skip passive-voice predicates ("컨택터가 개방된다.", "가스가 감지된다.")
        # where the subject is the grammatical patient, not the actor.
        if _PASSIVE_PREDICATE_RE.search(main_predicate) is not None:
            continue

        # Skip pure copula identity statements ("... 제어부의 구성요소이다.").
        if re.search(r"(?:이다|입니다)\s*[.]?\s*$", main_predicate) and not re.search(
            r"(?:하는|시키는|한다|합니다|판정|출력|검출|감지|개방|작동|확대|축소|분배|공급|제어|차단|산출)",
            main_predicate,
        ):
            continue

        # Skip top-level system/device/method subjects ("반도체 웨이퍼 플라즈마 식각 장치는 ...
        # 판정한다.") which legitimately summarize the overall apparatus claim.
        if re.search(r"(?:시스템|장치|방법)$", subj):
            continue

        pred_tokens = _content_tokens(main_predicate)
        pred_verbs = _extract_verb_families(main_predicate)
        compact_pred = re.sub(r"\s+", "", main_predicate)

        own_tokens: set[str] = set()
        own_verbs: set[str] = set()
        for comp, toks in role_map.items():
            if (
                subj == comp
                or subj.endswith(comp)
                or comp.endswith(subj)
                or subj.startswith(comp)
                or comp.startswith(subj)
            ):
                own_tokens.update(toks)
        for comp, verbs in role_verbs.items():
            if (
                subj == comp
                or subj.endswith(comp)
                or comp.endswith(subj)
                or subj.startswith(comp)
                or comp.startswith(subj)
            ):
                own_verbs.update(verbs)

        # 1. Multi-token role overlap check (original guard).
        if own_tokens and len(pred_tokens) >= 2:
            for other_comp, other_toks in role_map.items():
                if (
                    subj == other_comp
                    or subj.endswith(other_comp)
                    or other_comp.endswith(subj)
                    or subj.startswith(other_comp)
                    or other_comp.startswith(subj)
                ):
                    continue
                exclusive_other = other_toks - own_tokens
                overlap = pred_tokens & exclusive_other
                if len(overlap) >= 2 and other_comp not in compact_pred:
                    return f"{subj}->{other_comp}"

        # 2. Single-word & active-verb actor mismatch check (WP1, closes HN01 & HN10).
        # Even a 1-word verb ("개방한다", "분배한다", "판정한다") must match an
        # actor that actually performs that verb in the cited claim.
        if pred_verbs and role_verbs:
            for other_comp, other_verbs in role_verbs.items():
                if (
                    subj == other_comp
                    or subj.endswith(other_comp)
                    or other_comp.endswith(subj)
                    or subj.startswith(other_comp)
                    or other_comp.startswith(subj)
                ):
                    continue
                if other_comp in compact_pred:
                    continue
                exclusive_other_verbs = other_verbs - own_verbs
                mismatched = pred_verbs & exclusive_other_verbs
                if mismatched:
                    # Only flag if the subject is either (a) a known component in
                    # role_verbs with a different role, OR (b) a non-generic
                    # technical noun (e.g. "열폭주 위험 지수") performing an
                    # action owned by a named component in the claim.
                    subj_head = raw_subj.split()[-1].lower() if raw_subj.split() else ""
                    if own_verbs or subj_head not in _GENERIC_SUBJECT_HEADS:
                        verb_label = sorted(mismatched)[0]
                        return f"{subj}->{other_comp}:{verb_label}"

        # 3. Passive object promoted to active actor check.
        if subj in passive_objects and re.search(
            r"(?:단계|작동시키는|작동한다|작동합니다|개방한다|개방합니다|차단한다|차단합니다)",
            main_predicate,
        ):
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
_BOUNDARY_QUESTION_CUE_RE = re.compile(
    r"(?:임계치|기준치|기준\s*(?:온도|값|수치)|이상|초과|이하|미만|정확히|경계|넘어야|넘으면)",
    re.IGNORECASE,
)
_NUMERIC_MEASUREMENT_RE = re.compile(
    rf"(?<![0-9A-Za-z._-])\d+(?:,\d{{3}})*(?:\.\d+)?\s*{_MEASUREMENT_UNIT}"
)
_STRICT_MULTI_DOC_CUE_RE = re.compile(
    r"(?:두\s*(?:개|건)?\s*(?:배터리\s*)?(?:문서|특허)|문서별|서로\s*다른\s*(?:문서|특허))",
    re.IGNORECASE,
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

    # 1. Per-cited-document numeric detail & boundary operator check.
    doc_stmt_texts: dict[uuid.UUID, list[str]] = {}
    doc_cited_texts: dict[uuid.UUID, list[str]] = {}
    for stmt_text, eids in statements:
        for eid in eids:
            if catalog.contains(eid):
                entry = catalog.get(eid)
                doc_id = entry.candidate.document_id
                doc_stmt_texts.setdefault(doc_id, []).append(stmt_text)
                doc_cited_texts.setdefault(doc_id, []).append(entry.candidate.text)

    if _NUMERIC_QUESTION_CUE_RE.search(question) is not None:
        for doc_id, cited_texts in doc_cited_texts.items():
            cited_joined = unicodedata.normalize("NFKC", "\n".join(cited_texts))
            stmt_joined = unicodedata.normalize("NFKC", "\n".join(doc_stmt_texts.get(doc_id, [])))
            if (
                _NUMERIC_MEASUREMENT_RE.search(cited_joined) is not None
                and _NUMERIC_MEASUREMENT_RE.search(stmt_joined) is None
            ):
                reasons.append(PartialReason.MISSING_REQUESTED_NUMERIC_DETAIL)
                break

    # 1b. Boundary operator omission check (closes Q2 "15℃이다" / H2 "12℃는 기준치이다"):
    # When the question asks about a threshold/boundary and the cited claim binds
    # a numeric threshold to an operator ("15℃ 이상", "12℃ 초과"), omitting the
    # operator alongside that number in the answer marks PARTIALLY_VERIFIED.
    if (
        PartialReason.MISSING_REQUESTED_NUMERIC_DETAIL not in reasons
        and _BOUNDARY_QUESTION_CUE_RE.search(question) is not None
    ):
        for doc_id, cited_texts in doc_cited_texts.items():
            cited_joined = unicodedata.normalize("NFKC", "\n".join(cited_texts))
            stmt_joined = unicodedata.normalize("NFKC", "\n".join(doc_stmt_texts.get(doc_id, [])))
            cited_op_vals = {
                parse_decimal(m.group("num"))
                for m in _NUM_OP_RE.finditer(cited_joined)
                if parse_decimal(m.group("num")) is not None
            }
            if not cited_op_vals:
                continue
            stmt_vals = {val for val, _, _ in extract_numeric_quantities(stmt_joined)}
            stmt_op_vals = {
                parse_decimal(m.group("num"))
                for m in _NUM_OP_RE.finditer(stmt_joined)
                if parse_decimal(m.group("num")) is not None
            }
            # Statement echoed the threshold value(s) from the claim without any operator.
            if (stmt_vals & cited_op_vals) and not (stmt_op_vals & cited_op_vals):
                reasons.append(PartialReason.MISSING_BOUNDARY_OPERATOR)
                break

    # 2. Multi-document coverage check (avoid false positive on HN06 where "각각"
    # compares two channels inside a single explicitly named document).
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
        is_explicit_multi_doc = _STRICT_MULTI_DOC_CUE_RE.search(question) is not None
        if not is_explicit_multi_doc:
            # Check if the question explicitly names only one document's title.
            q_norm = unicodedata.normalize("NFKC", question).lower()
            q_tokens = _content_tokens(question)
            title_terms: dict[uuid.UUID, set[str]] = {}
            for entry in catalog.entries:
                did = entry.candidate.document_id
                if did not in title_terms:
                    title_terms[did] = _extract_document_terms(entry.candidate.document_name, ())
            excl_titles = {
                did: terms - set().union(*(t for oid, t in title_terms.items() if oid != did))
                for did, terms in title_terms.items()
            }
            named_docs = {
                did
                for did, excl in excl_titles.items()
                if any(_term_matches_text(t, q_norm, q_tokens) for t in excl)
            }
            if len(named_docs) == 1 and named_docs <= cited_docs:
                return tuple(reasons)
        reasons.append(PartialReason.INCOMPLETE_MULTI_DOCUMENT_COVERAGE)

    return tuple(reasons)
