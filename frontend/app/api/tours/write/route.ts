import { promises as fs } from "fs";
import path from "path";

import { NextResponse } from "next/server";
import { revalidatePath } from "next/cache";

import { TourSchema } from "../../../../src/lib/tours/schema";


function toursDir(): string {
  // repoRoot/content/tours
  return path.join(process.cwd(), "content", "tours");
}

export async function POST(req: Request) {
  try {
    const body = await req.json();
    const result = TourSchema.safeParse(body);

    if (!result.success) {
      return NextResponse.json(
        {
          ok: false,
          error: "Validation failed",
          issues: result.error.issues.map((i) => ({ path: i.path, message: i.message })),
        },
        { status: 400 }
      );
    }

    const tour = result.data;
    const dir = toursDir();
    await fs.mkdir(dir, { recursive: true });

    const filePath = path.join(dir, `${tour.id}.json`);
    await fs.writeFile(filePath, JSON.stringify(tour, null, 2) + "\n", "utf-8");

  // Ensure UI reflects the new/updated tour immediately.
  revalidatePath("/trips");
  revalidatePath("/dashboard");
  // Detail pages are filesystem-backed; invalidate by route segment.
  revalidatePath(`/trips/${tour.slug}/${tour.id}`);

    // TODO: trigger RAG ingestion / vector embedding update here

    return NextResponse.json({ ok: true, id: tour.id, slug: tour.slug });
  } catch (err) {
    const msg = err instanceof Error ? err.message : String(err);
    return NextResponse.json({ ok: false, error: msg }, { status: 500 });
  }
}
