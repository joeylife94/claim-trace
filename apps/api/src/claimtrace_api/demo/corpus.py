"""Deterministic synthetic Korean patent corpus for V1-DEMO.

Generates multi-page Korean patent specification PDFs with embedded CJK text
layers so the entire ingestion -> claim parsing -> indexing -> retrieval ->
grounded Q&A -> comparison pipeline runs end-to-end without committing any
third-party or copyrighted PDF binaries to the repository.

To replace these synthetic documents with real KIPRIS public patent PDFs, place
the target PDFs in a local folder and run ``scripts/seed_demo.py --pdf-dir``.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

import pymupdf

_PDF_TRAILER_ID_RE = re.compile(rb"/ID\[.*?\](?=>>\s*startxref)", re.DOTALL)


@dataclass(frozen=True, slots=True)
class DemoPatentSpec:
    """One synthetic Korean patent specification used in the live demo."""

    key: str
    filename: str
    title: str
    role: str
    summary: str
    pages: tuple[str, ...]


TARGET_BATTERY_PATENT = DemoPatentSpec(
    key="target_battery",
    filename="KR-DEMO-2026-001_배터리_열폭주_예측_및_능동냉각_시스템.pdf",
    title="이차전지 배터리 팩의 열폭주 조기 예측 및 다중 유로 능동 냉각 제어 시스템",
    role="target",
    summary=(
        "온도 센서 어레이, 전압·전류 계측부, 복합 가스(CO/H2) 감지 격리 릴레이 및 "
        "다중 유로 냉각 밸브 PWM·국부 집중 냉각을 포함한 기준 특허 샘플 (3페이지, 6항)."
    ),
    pages=(
        """【발명의 명칭】
이차전지 배터리 팩의 열폭주 조기 예측 및 다중 유로 능동 냉각 제어 시스템

【기술분야】
본 발명은 전기자동차 및 에너지저장장치(ESS)용 배터리 팩의 열관리 기술에 관한 것으로,
셀 단위의 이상 발열 및 내부 가스를 조기에 감지하여
국부 냉각과 전기적 격리 차단을 연계 수행하는 시스템에 관한 것이다.

【배경기술】
대용량 리튬이온 배터리 팩은 고율 충방전 또는 내부 단락 시 특정 셀의 온도가
급격히 상승하여 인접 셀로 열폭주가 전이되는 위험이 있다.
종래의 단일 유로 냉각 방식은 전체 모듈을 균일하게 냉각할 뿐,
이상 셀에 냉매를 집중 공급하거나 가스 발생 시 즉각 격리하는 데 한계가 있었다.

【청구범위】
【청구항 1】
복수의 배터리 모듈 각각에 배치되어 셀 표면 온도를 실시간 측정하는 온도 센서 어레이와,
각 배터리 모듈의 단자 전압 및 충방전 전류를 측정하는 전기 계측부와,
상기 온도 센서 어레이 및 전기 계측부의 측정값을 기반으로
열폭주 위험 지수를 산출하는 이상 발열 예측 제어부와,
상기 이상 발열 예측 제어부의 지령에 따라 복수의 분기 유로로
냉매 유량을 개별 조절하는 다중 유로 냉각 밸브 구동부를 포함하는
배터리 열폭주 예방 시스템.

【청구항 2】
제1항에 있어서, 상기 다중 유로 냉각 밸브 구동부는
상기 열폭주 위험 지수의 등급에 따라 냉각 펌프의 회전수 및 밸브 개도를
펄스폭변조(PWM) 신호로 가변 제어하는 것을 특징으로 하는
배터리 열폭주 예방 시스템.

【청구항 3】
제1항에 있어서, 배터리 팩 하우징 내부에 설치되어
일산화탄소(CO) 및 수소(H2) 가스를 검출하는 복합 가스 센서와,
""",
        """상기 복합 가스 센서에서 기준 농도 이상의 오프가스가 감지되는 경우
해당 배터리 모듈의 고전압 경로를 물리적으로 개방하는 격리 차단 릴레이를
더 포함하는 것을 특징으로 하는 배터리 열폭주 예방 시스템.

【청구항 4】
제1항 또는 제2항에 있어서, 상기 이상 발열 예측 제어부는
복수의 배터리 모듈 간 온도 편차가 임계치 15℃ 이상으로 측정되는 경우
정상 모듈 측 유로를 축소하고 과열 모듈 측 유로의 밸브 개도를 최대로 확장하여
냉매를 우선 분배하는 국부 집중 냉각부를 더 포함하는 것을 특징으로 하는
배터리 열폭주 예방 시스템.

【청구항 5】
제1항 내지 제3항 중 어느 한 항에 있어서,
상기 열폭주 위험 지수 및 격리 차단 이력을 암호화된 패킷으로 변환하여
원격 관제 서버에 실시간 송신하는 보안 통신 모듈을 더 포함하는
배터리 열폭주 예방 시스템.

【청구항 6】
배터리 팩의 온도 센서 어레이와 복합 가스 센서로부터
상태 신호를 주기적으로 수집하는 단계와,
수집된 신호로부터 모듈별 온도 상승률과 가스 농도를 연산하여
이상 발열 여부를 판정하는 단계와,
이상 발열 판정 시 과열 모듈로 냉매를 우선 공급하는 다중 유로 냉각 밸브를 구동하고
기준 가스 농도 초과 시 격리 차단 릴레이를 순차 작동시키는 단계를 포함하는
배터리 열폭주 예방 제어 방법.
""",
        """【요약서】
【요약】
본 발명은 복수의 배터리 모듈의 온도·전압·전류 및 내부 오프가스(CO/H2)를 통합 감시하고,
열폭주 위험 지수 및 모듈 간 온도 편차(15℃ 이상)에 따라
다중 유로 냉각 밸브를 PWM 및 국부 집중 방식으로 제어하며,
가스 감지 시 격리 차단 릴레이로 고전압 경로를 차단하는 시스템에 관한 것이다.

【부호의 설명】
100: 배터리 팩 하우징
110: 온도 센서 어레이
120: 전기 계측부
130: 이상 발열 예측 제어부
140: 다중 유로 냉각 밸브 구동부
150: 복합 가스 센서
160: 격리 차단 릴레이
""",
    ),
)


REFERENCE_BATTERY_PATENT = DemoPatentSpec(
    key="reference_battery",
    filename="KR-DEMO-2026-002_전기차_배터리팩_국부냉각_및_차단장치.pdf",
    title="전기자동차 배터리 팩의 모듈별 비례 밸브 국부 냉각 및 비상 차단 장치",
    role="reference",
    summary=(
        "서미스터 온도 센서, 비례 제어 밸브, 12℃ 편차 기반 국부 냉각, 복합 가스(CO/H2) "
        "비상 컨택터 차단 및 CAN BMS 진단 인터페이스를 포함한 유사 기술 참조 특허 (2p, 5항)."
    ),
    pages=(
        """【발명의 명칭】
전기자동차 배터리 팩의 모듈별 비례 밸브 국부 냉각 및 비상 차단 장치

【기술분야】
본 발명은 전기자동차용 고전압 배터리 팩의 냉각수 분배 제어 및
이상 가스 발생 시 주전원 차단 장치에 관한 것이다.

【청구범위】
【청구항 1】
복수의 배터리 모듈에 각각 부착되는 서미스터 온도 센서와,
각 배터리 모듈로 분기되어 냉각수를 공급하는 분기 냉각 유로 및
각 분기 유로에 설치되는 비례 제어 밸브와,
상기 서미스터 온도 센서의 출력 신호에 따라 상기 비례 제어 밸브의 개도를
개별 제어하는 열관리 제어기를 포함하는 전기차 배터리 팩 열관리 장치.

【청구항 2】
제1항에 있어서, 상기 열관리 제어기는 인접 배터리 모듈 간의 온도 차이가
기준치 12℃를 초과하는 경우 과열된 모듈에 연결된 비례 제어 밸브의 개도를 확대하여
냉각수를 집중 공급하는 국부 냉각 제어부를 포함하는
전기차 배터리 팩 열관리 장치.

【청구항 3】
제1항에 있어서, 배터리 팩 내부 공간의 일산화탄소 및 수소 가스 농도를
계측하는 복합 가스 감지기와,
계측된 가스 농도가 설정값을 초과할 때 고전압 주전원 컨택터를 개방하여
전류 흐름을 차단하는 비상 차단 회로를 더 포함하는
전기차 배터리 팩 열관리 장치.
""",
        """【청구항 4】
제1항 또는 제2항에 있어서, 냉각수 순환 펌프의 회전 속도를
듀티비(PWM) 제어 신호로 가변 구동하여 평상시 냉각 소비 전력을 저감하는
펌프 구동부를 더 포함하는 전기차 배터리 팩 열관리 장치.

【청구항 5】
제1항 내지 제3항 중 어느 한 항에 있어서, 차량용 CAN 통신 버스를 통해
모듈별 온도 및 비상 차단 상태 코드를 상위 배터리 관리 시스템(BMS)에 보고하는
진단 인터페이스를 더 포함하는 전기차 배터리 팩 열관리 장치.

【요약서】
【요약】
본 발명은 전기차 배터리 팩의 각 모듈에 분기 냉각 유로와 비례 제어 밸브를 배치하고,
모듈 간 12℃ 초과 온도 편차 시 과열 모듈에 냉각수를 집중 공급하며,
일산화탄소·수소 가스 감지 시 고전압 주전원 컨택터를 개방하는 장치에 관한 것이다.
""",
    ),
)


REFERENCE_SEMICONDUCTOR_PATENT = DemoPatentSpec(
    key="reference_semiconductor",
    filename="KR-DEMO-2026-003_반도체_웨이퍼_플라즈마_식각_종점검출_장치.pdf",
    title="광학 방출 분광 기반 반도체 웨이퍼 플라즈마 식각 종점 검출 장치",
    role="contrast",
    summary=(
        "배터리 도메인과 무관한 반도체 웨이퍼 플라즈마 식각 종점 검출(OES) 대조용 특허 샘플 "
        "(2페이지, 3항) — 검색 범위 분리 및 무관 문서 필터링 검증용."
    ),
    pages=(
        """【발명의 명칭】
광학 방출 분광 기반 반도체 웨이퍼 플라즈마 식각 종점 검출 장치

【기술분야】
본 발명은 반도체 제조 공정 중 건식 플라즈마 식각 챔버의
식각 종점(End-Point)을 광학 스펙트럼 분석으로 검출하는 장치에 관한 것이다.

【청구범위】
【청구항 1】
식각 공정 챔버 내부의 플라즈마 발광 스펙트럼을 수광하는 광섬유 뷰포트와,
수광된 광 신호를 파장 대역별로 분해하여 세기 시계열 데이터를 출력하는 분광 검출기와,
특정 반응 부산물 파장의 세기 변화율이 설정 기울기 이하로 수렴하는 시점을
식각 종점으로 판정하는 종점 분석 제어부를 포함하는
플라즈마 식각 종점 검출 장치.

【청구항 2】
제1항에 있어서, 상기 종점 분석 제어부는 공정 가스의 유량 변동에 의한
배경 노이즈를 제거하기 위해 다중 파장 비율 정규화 필터를 적용하는 것을 특징으로 하는
플라즈마 식각 종점 검출 장치.
""",
        """【청구항 3】
제1항 또는 제2항에 있어서, 상기 광섬유 뷰포트의 윈도우 오염도를 주기적으로 측정하여
투과율 저하 보상 계수를 산출하는 광학 보정 모듈을 더 포함하는
플라즈마 식각 종점 검출 장치.

【요약서】
【요약】
본 발명은 반도체 웨이퍼 플라즈마 식각 공정에서 광섬유 뷰포트와 분광 검출기를 이용해
반응 부산물 파장의 시계열 변화로부터 식각 종점을 판정하고
윈도우 오염을 보정하는 장치에 관한 것이다.
""",
    ),
)


DEMO_PATENTS: tuple[DemoPatentSpec, ...] = (
    TARGET_BATTERY_PATENT,
    REFERENCE_BATTERY_PATENT,
    REFERENCE_SEMICONDUCTOR_PATENT,
)

DEMO_PATENTS_BY_KEY: dict[str, DemoPatentSpec] = {spec.key: spec for spec in DEMO_PATENTS}


def build_demo_pdf(spec: DemoPatentSpec) -> bytes:
    """Build a deterministic digital Korean PDF for ``spec``.

    Timestamps and producer metadata are pinned and the PDF trailer ``/ID``
    pair is replaced with a fixed-width deterministic digest so repeated seed
    runs produce identical SHA-256 hashes and remain idempotent.
    """
    document = pymupdf.open()
    try:
        for body in spec.pages:
            page = document.new_page(width=595, height=842)
            writer = pymupdf.TextWriter(page.rect)
            font = pymupdf.Font("cjk")
            y = 56.0
            for raw_line in body.splitlines():
                line = raw_line.strip()
                if not line:
                    y += 8.0
                    continue
                for chunk in _wrap_line(line, max_chars=44):
                    if y > 790.0:
                        break
                    writer.append((52.0, y), chunk, font=font, fontsize=10.5)
                    y += 15.0
            writer.write_text(page)
        document.set_metadata(
            {
                "title": spec.title,
                "author": "ClaimTrace Demo Corpus",
                "creator": "ClaimTrace Demo Builder",
                "producer": "ClaimTrace Demo Builder",
                "creationDate": "D:20260101000000Z",
                "modDate": "D:20260101000000Z",
            }
        )
        raw = document.tobytes(garbage=3, deflate=True, use_objstms=False)
        fixed_id = hashlib.md5(spec.key.encode("utf-8"), usedforsecurity=False).hexdigest().upper()
        replacement = f"/ID[<{fixed_id}><{fixed_id}>]".encode("ascii")
        return _PDF_TRAILER_ID_RE.sub(replacement, raw)
    finally:
        document.close()


def _wrap_line(text: str, *, max_chars: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    chunks: list[str] = []
    remaining = text
    while len(remaining) > max_chars:
        split_at = remaining.rfind(" ", 0, max_chars + 1)
        if split_at < max_chars // 2:
            split_at = max_chars
        chunks.append(remaining[:split_at].rstrip())
        remaining = remaining[split_at:].lstrip()
    if remaining:
        chunks.append(remaining)
    return chunks
