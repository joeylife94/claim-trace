import Link from "next/link";
import { GroundedAnswerPanel } from "@/components/GroundedAnswerPanel";
import { PocCtaCard } from "@/components/PocCtaCard";
import { INITIAL_GROUNDED_STATE, type GroundedAnswerState } from "@/lib/action-state";
import { IS_DEMO_MODE, loadDemoPresets } from "@/lib/demo";
import { listDocuments } from "@/lib/documents";
import { askGrounded } from "@/lib/grounded";

export const dynamic = "force-dynamic";

export default async function GroundedPage({
  searchParams,
}: {
  searchParams: Promise<{ document?: string; preset?: string }>;
}) {
  const { document, preset } = await searchParams;

  const [documents, presets] = await Promise.all([
    listDocuments(100)
      .then((response) => response.items)
      .catch(() => []),
    loadDemoPresets(),
  ]);

  const demoMode = IS_DEMO_MODE || Boolean(presets?.demo_mode);
  const groundedPresets = (presets?.scenarios ?? []).filter((s) => s.kind === "grounded");
  const matchedPreset = preset ? groundedPresets.find((s) => s.id === preset) ?? null : null;

  let initialState: GroundedAnswerState = {
    ...INITIAL_GROUNDED_STATE,
    documentId: document ?? matchedPreset?.target_document_id ?? "",
    question: matchedPreset?.query ?? "",
  };

  // One-click preset execution during SSR so first-time visitors see verified
  // citations + highlighted original text immediately without extra clicks.
  if (matchedPreset?.query) {
    const scopeId = document ?? matchedPreset.target_document_id ?? "";
    const outcome = await askGrounded({
      query: matchedPreset.query,
      mode: "hybrid",
      top_k: 6,
      document_ids: scopeId ? [scopeId] : undefined,
    });
    if (outcome.ok) {
      const { answer } = outcome;
      initialState = {
        status: "answered",
        message: answer.insufficient_evidence
          ? "문서 근거 부족으로 답변을 보류했습니다. (환각 차단 작동)"
          : `검증된 문장 ${answer.statements.length}건, 원문 근거 청구항 ${answer.evidence.length}건을 연결했습니다.`,
        answer,
        question: matchedPreset.query,
        mode: "hybrid",
        documentId: scopeId,
        topK: 6,
      };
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
          <Link href="/">ClaimTrace</Link> · {demoMode ? "근거 추적 Q&A" : "Grounded answers"}
        </p>
        <h1 className="document-title">
          {demoMode ? "환각 0% 근거 기반 질의응답" : "Evidence-grounded answers"}
        </h1>
        <p className="tagline">
          {demoMode
            ? "모든 답변 문장은 저장된 원문 근거 태그([EV-xxx])에 강제 연결됩니다. 태그를 클릭하면 우측 원문 뷰어가 정확한 페이지와 문장으로 즉시 이동해 하이라이트합니다."
            : "A question is answered only from claims retrieved out of your indexed documents. Every statement carries the evidence it was checked against, and every citation opens the exact page and character range it came from."}
        </p>

        <GroundedAnswerPanel
          documents={documents}
          initialState={initialState}
          demoMode={demoMode}
          groundedPresets={groundedPresets}
        />

        {demoMode && <PocCtaCard compact />}
      </main>
      <footer className="footer-wide">
        {demoMode
          ? "ClaimTrace 라이브 데모 · 인용 검증은 답변이 실제 저장된 원문 구간을 가리킴을 보장하며, 최종 의사결정 전 담당자의 원문 확인을 지원합니다. 법률 자문이나 침해·특허성 판단을 제공하지 않습니다."
          : "MVP portfolio project. A resolvable citation shows that a statement points at retrieved source text; it is not a proof that the cited text entails the statement, and answers should be read against their sources. ClaimTrace does not provide legal advice and does not determine infringement, validity, novelty, inventive step, or patentability."}
      </footer>
    </>
  );
}
