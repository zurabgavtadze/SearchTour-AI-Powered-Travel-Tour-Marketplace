// Shared small app-only types live here when they don't have a better domain home.

export type TripType = "small_group" | "large_group" | "family" | "private";

export type TravelStyle =
  | "Classic"
  | "Adventure"
  | "Active"
  | "Cultural / Heritage"
  | "Nature & Wildlife"
  | "Relaxed / Leisure"
  | "Beach / Island Escape"
  | "Food & Wine (Culinary)"
  | "Food & Wine"
  | "Family-Friendly"
  | "Expedition / Off-the-Beaten-Path"
  | "Expedition";

export type AgeRange = "all" | "+6" | "+12" | "+16";

export type ServiceLevel = "Easy" | "Medium" | "Active" | "Explorer";
