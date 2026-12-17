import { CONTACT_URL } from "@/lib/demo";

export function PocCtaCard({
  compact = false,
  title = "귀사의 사내 문서로 비공개 온프레미스 PoC 테스트하기",
  description = "공개 데모는 보안과 안정성을 위해 사전 탑재된 특허 문서만 열람·분석할 수 있습니다. 실제 특허·계약서·법무 검토서·사내 규정·기술 매뉴얼을 외부 유출 없이 사내 서버(폐쇄망)에서 검증하는 맞춤형 PoC를 지원합니다.",
}: {
  compact?: boolean;
  title?: string;
  description?: string;
}) {
  return (
    <section
      className={compact ? "panel cta-card cta-card-compact" : "panel cta-card"}
      aria-labelledby="poc-cta-heading"
    >
      <div className="cta-card-body">
        <div>
          <p className="cta-eyebrow">PRIVATE ON-PREMISE POC</p>
          <h2 id="poc-cta-heading" className="cta-title">
            {title}
          </h2>
          <p className="cta-description">{description}</p>
          <ul className="cta-chips" aria-label="적용 가능 문서 및 강점">
            <li>외부 API 데이터 유출 0%</li>
            <li>사내 서버·폐쇄망 배포</li>
            <li>특허 · 법무 · 계약서 · 사내 규정 · 기술 매뉴얼</li>
          </ul>
        </div>

        <div className="cta-action">
          <a
            href={CONTACT_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="primary-button"
          >
            비공개 PoC / 구축 문의 →
          </a>
        </div>
      </div>
    </section>
  );
}
