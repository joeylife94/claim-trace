"use client";

import { useState } from "react";
import { CONTACT_URL } from "@/lib/demo";

const POC_INQUIRY_TEMPLATE = `[ClaimTrace 비공개 온프레미스 PoC 문의]
- 도입 검토 부서/업종: (예: 특허팀 / 법무팀 / R&D 기술기획)
- 검증 대상 문서 유형 및 수량: (예: 한국어 특허 명세서 또는 계약서 PDF 10~20건)
- 사내 배포 환경: (예: 사내 Linux 서버 / GPU 유무 / 폐쇄망 여부)
- 보안/기밀 요구사항: (예: NDA 사전 체결 필요, 외부 API 차단 필수)
- 희망 PoC 일정 및 검증 기준: (예: 2주 파일럿, 인용 위치 정확도 및 검토 시간 단축 비교)`;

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

export function PocInquiryTemplate() {
  const [copied, setCopied] = useState(false);
  const contactHref = buildContactHref(CONTACT_URL);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(POC_INQUIRY_TEMPLATE);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 3000);
    } catch {
      setCopied(false);
    }
  }

  return (
    <section className="panel" aria-labelledby="poc-template-heading">
      <div className="panel-header">
        <h2 id="poc-template-heading">상담 접수용 PoC 문의 초안</h2>
        <span className="badge" data-tone="ok">
          24~48시간 내 1차 회신
        </span>
      </div>
      <p className="meta" style={{ marginTop: 0 }}>
        아래 초안을 복사해 상담 양식(<code>problemsolver-jeon.com</code>)에 그대로 붙여넣으시면
        ClaimTrace 온프레미스 PoC 건으로 바로 식별되어 빠르게 안내받으실 수 있습니다.{" "}
        <strong>실제 기밀 문서나 고객 정보는 첫 상담 양식에 첨부하지 마세요.</strong>
      </p>

      <pre className="page-text poc-template-box">{POC_INQUIRY_TEMPLATE}</pre>

      <div className="actions poc-action-row">
        <button type="button" onClick={handleCopy}>
          {copied ? "초안이 복사되었습니다 ✓" : "문의 초안 복사하기"}
        </button>
        <a
          href={contactHref}
          target="_blank"
          rel="noopener noreferrer"
          className="primary-button"
        >
          상담 양식 열기 (problemsolver-jeon.com) →
        </a>
      </div>
    </section>
  );
}
