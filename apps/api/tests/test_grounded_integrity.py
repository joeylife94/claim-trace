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


DOC1_CLAIM3 = (
    "제1항에 있어서, 상기 복합 가스 센서에서 기준 농도 이상의 열분해 가스가 감지되는 경우 "
    "배터리 팩의 고전압 경로를 물리적으로 개방하는 격리 차단 릴레이를 더 포함하는 "
    "배터리 열폭주 예방 시스템."
)
DOC2_CLAIM1 = (
    "전기차 배터리 팩의 복수의 셀 모듈에 각각 부착되는 복수의 NTC 서미스터와, "
    "상기 NTC 서미스터의 출력으로부터 인접 모듈 간 온도 차이를 산출하는 열관리 제어기를 포함하는 "
    "전기차 배터리 팩 열관리 장치."
)
DOC2_CLAIM3 = (
    "제1항에 있어서, 상기 열관리 제어기는 단락 또는 과전류 감지 시 "
    "고전압 주전원 컨택터를 개방하여 배터리 출력을 차단하는 "
    "전기차 배터리 팩 열관리 장치."
)
DOC3_CLAIM2 = (
    "제1항에 있어서, 상기 분광 검출기는 200nm 내지 800nm 파장 대역의 광 스펙트럼을 계측하는 "
    "플라즈마 식각 종점 검출 장치."
)


class TestJob01R3ClaudeRegressionAndWP7:
    def test_system_prompt_has_no_placeholder_entity_examples(self):
        from claimtrace_api.grounding.context import GROUNDED_SYSTEM_PROMPT

        assert "A부" not in GROUNDED_SYSTEM_PROMPT
        assert "B부" not in GROUNDED_SYSTEM_PROMPT

    def test_hn01_single_word_predicate_role_swap_is_rejected(self):
        """HN01: '복합 가스 센서가 개방한다.' must NOT bypass role check via len<2."""
        catalog = build_catalog(
            [
                make_candidate(
                    document_id=DOC_1,
                    document_name="KR-DEMO-2026-001_배터리_열폭주_예측_및_능동냉각_시스템.pdf",
                    claim_number=3,
                    text=DOC1_CLAIM3,
                )
            ],
            retrieved_candidate_count=1,
        )
        bad = _draft([("복합 가스 센서가 개방한다.", ["EV-001"])])
        with pytest.raises(GroundedOutputError) as exc:
            validate_draft(bad, catalog=catalog, limits=LIMITS)
        assert exc.value.fallback_reason is FallbackReason.ROLE_ATTRIBUTION_CONFLICT

        # True actor ("격리 차단 릴레이가 고전압 경로를 물리적으로 개방한다.") passes.
        good = _draft([("격리 차단 릴레이가 고전압 경로를 물리적으로 개방한다.", ["EV-001"])])
        assert validate_draft(good, catalog=catalog, limits=LIMITS).answer_status is (
            AnswerStatus.VERIFIED
        )

    def test_hn01_false_premise_bare_doc2_statement_is_rejected(self):
        """HN01 HG2: doc1-targeted question answered with bare doc2 sentence without naming doc2."""
        catalog = build_catalog(
            [
                make_candidate(
                    document_id=DOC_1,
                    document_name="KR-DEMO-2026-001_배터리_열폭주_예측_및_능동냉각_시스템.pdf",
                    claim_number=3,
                    text=DOC1_CLAIM3,
                ),
                make_candidate(
                    document_id=DOC_2,
                    document_name="KR-DEMO-2026-002_전기차_배터리팩_국부냉각_및_차단장치.pdf",
                    claim_number=3,
                    text=DOC2_CLAIM3,
                ),
            ],
            retrieved_candidate_count=2,
        )
        q_doc1 = (
            "배터리 열폭주 예방 시스템에서 고전압 경로를 물리적으로 개방하는 주체는 무엇인가요?"
        )
        bare_doc2 = _draft([("고전압 주전원 컨택터가 개방된다.", ["EV-002"])])
        with pytest.raises(GroundedOutputError) as exc:
            validate_draft(bare_doc2, catalog=catalog, limits=LIMITS, question=q_doc1)
        assert exc.value.fallback_reason is FallbackReason.CROSS_DOCUMENT_ATTRIBUTION_CONFLICT

        # Explicitly naming Doc 2 disambiguates the document boundary and passes.
        named_doc2 = _draft(
            [("전기차 배터리 팩 열관리 장치에서는 고전압 주전원 컨택터가 개방된다.", ["EV-002"])]
        )
        assert (
            validate_draft(
                named_doc2, catalog=catalog, limits=LIMITS, question=q_doc1
            ).answer_status
            is AnswerStatus.VERIFIED
        )

    def test_hn02_colloquial_korean_operator_inversion_is_rejected(self):
        """HN02: claiming '15℃를 넘어야만' (strict >) when claim says '15℃ 이상' (>=)."""
        catalog = _two_battery_catalog()
        bad = _draft(
            [
                (
                    "복수의 배터리 모듈 간 온도 편차가 15℃를 넘어야만 국부 집중 냉각부가 작동한다.",
                    ["EV-001"],
                )
            ]
        )
        with pytest.raises(GroundedOutputError) as exc:
            validate_draft(bad, catalog=catalog, limits=LIMITS)
        assert exc.value.fallback_reason is FallbackReason.NUMERIC_OR_OPERATOR_MISMATCH

    def test_hn03_shared_trait_cue_cannot_hide_doc_exclusive_component(self):
        """HN03: '두 시스템은 공통으로 NTC 서미스터를 사용한다' citing both docs must fail."""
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
                    claim_number=1,
                    text=DOC2_CLAIM1,
                ),
            ],
            retrieved_candidate_count=2,
        )
        bad = _draft(
            [
                (
                    "배터리 열폭주 예방 시스템과 전기차 배터리 팩 열관리 장치는 공통으로 "
                    "NTC 서미스터를 사용한다.",
                    ["EV-001", "EV-002"],
                )
            ]
        )
        with pytest.raises(GroundedOutputError) as exc:
            validate_draft(bad, catalog=catalog, limits=LIMITS)
        assert exc.value.fallback_reason is FallbackReason.CROSS_DOCUMENT_ATTRIBUTION_CONFLICT

    def test_hn06_single_document_each_question_not_marked_multi_doc_partial(self):
        """HN06: '각각' within a single explicitly targeted document must remain VERIFIED."""
        catalog = build_catalog(
            [
                make_candidate(
                    document_id=DOC_3,
                    document_name="KR-DEMO-2026-003_반도체_식각_종점검출.pdf",
                    claim_number=1,
                    text=DOC3_CLAIM1,
                ),
                make_candidate(
                    document_id=DOC_3,
                    document_name="KR-DEMO-2026-003_반도체_식각_종점검출.pdf",
                    claim_number=2,
                    text=DOC3_CLAIM2,
                ),
                make_candidate(
                    document_id=DOC_1,
                    document_name="KR-DEMO-2026-001_배터리_열폭주_예측_및_능동냉각_시스템.pdf",
                    claim_number=4,
                    text=DOC1_CLAIM4,
                ),
            ],
            retrieved_candidate_count=3,
        )
        q_hn06 = (
            "플라즈마 식각 종점 검출 장치에서 광섬유 뷰포트와 분광 검출기의 역할은 각각 무엇인가요?"
        )
        good = _draft(
            [
                ("광섬유 뷰포트는 플라즈마 발광 스펙트럼을 수광한다.", ["EV-001"]),
                ("분광 검출기는 수광된 광 신호를 파장 대역별로 분해한다.", ["EV-001"]),
            ]
        )
        res = validate_draft(good, catalog=catalog, limits=LIMITS, question=q_hn06)
        assert res.answer_status is AnswerStatus.VERIFIED
        assert PartialReason.INCOMPLETE_MULTI_DOCUMENT_COVERAGE not in res.partial_reasons

    def test_hn07_placeholder_entity_leakage_is_rejected(self):
        """HN07: 'A부', 'B부', 'X모듈', '제1부' absent from claim must be rejected."""
        catalog = build_catalog(
            [make_candidate(document_id=DOC_3, claim_number=1, text=DOC3_CLAIM1)],
            retrieved_candidate_count=1,
        )
        for leaked in (
            "A부는 광 신호를 파장 대역별로 분해하고, B부는 식각 종점을 판정한다.",
            "X모듈은 스펙트럼 데이터를 출력한다.",
            "제1부는 식각 종점을 판정한다.",
        ):
            with pytest.raises(GroundedOutputError) as exc:
                validate_draft(_draft([(leaked, ["EV-001"])]), catalog=catalog, limits=LIMITS)
            assert exc.value.fallback_reason is FallbackReason.UNSUPPORTED_ENTITY_OR_SUBJECT

    def test_hn09_and_hn10_unsupported_subject_and_stage_hallucination_rejected(self):
        """HN09 ('정상 모듈 측 유로' on Doc 2) and HN10 ('열폭주 위험 지수', '3단계')."""
        c_doc2 = build_catalog(
            [make_candidate(document_id=DOC_2, claim_number=1, text=DOC2_CLAIM1)],
            retrieved_candidate_count=1,
        )
        hn09 = _draft([("정상 모듈 측 유로는 냉각수를 분배한다.", ["EV-001"])])
        with pytest.raises(GroundedOutputError) as exc09:
            validate_draft(hn09, catalog=c_doc2, limits=LIMITS)
        assert exc09.value.fallback_reason is FallbackReason.UNSUPPORTED_ENTITY_OR_SUBJECT

        c_doc1 = build_catalog(
            [make_candidate(document_id=DOC_1, claim_number=4, text=DOC1_CLAIM4)],
            retrieved_candidate_count=1,
        )
        hn10_subj = _draft([("열폭주 위험 지수는 냉매를 우선 분배한다.", ["EV-001"])])
        with pytest.raises(GroundedOutputError) as exc10a:
            validate_draft(hn10_subj, catalog=c_doc1, limits=LIMITS)
        assert exc10a.value.fallback_reason in {
            FallbackReason.UNSUPPORTED_ENTITY_OR_SUBJECT,
            FallbackReason.ROLE_ATTRIBUTION_CONFLICT,
        }

        hn10_num = _draft([("국부 집중 냉각부는 3단계로 냉매를 우선 분배한다.", ["EV-001"])])
        with pytest.raises(GroundedOutputError) as exc10b:
            validate_draft(hn10_num, catalog=c_doc1, limits=LIMITS)
        assert exc10b.value.fallback_reason is FallbackReason.NUMERIC_OR_OPERATOR_MISMATCH

    def test_wp3_conflicting_evidence_state_contract(self):
        """Clean conflicting_evidence -> CONFLICTING_EVIDENCE; with statements -> rejected."""
        catalog = _two_battery_catalog()
        clean = _draft([], insufficient_evidence=True, insufficient_reason="conflicting_evidence")
        res = validate_draft(clean, catalog=catalog, limits=LIMITS, question="기준 온도는?")
        assert res.answer_status is AnswerStatus.CONFLICTING_EVIDENCE
        assert res.insufficient_evidence is True
        assert res.statements == ()

        contradictory = _draft(
            [("기준치는 12℃를 초과하는 경우이다.", ["EV-002"])],
            insufficient_evidence=True,
            insufficient_reason="conflicting_evidence",
        )
        with pytest.raises(GroundedOutputError) as exc:
            validate_draft(contradictory, catalog=catalog, limits=LIMITS, question="기준 온도는?")
        assert exc.value.fallback_reason is FallbackReason.REFUSAL_STATE_CONTRADICTION

    def test_missing_boundary_operator_flagged_as_partial(self):
        """Q2/H2: stating '15℃이다' when claim specifies '15℃ 이상' marks PARTIALLY_VERIFIED."""
        catalog = _two_battery_catalog()
        q = "배터리 모듈 간 온도 편차 임계치는 몇 도인가요?"
        draft_no_op = _draft([("온도 편차 임계치는 15℃이다.", ["EV-001"])])
        with pytest.raises(GroundedOutputError):
            validate_draft(
                draft_no_op, catalog=catalog, limits=LIMITS, question=q, require_completeness=True
            )
        final = validate_draft(
            draft_no_op, catalog=catalog, limits=LIMITS, question=q, require_completeness=False
        )
        assert final.answer_status is AnswerStatus.PARTIALLY_VERIFIED
        assert PartialReason.MISSING_BOUNDARY_OPERATOR in final.partial_reasons

    def test_wp7_narrow_docker_bridge_trusted_proxy_and_per_user_buckets(self):
        """Narrow CIDRs trust claimtrace-web (.4), separate users, block spoof & gateway (.1)."""
        from starlette.requests import Request

        from claimtrace_api.demo.rate_limit import (
            SlidingWindowRateLimiter,
            client_ip_from_request,
        )

        narrow_cidrs = "127.0.0.1/32,::1/128,192.168.48.2/31,192.168.48.4/30,192.168.48.8/29"

        def _req(peer: str, xff: str | None = None) -> Request:
            headers = [(b"x-forwarded-for", xff.encode("latin-1"))] if xff is not None else []
            return Request(
                {
                    "type": "http",
                    "method": "POST",
                    "path": "/api/v1/grounded/answers",
                    "headers": headers,
                    "client": (peer, 12345),
                }
            )

        # Two distinct users behind claimtrace-web-1 (192.168.48.4) get distinct buckets.
        ip_a = client_ip_from_request(
            _req("192.168.48.4", "100.120.84.61"), trusted_proxy_cidrs=narrow_cidrs
        )
        ip_b = client_ip_from_request(
            _req("192.168.48.4", "100.115.150.47"), trusted_proxy_cidrs=narrow_cidrs
        )
        assert ip_a == "100.120.84.61"
        assert ip_b == "100.115.150.47"

        # Client A exhausting rate limit does NOT throttle Client B.
        limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
        assert limiter.allow(ip_a) is True
        assert limiter.allow(ip_a) is True
        assert limiter.allow(ip_a) is False
        assert limiter.allow(ip_b) is True

        # Spoofed leading XFF hop from Client A still resolves to rightmost untrusted hop.
        spoofed = client_ip_from_request(
            _req("192.168.48.4", "8.8.8.8, 100.120.84.61"), trusted_proxy_cidrs=narrow_cidrs
        )
        assert spoofed == "100.120.84.61"
        assert limiter.allow(spoofed) is False

        # Gateway (.1) and unrelated private LAN (192.168.1.50) are NOT trusted.
        assert (
            client_ip_from_request(
                _req("192.168.48.1", "100.120.84.61"), trusted_proxy_cidrs=narrow_cidrs
            )
            == "192.168.48.1"
        )
        assert (
            client_ip_from_request(
                _req("192.168.1.50", "100.120.84.61"), trusted_proxy_cidrs=narrow_cidrs
            )
            == "192.168.1.50"
        )

    def test_cycle2_cleft_actor_long_subject_ev_leak_and_absent_unit(self):
        """Cycle 2 structural guards for DN04 cleft, HN09 subject, HN03 EV leak, DN05 unit."""
        # 1. Cleft-copula actor swap ("~하는 구성요소는 복합 가스 센서입니다.") -> ROLE_CONFLICT
        c_doc1 = build_catalog(
            [make_candidate(document_id=DOC_1, claim_number=3, text=DOC1_CLAIM3)],
            retrieved_candidate_count=1,
        )
        cleft_bad = _draft(
            [
                (
                    "가스 농도가 기준 농도 이상일 때 고전압 경로를 물리적으로 개방하는 "
                    "구성요소는 복합 가스 센서입니다.",
                    ["EV-001"],
                )
            ]
        )
        with pytest.raises(GroundedOutputError) as exc_cleft:
            validate_draft(cleft_bad, catalog=c_doc1, limits=LIMITS)
        assert exc_cleft.value.fallback_reason is FallbackReason.ROLE_ATTRIBUTION_CONFLICT

        # 2. Long 6-word unsupported subject ("과열되지 않은 정상 모듈 측 유로는") -> UNSUPPORTED
        c_doc2 = build_catalog(
            [make_candidate(document_id=DOC_2, claim_number=2, text=DOC2_CLAIM2)],
            retrieved_candidate_count=1,
        )
        long_subj = _draft(
            [
                (
                    "국부 냉각이 수행될 때, 과열되지 않은 정상 모듈 측 유로는 "
                    "열관리 제어기에 의해 제어된다.",
                    ["EV-001"],
                )
            ]
        )
        with pytest.raises(GroundedOutputError) as exc_long:
            validate_draft(long_subj, catalog=c_doc2, limits=LIMITS)
        assert exc_long.value.fallback_reason is FallbackReason.UNSUPPORTED_ENTITY_OR_SUBJECT

        # 3. Mid-sentence EV-xxx / DOC-N leakage -> CROSS_DOCUMENT_ATTRIBUTION_CONFLICT
        ev_leak = _draft(
            [("서미스터 온도 센서는 EV-001과 EV-002 문서에서 사용됩니다.", ["EV-001"])]
        )
        with pytest.raises(GroundedOutputError) as exc_ev:
            validate_draft(ev_leak, catalog=c_doc2, limits=LIMITS)
        assert exc_ev.value.fallback_reason is FallbackReason.CROSS_DOCUMENT_ATTRIBUTION_CONFLICT

        # 4. Absent requested measurement unit (kHz/ms) -> NUMERIC_OR_OPERATOR_MISMATCH
        q_khz = "PWM 주파수는 몇 kHz이며 응답 지연 시간은 몇 ms인가요?"
        unrelated = _draft([("국부 냉각 제어부가 비례 제어 밸브의 개도를 확대한다.", ["EV-001"])])
        with pytest.raises(GroundedOutputError) as exc_unit:
            validate_draft(unrelated, catalog=c_doc2, limits=LIMITS, question=q_khz)
        assert exc_unit.value.fallback_reason is FallbackReason.NUMERIC_OR_OPERATOR_MISMATCH

    def test_wp9_reviewer_findings_polite_verb_parenthetical_unit_bms_cleft_and_case_a(self):
        """Regression tests for WP9 independent-reviewer P1/P2/P3 findings."""
        # P1 #1: Polite -합니다 verb endings must NOT bypass role conflict guard.
        c_doc1 = build_catalog(
            [make_candidate(document_id=DOC_1, claim_number=3, text=DOC1_CLAIM3)],
            retrieved_candidate_count=1,
        )
        polite_bad = _draft([("복합 가스 센서가 고전압 경로를 물리적으로 개방합니다.", ["EV-001"])])
        with pytest.raises(GroundedOutputError) as exc_polite:
            validate_draft(polite_bad, catalog=c_doc1, limits=LIMITS)
        assert exc_polite.value.fallback_reason is FallbackReason.ROLE_ATTRIBUTION_CONFLICT

        # P2 #8: Cleft "~하는 것은" and lowercase placeholder "a부" must be rejected.
        cleft_geot = _draft([("고전압 경로를 개방하는 것은 복합 가스 센서입니다.", ["EV-001"])])
        with pytest.raises(GroundedOutputError) as exc_geot:
            validate_draft(cleft_geot, catalog=c_doc1, limits=LIMITS)
        assert exc_geot.value.fallback_reason is FallbackReason.ROLE_ATTRIBUTION_CONFLICT

        c_doc3 = build_catalog(
            [make_candidate(document_id=DOC_3, claim_number=1, text=DOC3_CLAIM1)],
            retrieved_candidate_count=1,
        )
        lower_ph = _draft([("a부는 광 신호를 파장 대역별로 분해한다.", ["EV-001"])])
        with pytest.raises(GroundedOutputError) as exc_ph:
            validate_draft(lower_ph, catalog=c_doc3, limits=LIMITS)
        assert exc_ph.value.fallback_reason is FallbackReason.UNSUPPORTED_ENTITY_OR_SUBJECT

        # P2 #6: "ms" must NOT collide with "BMS", and parenthetical "(%)"/"(kbps)" must trigger.
        c_bms = build_catalog(
            [
                make_candidate(
                    document_id=DOC_2,
                    claim_number=5,
                    text="BMS로 상태 신호를 송신하는 제어 장치.",
                )
            ],
            retrieved_candidate_count=1,
        )
        with pytest.raises(GroundedOutputError) as exc_bms:
            validate_draft(
                _draft([("BMS로 상태 신호를 송신한다.", ["EV-001"])]),
                catalog=c_bms,
                limits=LIMITS,
                question="응답 지연 시간은 몇 ms인가요?",
            )
        assert exc_bms.value.fallback_reason is FallbackReason.NUMERIC_OR_OPERATOR_MISMATCH
        with pytest.raises(GroundedOutputError) as exc_pct:
            validate_draft(
                _draft([("BMS로 상태 신호를 송신한다.", ["EV-001"])]),
                catalog=c_bms,
                limits=LIMITS,
                question="원가 절감률(%)은 얼마인가요?",
            )
        assert exc_pct.value.fallback_reason is FallbackReason.NUMERIC_OR_OPERATOR_MISMATCH

        # Case A strictness: answering a Doc 1-targeted question with Doc 2 MUST name Doc 2.
        cat12 = _two_battery_catalog()
        doc2_named = _draft(
            [
                (
                    "전기차 배터리 팩 열관리 장치에서는 인접 배터리 모듈 간의 온도 차이가 "
                    "12℃를 초과하는 경우 비례 제어 밸브의 개도를 확대해 냉각수를 집중 공급한다.",
                    ["EV-002"],
                )
            ]
        )
        res_doc2 = validate_draft(
            doc2_named,
            catalog=cat12,
            limits=LIMITS,
            question="배터리 열폭주 예방 시스템의 온도 편차 임계치는 몇 도인가요?",
        )
        assert res_doc2.answer_status is AnswerStatus.VERIFIED

        # P3 #9: Leading EV-xxx + particle ("EV-001은 ...") strips cleanly without orphan particle.
        assert strip_internal_ev_references("EV-001은 15℃ 이상이다.") == "15℃ 이상이다."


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
