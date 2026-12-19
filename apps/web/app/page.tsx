import Link from "next/link";
import { EnterpriseAddonBadges } from "@/components/EnterpriseAddonBadges";
import { PocCtaCard } from "@/components/PocCtaCard";
import { SystemStatusPanel } from "@/components/SystemStatusPanel";
import { loadSystemStatus } from "@/lib/api";
import { IS_DEMO_MODE, loadDemoPresets, scenarioHref, type DemoScenario } from "@/lib/demo";

// Status and demo presets must reflect the API at request time, never a build-time snapshot.
export const dynamic = "force-dynamic";

export default async function Home() {
  const [status, presets] = await Promise.all([loadSystemStatus(), loadDemoPresets()]);
  const demoMode = IS_DEMO_MODE || Boolean(presets?.demo_mode);

  if (demoMode) {
    return <CommercialDemoHome presets={presets} />;
  }

  return (
    <>
      <main>
        <p className="eyebrow">On-premise · Retrieval-augmented</p>
        <h1>ClaimTrace</h1>
        <p className="tagline">Evidence-Grounded Patent Claim Analysis</p>
        <SystemStatusPanel status={status} />

        <section className="panel" aria-labelledby="documents-heading">
          <div className="panel-header">
            <h2 id="documents-heading">Documents</h2>
          </div>
          <p className="meta">
            Upload a text-based patent PDF and review the extracted text page by page.
          </p>
          <div className="actions">
            <Link href="/documents">Go to documents →</Link>
          </div>
        </section>

        <section className="panel" aria-labelledby="search-heading">
          <div className="panel-header">
            <h2 id="search-heading">Claim search</h2>
          </div>
          <p className="meta">
            Hybrid retrieval over indexed claims - vector similarity and Korean lexical matching,
            fused by rank. Every result links back to the exact page and character range it came
            from.
          </p>
          <div className="actions">
            <Link href="/search">Search claims →</Link>
          </div>
        </section>

        <section className="panel" aria-labelledby="grounded-heading">
          <div className="panel-header">
            <h2 id="grounded-heading">Grounded answers</h2>
          </div>
          <p className="meta">
            Ask a question and get an answer built only from retrieved claim text. Every statement
            cites evidence the server issued, and every citation resolves to the exact page and
            character range it came from.
          </p>
          <div className="actions">
            <Link href="/grounded">Ask a question →</Link>
          </div>
        </section>

        <section className="panel" aria-labelledby="compare-heading">
          <div className="panel-header">
            <h2 id="compare-heading">Claim comparison</h2>
          </div>
          <p className="meta">
            Compare one stored target claim against claims inside a single selected reference
            document, with side-by-side original source highlighting.
          </p>
          <div className="actions">
            <Link href="/compare">Compare claims →</Link>
          </div>
        </section>

        <section className="panel" aria-labelledby="llm-heading">
          <div className="panel-header">
            <h2 id="llm-heading">Local LLM</h2>
          </div>
          <p className="meta">
            Status, capabilities, and diagnostics for the configured local model provider - the
            boundary grounded answering generates through.
          </p>
          <div className="actions">
            <Link href="/llm">Provider diagnostics →</Link>
          </div>
        </section>
      </main>
      <footer>
        MVP portfolio project. ClaimTrace does not provide legal advice and does not determine
        patent infringement, validity, or patentability.
      </footer>
    </>
  );
}

function CommercialDemoHome({
  presets,
}: {
  presets: Awaited<ReturnType<typeof loadDemoPresets>>;
}) {
  const scenarios: DemoScenario[] = presets?.scenarios ?? [];
  const documents = presets?.documents ?? [];

  return (
    <>
      <main className="main-wide">
        <section className="hero-banner" aria-labelledby="hero-heading">
          <p className="eyebrow">ON-PREMISE DOCUMENT AI · READ-ONLY LIVE SHOWCASE</p>
          <h1 id="hero-heading" className="hero-title">
            인용 없는 문장 차단, 원클릭 원문 대조 온프레미스 문서 AI
          </h1>
          <p className="hero-subtitle">
            로그인이나 파일 업로드 없이 바로 핵심 기능을 체험해 보세요. ClaimTrace는 모든 답변
            문장을 저장된 원문의 정확한 페이지와 문자 구간에 강제 연결하고, 문서 근거가 부족한
            질문은 추측 대신 보류합니다. 최종 내용 일치 여부는 연결된 원문에서 1초 만에 직접
            확인할 수 있습니다.
          </p>

          <ul className="value-pills" aria-label="핵심 도입 가치">
            <li>미인용 문장 출력 차단 · 근거 부족 시 보류</li>
            <li>원클릭 원문 페이지 · 문자 구간 하이라이트</li>
            <li>외부 상용 API 0건 · 사내 서버 온프레미스 구축</li>
            <li>적용 분야: 특허 · 법무 · 계약서 · 사내 규정 · 기술 매뉴얼</li>
          </ul>
        </section>

        <section aria-labelledby="scenarios-heading" className="demo-section">
          <div className="section-heading-row">
            <div>
              <h2 id="scenarios-heading" className="section-title">
                사전 검증 예시 3종 (원클릭 즉시 체험)
              </h2>
              <p className="meta" style={{ marginTop: "0.25rem" }}>
                아래 카드는 사전 탑재된 특허와 검증된 예시 응답으로 즉시 원문 대조를 체험하는
                경로입니다. 이동 후 입력창에서 원하는 질문을 직접 입력하면 로컬 AI가 실시간으로
                답변합니다.
              </p>
            </div>
          </div>

          {scenarios.length === 0 ? (
            <div className="panel">
              <p className="notice" data-tone="warn" style={{ marginTop: 0 }}>
                사전 탑재 데모 문서를 불러오지 못했습니다. 운영자는 <code>make seed-demo</code>를
                실행해 샘플 특허를 적재해 주세요.
              </p>
            </div>
          ) : (
            <div className="scenario-grid">
              {scenarios.map((scenario) => (
                <article key={scenario.id} className="panel scenario-card">
                  <span className="badge" data-tone={scenario.id === "hallucination-guard" ? "warn" : "ok"}>
                    {scenario.badge}
                  </span>
                  <h3 className="scenario-card-title">{scenario.title}</h3>
                  <p className="scenario-card-body">{scenario.subtitle}</p>
                  {scenario.query && (
                    <p className="scenario-query-preview">&ldquo;{scenario.query}&rdquo;</p>
                  )}
                  <div className="scenario-card-footer">
                    {scenario.ready ? (
                      <Link href={scenarioHref(scenario)} className="primary-button">
                        지금 즉시 체험하기 →
                      </Link>
                    ) : (
                      <span className="badge" data-tone="warn">
                        샘플 문서 시딩 필요
                      </span>
                    )}
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>

        {documents.length > 0 && (
          <section className="panel demo-section" aria-labelledby="preloaded-docs-heading">
            <div className="panel-header">
              <h2 id="preloaded-docs-heading">사전 탑재된 데모 특허 문서</h2>
              <Link href="/documents" className="meta">
                문서 전체 목록 →
              </Link>
            </div>
            <div className="demo-doc-grid">
              {documents.map((doc) => (
                <article key={doc.key} className="demo-doc-card">
                  <div className="claim-header">
                    <span className="badge" data-claim-type={doc.role === "target" ? "independent" : undefined}>
                      {doc.role === "target"
                        ? "기준 특허"
                        : doc.role === "reference"
                          ? "유사 기술 참조"
                          : "이종 도메인 대조"}
                    </span>
                    <span className="badge" data-tone={doc.available ? "ok" : "warn"}>
                      {doc.available ? "색인 완료" : "미탑재"}
                    </span>
                  </div>
                  <h3 className="demo-doc-title">{doc.title}</h3>
                  <p className="meta" style={{ marginTop: "0.35rem" }}>
                    {doc.summary}
                  </p>
                  {doc.document_id && (
                    <div className="actions">
                      <Link href={`/documents/${doc.document_id}`}>원문 및 청구항 구조 보기 →</Link>
                    </div>
                  )}
                </article>
              ))}
            </div>
          </section>
        )}

        <section className="panel demo-section" aria-labelledby="addon-heading">
          <div className="panel-header">
            <h2 id="addon-heading">맞춤형 온프레미스 구축 시 확장 기능</h2>
          </div>
          <p className="meta" style={{ marginTop: 0 }}>
            아래 기능은 사내 구축 프로젝트에서 도메인 요구사항에 맞춰 활성화되는 엔터프라이즈 애드온
            모듈입니다.
          </p>
          <EnterpriseAddonBadges />
        </section>

        <div className="demo-section">
          <PocCtaCard />
        </div>
      </main>
      <footer className="footer-wide">
        ClaimTrace 라이브 쇼케이스 · 본 데모는 텍스트 근거 추적 및 문서 간 대응 비교 기술을 시연하기 위한
        읽기 전용 환경입니다. 법률 자문이나 특허 침해·무효·특허성 판단을 제공하지 않습니다.
      </footer>
    </>
  );
}
