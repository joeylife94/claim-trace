import Link from "next/link";
import { PocCtaCard } from "@/components/PocCtaCard";
import { SearchPanel } from "@/components/SearchPanel";
import { IS_DEMO_MODE, loadDemoPresets } from "@/lib/demo";
import { listDocuments } from "@/lib/documents";

export const dynamic = "force-dynamic";

export default async function SearchPage({
  searchParams,
}: {
  searchParams: Promise<{ document?: string }>;
}) {
  const { document } = await searchParams;

  const [allDocuments, presets] = await Promise.all([
    listDocuments(100)
      .then((response) => response.items)
      .catch(() => []),
    loadDemoPresets(),
  ]);

  const demoMode = IS_DEMO_MODE || Boolean(presets?.demo_mode);
  const demoDocIds = new Set(
    (presets?.documents ?? []).map((item) => item.document_id).filter(Boolean) as string[],
  );
  const documents =
    demoMode && demoDocIds.size > 0
      ? allDocuments.filter((item) => demoDocIds.has(item.id))
      : allDocuments;

  return (
    <>
      <main className={demoMode ? "main-wide" : undefined}>
        <p className="eyebrow">
          <Link href="/">ClaimTrace</Link> · {demoMode ? "청구항 하이브리드 검색" : "Search"}
        </p>
        <h1 className="document-title">
          {demoMode ? "청구항 의미·어휘 하이브리드 검색" : "Claim search"}
        </h1>
        <p className="tagline">
          {demoMode
            ? "의미 기반 벡터 검색과 한국어 어휘 검색을 결합(RRF)해 관련 청구항 후보를 찾습니다. 각 결과의 구간 링크를 누르면 문서 원문의 정확한 위치로 바로 이동합니다."
            : "Hybrid retrieval over indexed claims. Every result carries the page and character range it came from, so it can be checked against the document."}
        </p>

        <SearchPanel
          key={document ?? ""}
          documents={documents}
          initialDocumentId={document ?? ""}
          demoMode={demoMode}
        />

        {demoMode && <PocCtaCard compact />}
      </main>
      <footer className={demoMode ? "footer-wide" : undefined}>
        {demoMode
          ? "ClaimTrace 라이브 데모 · 검색 결과는 저장된 청구항 텍스트의 유사도 기반 후보이며 법률 자문이나 침해·유효성 판단을 제공하지 않습니다."
          : "MVP portfolio project. Results are textual matches against stored claim text, ranked by similarity - not an assessment of relevance in law. ClaimTrace does not provide legal advice and does not determine infringement, validity, novelty, or patentability."}
      </footer>
    </>
  );
}
