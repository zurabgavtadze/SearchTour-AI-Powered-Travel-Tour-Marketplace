import { promises as fs } from "fs";
import path from "path";

import { NextResponse } from "next/server";
import { revalidatePath } from "next/cache";

function toursDir(): string {
  // repoRoot/content/tours
  return path.join(process.cwd(), "content", "tours");
}

function sanitizeTourId(id: string): string {
  // Tour IDs in this project look like "GE9TY" and are used as filenames.
  // Hard-block path traversal and odd characters.
  if (!/^[A-Za-z0-9_-]+$/.test(id)) {
    throw new Error("Invalid tour id");
  }
  return id;
}

export async function DELETE(
  _req: Request,
  context: { params: Promise<{ id: string }> }
) {
  try {
    const { id } = await context.params;
    const safeId = sanitizeTourId(id);

    const filePath = path.join(toursDir(), `${safeId}.json`);

    await fs.unlink(filePath);

    // Ensure the dashboard re-fetches server data and drops the deleted row.
    revalidatePath("/dashboard");
    // Trips list is filesystem-backed too.
    revalidatePath("/trips");

    return NextResponse.json({ ok: true, id: safeId });
  } catch (err) {
    const msg = err instanceof Error ? err.message : String(err);
    const status = /ENOENT/i.test(msg) ? 404 : 500;
    return NextResponse.json({ ok: false, error: msg }, { status });
  }
}
