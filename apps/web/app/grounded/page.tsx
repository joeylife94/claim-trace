import Link from "next/link";
import { Suspense } from "react";
import { GroundedAnswerPanel } from "@/components/GroundedAnswerPanel";
import { PocCtaCard } from "@/components/PocCtaCard";
import { INITIAL_GROUNDED_STATE, type GroundedAnswerState } from "@/lib/action-state";
import { IS_DEMO_MODE, loadDemoPresets } from "@/lib/demo";
import { getDocumentPages, listDocuments, type DocumentPage } from "@/lib/documents";
import {
  askGrounded,
  buildAnswerStatusMessage,
  classifyGroundedErrorKo,
} from "@/lib/grounded";
import { forwardedClientHeaders } from "@/lib/proxy-headers";
import { isQaDisabled } from "@/lib/qa";

export const dynamic = "force-dynamic";

export default async function GroundedPage({
  searchParams,
}: {
  searchParams: Promise<{ document?: string; preset?: string }>;
}) {
  const { document, preset } = await searchParams;

  const [allDocuments, presets] = await Promise.all([
    listDocuments(100)
      .then((response) => response.items)
      .catch(() => []),
    loadDemoPresets(),
  ]);

  const demoMode = IS_DEMO_MODE || Boolean(presets?.demo_mode);
  const qaDisabledByEnv = isQaDisabled();
  let qaDisabled = qaDisabledByEnv;
  const demoDocIds = new Set(
    (presets?.documents ?? []).map((item) => item.document_id).filter(Boolean) as string[],
  );
  // In DEMO_MODE=true, keep the selector strictly limited to curated demo
  // patents (backend enforces the same allowlist server-side).
  const documents =
    demoMode && demoDocIds.size > 0
      ? allDocuments.filter((item) => demoDocIds.has(item.id))
      : allDocuments;

  const groundedPresets = (presets?.scenarios ?? []).filter((s) => s.kind === "grounded");
  const matchedPreset = preset ? groundedPresets.find((s) => s.id === preset) ?? null : null;

  const allowedDocIdSet = new Set(documents.map((item) => item.id));
  const initialDocId =
    document && allowedDocIdSet.has(document)
      ? document
      : (matchedPreset?.target_document_id ?? "");

  let initialState: GroundedAnswerState = {
    ...INITIAL_GROUNDED_STATE,
    documentId: initialDocId,
    question: matchedPreset?.query ?? "",
  };

  const initialPagesByDoc: Record<string, DocumentPage[]> = {};

  if (matchedPreset?.query && !qaDisabledByEnv) {
    const scopeId = document ?? matchedPreset.target_document_id ?? "";
    const outcome = await askGrounded(
      {
        query: matchedPreset.query,
        mode: "hybrid",
        top_k: 6,
        document_ids: scopeId ? [scopeId] : undefined,
      },
      await forwardedClientHeaders(),
    );
    if (outcome.ok) {
      const { answer } = outcome;
      initialState = {
        status: "answered",
        message: buildAnswerStatusMessage(answer),
        answer,
        question: matchedPreset.query,
        mode: "hybrid",
        documentId: scopeId,
        topK: 6,
      };

      // Preload cited document pages on SSR so the source inspector opens with
      // the exact highlighted text at t=0ms without waiting on a client fetch.
      const citedDocIds = Array.from(
        new Set(
          [...answer.evidence, ...(answer.fallback_evidence ?? [])].map((ev) => ev.document_id),
        ),
      );
      const loaded = await Promise.all(
        citedDocIds.map(async (docId) => ({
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
      const classified = classifyGroundedErrorKo(null, outcome.errorCode, outcome.detail);
      if (classified.kind === "qa_disabled") {
        qaDisabled = true;
      }
      initialState = {
        ...initialState,
        status: "error",
        errorKind: classified.kind,
        message: classified.message,
      };
    }
  }

  return (
    <>
      <main className="main-wide">
        <p className="eyebrow">
          <Link href="/">ClaimTrace</Link> · {demoMode ? (qaDisabled ? "이용 안내" : "근거 추적 Q&A") : "Grounded answers"}
        </p>
        <h1 className="document-title">
          {demoMode
            ? qaDisabled
              ? "이 데모는 원문 근거 검색에 집중합니다"
              : "원문 근거 연결 질의응답"
            : "Evidence-grounded answers"}
        </h1>
        <p className="tagline">
          {demoMode
            ? qaDisabled
              ? "AI가 작성한 답변 대신, 관련 청구항과 원문 위치를 직접 찾아 확인할 수 있습니다."
              : "답변 문장은 저장된 원문 근거 태그([EV-xxx])에 연결되며, 근거가 부족하면 추측 대신 답변을 보류합니다. 태그를 클릭하면 원문 검증 뷰어에서 해당 페이지와 문장 구간이 하이라이트됩니다."
            : "A question is answered only from claims retrieved out of your indexed documents. Every statement carries the evidence it was checked against, and every citation opens the exact page and character range it came from."}
        </p>

        <Suspense fallback={<div className="panel">불러오는 중입니다…</div>}>
          <GroundedAnswerPanel
            key={`${preset ?? ""}|${document ?? ""}|${initialState.documentId}|${initialState.question}`}
            routeKey={`${preset ?? ""}|${document ?? ""}|${initialState.documentId}|${initialState.question}`}
            rawPresetParam={preset ?? ""}
            activePresetId={matchedPreset?.id ?? null}
            documents={documents}
            initialState={initialState}
            initialPagesByDoc={initialPagesByDoc}
            demoMode={demoMode}
            qaDisabled={qaDisabled}
            groundedPresets={groundedPresets}
          />
        </Suspense>

        {demoMode && <PocCtaCard compact />}
      </main>
      <footer className="footer-wide">
        {demoMode
          ? qaDisabled
            ? "ClaimTrace 라이브 데모 · 검색과 비교 결과는 검토를 돕는 후보이며, 법률적 판단은 검토자가 원문을 직접 대조해 확인해야 합니다."
            : "ClaimTrace 라이브 데모 · 인용 연결은 문장이 실제 저장된 원문 구간을 가리킴을 서버가 확인한 결과이며, 내용의 최종 일치 여부와 법률적 판단은 검토자가 원문을 직접 대조해 확인해야 합니다."
          : "MVP portfolio project. A resolvable citation shows that a statement points at retrieved source text; it is not a proof that the cited text entails the statement, and answers should be read against their sources. ClaimTrace does not provide legal advice and does not determine infringement, validity, novelty, inventive step, or patentability."}
      </footer>
    </>
  );
}
