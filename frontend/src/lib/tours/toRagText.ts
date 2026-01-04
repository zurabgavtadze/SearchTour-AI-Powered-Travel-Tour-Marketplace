import type { Tour } from "./schema";

export type RagDoc = {
  id: string;
  type: string;
  metadata: Record<string, string | number | boolean>;
  text: string;
};

function baseMetadata(tour: Tour): RagDoc["metadata"] {
  return {
    tourId: tour.id,
    slug: tour.slug,
    trip_type: tour.trip_type,
    travel_style: tour.travel_style,
    duration_days: tour.duration_days,
    start_city: tour.start_city,
    end_city: tour.end_city,
  };
}

function clean(s: string): string {
  return s
    .replace(/\r\n/g, "\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

function bulletList(items: string[]): string {
  return items
    .map((i) => i.trim())
    .filter(Boolean)
    .map((i) => `- ${i}`)
    .join("\n");
}

export function tourToRagDocuments(tour: Tour): RagDoc[] {
  const meta = baseMetadata(tour);

  const docs: RagDoc[] = [];

  // Overview
  docs.push({
    id: `${tour.id}::overview`,
    type: "overview",
    metadata: meta,
    text: clean(
      [
        `Tour: ${tour.title}`,
        "Overview:",
        tour.overview,
        `Operator: ${tour.operator}`,
        `Price: ${tour.price_eur}`,
      ].join("\n")
    ),
  });

  // Highlights
  if (tour.highlights?.length) {
    docs.push({
      id: `${tour.id}::highlights`,
      type: "highlights",
      metadata: meta,
      text: clean([`Tour: ${tour.title}`, "Highlights:", bulletList(tour.highlights)].join("\n")),
    });
  }

  // Itinerary days
  for (const day of tour.itinerary ?? []) {
    const routeBits = [day.from_city, day.to_city].filter(Boolean);
    const route =
      routeBits.length === 2
        ? `${String(day.from_city)} → ${String(day.to_city)}`
        : routeBits.length === 1
          ? String(routeBits[0])
          : "";

    docs.push({
      id: `${tour.id}::day-${day.day}`,
      type: "itinerary_day",
      metadata: {
        ...meta,
        day: day.day,
      },
      text: clean(
        [
          `Tour: ${tour.title}`,
          `Day ${day.day}: ${day.title}`,
          route ? `Route: ${route}` : "",
          "Details:",
          day.description,
        ]
          .filter(Boolean)
          .join("\n")
      ),
    });
  }

  // Included
  if (tour.included?.length) {
    docs.push({
      id: `${tour.id}::included`,
      type: "included",
      metadata: meta,
      text: clean(
        [
          `Tour: ${tour.title}`,
          "What's included:",
          tour.included.map((i) => clean([`- ${i.title}`, `  ${i.description}`].join("\n"))).join("\n"),
        ].join("\n")
      ),
    });
  }

  // Excluded
  if (tour.excluded?.length) {
    docs.push({
      id: `${tour.id}::excluded`,
      type: "excluded",
      metadata: meta,
      text: clean(
        [
          `Tour: ${tour.title}`,
          "What's not included:",
          tour.excluded.map((i) => clean([`- ${i.title}`, `  ${i.description}`].join("\n"))).join("\n"),
        ].join("\n")
      ),
    });
  }

  return docs;
}
