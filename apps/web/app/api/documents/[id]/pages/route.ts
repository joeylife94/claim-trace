import { NextResponse } from "next/server";
import { API_BASE_URL } from "@/lib/api";

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/**
 * Read-only same-origin proxy for fetching stored document pages into the
 * split-view source highlighter without exposing internal backend addresses.
 */
export async function GET(
  request: Request,
  context: { params: Promise<{ id: string }> },
): Promise<NextResponse> {
  const { id } = await context.params;
  if (!UUID_RE.test(id)) {
    return NextResponse.json({ detail: "Invalid document id." }, { status: 400 });
  }

  const reqUrl = new URL(request.url);
  const pageParam = reqUrl.searchParams.get("page_number");
  const upstreamParams = new URLSearchParams({ limit: "200" });
  if (pageParam && /^\d+$/.test(pageParam) && Number(pageParam) >= 1) {
    upstreamParams.set("page_number", pageParam);
  }

  try {
    const upstream = await fetch(
      `${API_BASE_URL}/api/v1/documents/${id}/pages?${upstreamParams.toString()}`,
      {
        headers: { Accept: "application/json" },
        cache: "no-store",
      },
    );
    const body = await upstream.text();
    return new NextResponse(body, {
      status: upstream.status,
      headers: { "Content-Type": "application/json" },
    });
  } catch {
    return NextResponse.json(
      { detail: "API에 연결할 수 없습니다.", error_code: "api_unreachable" },
      { status: 503 },
    );
  }
}
