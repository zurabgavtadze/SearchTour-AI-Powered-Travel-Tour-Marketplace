import { NextResponse } from "next/server";

export async function POST(req: Request) {
  const baseUrl = (process.env.FASTAPI_URL || "").replace(/\/$/, "");
  if (!baseUrl) {
    return NextResponse.json(
      { error: "FASTAPI_URL is not set" },
      { status: 500 }
    );
  }

  const body = await req.json();

  const upstream = await fetch(`${baseUrl}/chat`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
    cache: "no-store",
  });

  const contentType = upstream.headers.get("content-type") ?? "";

  if (contentType.includes("application/json")) {
    const data = await upstream.json();
    return NextResponse.json(data, { status: upstream.status });
  }

  const text = await upstream.text();
  return new NextResponse(text, {
    status: upstream.status,
    headers: { "content-type": contentType || "text/plain" },
  });
}
