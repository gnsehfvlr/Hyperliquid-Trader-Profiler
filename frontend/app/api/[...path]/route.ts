import { NextRequest } from "next/server";
const allowed = /^\/(analyze|insights|report\/0x[0-9a-fA-F]{40})$/;
async function forward(
  request: NextRequest,
  { params }: { params: Promise<{ path: string[] }> },
) {
  const { path } = await params;
  const suffix = "/" + path.join("/");
  if (!allowed.test(suffix))
    return Response.json({ detail: "Unknown API route" }, { status: 404 });
  try {
    let body: Uint8Array | undefined;
    if (request.method === "POST") {
      const reader = request.body?.getReader();
      const chunks: Uint8Array[] = [];
      let length = 0;
      if (reader)
        for (;;) {
          const { done, value } = await reader.read();
          if (done) break;
          length += value.length;
          if (length > 8192) {
            await reader.cancel();
            return Response.json(
              { detail: "Request body too large" },
              { status: 413 },
            );
          }
          chunks.push(value);
        }
      body = new Uint8Array(length);
      let offset = 0;
      for (const c of chunks) {
        body.set(c, offset);
        offset += c.length;
      }
    }
    const response = await fetch(
      `${process.env.BACKEND_URL || "http://127.0.0.1:8000"}/api${suffix}${request.nextUrl.search}`,
      {
        method: request.method,
        headers: { "Content-Type": "application/json" },
        body: body as BodyInit | undefined,
        signal: AbortSignal.timeout(190000),
        cache: "no-store",
        redirect: "error",
      },
    );
    const headers = new Headers();
    for (const key of [
      "content-type",
      "content-disposition",
      "retry-after",
      "content-security-policy",
    ]) {
      const value = response.headers.get(key);
      if (value) headers.set(key, value);
    }
    headers.set("Cache-Control", "no-store");
    return new Response(response.body, { status: response.status, headers });
  } catch {
    return Response.json(
      { detail: "Analytics service is unavailable. Please retry." },
      { status: 503 },
    );
  }
}
export const POST = forward;
export const GET = forward;
