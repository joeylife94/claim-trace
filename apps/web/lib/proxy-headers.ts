import { isIP } from "node:net";
import { headers } from "next/headers";

/**
 * Fail-closed X-Forwarded-For sanitizer: if ANY hop is malformed / non-IP,
 * discard the entire header rather than stripping bad hops and promoting an
 * attacker-controlled leading IP.
 */
export function sanitizeForwardedFor(raw: string | null): string | null {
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

export function sanitizeSingleIp(raw: string | null): string | null {
  if (!raw) return null;
  const trimmed = raw.trim();
  return isIP(trimmed) !== 0 ? trimmed : null;
}

/**
 * Extract sanitized client-IP proxy headers from a Headers object.
 *
 * Fail-closed: if `x-forwarded-for` is present but malformed, drop BOTH
 * `X-Forwarded-For` and `X-Real-IP` so a forged `X-Real-IP` cannot bypass a
 * malformed XFF header (the backend then falls back safely to the TCP peer).
 */
export function buildForwardedClientHeaders(
  incoming: Pick<Headers, "get">,
): Record<string, string> {
  const result: Record<string, string> = {};
  const rawXff = incoming.get("x-forwarded-for");
  if (rawXff !== null && rawXff.trim().length > 0) {
    const xff = sanitizeForwardedFor(rawXff);
    if (!xff) {
      return result;
    }
    result["X-Forwarded-For"] = xff;
  }
  const realIp = sanitizeSingleIp(incoming.get("x-real-ip"));
  if (realIp) {
    result["X-Real-IP"] = realIp;
  }
  return result;
}

/**
 * Extract sanitized client-IP proxy headers from the current Next.js server
 * request so Server Components and Server Actions preserve per-user rate-limit
 * buckets when forwarding requests to the backend API over Docker bridge.
 */
export async function forwardedClientHeaders(): Promise<Record<string, string>> {
  try {
    const incoming = await headers();
    return buildForwardedClientHeaders(incoming);
  } catch {
    // Outside an active request context (e.g. build-time evaluation): send no
    // spoofed or fallback forwarding headers.
    return {};
  }
}
