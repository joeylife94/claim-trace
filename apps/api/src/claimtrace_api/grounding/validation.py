"""Turning a model's draft into something the server is willing to say.

Everything here runs *after* generation and trusts none of it. A draft that
satisfies the JSON schema has proved only that it has the right shape; this
module decides whether it has the right content, which for this phase means
exactly one thing: that every statement is attached to at least one evidence
identifier this server issued for this request.

What a passing result does and does not establish is worth being precise about,
because it is easy to oversell:

*It establishes* that each returned statement points at retrieved source text,
that the text is one this deployment stores, and that the reader can open the
exact page and character range it came from.

*It does not establish* that the cited claim entails the statement. No amount of
identifier checking can prove that a sentence is a faithful reading of the text
it cites; that is a semantic judgement, and this pipeline makes none. A grounded
answer is therefore a *checkable* answer, not a verified one - the citation is
what lets a reader do the checking, not a substitute for it.

The failure vocabulary is a closed enum rather than free text because two very
different consumers read it: the repair attempt, which needs to phrase safe
corrective feedback, and the error mapper, which needs to pick a status code.
Neither can be driven by a message string.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum

from claimtrace_api.grounding.draft import GroundedAnswerDraft, InsufficientReason
from claimtrace_api.grounding.evidence import (
    EvidenceCatalog,
    EvidenceEntry,
    is_well_formed_evidence_id,
)
from claimtrace_api.grounding.integrity import (
    AnswerStatus,
    FallbackReason,
    PartialReason,
    detect_partial_reasons,
    find_component_role_conflict,
    find_cross_document_conflict,
    find_internal_ref_leakage,
    find_operator_or_modifier_mismatch,
    find_unanswered_requested_unit,
    find_ungrounded_number,
    find_unsupported_subject_or_entity,
    is_question_echo,
    normalize_for_comparison,
    strip_internal_ev_references,
)


class GroundedViolation(StrEnum):
    """Why a structurally valid draft is not an acceptable answer."""

    #: An id that is not in this request's catalog. Includes ids from another
    #: request, which are not special: they are simply not here.
    UNKNOWN_EVIDENCE_ID = "unknown_evidence_id"
    #: An id that is not even the right shape - a bare claim number, a lowercased
    #: id, one with surrounding whitespace.
    MALFORMED_EVIDENCE_ID = "malformed_evidence_id"
    #: A statement carrying no citations at all.
    UNCITED_STATEMENT = "uncited_statement"
    #: Text that is blank, or is only punctuation, once stripped.
    EMPTY_STATEMENT = "empty_statement"
    #: ``insufficient_evidence`` is false but nothing survived to answer with.
    NO_SUPPORTED_STATEMENTS = "no_supported_statements"
    #: The insufficiency flag and its reason disagree in one of two directions.
    CONTRADICTORY_INSUFFICIENCY = "contradictory_insufficiency"
    TOO_MANY_STATEMENTS = "too_many_statements"
    STATEMENT_TOO_LONG = "statement_too_long"
    TOO_MANY_EVIDENCE_IDS = "too_many_evidence_ids"


class GroundedOutputError(Exception):
    """A draft that cannot be returned, with feedback safe enough to send back.

    ``message`` is client-facing and says what went wrong in general terms.
    ``feedback`` is model-facing and is the only thing a repair attempt is
    allowed to add to the prompt. Neither ever contains a statement, a claim, an
    evidence body, or the offending value itself - see
    :func:`claimtrace_api.grounding.context.repair_instruction`.
    """

    def __init__(
        self,
        violation: GroundedViolation,
        *,
        message: str,
        feedback: str,
        fallback_reason: FallbackReason | None = None,
    ) -> None:
        super().__init__(message)
        self.violation = violation
        self.message = message
        self.feedback = feedback
        #: When set, the failure is a semantic/attribution/integrity violation
        #: eligible for WP3 Evidence-only Fallback if bounded repair still fails.
        #: Structural citation defects (such as unknown/malformed EV ids) leave
        #: this as ``None`` and keep raising the hard grounding AppError.
        self.fallback_reason = fallback_reason

    @property
    def is_repairable(self) -> bool:
        """Whether one more attempt could plausibly produce a valid answer.

        Every violation in this module is repairable: each one describes a model
        that produced a well-formed answer and broke a stated rule, which is the
        situation a corrective instruction addresses. Provider failures - a
        timeout, an unreachable server, a missing model - never reach here at
        all; they are raised as ``AppError`` before validation runs, and
        retrying those is the transport layer's business, not this one's.

        The property exists rather than being assumed so that adding a
        non-repairable violation later is a visible decision.
        """
        return True


@dataclass(frozen=True, slots=True)
class OutputLimits:
    """Per-deployment ceilings, re-checked after generation.

    These duplicate the bounds declared on the draft schema on purpose.
    Schema-constrained decoding enforces structure, not values: Ollama's grammar
    guarantees an array where an array is declared and does not enforce
    ``maxItems``. The schema asks; this checks.
    """

    max_statements: int
    max_statement_characters: int
    max_evidence_ids_per_statement: int


@dataclass(frozen=True, slots=True)
class ValidatedStatement:
    """One statement the server will repeat, and the evidence behind it."""

    text: str
    #: Deduplicated, in first-mentioned order, every one present in the catalog.
    evidence_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ValidatedAnswer:
    """A draft that passed. Everything below is server-owned from here on."""

    statements: tuple[ValidatedStatement, ...]
    #: Only the entries actually cited by a surviving statement, in catalog
    #: order. Evidence that was retrieved, shown to the model, and not used is
    #: not part of the answer and is not returned as though it were.
    cited: tuple[EvidenceEntry, ...]
    insufficient_evidence: bool
    insufficient_reason: InsufficientReason | None
    #: Statements removed by the filler policy. Reported as a warning rather
    #: than hidden: the reader should know the model said something that was
    #: dropped, even though what it said carried no information.
    dropped_filler_count: int = 0
    answer_status: AnswerStatus = AnswerStatus.VERIFIED
    partial_reasons: tuple[PartialReason, ...] = ()


def validate_draft(
    draft: GroundedAnswerDraft,
    *,
    catalog: EvidenceCatalog,
    limits: OutputLimits,
    question: str | None = None,
    require_completeness: bool = False,
) -> ValidatedAnswer:
    """Check a draft against the catalog and the configured ceilings.

    Raises:
        GroundedOutputError: the draft is not an acceptable answer. Never
            partially returned - a draft either passes whole or is rejected
            whole, because returning the statements that happened to validate
            would silently answer a question from a subset the model did not
            choose.
    """
    _check_insufficiency(draft)

    if len(draft.supported_statements) > limits.max_statements:
        raise GroundedOutputError(
            GroundedViolation.TOO_MANY_STATEMENTS,
            message="The model returned more statements than this deployment allows.",
            feedback=f"you returned more than {limits.max_statements} statements",
        )

    statements: list[ValidatedStatement] = []
    seen_stmt_keys: set[str] = set()
    dropped = 0

    for statement in draft.supported_statements:
        text = statement.text.strip()
        if not text:
            raise GroundedOutputError(
                GroundedViolation.EMPTY_STATEMENT,
                message="The model returned an empty statement.",
                feedback="one of your statements was empty",
            )
        if len(text) > limits.max_statement_characters:
            raise GroundedOutputError(
                GroundedViolation.STATEMENT_TOO_LONG,
                message="The model returned a statement longer than this deployment allows.",
                feedback=(
                    f"one of your statements was longer than "
                    f"{limits.max_statement_characters} characters"
                ),
            )
        if _is_filler(text):
            dropped += 1
            continue

        evidence_ids = _validate_evidence_ids(statement.evidence_ids, catalog, limits)

        if draft.insufficient_evidence and _is_negative_absence_claim(text):
            dropped += 1
            continue

        cleaned_text = strip_internal_ev_references(text)

        leaked_ref = find_internal_ref_leakage(cleaned_text)
        if leaked_ref is not None:
            raise GroundedOutputError(
                GroundedViolation.UNCITED_STATEMENT,
                message="The model referenced an internal evidence or document tag inside prose.",
                feedback=(
                    "never write EV-xxx or DOC-N labels inside the statement text; refer to the "
                    "actual patent document or component name and put EV-xxx only in evidence_ids"
                ),
                fallback_reason=FallbackReason.CROSS_DOCUMENT_ATTRIBUTION_CONFLICT,
            )

        if question and is_question_echo(cleaned_text, question):
            raise GroundedOutputError(
                GroundedViolation.UNCITED_STATEMENT,
                message="The model repeated the question instead of answering from the evidence.",
                feedback=(
                    "you repeated the question instead of answering it; state the actual facts "
                    "from the cited evidence in declarative sentences"
                ),
                fallback_reason=FallbackReason.QUESTION_ECHO_DETECTED,
            )

        _check_numeric_grounding(cleaned_text, evidence_ids, catalog)

        operator_mismatch = find_operator_or_modifier_mismatch(cleaned_text, evidence_ids, catalog)
        if operator_mismatch is not None:
            raise GroundedOutputError(
                GroundedViolation.UNCITED_STATEMENT,
                message=(
                    "The model altered a numeric comparison operator or valve action modifier "
                    "from the cited claim text."
                ),
                feedback=(
                    "keep the exact comparison operator (such as '이상' vs '초과' or '이하' vs "
                    "'미만') and valve action wording from the cited evidence block"
                ),
                fallback_reason=FallbackReason.NUMERIC_OR_OPERATOR_MISMATCH,
            )

        cross_doc_conflict = find_cross_document_conflict(
            cleaned_text, evidence_ids, catalog, question=question
        )
        if cross_doc_conflict is not None:
            raise GroundedOutputError(
                GroundedViolation.UNCITED_STATEMENT,
                message=(
                    "The model attributed a system name or technical condition from one document "
                    "to an evidence citation from a different document."
                ),
                feedback=(
                    "you mixed a system name or technical term from another document into a "
                    "citation from a different document; keep each document strictly separate "
                    "and cite only EV-xxx ids from the document each statement describes"
                ),
                fallback_reason=FallbackReason.CROSS_DOCUMENT_ATTRIBUTION_CONFLICT,
            )

        unsupported_entity = find_unsupported_subject_or_entity(cleaned_text, evidence_ids, catalog)
        if unsupported_entity is not None:
            raise GroundedOutputError(
                GroundedViolation.UNCITED_STATEMENT,
                message=(
                    "The model introduced a component name, placeholder, or subject absent from "
                    "the cited claim text."
                ),
                feedback=(
                    "use only component names and technical subjects that actually appear in the "
                    "cited evidence block; never invent placeholders or unsupported concepts, and "
                    "if the requested concept is absent set insufficient_evidence=true with "
                    "supported_statements=[]"
                ),
                fallback_reason=FallbackReason.UNSUPPORTED_ENTITY_OR_SUBJECT,
            )

        if not draft.insufficient_evidence:
            absent_unit = find_unanswered_requested_unit(question, evidence_ids, catalog)
            if absent_unit is not None:
                raise GroundedOutputError(
                    GroundedViolation.UNCITED_STATEMENT,
                    message=(
                        "The question requested a specific measurement unit absent from all "
                        "cited claims."
                    ),
                    feedback=(
                        "the requested measurement unit is not stated in any supplied claim; "
                        "set insufficient_evidence=true with insufficient_reason "
                        "evidence_not_specific_enough and supported_statements=[]"
                    ),
                    fallback_reason=FallbackReason.NUMERIC_OR_OPERATOR_MISMATCH,
                )

        role_conflict = find_component_role_conflict(cleaned_text, evidence_ids, catalog)
        if role_conflict is not None:
            raise GroundedOutputError(
                GroundedViolation.UNCITED_STATEMENT,
                message=(
                    "The model attributed an action to a different component than the one "
                    "specified in the cited claim."
                ),
                feedback=(
                    "match each component name strictly to its own action from the cited Korean "
                    "claim ('[동작]하는 [구성요소]' -> '[구성요소]는 [동작]한다') "
                    "without swapping roles"
                ),
                fallback_reason=FallbackReason.ROLE_ATTRIBUTION_CONFLICT,
            )

        # Collapse exact/normalized duplicate statements (e.g. small models
        # repeating the identical sentence two or three times).
        dedup_key = normalize_for_comparison(cleaned_text)
        if dedup_key in seen_stmt_keys:
            dropped += 1
            continue
        seen_stmt_keys.add(dedup_key)

        statements.append(ValidatedStatement(text=cleaned_text, evidence_ids=evidence_ids))

    # Reject refusal-plus-conclusion contradictions. Disallow statements
    # alongside outside-document and conflicting_evidence refusals always, and
    # alongside all insufficiency reasons for live questions (WP3: zero
    # simultaneous refusal + unverified conclusion).
    if draft.insufficient_evidence and statements:
        contradictory_reasons = {
            InsufficientReason.QUESTION_OUTSIDE_AVAILABLE_DOCUMENTS,
            InsufficientReason.CONFLICTING_EVIDENCE,
        }
        if question is not None:
            contradictory_reasons.add(InsufficientReason.EVIDENCE_NOT_SPECIFIC_ENOUGH)
            contradictory_reasons.add(InsufficientReason.NO_RETRIEVED_EVIDENCE)
        if draft.insufficient_reason in contradictory_reasons:
            raise GroundedOutputError(
                GroundedViolation.CONTRADICTORY_INSUFFICIENCY,
                message=(
                    "The model declared insufficient evidence while also returning "
                    "supported statements."
                ),
                feedback=(
                    "never return both insufficient_evidence=true and supported_statements "
                    "(including for conflicting_evidence); if the evidence answers the question, "
                    "set insufficient_evidence to false and insufficient_reason to null, "
                    "otherwise return supported_statements as []"
                ),
                fallback_reason=FallbackReason.REFUSAL_STATE_CONTRADICTION,
            )

    if (
        not draft.insufficient_evidence
        and statements
        and all(_is_negative_absence_claim(statement.text) for statement in statements)
    ):
        raise GroundedOutputError(
            GroundedViolation.CONTRADICTORY_INSUFFICIENCY,
            message=(
                "The model reported sufficient evidence while only stating that "
                "the requested information is absent."
            ),
            feedback=(
                "if the requested information is not stated in the supplied evidence, "
                "set insufficient_evidence to true with insufficient_reason "
                "evidence_not_specific_enough and return supported_statements as []"
            ),
        )

    if not draft.insufficient_evidence and not statements:
        raise GroundedOutputError(
            GroundedViolation.NO_SUPPORTED_STATEMENTS,
            message="The model claimed the evidence was sufficient but cited nothing.",
            feedback=(
                "you reported sufficient evidence but returned no usable supported statement"
            ),
        )

    insufficient_reason = draft.insufficient_reason
    # NO_RETRIEVED_EVIDENCE is reserved for the zero-retrieval short-circuit
    # before any model is called. Small models frequently select it as the first
    # enum option even when retrieved claims were supplied; normalising it here
    # prevents a factual contradiction ("no claims retrieved" alongside
    # "6 of 6 retrieved claims given to the model").
    if (
        draft.insufficient_evidence
        and insufficient_reason is InsufficientReason.NO_RETRIEVED_EVIDENCE
        and len(catalog) > 0
    ):
        insufficient_reason = InsufficientReason.EVIDENCE_NOT_SPECIFIC_ENOUGH

    cited_ids = {evidence_id for statement in statements for evidence_id in statement.evidence_ids}
    partial_reasons = detect_partial_reasons(
        question=question,
        statements=[(s.text, s.evidence_ids) for s in statements],
        cited_evidence_ids=cited_ids,
        catalog=catalog,
        insufficient_evidence=draft.insufficient_evidence,
    )

    if require_completeness and not draft.insufficient_evidence and partial_reasons:
        if PartialReason.INCOMPLETE_MULTI_DOCUMENT_COVERAGE in partial_reasons:
            raise GroundedOutputError(
                GroundedViolation.UNCITED_STATEMENT,
                message="The answer covered only one document for a multi-document comparison.",
                feedback=(
                    "the question asks to compare multiple documents present in the supplied "
                    "evidence; write separate statements for each relevant document using its "
                    "own EV-xxx id and exact threshold numbers"
                ),
            )
        if PartialReason.MISSING_REQUESTED_NUMERIC_DETAIL in partial_reasons:
            raise GroundedOutputError(
                GroundedViolation.UNCITED_STATEMENT,
                message="The answer omitted a requested numeric threshold present in the evidence.",
                feedback=(
                    "the question asks for a numeric threshold or value that is explicitly stated "
                    "in the cited claim; include the exact number, unit, comparison operator, and "
                    "associated control action in your answer"
                ),
            )
        if PartialReason.MISSING_BOUNDARY_OPERATOR in partial_reasons:
            raise GroundedOutputError(
                GroundedViolation.UNCITED_STATEMENT,
                message=(
                    "The answer omitted the comparison operator ('이상'/'초과'/'이하'/'미만') "
                    "attached to the threshold in the cited claim."
                ),
                feedback=(
                    "include the exact comparison operator (such as '이상', '초과', '이하', or "
                    "'미만') next to the threshold number as written in the cited claim"
                ),
            )

    if draft.insufficient_evidence and not statements:
        if insufficient_reason is InsufficientReason.CONFLICTING_EVIDENCE:
            answer_status = AnswerStatus.CONFLICTING_EVIDENCE
        else:
            answer_status = AnswerStatus.INSUFFICIENT_EVIDENCE
    elif partial_reasons:
        answer_status = AnswerStatus.PARTIALLY_VERIFIED
    else:
        answer_status = AnswerStatus.VERIFIED

    return ValidatedAnswer(
        statements=tuple(statements),
        # Catalog order, not citation order: the evidence list is a stable
        # reference section, and its ordering should not shuffle because the
        # model happened to mention EV-003 in its first sentence.
        cited=tuple(entry for entry in catalog.entries if entry.evidence_id in cited_ids),
        insufficient_evidence=draft.insufficient_evidence,
        insufficient_reason=insufficient_reason,
        dropped_filler_count=dropped,
        answer_status=answer_status,
        partial_reasons=partial_reasons,
    )


# -- internals --------------------------------------------------------------


def _check_insufficiency(draft: GroundedAnswerDraft) -> None:
    """Reject the two ways the insufficiency fields can contradict each other.

    Both directions matter. A reason without the flag would render a limitation
    notice on an answer that claims to be supported; the flag without a reason
    would tell a reader that the system declined without saying why, which is
    the least useful possible refusal.
    """
    if draft.insufficient_evidence and draft.insufficient_reason is None:
        raise GroundedOutputError(
            GroundedViolation.CONTRADICTORY_INSUFFICIENCY,
            message="The model reported insufficient evidence without a reason.",
            feedback="you set insufficient_evidence to true without giving insufficient_reason",
        )
    if not draft.insufficient_evidence and draft.insufficient_reason is not None:
        raise GroundedOutputError(
            GroundedViolation.CONTRADICTORY_INSUFFICIENCY,
            message="The model gave a reason for insufficient evidence it did not report.",
            feedback="you gave an insufficient_reason while insufficient_evidence was false",
        )


def _validate_evidence_ids(
    evidence_ids: list[str], catalog: EvidenceCatalog, limits: OutputLimits
) -> tuple[str, ...]:
    """Check, deduplicate, and order one statement's citations.

    Duplicates are collapsed rather than rejected, keeping first-mentioned
    order. A model citing the same claim twice for one sentence has expressed a
    true thing clumsily, not an invalid thing, and the deduplication is
    deterministic - so the same draft always produces the same citation list.
    Every other defect is fatal.
    """
    if not evidence_ids:
        raise GroundedOutputError(
            GroundedViolation.UNCITED_STATEMENT,
            message="The model returned a statement with no citation.",
            feedback="one of your statements cited no evidence",
        )
    if len(evidence_ids) > limits.max_evidence_ids_per_statement:
        raise GroundedOutputError(
            GroundedViolation.TOO_MANY_EVIDENCE_IDS,
            message="The model cited more evidence for one statement than is allowed.",
            feedback=(
                f"one statement cited more than {limits.max_evidence_ids_per_statement} "
                "pieces of evidence"
            ),
        )

    accepted: list[str] = []
    for evidence_id in evidence_ids:
        # Compared exactly as received. No strip(), no casefold(), no accepting
        # a bare number: each of those would let output the server never issued
        # become a citation, which is the one thing this phase exists to stop.
        if not is_well_formed_evidence_id(evidence_id):
            raise GroundedOutputError(
                GroundedViolation.MALFORMED_EVIDENCE_ID,
                message="The model returned a citation that is not an evidence id.",
                feedback="one of your citations was not an evidence id of the form EV-001",
            )
        if not catalog.contains(evidence_id):
            raise GroundedOutputError(
                GroundedViolation.UNKNOWN_EVIDENCE_ID,
                message="The model cited evidence that was not supplied to it.",
                feedback="you cited an evidence id that was not in the supplied evidence",
            )
        if evidence_id not in accepted:
            accepted.append(evidence_id)

    return tuple(accepted)


#: Statements that are entirely boilerplate. Anchored to the whole string, so a
#: real statement that merely *begins* with "Based on the evidence," is kept -
#: only a sentence that is nothing but the preamble is dropped.
#:
#: The list is short and stays short on purpose. Every entry is a phrase
#: observed to carry no information about the claim text; guessing at more would
#: risk deleting a genuine statement, which is a far worse failure than
#: rendering an empty-sounding one.
_FILLER_PHRASES = re.compile(
    r"\A(?:"
    r"(?:this|the)\s+(?:answer|response)\s+is\s+not\s+legal\s+advice"
    r"|i\s+am\s+an?\s+(?:ai|language\s+model)[^.]*"
    r"|based\s+on\s+the\s+(?:provided\s+|supplied\s+)?evidence"
    r"|(?:본|이)\s*(?:답변|응답)은\s*법률\s*자문이\s*아닙니다"
    r"|제공된\s*증거에\s*따르면"
    r"|위\s*증거에\s*따르면"
    r")\s*[.,:;!?]*\s*\Z",
    re.IGNORECASE,
)

#: Below this many letter-or-digit characters, a statement cannot be saying
#: anything about a claim. Catches "N/A", "-", "없음.", and the punctuation-only
#: fragments a small model emits when it has nothing to add.
_MIN_CONTENT_CHARACTERS = 4


def _is_filler(text: str) -> bool:
    """Whether a statement carries no assertion about the evidence.

    Filler is *dropped*, not rejected. A model that appends a disclaimer to an
    otherwise good answer has not produced an invalid answer, and failing the
    whole generation - or worse, spending the one repair attempt - over a
    sentence that says nothing would trade a good answer for no answer. Dropping
    is counted and surfaced as a warning so the removal is visible.
    """
    if _content_length(text) < _MIN_CONTENT_CHARACTERS:
        return True
    return _FILLER_PHRASES.match(text) is not None


#: Contrastive markers indicating a statement mixes a factual claim with an
#: absence caveat (e.g. "Claim 1 says X, although Y is not specified"). Such
#: mixed partial-fact statements must NOT be stripped by the absence filter.
_CONTRASTIVE_CLAUSE_RE = re.compile(
    r"(?:으나|지만|그러나|반면|다만|although|though|however|while|whereas|\bbut\b)",
    re.IGNORECASE,
)

#: Standalone statements whose only assertion is that a requested specification
#: or value is not specified/present in the text (as opposed to a genuine
#: technical negative claim limitation like "외부 배관이 포함되지 않는다").
_NEGATIVE_ABSENCE_PHRASES = re.compile(
    r"(?:"
    r"(?:규정|명시|기재|언급|제시|설명|정의)\s*되어\s*있지\s*않"
    r"|(?:규정|명시|기재|언급|제시|설명|정의)\s*되지\s*않"
    r"|(?:내용|정보|수치|기준|값|조성|사용량|기간|연수)(?:은|는|이|가)?\s*"
    r"(?:없습니다|없다|확인되지\s*않|찾을\s*수\s*없)"
    r"|does\s+not\s+(?:specify|mention|state|disclose|define)"
    r"|is\s+not\s+(?:specified|mentioned|stated|disclosed|defined)"
    r"|are\s+not\s+(?:specified|mentioned|stated|disclosed|defined)"
    r"|no\s+(?:information|mention|specification)\s+(?:is\s+)?(?:provided|found|available)"
    r")",
    re.IGNORECASE,
)

#: Numeric quantities that must appear literally in at least one cited evidence
#: block: either a multi-digit number (2+ digits, excluding claim/EV refs) or a
#: number attached to a measurement/quantity unit.
_MEASUREMENT_UNIT = (
    r"(?:℃|°C|°|%|ppm|ppb|mTorr|Torr|kPa|MPa|Pa|bar|RPM|kHz|MHz|GHz|Hz|"
    r"mV|kV|V|mA|A|kW|MW|W|mm|cm|nm|μm|kg|mg|mL|년|개월|시간|도)"
)
_NUMERIC_QUANTITY_RE = re.compile(
    rf"(?<![A-Za-z0-9._-])(?P<num>\d+(?:,\d{{3}})*(?:\.\d+)?)\s*(?P<unit>{_MEASUREMENT_UNIT})?"
)
_CLAIM_REF_PREFIX_RE = re.compile(r"(?:청구항|제|claim|ev-)\s*$", re.IGNORECASE)


_FACTUAL_PREDICATE_CUE_RE = re.compile(
    r"(?:\d+|포함|측정|검출|제어|구동|작동|개방|확대|축소|분배|공급|판정|출력|전송|송신|보고|적용|"
    r"includes?|measures?|detects?|controls?|opens?|outputs?)",
    re.IGNORECASE,
)


def _is_negative_absence_claim(text: str) -> bool:
    """Whether a statement is a standalone absence claim without a partial factual clause.

    When a contrastive marker ("~이지만", "그러나", "although") is present,
    the non-absence clause must carry an actual factual predicate (not merely
    a topic label like "LFP 배터리 관련 특허이지만 ...") to avoid being treated
    as a pure absence disclaimer.
    """
    if _NEGATIVE_ABSENCE_PHRASES.search(text) is None:
        return False
    if _CONTRASTIVE_CLAUSE_RE.search(text) is None:
        return True
    parts = _CONTRASTIVE_CLAUSE_RE.split(text)
    other_clauses = [
        p.strip() for p in parts if p.strip() and _NEGATIVE_ABSENCE_PHRASES.search(p) is None
    ]
    return not any(_FACTUAL_PREDICATE_CUE_RE.search(clause) is not None for clause in other_clauses)


def _check_numeric_grounding(
    text: str, evidence_ids: tuple[str, ...], catalog: EvidenceCatalog
) -> None:
    """Reject statements that introduce numeric values or units absent from cited claims."""
    offending = find_ungrounded_number(text, evidence_ids, catalog)
    if offending is not None:
        raise GroundedOutputError(
            GroundedViolation.UNCITED_STATEMENT,
            message="The model stated a numeric value or unit that is not in the cited evidence.",
            feedback=(
                "you wrote a numeric value or unit that does not appear in the cited evidence; "
                "never invent numbers or alter units, and set insufficient_evidence to true with "
                "supported_statements as [] if the requested value is absent"
            ),
            fallback_reason=FallbackReason.NUMERIC_OR_OPERATOR_MISMATCH,
        )


def _content_length(text: str) -> int:
    """How many letters or digits a statement contains.

    Uses Unicode categories rather than ``str.isalnum`` per character for the
    same reason the rest of this codebase normalises with NFKC: the text is
    Korean as often as it is English, and "is this punctuation?" has to be
    answered the same way for both.
    """
    return sum(1 for character in text if unicodedata.category(character)[0] in {"L", "N"})
