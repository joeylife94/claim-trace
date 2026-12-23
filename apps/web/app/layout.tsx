import type { Metadata } from "next";
import type { ReactNode } from "react";
import { TopNav } from "@/components/TopNav";
import { IS_DEMO_MODE } from "@/lib/demo";
import "./globals.css";

export const metadata: Metadata = {
  title: IS_DEMO_MODE
    ? "ClaimTrace — 원문 근거 연결 온프레미스 문서 AI 데모"
    : "ClaimTrace — Evidence-Grounded Patent Claim Analysis",
  description: IS_DEMO_MODE
    ? "모든 답변 문장에 원문 페이지 구간을 연결하고 근거가 부족하면 답변을 보류하는 온프레미스 문서 AI 라이브 데모"
    : "Evidence-Grounded Patent Claim Analysis",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang={IS_DEMO_MODE ? "ko" : "en"}>
      <body>
        <TopNav demoMode={IS_DEMO_MODE} />
        {children}
      </body>
    </html>
  );
}
