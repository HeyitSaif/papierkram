// Same-origin proxy: /api/brain/<path> -> http://127.0.0.1:8765/<path>. Streams bodies both ways, so SSE
// (/events), multipart uploads (/ingest) and Range requests (/items/:id/file for audio seeking) pass through.
export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const BRAIN = process.env.BRAIN_URL ?? "http://127.0.0.1:8765";
const PASS_REQ = ["range", "content-type", "accept", "if-none-match", "if-modified-since"];
const PASS_RES = ["content-type", "content-length", "content-range", "accept-ranges", "cache-control", "etag", "last-modified",
  "content-disposition"];

async function proxy(req: Request, ctx: { params: Promise<{ path: string[] }> }) {
  const { path } = await ctx.params;
  const url = new URL(req.url);
  const target = `${BRAIN}/${path.map(encodeURIComponent).join("/")}${url.search}`;
  const headers = new Headers();
  for (const h of PASS_REQ) {
    const v = req.headers.get(h);
    if (v) headers.set(h, v);
  }
  const hasBody = req.method !== "GET" && req.method !== "HEAD";
  let upstream: Response;
  try {
    upstream = await fetch(target, {
      method: req.method,
      headers,
      body: hasBody ? req.body : undefined,
      // @ts-expect-error Node fetch needs duplex for streamed request bodies
      duplex: hasBody ? "half" : undefined,
      cache: "no-store",
      signal: req.signal,
    });
  } catch {
    return Response.json({ error: "brain API not reachable on 127.0.0.1:8765" }, { status: 502 });
  }
  const out = new Headers();
  for (const h of PASS_RES) {
    const v = upstream.headers.get(h);
    if (v) out.set(h, v);
  }
  if (out.get("content-type")?.startsWith("text/event-stream")) {
    out.set("cache-control", "no-cache, no-transform");
    out.set("x-accel-buffering", "no");
  }
  return new Response(upstream.body, { status: upstream.status, headers: out });
}

export { proxy as GET, proxy as POST, proxy as DELETE, proxy as HEAD };
