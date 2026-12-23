"""Deterministic verified preset scenarios for V1-DEMO.

Preset answers NEVER bypass the Grounding validator or the canonical
``SourceResolver``. When ``DEMO_MODE=true`` and a caller submits one of the
documented preset queries, this module constructs a ``GroundedAnswerDraft``
referencing ONLY the server-issued ``EV-xxx`` identifiers present in the live
request-scoped ``EvidenceCatalog`` — and then hands that draft straight back to
``validate_draft()`` and ``SourceResolver`` so every returned quote is verified
against PostgreSQL ``document_pages.text`` at its exact
``(document_id, page_number, start_char, end_char)`` coordinate.
"""

from __future__ import annotations

from dataclasses import dataclass

from claimtrace_api.demo.corpus import REFERENCE_BATTERY_PATENT, TARGET_BATTERY_PATENT
from claimtrace_api.grounding.context import EvidenceContext
from claimtrace_api.grounding.draft import (
    GroundedAnswerDraft,
    GroundedStatementDraft,
    InsufficientReason,
)

PRESET_QA_ID = "grounded-qa"
PRESET_HALLUCINATION_ID = "hallucination-guard"
PRESET_COMPARE_ID = "claim-compare"

PRESET_QA_QUERY = (
    "배터리 열폭주 예방 시스템에서 이상 발열이나 가스가 감지되었을 때 "
    "어떤 냉각 및 차단 동작을 수행하나요?"
)

PRESET_HALLUCINATION_QUERY = (
    "이 특허 명세서에 명시된 리튬인산철(LFP) 배터리의 양극재 소성 온도(℃)와 "
    "제조 원가 절감률(%)은 얼마인가요?"
)


@dataclass(frozen=True, slots=True)
class DemoScenarioDefinition:
    """Metadata describing one of the three commercial demo showcase scenarios."""

    id: str
    kind: str  # "grounded" | "compare"
    badge: str
    title: str
    subtitle: str
    query: str | None = None
    target_document_key: str | None = None
    reference_document_key: str | None = None
    target_claim_number: int | None = None


DEMO_SCENARIOS: tuple[DemoScenarioDefinition, ...] = (
    DemoScenarioDefinition(
        id=PRESET_QA_ID,
        kind="grounded",
        badge="시나리오 1 · 근거 추적 Q&A",
        title="이상 발열·가스 감지 시 냉각 및 차단 동작 질의",
        subtitle=(
            "사전 탑재된 특허 문서에 질의하면 모든 문장이 검증된 근거 태그([EV-xxx])와 함께 "
            "생성되며, 클릭 즉시 원문 페이지의 정확한 구간이 하이라이트됩니다."
        ),
        query=PRESET_QA_QUERY,
        target_document_key=TARGET_BATTERY_PATENT.key,
    ),
    DemoScenarioDefinition(
        id=PRESET_HALLUCINATION_ID,
        kind="grounded",
        badge="시나리오 2 · 환각 차단 실증",
        title="문서에 없는 정보(LFP 소성 온도·원가 절감률) 질문",
        subtitle=(
            "문서에 없는 수치나 조건을 의도적으로 질문해도 AI가 임의로 추측·창작하지 않고, "
            "근거 부족(insufficient_evidence)으로 안전하게 답변을 거부합니다."
        ),
        query=PRESET_HALLUCINATION_QUERY,
        target_document_key=TARGET_BATTERY_PATENT.key,
    ),
    DemoScenarioDefinition(
        id=PRESET_COMPARE_ID,
        kind="compare",
        badge="시나리오 3 · 청구항 교차 비교",
        title="기준 특허 청구항 1 vs 유사 기술 참조 특허 대응 비교",
        subtitle=(
            "기준 특허의 청구항 원문을 질의어로 삼아 지정된 참조 특허 내부에서만 대응 청구항을 "
            "탐색하고, 양측 원문 위치를 나란히 대조 검증합니다."
        ),
        target_document_key=TARGET_BATTERY_PATENT.key,
        reference_document_key=REFERENCE_BATTERY_PATENT.key,
        target_claim_number=1,
    ),
)


def _normalize_query(query: str) -> str:
    return " ".join(query.strip().split())


def build_preset_grounded_draft(
    *,
    query: str,
    context: EvidenceContext,
) -> GroundedAnswerDraft | None:
    """Return a deterministic ``GroundedAnswerDraft`` for a known demo preset.

    Returns ``None`` when ``query`` is not one of the preset showcase queries or
    when the expected demo claims are not present in ``context.catalog`` (for
    instance, after an operator replaces the demo corpus with real KIPRIS PDFs).
    In that case the caller falls back cleanly to the configured LLM provider.
    """
    normalized = _normalize_query(query)
    target_name = TARGET_BATTERY_PATENT.filename
    has_target_patent = any(
        entry.candidate.document_name == target_name for entry in context.catalog.entries
    )

    if normalized == _normalize_query(PRESET_HALLUCINATION_QUERY):
        if not has_target_patent:
            return None
        return GroundedAnswerDraft(
            insufficient_evidence=True,
            insufficient_reason=InsufficientReason.EVIDENCE_NOT_SPECIFIC_ENOUGH,
            supported_statements=[],
        )

    if normalized != _normalize_query(PRESET_QA_QUERY):
        return None

    by_claim: dict[tuple[str, int], str] = {
        (entry.candidate.document_name, entry.candidate.claim_number): entry.evidence_id
        for entry in context.catalog.entries
    }

    ev_claim_1 = by_claim.get((target_name, 1))
    ev_claim_2 = by_claim.get((target_name, 2))
    ev_claim_3 = by_claim.get((target_name, 3))
    ev_claim_4 = by_claim.get((target_name, 4))
    ev_claim_6 = by_claim.get((target_name, 6))

    statements: list[GroundedStatementDraft] = []

    if ev_claim_1 is not None:
        ids = [ev_claim_1] + ([ev_claim_2] if ev_claim_2 is not None else [])
        pwm_sentence = (
            " 또한 다중 유로 냉각 밸브 구동부는 위험 지수 등급에 따라 펌프 회전수 및 밸브 개도를 "
            "PWM 신호로 가변 제어합니다."
            if ev_claim_2 is not None
            else ""
        )
        statements.append(
            GroundedStatementDraft(
                text=(
                    "이상 발열 예측 제어부는 온도 센서 어레이와 전기 계측부의 측정값으로 "
                    "열폭주 위험 지수를 산출하고, 다중 유로 냉각 밸브 구동부가 분기 유로별 "
                    "냉매 유량을 조절합니다." + pwm_sentence
                ),
                evidence_ids=ids,
            )
        )

    if ev_claim_4 is not None:
        statements.append(
            GroundedStatementDraft(
                text=(
                    "배터리 모듈 간 온도 편차가 임계치 15℃ 이상으로 측정되면, "
                    "국부 집중 냉각부가 정상 모듈 측 유로를 축소하고 과열 모듈 측 밸브 개도를 "
                    "최대로 확장해 냉매를 우선 분배합니다."
                ),
                evidence_ids=[ev_claim_4],
            )
        )

    if ev_claim_3 is not None:
        ids = [ev_claim_3] + ([ev_claim_6] if ev_claim_6 is not None else [])
        statements.append(
            GroundedStatementDraft(
                text=(
                    "복합 가스 센서가 배터리 팩 하우징 내부에서 기준 농도 이상의 "
                    "일산화탄소(CO) 및 수소(H2) 오프가스를 감지하면, 격리 차단 릴레이가 "
                    "해당 배터리 모듈의 고전압 경로를 물리적으로 개방합니다."
                ),
                evidence_ids=ids,
            )
        )

    if not statements:
        return None

    return GroundedAnswerDraft(
        insufficient_evidence=False,
        insufficient_reason=None,
        supported_statements=statements,
    )
