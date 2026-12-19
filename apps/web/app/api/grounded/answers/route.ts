import { NextResponse, type NextRequest } from "next/server";
import { API_BASE_URL } from "@/lib/api";

export const dynamic = "force-dynamic";

const ALLOWED_MODES = new Set(["hybrid", "dense", "lexical"]);

/**
 * Same-origin proxy for grounded Q&A requests so client components can cancel
 * superseded in-flight requests with AbortController and prevent stale async
 * responses from overwriting a newly selected scenario.
 */
export async function POST(request: NextRequest) {
  let rawBody: unknown;
  try {
    rawBody = await request.json();
  } catch {
    return NextResponse.json(
      { error_code: "invalid_request", detail: "요청 형식이 올바르지 않습니다." },
      { status: 400 },
    );
  }
  if (rawBody === null || typeof rawBody !== "object" || Array.isArray(rawBody)) {
    return NextResponse.json(
      { error_code: "invalid_request", detail: "JSON 객체 형식의 요청 본문이 필요합니다." },
      { status: 400 },
    );
  }
  const body = rawBody as Record<string, unknown>;

  const query = typeof body.query === "string" ? body.query : "";
  const mode = typeof body.mode === "string" && ALLOWED_MODES.has(body.mode) ? body.mode : "hybrid";
  const topK = typeof body.top_k === "number" && Number.isInteger(body.top_k) ? body.top_k : 6;
  const documentIds = Array.isArray(body.document_ids)
    ? body.document_ids.filter((id): id is string => typeof id === "string" && id.trim().length > 0)
    : undefined;

  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    Accept: "application/json",
  };
  const forwardedFor = request.headers.get("x-forwarded-for");
  if (forwardedFor) {
    headers["X-Forwarded-For"] = forwardedFor;
  }
  const realIp = request.headers.get("x-real-ip");
  if (realIp) {
    headers["X-Real-IP"] = realIp;
  }

  try {
    const upstream = await fetch(`${API_BASE_URL}/api/v1/grounded/answers`, {
      method: "POST",
      headers,
      body: JSON.stringify({
        query,
        mode,
        top_k: topK,
        ...(documentIds && documentIds.length > 0 ? { document_ids: documentIds } : {}),
      }),
      cache: "no-store",
      signal: request.signal,
    });

    const text = await upstream.text();
    return new NextResponse(text, {
      status: upstream.status,
      headers: {
        "Content-Type": upstream.headers.get("content-type") ?? "application/json",
        "Cache-Control": "no-store",
      },
    });
  } catch (err: unknown) {
    if (request.signal.aborted || (err instanceof Error && err.name === "AbortError")) {
      return new NextResponse(null, { status: 499 });
    }
    return NextResponse.json(
      { error_code: "upstream_unreachable", detail: "ClaimTrace API에 연결할 수 없습니다." },
      { status: 502 },
    );
  }
}
