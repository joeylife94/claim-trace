import { isIP } from "node:net";
import { NextResponse, type NextRequest } from "next/server";
import { API_BASE_URL } from "@/lib/api";

export const dynamic = "force-dynamic";

const ALLOWED_MODES = new Set(["hybrid", "dense", "lexical"]);
/** Hard ceiling on incoming grounded Q&A JSON payload size (16 KiB). */
const MAX_REQUEST_BYTES = 16 * 1024;
/** Strictly above backend unified grounded_timeout_seconds (150s). */
const UPSTREAM_TIMEOUT_MS = 160_000;

/**
 * Fail-closed X-Forwarded-For sanitizer: if ANY hop is malformed / non-IP,
 * discard the entire header rather than stripping bad hops and promoting an
 * attacker-controlled leading IP.
 */
function sanitizeForwardedFor(raw: string | null): string | null {
  if (!raw) return null;
  const parts = raw
    .split(",")
    .map((part) => part.trim())
    .filter((part) => part.length > 0);
  if (parts.length === 0) return null;
  for (const part of parts) {
    if (isIP(part) === 0) {
      return null;
    }
  }
  return parts.join(", ");
}

function sanitizeSingleIp(raw: string | null): string | null {
  if (!raw) return null;
  const trimmed = raw.trim();
  return isIP(trimmed) !== 0 ? trimmed : null;
}

async function readBoundedText(
  request: NextRequest,
  maxBytes: number,
): Promise<{ ok: true; text: string } | { ok: false; status: 400 | 413 }> {
  const body = request.body;
  if (!body) {
    return { ok: true, text: "" };
  }
  const reader = body.getReader();
  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      if (value) {
        total += value.byteLength;
        if (total > maxBytes) {
          await reader.cancel();
          return { ok: false, status: 413 };
        }
        chunks.push(value);
      }
    }
  } catch {
    return { ok: false, status: 400 };
  }
  const merged = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    merged.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return { ok: true, text: new TextDecoder("utf-8").decode(merged) };
}

/**
 * Same-origin proxy for grounded Q&A requests so client components can cancel
 * superseded in-flight requests with AbortController and prevent stale async
 * responses from overwriting a newly selected scenario.
 */
export async function POST(request: NextRequest) {
  const contentLengthHeader = request.headers.get("content-length");
  if (contentLengthHeader) {
    const declaredBytes = Number(contentLengthHeader);
    if (Number.isFinite(declaredBytes) && declaredBytes > MAX_REQUEST_BYTES) {
      return NextResponse.json(
        { error_code: "payload_too_large", detail: "요청 본문 크기가 허용 한도를 초과했습니다." },
        { status: 413 },
      );
    }
  }

  const readResult = await readBoundedText(request, MAX_REQUEST_BYTES);
  if (!readResult.ok) {
    return NextResponse.json(
      readResult.status === 413
        ? { error_code: "payload_too_large", detail: "요청 본문 크기가 허용 한도를 초과했습니다." }
        : { error_code: "invalid_request", detail: "요청 본문을 읽을 수 없습니다." },
      { status: readResult.status },
    );
  }
  const rawText = readResult.text;

  let rawBody: unknown;
  try {
    rawBody = JSON.parse(rawText);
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
    // Avoid stale keep-alive socket reset races between Node undici and
    // uvicorn's 5s default keep-alive timeout during long local LLM runs.
    Connection: "close",
  };
  const forwardedFor = sanitizeForwardedFor(request.headers.get("x-forwarded-for"));
  if (forwardedFor) {
    headers["X-Forwarded-For"] = forwardedFor;
  }
  const realIp = sanitizeSingleIp(request.headers.get("x-real-ip"));
  if (realIp) {
    headers["X-Real-IP"] = realIp;
  }

  const timeoutSignal = AbortSignal.timeout(UPSTREAM_TIMEOUT_MS);
  const combinedSignal = AbortSignal.any([request.signal, timeoutSignal]);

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
      signal: combinedSignal,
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
    if (request.signal.aborted) {
      return new NextResponse(null, { status: 499 });
    }
    if (timeoutSignal.aborted || (err instanceof Error && err.name === "TimeoutError")) {
      return NextResponse.json(
        {
          error_code: "upstream_timeout",
          detail: "로컬 모델 응답 시간이 초과되었습니다. 잠시 후 다시 시도해 주세요.",
          retryable: true,
        },
        { status: 504 },
      );
    }
    return NextResponse.json(
      {
        error_code: "upstream_unreachable",
        detail: "ClaimTrace API 연결이 일시적으로 중단되었습니다. 잠시 후 다시 시도해 주세요.",
        retryable: true,
      },
      { status: 502 },
    );
  }
}
