/**
 * Non-interactive Enterprise Add-on roadmap badges (V1-04 / V1-05).
 *
 * Strictly visual extensibility markers only — no V1-04 decomposition or
 * V1-05 review persistence logic is executed in V1-DEMO.
 */
export function EnterpriseAddonBadges({ compact = false }: { compact?: boolean }) {
  return (
    <div
      className={compact ? "addon-strip addon-strip-compact" : "addon-strip"}
      aria-label="엔터프라이즈 확장 기능"
    >
      <span
        className="addon-badge"
        aria-disabled="true"
        title="맞춤형 온프레미스 구축 시 제공되는 확장 기능입니다."
      >
        <span className="addon-tag">Enterprise Add-on</span>
        <span>청구항 구성요소 자동 분해</span>
      </span>
      <span
        className="addon-badge"
        aria-disabled="true"
        title="맞춤형 온프레미스 구축 시 제공되는 확장 기능입니다."
      >
        <span className="addon-tag">Enterprise Add-on</span>
        <span>검토자 승인 · 이력 영속 관리</span>
      </span>
    </div>
  );
}
