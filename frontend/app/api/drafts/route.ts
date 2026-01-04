import { promises as fs } from "fs";
import path from "path";

import { NextResponse } from "next/server";

function draftsDir(): string {
  // repoRoot/content/drafts
  return path.join(process.cwd(), "..", "content", "drafts");
}

export async function GET() {
  try {
    const dir = draftsDir();

    // If the folder doesn't exist yet, treat as empty.
    const files = await fs.readdir(dir).catch(() => [] as string[]);

    const drafts = files
      .filter((f) => f.endsWith(".json"))
      .map((f) => ({
        id: f.replace(/\.json$/, ""),
        filename: f,
      }))
      .sort((a, b) => a.id.localeCompare(b.id));

    return NextResponse.json({ ok: true, drafts });
  } catch (err) {
    const msg = err instanceof Error ? err.message : String(err);
    return NextResponse.json({ ok: false, error: msg }, { status: 500 });
  }
}
