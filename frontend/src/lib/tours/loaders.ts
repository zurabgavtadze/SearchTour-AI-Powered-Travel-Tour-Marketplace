import "server-only";

import { promises as fs } from "fs";
import path from "path";

import { unstable_noStore as noStore } from "next/cache";

import type { Tour } from "./schema";
import { parseTour } from "./schema";

function toursDir(): string {
    // repoRoot/content/tours
  return path.join(process.cwd(), "content", "tours");
}


async function readTourFile(filePath: string): Promise<Tour> {
  const raw = await fs.readFile(filePath, "utf-8");
  const data: unknown = JSON.parse(raw);
  try {
    return parseTour(data);
  } catch (err) {
    const name = path.basename(filePath);
    const msg = err instanceof Error ? err.message : String(err);
    throw new Error(`Tour file ${name} is invalid.\n${msg}`);
  }
}

export async function getAllTours(): Promise<Tour[]> {
  // Tours are edited locally (create/delete) during runtime.
  // Ensure Next doesn't cache this and accidentally serve stale lists.
  noStore();
  const dir = toursDir();
  const entries = await fs.readdir(dir);

  const jsonFiles = entries.filter((f) => f.toLowerCase().endsWith(".json"));

  const tours = await Promise.all(jsonFiles.map((f) => readTourFile(path.join(dir, f))));

  return tours.sort((a, b) => a.title.localeCompare(b.title));
}

export async function getTourById(id: string): Promise<Tour | null> {
  // Same rationale as above: content can change while the server is running.
  noStore();
  const dir = toursDir();
  const filePath = path.join(dir, `${id}.json`);

  try {
    return await readTourFile(filePath);
  } catch (err) {
    // Missing file should return null; invalid file should still throw.
    if (err instanceof Error && /no such file or directory/i.test(err.message)) return null;
    if (err instanceof Error && /ENOENT/i.test(err.message)) return null;
    throw err;
  }
}

export async function getTourBySlugAndId(slug: string, id: string): Promise<Tour | null> {
  const tour = await getTourById(id);
  if (!tour) return null;
  if (tour.slug !== slug) return null;
  return tour;
}
