import Link from "next/link";
import { CompareWorkspace } from "@/components/CompareWorkspace";
import { ComparisonPanel, type ComparisonDocument } from "@/components/ComparisonPanel";
import { PocCtaCard } from "@/components/PocCtaCard";
import { INITIAL_COMPARE_STATE, type CompareClaimsState } from "@/lib/action-state";
import { getClaims } from "@/lib/claims";
import { compareClaims } from "@/lib/compare";
import { IS_DEMO_MODE, loadDemoPresets } from "@/lib/demo";
import { getDocumentPages, listDocuments, type DocumentPage } from "@/lib/documents";
import { forwardedClientHeaders } from "@/lib/proxy-headers";

export const dynamic = "force-dynamic";

export default async function ComparePage({
  searchParams,
}: {
  searchParams: Promise<{
    preset?: string;
    target?: string;
    ref?: string;
    claim?: string;
  }>;
}) {
  const params = await searchParams;
  const [allDocuments, presets] = await Promise.all([
    listDocuments(100)
      .then((res) => res.items.filter((doc) => doc.status === "completed"))
      .catch(() => []),
    loadDemoPresets(),
  ]);

  const demoMode = IS_DEMO_MODE || Boolean(presets?.demo_mode);
  const demoDocIds = new Set(
    (presets?.documents ?? []).map((item) => item.document_id).filter(Boolean) as string[],
  );
  const documents =
    demoMode && demoDocIds.size > 0
      ? allDocuments.filter((doc) => demoDocIds.has(doc.id))
      : allDocuments;

  if (!demoMode && !params.preset) {
    const comparisonDocuments: ComparisonDocument[] = await Promise.all(
      documents.map(async (document) => ({
        document,
        claims: await getClaims(document.id)
          .then((claimSet) => (claimSet?.result.status === "completed" ? claimSet.claims : []))
          .catch(() => []),
      })),
    );

    return (
      <>
        <main>
          <p className="eyebrow">
            <Link href="/">ClaimTrace</Link> · Compare
          </p>
          <h1 className="document-title">Claim comparison</h1>
          <p className="tagline">
            Compare one stored claim against claims retrieved only from one selected reference
            document. Results show textual correspondence and exact source locations, not a legal
            conclusion.
          </p>

          <ComparisonPanel
            documents={comparisonDocuments}
            initialTargetDocumentId={params.target ?? ""}
          />
        </main>
        <footer>
          ClaimTrace does not determine infringement, validity, novelty, equivalence, inventive
          step, or patentability. Read every comparison against the linked source text.
        </footer>
      </>
    );
  }

  const comparePreset = presets?.scenarios.find((s) => s.kind === "compare") ?? null;

  const targetDocumentId =
    params.target ?? comparePreset?.target_document_id ?? documents[0]?.id ?? "";

  const referenceDocumentId =
    params.ref ??
    comparePreset?.reference_document_id ??
    documents.find((doc) => doc.id !== targetDocumentId)?.id ??
    "";

  const parsedClaim = Number(params.claim);
  const targetClaimNumber =
    Number.isInteger(parsedClaim) && parsedClaim >= 1
      ? parsedClaim
      : (comparePreset?.target_claim_number ?? 1);

  const initialTargetClaims = targetDocumentId
    ? await getClaims(targetDocumentId)
        .then((res) => res?.claims ?? [])
        .catch(() => [])
    : [];

  let initialState: CompareClaimsState = {
    ...INITIAL_COMPARE_STATE,
    targetDocumentId,
    referenceDocumentId,
    targetClaimNumber,
  };

  const initialPagesByDoc: Record<string, DocumentPage[]> = {};

  if (
    params.preset === "claim-compare" &&
    targetDocumentId &&
    referenceDocumentId &&
    targetDocumentId !== referenceDocumentId
  ) {
    const outcome = await compareClaims(
      {
        target_document_id: targetDocumentId,
        target_claim_number: targetClaimNumber,
        reference_document_id: referenceDocumentId,
        mode: "hybrid",
        top_k: 5,
      },
      await forwardedClientHeaders(),
    );
    if (outcome.ok) {
      const { result } = outcome;
      initialState = {
        status: "compared",
        message: result.no_correspondence_found
          ? "선택한 참조 문서 내에서 대응되는 청구항을 찾지 못했습니다."
          : `참조 문서 내에서 ${result.match_count}건의 텍스트 대응 청구항을 찾았습니다.`,
        result,
        targetDocumentId,
        referenceDocumentId,
        targetClaimNumber,
        mode: "hybrid",
        topK: 5,
      };
      // Preload both target and reference pages during SSR so switching
      // highlights between target and reference claims renders instantly.
      const loaded = await Promise.all(
        [targetDocumentId, referenceDocumentId].map(async (docId) => ({
          docId,
          pages: await getDocumentPages(docId)
            .then((res) => res.items)
            .catch(() => []),
        })),
      );
      for (const item of loaded) {
        if (item.pages.length > 0) {
          initialPagesByDoc[item.docId] = item.pages;
        }
      }
    } else {
      initialState = {
        ...initialState,
        status: "error",
        message: outcome.detail,
      };
    }
  }

  return (
    <>
      <main className="main-wide">
        <p className="eyebrow">
          <Link href="/">ClaimTrace</Link> · {demoMode ? "청구항 교차 비교" : "Claim Comparison"}
        </p>
        <h1 className="document-title">
          {demoMode ? "특허 청구항 교차 비교 · 원문 대조" : "Claim-to-claim comparison"}
        </h1>
        <p className="tagline">
          기준 특허의 저장된 청구항 원문을 그대로 사용해 지정된 참조 특허 1건 내부에서만 대응 청구항을
          탐색합니다. 결과 구간을 클릭하면 원문 검증 뷰어에서 해당 페이지와 문장이 즉시 하이라이트됩니다.
        </p>

        <CompareWorkspace
          key={`${params.preset ?? ""}|${targetDocumentId}|${referenceDocumentId}|${targetClaimNumber}`}
          documents={documents}
          initialState={initialState}
          initialTargetClaims={initialTargetClaims}
          initialPagesByDoc={initialPagesByDoc}
          demoMode={demoMode}
        />

        {demoMode && <PocCtaCard compact />}
      </main>
      <footer className="footer-wide">
        ClaimTrace 라이브 데모 · 출력은 문서 간 텍스트 대응 관계와 원문 위치 검증 정보만 제공하며 법률
        자문이나 침해·유효성 판단을 대체하지 않습니다.
      </footer>
    </>
  );
}
