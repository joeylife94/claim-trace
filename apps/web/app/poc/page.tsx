import Link from "next/link";
import { EnterpriseAddonBadges } from "@/components/EnterpriseAddonBadges";
import { PocInquiryTemplate } from "@/components/PocInquiryTemplate";
import { isQaDisabled } from "@/lib/qa";

export const dynamic = "force-dynamic";

export default function PocPage() {
  return (
    <>
      <main className="main-wide">
        <p className="eyebrow">
          <Link href="/">ClaimTrace</Link> · 비공개 온프레미스 PoC 안내
        </p>
        <h1 className="document-title">ClaimTrace 사내 문서 비공개 PoC 안내</h1>
        <p className="tagline">
          공개 라이브 데모는 읽기 전용 샘플 특허 3건으로만 운영됩니다. 귀사의 실제 문서로 근거 위치
          정확도, 근거 부족 시 보류 동작, 수작업 대비 검토 시간 단축 효과를 검증하는 비공개 온프레미스
          PoC 절차와 준비 사항을 안내합니다. 아래 문서 수와 기간은 확정된 계약 조건이 아닌{" "}
          <strong>협의 가능한 초기 예시</strong>입니다.
        </p>

        <div className="poc-grid">
          <section className="panel" aria-labelledby="poc-inputs-heading">
            <div className="panel-header">
              <h2 id="poc-inputs-heading">1. 준비 자료 및 문서 형식</h2>
            </div>
            <ul className="poc-list">
              <li>
                <strong>문서 수 예시 (협의 가능):</strong> 대표 특허 명세서·계약서·사내 규정 등{" "}
                <strong>예시 5~20건</strong> (확정 기준이 아니며 검증 목적에 따라 소량·대량 모두 협의
                가능)
              </li>
              <li>
                <strong>지원 형식:</strong> 텍스트 선택·복사가 가능한 디지털 PDF (스캔 이미지 PDF는
                별도 OCR 파이프라인 협의)
              </li>
              <li>
                <strong>검증 질의 세트:</strong> 실무자가 정답을 이미 알고 있는 질문 10~15건 + 문서에
                없는 함정 질문 3~5건
              </li>
            </ul>
          </section>

          <section className="panel" aria-labelledby="poc-infra-heading">
            <div className="panel-header">
              <h2 id="poc-infra-heading">2. 고객사 설치 조건</h2>
            </div>
            <ul className="poc-list">
              <li>
                <strong>배포 방식:</strong> Docker Compose 기반 단일 Linux 서버 또는 사내 워크스테이션
                (PostgreSQL/pgvector + 로컬 임베딩 + 로컬 LLM)
              </li>
              <li>
                <strong>하드웨어 권장:</strong> 실무 속도(1~3초 응답)는 NVIDIA GPU 서버(예: 14B~32B
                로컬 모델) 권장, 소규모 기능 검증은 CPU 서버에서도 가능
              </li>
              <li>
                <strong>망분리/폐쇄망:</strong> 모델 가중치 사전 반입 시 런타임 외부 인터넷·상용 API
                호출 0건으로 동작
              </li>
            </ul>
          </section>

          <section className="panel" aria-labelledby="poc-security-heading">
            <div className="panel-header">
              <h2 id="poc-security-heading">3. 기밀 자료 처리 원칙</h2>
            </div>
            <ul className="poc-list">
              <li>
                <strong>외부 전송 차단:</strong> OpenAI 등 외부 상용 LLM API를 기본 경로로 사용하지
                않습니다.
              </li>
              <li>
                <strong>비로깅 원칙:</strong> 검색 질의, 프롬프트, 문서 원문 텍스트는 서버 로그에
                기록하지 않습니다.
              </li>
              <li>
                <strong>사전 협의:</strong> 필요 시 NDA 체결 후 진행하며, PoC 종료 시 검증용 볼륨과
                문서 원본은 즉시 파기합니다.
              </li>
            </ul>
          </section>

          <section className="panel" aria-labelledby="poc-criteria-heading">
            <div className="panel-header">
              <h2 id="poc-criteria-heading">4. 진행 일정 예시 및 검증 기준</h2>
            </div>
            <ul className="poc-list">
              <li>
                <strong>기간 예시 (협의 가능):</strong> 환경 구성 및 문서 적재 2~3일 + 실무자 블라인드
                대조 검증 1주 등 <strong>예시 1~2주</strong> (확정 계약 조건이 아니며, 문서 규모·보안
                심사·범위에 따라 기간과 견적을 별도 협의합니다)
              </li>
              <li>
                <strong>검증 지표 3가지:</strong> ① 인용 위치(페이지·문장 구간) 일치율, ② 문서에 없는
                질문 보류 정확도, ③ 기존 수작업 대비 1건당 원문 대조 소요 시간
              </li>
              <li>
                <strong>고지 사항:</strong> ClaimTrace는 원문 근거 대조 지원 도구이며, 법률 자문이나
                침해·무효·특허성 판단을 대체하지 않습니다.
              </li>
            </ul>
          </section>
        </div>

        <section className="panel demo-section" aria-labelledby="poc-addons-heading">
          <div className="panel-header">
            <h2 id="poc-addons-heading">도입 프로젝트 선택 확장 모듈</h2>
          </div>
          <p className="meta" style={{ marginTop: 0 }}>
            본 데모에 표시된{" "}
            {isQaDisabled() ? "청구항 검색·교차 비교" : "기본 검색·근거 Q&A·청구항 교차 비교"} 외에, 사내 구축 시 도메인
            워크플로우에 맞춰 아래 확장 모듈을 함께 구성할 수 있습니다.
          </p>
          <EnterpriseAddonBadges compact />
        </section>

        <div className="demo-section">
          <PocInquiryTemplate />
        </div>
      </main>
      <footer className="footer-wide">
        ClaimTrace 라이브 데모 · 비공개 온프레미스 PoC 안내 페이지입니다. 첫 상담 양식에는 기밀 문서를
        첨부하지 마시고, 문서 유형·건수·인프라 조건만 간단히 공유해 주세요.
      </footer>
    </>
  );
}
