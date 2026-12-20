"""Unit and service regression tests for WP1-WP3 grounded answer integrity.

Covers cross-document misattribution (H4/H4-b and general multi-document
corpora), comparison operator polarity (이상 vs 초과, 이하 vs 미만), Korean
component role attribution, verbatim/interrogative question echoes (H3),
refusal-plus-conclusion contradictions (Q3-b/H4-b), partial completeness
surfacing (Q5), and Evidence-only Fallback (WP3).
"""

from __future__ import annotations

import json
import uuid

import pytest

from claimtrace_api.core.config import Settings
from claimtrace_api.db.models import ClaimType
from claimtrace_api.grounding.draft import GroundedAnswerDraft
from claimtrace_api.grounding.evidence import EvidenceCatalog, build_catalog
from claimtrace_api.grounding.integrity import (
    AnswerStatus,
    FallbackReason,
    PartialReason,
    is_question_echo,
    strip_internal_ev_references,
)
from claimtrace_api.grounding.validation import (
    GroundedOutputError,
    OutputLimits,
    validate_draft,
)
from claimtrace_api.llm.fake import FakeLLMProvider
from claimtrace_api.services.grounded_generation import GroundedGenerationService
from tests.grounded_fixtures import (
    StubPageSession,
    StubSearchService,
    make_candidate,
    make_outcome,
    make_search_result,
)

DOC_1 = uuid.UUID("11111111-1111-1111-1111-111111111111")
DOC_2 = uuid.UUID("22222222-2222-2222-2222-222222222222")
DOC_3 = uuid.UUID("33333333-3333-3333-3333-333333333333")

DOC1_CLAIM4 = (
    "제1항 또는 제2항에 있어서, 상기 이상 발열 예측 제어부는 "
    "복수의 배터리 모듈 간 온도 편차가 임계치 15℃ 이상으로 측정되는 경우 "
    "정상 모듈 측 유로를 축소하고 과열 모듈 측 유로의 밸브 개도를 최대로 확장하여 "
    "냉매를 우선 분배하는 국부 집중 냉각부를 더 포함하는 것을 특징으로 하는 "
    "배터리 열폭주 예방 시스템."
)
DOC1_CLAIM6 = (
    "배터리 팩의 온도 센서 어레이와 복합 가스 센서로부터 상태 신호를 주기적으로 수집하는 단계와, "
    "이상 발열 판정 시 과열 모듈로 냉매를 우선 공급하는 다중 유로 냉각 밸브를 구동하고 "
    "기준 가스 농도 초과 시 격리 차단 릴레이를 순차 작동시키는 단계를 포함하는 "
    "배터리 열폭주 예방 제어 방법."
)
DOC2_CLAIM2 = (
    "제1항에 있어서, 상기 열관리 제어기는 인접 배터리 모듈 간의 온도 차이가 "
    "기준치 12℃를 초과하는 경우 과열된 모듈에 연결된 비례 제어 밸브의 개도를 확대하여 "
    "냉각수를 집중 공급하는 국부 냉각 제어부를 포함하는 "
    "전기차 배터리 팩 열관리 장치."
)
DOC3_CLAIM1 = (
    "식각 공정 챔버 내부의 플라즈마 발광 스펙트럼을 수광하는 광섬유 뷰포트와, "
    "수광된 광 신호를 파장 대역별로 분해하여 세기 시계열 데이터를 출력하는 분광 검출기와, "
    "특정 반응 부산물 파장의 세기 변화율이 설정 기울기 이하로 수렴하는 시점을 "
    "식각 종점으로 판정하는 종점 분석 제어부를 포함하는 플라즈마 식각 종점 검출 장치."
)

LIMITS = OutputLimits(
    max_statements=8,
    max_statement_characters=600,
    max_evidence_ids_per_statement=4,
)


def _draft(
    statements: list[tuple[str, list[str]]],
    *,
    insufficient_evidence: bool = False,
    insufficient_reason: str | None = None,
) -> GroundedAnswerDraft:
    return GroundedAnswerDraft.model_validate(
        {
            "supported_statements": [
                {"text": text, "evidence_ids": ids} for text, ids in statements
            ],
            "insufficient_evidence": insufficient_evidence,
            "insufficient_reason": insufficient_reason,
        }
    )


def _draft_json(
    statements: list[tuple[str, list[str]]],
    *,
    insufficient_evidence: bool = False,
    insufficient_reason: str | None = None,
) -> str:
    return json.dumps(
        {
            "supported_statements": [
                {"text": text, "evidence_ids": ids} for text, ids in statements
            ],
            "insufficient_evidence": insufficient_evidence,
            "insufficient_reason": insufficient_reason,
        },
        ensure_ascii=False,
    )


def _two_battery_catalog() -> EvidenceCatalog:
    candidates = [
        make_candidate(
            document_id=DOC_1,
            document_name="KR-DEMO-2026-001_배터리_열폭주_예측_및_능동냉각_시스템.pdf",
            claim_number=4,
            text=DOC1_CLAIM4,
        ),
        make_candidate(
            document_id=DOC_2,
            document_name="KR-DEMO-2026-002_전기차_배터리팩_국부냉각_및_차단장치.pdf",
            claim_number=2,
            text=DOC2_CLAIM2,
        ),
        make_candidate(
            document_id=DOC_1,
            document_name="KR-DEMO-2026-001_배터리_열폭주_예측_및_능동냉각_시스템.pdf",
            claim_number=6,
            text=DOC1_CLAIM6,
        ),
    ]
    return build_catalog(candidates, retrieved_candidate_count=len(candidates))


class TestWP1AttributionGuards:
    def test_cross_document_misattribution_blocks_h4_mixing(self):
        """H4 failure: attributing Doc 1's '열폭주 시스템' to Doc 2's 12℃ EV-002."""
        catalog = _two_battery_catalog()
        bad = _draft(
            [
                (
                    "열폭주 시스템에서 열관리 제어기는 인접 배터리 모듈 간의 온도 차이가 "
                    "기준치 12℃를 초과하는 경우 비례 제어 밸브의 개도를 확대한다.",
                    ["EV-002"],
                )
            ]
        )
        with pytest.raises(GroundedOutputError) as exc:
            validate_draft(bad, catalog=catalog, limits=LIMITS)
        assert exc.value.fallback_reason is FallbackReason.CROSS_DOCUMENT_ATTRIBUTION_CONFLICT

    def test_cross_document_guard_generalizes_to_arbitrary_new_patents(self):
        """Verify zero hardcoding: works on brand-new unrelated patent documents."""
        doc_a = uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
        doc_b = uuid.UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
        catalog = build_catalog(
            [
                make_candidate(
                    document_id=doc_a,
                    document_name="수소연료전지_가습막_제어시스템.pdf",
                    claim_number=1,
                    text=(
                        "고분자 전해질 막의 습도가 40% 미만일 때 초음파 가습기를 가동하는 "
                        "수소연료전지 시스템."
                    ),
                ),
                make_candidate(
                    document_id=doc_b,
                    document_name="고체산화물_배기가스_재순환장치.pdf",
                    claim_number=1,
                    text=(
                        "배기가스 온도가 650℃ 이상일 때 세라믹 열교환기를 우회하는 고체산화물 장치."
                    ),
                ),
            ],
            retrieved_candidate_count=2,
        )
        mixed = _draft(
            [
                (
                    "수소연료전지 시스템에서 배기가스 온도가 650℃ 이상일 때 "
                    "세라믹 열교환기를 우회한다.",
                    ["EV-002"],
                )
            ]
        )
        with pytest.raises(GroundedOutputError) as exc:
            validate_draft(mixed, catalog=catalog, limits=LIMITS)
        assert exc.value.fallback_reason is FallbackReason.CROSS_DOCUMENT_ATTRIBUTION_CONFLICT

    def test_properly_separated_multi_doc_statements_pass(self):
        catalog = _two_battery_catalog()
        good = _draft(
            [
                (
                    "배터리 열폭주 예방 시스템의 이상 발열 예측 제어부는 복수의 배터리 모듈 간 "
                    "온도 편차가 임계치 15℃ 이상인 경우 정상 모듈 측 유로를 축소하고 과열 모듈 측 "
                    "유로의 밸브 개도를 최대로 확장해 냉매를 우선 분배한다.",
                    ["EV-001"],
                ),
                (
                    "전기차 배터리 팩 열관리 장치의 열관리 제어기는 인접 배터리 모듈 간의 "
                    "온도 차이가 기준치 12℃를 초과하는 경우 과열된 모듈에 연결된 "
                    "비례 제어 밸브의 개도를 확대해 냉각수를 집중 공급한다.",
                    ["EV-002"],
                ),
            ]
        )
        validated = validate_draft(
            good,
            catalog=catalog,
            limits=LIMITS,
            question="두 배터리 문서의 국부 냉각 기준 온도 차이와 밸브 제어를 비교해 주세요.",
            require_completeness=True,
        )
        assert validated.answer_status is AnswerStatus.VERIFIED
        assert len(validated.statements) == 2

    def test_comparison_operator_inversion_is_rejected(self):
        """12℃를 초과 -> claiming 12℃ 이상 must be rejected."""
        catalog = _two_battery_catalog()
        inverted = _draft(
            [
                (
                    "열관리 제어기는 인접 배터리 모듈 간의 온도 차이가 기준치 12℃ 이상인 경우 "
                    "비례 제어 밸브의 개도를 확대한다.",
                    ["EV-002"],
                )
            ]
        )
        with pytest.raises(GroundedOutputError) as exc:
            validate_draft(inverted, catalog=catalog, limits=LIMITS)
        assert exc.value.fallback_reason is FallbackReason.NUMERIC_OR_OPERATOR_MISMATCH

    def test_valve_max_opening_exaggeration_is_rejected(self):
        """Doc 2 says '개도를 확대' (no '최대'); claiming '최대 개방' must be rejected."""
        catalog = build_catalog(
            [make_candidate(document_id=DOC_2, claim_number=2, text=DOC2_CLAIM2)],
            retrieved_candidate_count=1,
        )
        exaggerated = _draft(
            [
                (
                    "인접 배터리 모듈 간의 온도 차이가 기준치 12℃를 초과하는 경우 "
                    "비례 제어 밸브를 최대 개방한다.",
                    ["EV-001"],
                )
            ]
        )
        with pytest.raises(GroundedOutputError) as exc:
            validate_draft(exaggerated, catalog=catalog, limits=LIMITS)
        assert exc.value.fallback_reason is FallbackReason.NUMERIC_OR_OPERATOR_MISMATCH

    def test_component_role_swap_on_doc3_is_rejected(self):
        """Claiming 분광 검출기 judges 식각 종점 instead of 종점 분석 제어부 must be rejected."""
        catalog = build_catalog(
            [make_candidate(document_id=DOC_3, claim_number=1, text=DOC3_CLAIM1)],
            retrieved_candidate_count=1,
        )
        swapped = _draft(
            [
                (
                    "분광 검출기는 특정 반응 부산물 파장의 세기 변화율이 설정 기울기 이하로 "
                    "수렴하는 시점을 식각 종점으로 판정한다.",
                    ["EV-001"],
                )
            ]
        )
        with pytest.raises(GroundedOutputError) as exc:
            validate_draft(swapped, catalog=catalog, limits=LIMITS)
        assert exc.value.fallback_reason is FallbackReason.ROLE_ATTRIBUTION_CONFLICT

    def test_passive_object_promoted_to_actor_in_h4_is_rejected(self):
        """H4 run 1 failure: attributing 릴레이 작동 단계 to 다중 유로 냉각 밸브."""
        catalog = build_catalog(
            [
                make_candidate(
                    document_id=DOC_1,
                    document_name="KR-DEMO-2026-001_배터리_열폭주_예측_및_능동냉각_시스템.pdf",
                    claim_number=6,
                    text=DOC1_CLAIM6,
                )
            ],
            retrieved_candidate_count=1,
        )
        swapped = _draft(
            [
                (
                    "배터리 열폭주 예방 제어 방법에서, 다중 유로 냉각 밸브는 기준 가스 농도 "
                    "초과 시 격리 차단 릴레이를 순차 작동시키는 단계를 포함한다.",
                    ["EV-001"],
                )
            ]
        )
        with pytest.raises(GroundedOutputError) as exc:
            validate_draft(swapped, catalog=catalog, limits=LIMITS)
        assert exc.value.fallback_reason is FallbackReason.ROLE_ATTRIBUTION_CONFLICT


class TestWP2AnswerStateIntegrity:
    def test_question_echo_catches_h3_and_allows_concise_declarative(self):
        q = (
            "분광 검출기와 종점 분석 제어부가 각각 무엇을 하고 "
            "최종적으로 누가 식각 종점을 판단합니까?"
        )
        assert is_question_echo(q, q) is True
        assert (
            is_question_echo(
                "분광 검출기와 종점 분석 제어부가 각각 무엇을 하고 누가 식각 종점을 판단합니까?",
                q,
            )
            is True
        )
        assert (
            is_question_echo(
                "분광 검출기는 파장 대역별 세기 시계열 데이터를 출력하고, "
                "종점 분석 제어부는 식각 종점을 판정한다.",
                q,
            )
            is False
        )
        assert (
            is_question_echo(
                "임계치는 15℃이다.",
                "배터리 모듈 간 온도 편차 임계치는 몇 도인가요?",
            )
            is False
        )

    def test_refusal_with_outside_documents_and_statements_is_rejected(self):
        """Q3-b / H4-b failure: insufficient_evidence=True + outside docs + statements."""
        catalog = build_catalog(
            [make_candidate(document_id=DOC_1, claim_number=4, text=DOC1_CLAIM4)],
            retrieved_candidate_count=1,
        )
        contradictory = _draft(
            [
                (
                    "복수의 배터리 모듈 간 온도 편차가 임계치 15℃ 이상인 경우 "
                    "냉매를 우선 분배한다.",
                    ["EV-001"],
                )
            ],
            insufficient_evidence=True,
            insufficient_reason="question_outside_available_documents",
        )
        with pytest.raises(GroundedOutputError) as exc:
            validate_draft(contradictory, catalog=catalog, limits=LIMITS)
        assert exc.value.fallback_reason is FallbackReason.REFUSAL_STATE_CONTRADICTION

    def test_duplicate_statements_and_ev_prefixes_are_cleaned(self):
        assert strip_internal_ev_references(
            "EV-001의 청구항 2는 12℃를 초과하는 경우이다. (EV-001)"
        ) == ("청구항 2는 12℃를 초과하는 경우이다.")
        catalog = build_catalog(
            [make_candidate(document_id=DOC_2, claim_number=2, text=DOC2_CLAIM2)],
            retrieved_candidate_count=1,
        )
        dup = _draft(
            [
                (
                    "EV-001의 청구항 2는 기준치 12℃를 초과하는 경우 밸브 개도를 확대한다.",
                    ["EV-001"],
                ),
                ("청구항 2는 기준치 12℃를 초과하는 경우 밸브 개도를 확대한다.", ["EV-001"]),
            ]
        )
        validated = validate_draft(dup, catalog=catalog, limits=LIMITS)
        assert len(validated.statements) == 1
        assert not validated.statements[0].text.startswith("EV-001")
        assert validated.dropped_filler_count == 1

    def test_q5_omitted_numeric_triggers_repair_then_partially_verified(self):
        """Q5: answering only '밸브는 비례 제어 밸브이다.' when 12℃ is in cited claim."""
        catalog = build_catalog(
            [make_candidate(document_id=DOC_2, claim_number=2, text=DOC2_CLAIM2)],
            retrieved_candidate_count=1,
        )
        q5 = (
            "전기차 배터리 팩에서 인접 모듈 간 온도 차이가 어느 기준을 초과할 때 "
            "국부 냉각하며, 밸브는 어떻게 제어하나요?"
        )
        partial_draft = _draft([("밸브는 비례 제어 밸브이다.", ["EV-001"])])

        # Attempt 0 (require_completeness=True) requests corrective repair.
        with pytest.raises(GroundedOutputError):
            validate_draft(
                partial_draft,
                catalog=catalog,
                limits=LIMITS,
                question=q5,
                require_completeness=True,
            )

        # Final attempt (require_completeness=False) accepts as PARTIALLY_VERIFIED.
        validated = validate_draft(
            partial_draft,
            catalog=catalog,
            limits=LIMITS,
            question=q5,
            require_completeness=False,
        )
        assert validated.answer_status is AnswerStatus.PARTIALLY_VERIFIED
        assert PartialReason.MISSING_REQUESTED_NUMERIC_DETAIL in validated.partial_reasons


class TestWP3EvidenceOnlyFallback:
    async def test_persistent_cross_doc_conflict_returns_evidence_only_fallback(self):
        """When repair still fails cross-doc attribution, service returns safe fallback."""
        outcome = make_outcome(
            [
                make_search_result(
                    document_id=DOC_1,
                    document_filename="KR-DEMO-2026-001_배터리_열폭주_예측_및_능동냉각_시스템.pdf",
                    claim_number=4,
                    claim_type=ClaimType.MULTIPLE_DEPENDENT,
                    text=DOC1_CLAIM4,
                    depends_on=(1, 2),
                    pages=((2, 0, len(DOC1_CLAIM4)),),
                    fused_rank=1,
                ),
                make_search_result(
                    document_id=DOC_2,
                    document_filename="KR-DEMO-2026-002_전기차_배터리팩_국부냉각_및_차단장치.pdf",
                    claim_number=2,
                    claim_type=ClaimType.DEPENDENT,
                    text=DOC2_CLAIM2,
                    depends_on=(1,),
                    pages=((1, 0, len(DOC2_CLAIM2)),),
                    fused_rank=2,
                ),
            ],
            searched_index_run_count=2,
        )
        bad_json = _draft_json(
            [
                (
                    "열폭주 시스템에서 인접 배터리 모듈 간의 온도 차이가 기준치 12℃를 "
                    "초과하는 경우 비례 제어 밸브의 개도를 확대한다.",
                    ["EV-002"],
                )
            ]
        )
        provider = FakeLLMProvider(structured_text=[bad_json, bad_json])
        session = StubPageSession({(DOC_1, 2): DOC1_CLAIM4, (DOC_2, 1): DOC2_CLAIM2})
        service = GroundedGenerationService(
            search=StubSearchService(outcome),
            llm=provider_to_service(provider),
            session=session,
            settings=Settings(
                database_url="postgresql+psycopg://unused:unused@localhost:5432/unused",
                llm_provider="fake",
                embedding_provider="fake",
                grounded_repair_max_attempts=1,
            ),
        )

        answer = await service.answer(
            query="두 배터리 문서의 국부 냉각 기준과 밸브 제어를 문서별로 비교해 주세요.",
            top_k=6,
        )

        assert answer.answer_status is AnswerStatus.EVIDENCE_ONLY_FALLBACK
        assert answer.fallback_reason is FallbackReason.CROSS_DOCUMENT_ATTRIBUTION_CONFLICT
        assert answer.insufficient_evidence is False
        assert answer.statements == ()
        assert answer.evidence == ()
        assert len(answer.fallback_evidence) == 2
        assert {ev.entry.candidate.document_id for ev in answer.fallback_evidence} == {DOC_1, DOC_2}
        assert len(provider.calls) == 2

    async def test_broken_repair_preserves_prior_fallback_reason(self):
        """Fallback safely when repair omits insufficient_reason after a role conflict."""
        outcome = make_outcome(
            [
                make_search_result(
                    document_id=DOC_3,
                    document_filename="KR-DEMO-2026-003_반도체_식각_종점검출.pdf",
                    claim_number=1,
                    claim_type=ClaimType.INDEPENDENT,
                    text=DOC3_CLAIM1,
                    depends_on=(),
                    pages=((1, 0, len(DOC3_CLAIM1)),),
                    fused_rank=1,
                )
            ],
            searched_index_run_count=1,
        )
        attempt1 = _draft_json(
            [
                (
                    "분광 검출기는 특정 반응 부산물 파장의 세기 변화율이 설정 기울기 이하로 "
                    "수렴하는 시점을 식각 종점으로 판정한다.",
                    ["EV-001"],
                )
            ]
        )
        attempt2 = _draft_json([], insufficient_evidence=True, insufficient_reason=None)
        provider = FakeLLMProvider(structured_text=[attempt1, attempt2])
        session = StubPageSession({(DOC_3, 1): DOC3_CLAIM1})
        service = GroundedGenerationService(
            search=StubSearchService(outcome),
            llm=provider_to_service(provider),
            session=session,
            settings=Settings(
                database_url="postgresql+psycopg://unused:unused@localhost:5432/unused",
                llm_provider="fake",
                embedding_provider="fake",
                grounded_repair_max_attempts=1,
            ),
        )

        answer = await service.answer(
            query="플라즈마 식각 장치는 어떤 방식으로 식각 종점을 검출하나요?",
            top_k=6,
        )

        assert answer.answer_status is AnswerStatus.EVIDENCE_ONLY_FALLBACK
        assert answer.fallback_reason is FallbackReason.ROLE_ATTRIBUTION_CONFLICT
        assert len(answer.fallback_evidence) == 1


class TestReviewerSecurityAndEdgeProbes:
    def test_ungrounded_number_boundary_and_unit_mismatch(self):
        catalog = build_catalog(
            [make_candidate(document_id=DOC_1, claim_number=4, text=DOC1_CLAIM4)],
            retrieved_candidate_count=1,
        )
        # Substring '5℃' must NOT match '15℃', and '15%' must NOT match '15℃'.
        for bad_stmt in (
            "온도 편차가 5℃ 이상인 경우 냉각 유로를 최대 개방한다.",
            "온도 편차가 15% 이상인 경우 냉각 유로를 최대 개방한다.",
        ):
            with pytest.raises(GroundedOutputError) as exc:
                validate_draft(_draft([(bad_stmt, ["EV-001"])]), catalog=catalog, limits=LIMITS)
            assert exc.value.fallback_reason is FallbackReason.NUMERIC_OR_OPERATOR_MISMATCH

        # Decimal equivalence '15.0℃' matches '15℃' cleanly.
        ok = validate_draft(
            _draft(
                [
                    (
                        "복수의 배터리 모듈 간 온도 편차가 15.0℃ 이상인 경우 "
                        "냉각 유로를 최대 개방한다.",
                        ["EV-001"],
                    )
                ]
            ),
            catalog=catalog,
            limits=LIMITS,
        )
        assert ok.answer_status is AnswerStatus.VERIFIED

    def test_operator_polarity_reversals_and_particle_forms(self):
        c_doc2 = build_catalog(
            [make_candidate(document_id=DOC_2, claim_number=2, text=DOC2_CLAIM2)],
            retrieved_candidate_count=1,
        )
        for bad in (
            "온도 차이가 기준치 12℃ 미만인 경우 국부 냉각 제어부가 밸브 개도를 확대한다.",
            "온도 차이가 기준치 12℃ 이하인 경우 국부 냉각 제어부가 밸브 개도를 확대한다.",
            "온도 차이가 기준치 12℃보다 클 때 국부 냉각 제어부가 밸브 개도를 확대한다.",
            "온도 차이가 기준치 12℃를 넘지 않는 경우 국부 냉각 제어부가 밸브 개도를 확대한다.",
        ):
            if "보다 클" in bad:
                # '보다 클' IS strict greater-than (consistent with '초과').
                res = validate_draft(_draft([(bad, ["EV-001"])]), catalog=c_doc2, limits=LIMITS)
                assert res.answer_status is AnswerStatus.VERIFIED
            else:
                with pytest.raises(GroundedOutputError) as exc:
                    validate_draft(_draft([(bad, ["EV-001"])]), catalog=c_doc2, limits=LIMITS)
                assert exc.value.fallback_reason is FallbackReason.NUMERIC_OR_OPERATOR_MISMATCH

    def test_multi_citation_cross_doc_conflict_and_contrastive_exemption(self):
        catalog = build_catalog(
            [
                make_candidate(
                    document_id=DOC_1,
                    document_name="KR-DEMO-2026-001_배터리_열폭주_예측_및_능동냉각_시스템.pdf",
                    claim_number=4,
                    text=DOC1_CLAIM4,
                ),
                make_candidate(
                    document_id=DOC_2,
                    document_name="KR-DEMO-2026-002_전기차_배터리팩_국부냉각_및_차단장치.pdf",
                    claim_number=2,
                    text=DOC2_CLAIM2,
                ),
            ],
            retrieved_candidate_count=2,
        )
        # Citing BOTH EV-001 and EV-002 while attributing 12℃ to Doc 1's system must fail.
        mixed = _draft(
            [
                (
                    "열폭주 시스템에서는 온도 차이가 12℃를 초과할 때 밸브 개도를 확대한다.",
                    ["EV-001", "EV-002"],
                )
            ]
        )
        with pytest.raises(GroundedOutputError) as exc:
            validate_draft(mixed, catalog=catalog, limits=LIMITS)
        assert exc.value.fallback_reason is FallbackReason.CROSS_DOCUMENT_ATTRIBUTION_CONFLICT

        # Contrastive opener referencing Doc 1 while accurately describing Doc 2 must pass.
        contrastive = _draft(
            [
                (
                    "열폭주 조기 예측 시스템과 달리, 전기차 배터리 팩 장치에서는 온도 차이가 "
                    "기준치 12℃를 초과하는 경우 비례 제어 밸브의 개도를 확대한다.",
                    ["EV-002"],
                )
            ]
        )
        ok = validate_draft(contrastive, catalog=catalog, limits=LIMITS)
        assert ok.answer_status is AnswerStatus.VERIFIED

        from claimtrace_api.grounding.integrity import find_cross_document_conflict

        # Ordinary valid Doc 1 sentences containing 15℃를 / 간의 / 공급하는 / 초과하는 must NOT
        # false-positive against Doc 2 exclusive terms ('c를', '간의', '공급하', '초과하').
        for valid_doc1 in (
            "복수의 배터리 모듈 간의 온도 편차가 임계치 15℃ 이상인 경우 냉매를 분배한다.",
            (
                "온도 편차가 15℃ 이상이면 과열 모듈 측에 냉매를 우선 공급하는 "
                "국부 집중 냉각부를 포함한다."
            ),
            "온도 편차가 15℃를 초과하는 경우가 아니라 15℃ 이상이다.",
            "온도 편차가 15℃를 넘어서면 정상 모듈 측 유로를 축소한다.",
        ):
            assert find_cross_document_conflict(valid_doc1, ("EV-001",), catalog) is None

        # Shared-trait sentence citing both documents ("모두") must pass (P2b).
        shared = _draft(
            [
                (
                    "배터리 열폭주 예방 시스템과 전기차 배터리 팩 열관리 장치는 "
                    "모두 배터리 모듈을 냉각한다.",
                    ["EV-001", "EV-002"],
                )
            ]
        )
        assert validate_draft(shared, catalog=catalog, limits=LIMITS).answer_status is (
            AnswerStatus.VERIFIED
        )

        from claimtrace_api.grounding.integrity import find_operator_or_modifier_mismatch

        # General doc-scoped valve max-opening check catches Doc 2 exaggeration even when
        # both EV-001 and EV-002 are cited (P4l2).
        assert (
            find_operator_or_modifier_mismatch(
                "전기차 배터리 팩 열관리 장치의 밸브를 최대 개방한다.",
                ("EV-001", "EV-002"),
                catalog,
            )
            == "max_opening_not_in_cited_claim"
        )
        doc2_exag = _draft(
            [
                (
                    "전기차 배터리 팩 열관리 장치의 밸브를 최대 개방한다.",
                    ["EV-001", "EV-002"],
                )
            ]
        )
        with pytest.raises(GroundedOutputError) as exc_p4l2:
            validate_draft(doc2_exag, catalog=catalog, limits=LIMITS)
        assert exc_p4l2.value.fallback_reason in {
            FallbackReason.CROSS_DOCUMENT_ATTRIBUTION_CONFLICT,
            FallbackReason.NUMERIC_OR_OPERATOR_MISMATCH,
        }

    def test_role_conflict_catches_space_separated_discourse_opener(self):
        """P5b3: '청구항 1에 따르면 분광 검출기는 ... 식각 종점으로 판정한다.' must be caught."""
        catalog = build_catalog(
            [make_candidate(document_id=DOC_3, claim_number=1, text=DOC3_CLAIM1)],
            retrieved_candidate_count=1,
        )
        swapped = _draft(
            [
                (
                    "청구항 1에 따르면 분광 검출기는 특정 반응 부산물 파장의 세기 변화율이 "
                    "설정 기울기 이하로 수렴하는 시점을 식각 종점으로 판정한다.",
                    ["EV-001"],
                )
            ]
        )
        with pytest.raises(GroundedOutputError) as exc:
            validate_draft(swapped, catalog=catalog, limits=LIMITS)
        assert exc.value.fallback_reason is FallbackReason.ROLE_ATTRIBUTION_CONFLICT

    def test_echo_exempts_yes_no_confirmation_and_wh_slot_fill(self):
        # Yes/no confirmation (ECHO1)
        assert (
            is_question_echo(
                "격리 차단 릴레이는 고전압 경로를 물리적으로 개방한다.",
                "격리 차단 릴레이는 고전압 경로를 물리적으로 개방합니까?",
            )
            is False
        )
        # Wh-question declarative slot-fill (Q5 real output)
        assert (
            is_question_echo(
                "전기자동차 배터리 팩 열관리 장치에서 인접 셀 모듈 간 온도 차이가 기준치 12℃를 "
                "초과할 때 국부 냉각 제어부가 보조 냉각 유로의 개도를 확대한다.",
                "전기자동차 배터리 팩 열관리 장치에서 인접 셀 모듈 간 온도 차이가 얼마를 "
                "초과할 때 국부 냉각 제어부가 보조 냉각 유로의 개도를 확대하나요?",
            )
            is False
        )
        # H3-b interrogative-word echo still caught
        assert (
            is_question_echo(
                "분광 검출기와 종점 분석 제어부가 각각 무엇을 하고 "
                "최종적으로 누가 식각 종점을 판단한다.",
                "분광 검출기와 종점 분석 제어부가 각각 무엇을 하고 "
                "최종적으로 누가 식각 종점을 판단합니까?",
            )
            is True
        )

    def test_proxy_ip_canonicalization_ipv4_mapped_and_empty_trusted_cidrs(self):
        from starlette.requests import Request

        from claimtrace_api.demo.rate_limit import client_ip_from_request

        def _req(peer: str, xff: str | None = None) -> Request:
            headers = []
            if xff is not None:
                headers.append((b"x-forwarded-for", xff.encode("latin-1")))
            scope = {
                "type": "http",
                "method": "POST",
                "path": "/api/v1/grounded/answers",
                "headers": headers,
                "client": (peer, 12345),
            }
            return Request(scope)

        # IPv4-mapped IPv6 peer from Docker bridge is trusted and extracts real client IP.
        ip_mapped = client_ip_from_request(
            _req("::ffff:172.18.0.5", "100.120.84.61"),
            trusted_proxy_cidrs="127.0.0.1/32,172.16.0.0/12",
        )
        assert ip_mapped == "100.120.84.61"

        # Empty trusted_proxy_cidrs trusts NO proxy, not even localhost/testclient.
        assert (
            client_ip_from_request(
                _req("127.0.0.1", "203.0.113.9"),
                trusted_proxy_cidrs="",
            )
            == "127.0.0.1"
        )
        assert (
            client_ip_from_request(
                _req("testclient", "203.0.113.9"),
                trusted_proxy_cidrs="",
            )
            == "testclient"
        )

        # Tailnet peer (100.120.84.61) spoofing XFF is NOT trusted under default CIDRs.
        assert (
            client_ip_from_request(
                _req("100.120.84.61", "1.2.3.4"),
                trusted_proxy_cidrs="127.0.0.1/32,::1/128,172.16.0.0/12",
            )
            == "100.120.84.61"
        )

        # Malformed rightmost XFF hop falls back to peer IP instead of using garbage bucket key.
        assert (
            client_ip_from_request(
                _req("172.18.0.5", "100.120.84.61, not-an-ip"),
                trusted_proxy_cidrs="127.0.0.1/32,172.16.0.0/12",
            )
            == "172.18.0.5"
        )

    def test_llm_status_redacts_internal_diagnostics_in_demo_mode(self, tmp_path: object):
        from pathlib import Path

        from fastapi.testclient import TestClient

        from claimtrace_api.main import create_app

        assert isinstance(tmp_path, Path)
        app = create_app(
            Settings(
                database_url="postgresql+psycopg://unused:unused@localhost:5432/unused",
                storage_root=tmp_path,
                demo_mode=True,
                llm_provider="fake",
                embedding_provider="fake",
            )
        )
        with TestClient(app) as client:
            resp = client.get("/api/v1/llm/status")
            assert resp.status_code == 200
            body = resp.json()
            assert body["base_url"] is None
            assert body["transport"] == "redacted"
            assert body["model_version"] is None
            assert body["diagnostics_enabled"] is False
            assert body["detail"] == "Local LLM provider is ready."
            assert body["error_code"] is None


def provider_to_service(provider: FakeLLMProvider):
    from claimtrace_api.services.llm_generation import LLMGenerationService

    return LLMGenerationService(
        provider=provider,
        settings=Settings(
            database_url="postgresql+psycopg://unused:unused@localhost:5432/unused",
            llm_provider="fake",
            embedding_provider="fake",
        ),
    )
