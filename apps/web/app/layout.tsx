import type { Metadata } from "next";
import type { ReactNode } from "react";
import { TopNav } from "@/components/TopNav";
import { IS_DEMO_MODE } from "@/lib/demo";
import { isQaDisabled } from "@/lib/qa";
import "./globals.css";

// The navigation and description depend on a runtime variable, so no page may
// keep the value it had when the image was built.
export const dynamic = "force-dynamic";

export function generateMetadata(): Metadata {
  return {
    title: IS_DEMO_MODE
      ? "ClaimTrace — 원문 근거 연결 온프레미스 문서 AI 데모"
      : "ClaimTrace — Evidence-Grounded Patent Claim Analysis",
    description: IS_DEMO_MODE
      ? isQaDisabled()
        ? "특허 청구항을 검색하고 문서 간에 비교해 원문의 페이지와 문장 위치까지 바로 확인하는 온프레미스 문서 AI 라이브 데모"
        : "모든 답변 문장에 원문 페이지 구간을 연결하고 근거가 부족하면 답변을 보류하는 온프레미스 문서 AI 라이브 데모"
      : "Evidence-Grounded Patent Claim Analysis",
  };
}

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang={IS_DEMO_MODE ? "ko" : "en"}>
      <body>
        <TopNav demoMode={IS_DEMO_MODE} qaDisabled={isQaDisabled()} />
        {children}
      </body>
    </html>
  );
}
