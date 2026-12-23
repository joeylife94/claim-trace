"use client";

import { useState } from "react";
import { CONTACT_URL } from "@/lib/demo";

const POC_INQUIRY_TEMPLATE = `[ClaimTrace 비공개 온프레미스 PoC 문의]
- 문의 제품: ClaimTrace (원문 근거 연결 온프레미스 문서 AI)
- 도입 검토 부서/업종: (예: 특허팀 / 법무팀 / R&D 기술기획)
- 검증 대상 문서 유형 및 수량 예시(협의 가능): (예: 한국어 특허 명세서 또는 계약서 디지털 PDF 5~20건)
- 사내 배포 환경: (예: 사내 Linux 서버 / GPU 유무 / 망분리·폐쇄망 여부)
- 보안/기밀 요구사항: (예: NDA 사전 체결 필요, 외부 상용 LLM API 차단 필수)
- 희망 PoC 일정 및 검증 기준 예시(협의 가능): (예: 1~2주 파일럿, 인용 위치 일치율 및 검토 시간 단축 비교)`;

function buildContactHref(baseUrl: string): string {
  try {
    const url = new URL(baseUrl);
    url.searchParams.set("source", "claimtrace-demo");
    url.searchParams.set("product", "claimtrace-onprem-poc");
    return url.toString();
  } catch {
    return baseUrl;
  }
}

function contactDisplayHost(baseUrl: string): string {
  try {
    return new URL(baseUrl).host;
  } catch {
    return baseUrl;
  }
}

export function PocInquiryTemplate() {
  const [copyState, setCopyState] = useState<"idle" | "copied" | "failed">("idle");
  const contactHref = buildContactHref(CONTACT_URL);
  const displayHost = contactDisplayHost(CONTACT_URL);

  async function copyDraft(): Promise<boolean> {
    try {
      await navigator.clipboard.writeText(POC_INQUIRY_TEMPLATE);
      setCopyState("copied");
      window.setTimeout(() => setCopyState("idle"), 3000);
      return true;
    } catch {
      setCopyState("failed");
      return false;
    }
  }

  function handleCopyAndOpen() {
    // Trigger clipboard write and open new tab synchronously inside the click
    // gesture so mobile/Safari browsers do not block the popup.
    void copyDraft();
    window.open(contactHref, "_blank", "noopener,noreferrer");
  }

  return (
    <section className="panel" aria-labelledby="poc-template-heading">
      <div className="panel-header">
        <h2 id="poc-template-heading">상담 접수용 PoC 문의 초안</h2>
        <span className="badge" data-tone="ok">
          제품명 포함 · 원클릭 복사
        </span>
      </div>
      <p className="meta" style={{ marginTop: 0 }}>
        외부 상담 페이지(<code>{displayHost}</code>)는 통합 문의 양식으로 운영되어 제품명이 자동
        입력되지 않습니다. 아래 <strong>[ClaimTrace 비공개 온프레미스 PoC 문의]</strong> 초안을
        복사해 상담 양식 본문에 붙여넣으시면 ClaimTrace PoC 문의로 바로 식별됩니다.{" "}
        <strong>실제 기밀 문서나 고객 정보는 첫 상담 양식에 첨부하지 마세요.</strong>
      </p>

      <pre className="page-text poc-template-box">{POC_INQUIRY_TEMPLATE}</pre>

      <div className="actions poc-action-row">
        <button type="button" onClick={() => void copyDraft()}>
          {copyState === "copied" ? "초안이 복사되었습니다 ✓" : "문의 초안 복사하기"}
        </button>
        <button type="button" className="primary-button" onClick={handleCopyAndOpen}>
          초안 복사 후 상담 양식 열기 →
        </button>
        <a
          href={contactHref}
          target="_blank"
          rel="noopener noreferrer"
          className="inspector-open-link"
        >
          상담 양식만 새 탭으로 열기 ({displayHost}) ↗
        </a>
      </div>

      {copyState === "failed" && (
        <p className="notice" data-tone="warn" role="status">
          브라우저 권한으로 자동 복사가 차단되었습니다. 위 초안 박스를 직접 선택해 복사해 주세요.
        </p>
      )}
    </section>
  );
}
