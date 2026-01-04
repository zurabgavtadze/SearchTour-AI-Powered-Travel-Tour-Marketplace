import { readFile, readdir } from "node:fs/promises";
import path from "node:path";

// ESM import from TS is handled by Next/SWC in-app, but for a quick validation script
// we keep validation minimal here and rely on the real schema via ts-node later if desired.
// For now, just verify JSON parses and contains required top-level keys.

const repoRoot = path.resolve(process.cwd(), "..");
const toursDir = path.join(repoRoot, "content", "tours");

const requiredKeys = [
  "id",
  "slug",
  "title",
  "price_eur",
  "duration_days",
  "start_city",
  "end_city",
  "trip_type",
  "travel_style",
  "age_range",
  "service_level",
  "operator",
  "overview",
  "highlights",
  "cover_image",
  "route_map_image",
  "itinerary",
  "included",
  "excluded",
  "gallery_images",
];

const files = (await readdir(toursDir)).filter((f) => f.endsWith(".json"));

for (const f of files) {
  const filePath = path.join(toursDir, f);
  const raw = await readFile(filePath, "utf8");
  const data = JSON.parse(raw);

  const missing = requiredKeys.filter((k) => !(k in data));
  if (missing.length) {
    throw new Error(`${f} missing keys: ${missing.join(", ")}`);
  }
}

console.log(`OK: ${files.length} tour JSON files have expected keys.`);
