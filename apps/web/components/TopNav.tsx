import Link from "next/link";
import { IS_DEMO_MODE } from "@/lib/demo";

export function TopNav({
  demoMode = IS_DEMO_MODE,
  qaDisabled = false,
}: {
  demoMode?: boolean;
  qaDisabled?: boolean;
}) {
  return (
    <header className="top-nav">
      <div className="top-nav-inner">
        <Link href="/" className="brand">
          <span className="brand-mark" aria-hidden="true">
            CT
          </span>
          <span className="brand-name">ClaimTrace</span>
          {demoMode && <span className="demo-pill">LIVE DEMO</span>}
        </Link>

        <nav className="top-nav-links" aria-label="주요 메뉴">
          <Link href="/">{demoMode ? "체험 홈" : "홈"}</Link>
          {!(demoMode && qaDisabled) && (
            <Link href="/grounded">{demoMode ? "근거 Q&A" : "Grounded"}</Link>
          )}
          <Link href="/compare">{demoMode ? "청구항 비교" : "Compare"}</Link>
          <Link href="/search">{demoMode ? "검색" : "Search"}</Link>
          <Link href="/documents">{demoMode ? "탑재 문서" : "Documents"}</Link>
          {!demoMode && <Link href="/llm">LLM</Link>}
          {demoMode && (
            <Link href="/poc" className="nav-cta">
              PoC 안내 · 문의
            </Link>
          )}
        </nav>
      </div>
    </header>
  );
}
