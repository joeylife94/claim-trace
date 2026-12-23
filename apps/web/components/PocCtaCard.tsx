import Link from "next/link";

export function PocCtaCard({
  compact = false,
  title = "귀사의 사내 문서로 비공개 온프레미스 PoC 테스트하기",
  description = "공개 데모는 보안과 안정성을 위해 사전 탑재된 샘플 특허 문서만 열람·분석할 수 있습니다. 실제 특허·계약서·법무 검토서·사내 규정·기술 매뉴얼을 외부 상용 API 없이 사내 서버에서 검증하는 비공개 PoC 절차와 준비 조건을 확인해 보세요.",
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
            <li>로컬 모델 기반 · 외부 상용 API 비의존</li>
            <li>사내 서버 · 폐쇄망 배포 지원</li>
            <li>문서 수·기간 협의 가능 · NDA 지원</li>
            <li>특허 · 법무 · 계약서 · 사내 규정 · 기술 매뉴얼</li>
          </ul>
        </div>

        <div className="cta-action">
          <Link href="/poc" className="primary-button">
            비공개 PoC 안내 및 문의 →
          </Link>
        </div>
      </div>
    </section>
  );
}
