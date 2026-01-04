import { promises as fs } from "fs";
import path from "path";

import { NextResponse } from "next/server";

function draftsDir(): string {
  // repoRoot/content/drafts
  return path.join(process.cwd(), "..", "content", "drafts");
}

function sanitizeDraftId(id: string): string {
  // Block path traversal and odd characters.
  if (!/^[A-Za-z0-9_-]+$/.test(id)) {
    throw new Error("Invalid draft id");
  }
  return id;
}

export async function GET(_req: Request, context: { params: Promise<{ id: string }> }) {
  try {
    const { id } = await context.params;
    const safeId = sanitizeDraftId(id);

    const filePath = path.join(draftsDir(), `${safeId}.json`);
    const raw = await fs.readFile(filePath, "utf-8");
    const data = JSON.parse(raw) as unknown;

    return NextResponse.json({ ok: true, id: safeId, draft: data });
  } catch (err) {
    const msg = err instanceof Error ? err.message : String(err);
    const status = /ENOENT/i.test(msg) ? 404 : 500;
    return NextResponse.json({ ok: false, error: msg }, { status });
  }
}

export async function POST(req: Request, context: { params: Promise<{ id: string }> }) {
  try {
    const { id } = await context.params;
    const safeId = sanitizeDraftId(id);

    const body = (await req.json()) as unknown;

    const dir = draftsDir();
    await fs.mkdir(dir, { recursive: true });

    const filePath = path.join(dir, `${safeId}.json`);
    await fs.writeFile(filePath, JSON.stringify(body, null, 2) + "\n", "utf-8");

    return NextResponse.json({ ok: true, id: safeId });
  } catch (err) {
    const msg = err instanceof Error ? err.message : String(err);
    return NextResponse.json({ ok: false, error: msg }, { status: 500 });
  }
}

export async function DELETE(_req: Request, context: { params: Promise<{ id: string }> }) {
  try {
    const { id } = await context.params;
    const safeId = sanitizeDraftId(id);

    const filePath = path.join(draftsDir(), `${safeId}.json`);
    await fs.unlink(filePath);

    return NextResponse.json({ ok: true, id: safeId });
  } catch (err) {
    const msg = err instanceof Error ? err.message : String(err);
    const status = /ENOENT/i.test(msg) ? 404 : 500;
    return NextResponse.json({ ok: false, error: msg }, { status });
  }
}
