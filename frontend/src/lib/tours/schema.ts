import { z } from "zod";

// price rules:
// - positive only
// - digits up to 6 before decimals
// - optional .00 (2 decimals if present)
// - ends with "€"
// Accept: "199€", "1235.00€"
// Reject: "-125€", "1 200€", "1234567€", "12.0€"
const PriceEurSchema = z
  .string()
  .regex(/^[0-9]{1,6}(?:\.[0-9]{2})?€$/, {
    message:
      'Invalid price_eur. Expected like "199€" or "1235.00€" (up to 6 digits, optional 2 decimals, ending with €).',
  })
  .refine((v) => !v.startsWith("-"), {
    message: "price_eur must be positive",
  });

const IncludedItemSchema = z.object({
  title: z.enum(["Accommodation", "Transportation", "Meals", "Guide"]),
  description: z.string().min(1),
});

const ExcludedItemSchema = z.object({
  title: z.string().min(1),
  description: z.string().min(1),
});

const ItineraryItemSchema = z.object({
  day: z.number().int().positive(),
  title: z.string().min(1),
  from_city: z.string().min(1).optional(),
  to_city: z.string().min(1).optional(),
  description: z.string().min(1),
  // Allow empty when drafting in dashboard; runtime components should handle missing images.
  image: z.string().optional().or(z.literal("")),
});

export const TourSchema = z.object({
  id: z.string().min(1),
  slug: z.string().min(1),
  title: z.string().min(1),

  price_eur: PriceEurSchema,
  duration_days: z.number().int().positive(),
  start_city: z.string().min(1),
  end_city: z.string().min(1),

  trip_type: z.enum(["small_group", "large_group", "family", "private"]),
  travel_style: z.enum([
    "Classic",
    "Adventure",
    "Active",
    "Cultural / Heritage",
    "Nature & Wildlife",
    "Relaxed / Leisure",
    "Beach / Island Escape",
    "Food & Wine (Culinary)",
    "Food & Wine",
    "Family-Friendly",
    "Expedition / Off-the-Beaten-Path",
    "Expedition",
  ]),
  age_range: z.enum(["all", "+6", "+12", "+16"]),
  service_level: z.enum(["Easy", "Medium", "Active", "Explorer"]),

  operator: z.string().min(1),
  overview: z.string().min(1),

  highlights: z.array(z.string().min(1)).max(5, { message: "highlights must be <= 5" }),

  cover_image: z.string().min(1),
  route_map_image: z.string().min(1),

  itinerary: z.array(ItineraryItemSchema).min(1),

  included: z.array(IncludedItemSchema).min(1),
  excluded: z.array(ExcludedItemSchema).min(1),

  gallery_images: z.array(z.string().min(1)).max(7, { message: "gallery_images must be <= 7" }),
});

export type Tour = z.infer<typeof TourSchema>;

export function parseTour(data: unknown): Tour {
  const result = TourSchema.safeParse(data);
  if (result.success) return result.data;

  // human-friendly error message for content authors
  const pretty = result.error.issues
    .map((i) => {
      const path = i.path.length ? i.path.join(".") : "(root)";
      return `• ${path}: ${i.message}`;
    })
    .join("\n");

  throw new Error(`Invalid tour content:\n${pretty}`);
}
