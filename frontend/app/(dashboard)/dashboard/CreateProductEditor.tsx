"use client";

import Link from "next/link";
import { useMemo, useState } from "react";

import type { Tour } from "src/lib/tours/schema";
import { TourSchema } from "src/lib/tours/schema";

import styles from "./CreateProductEditor.module.css";

type StepKey =
  | "identity"
  | "pricing"
  | "forMe"
  | "overview"
  | "highlights"
  | "media"
  | "itinerary"
  | "included"
  | "excluded"
  | "publish";

type PublishResult =
  | { ok: true; id: string; slug: string }
  | { ok: false; error: string; issues?: Array<{ path: (string | number)[]; message: string }> };

type DraftListResult =
  | { ok: true; drafts: Array<{ id: string; filename: string }> }
  | { ok: false; error: string };

type DraftGetResult =
  | { ok: true; id: string; draft: unknown }
  | { ok: false; error: string };

type DraftWriteResult =
  | { ok: true; id: string }
  | { ok: false; error: string };

function createEmptyTour(): Tour {
  return {
    id: "",
    slug: "",
    title: "",

    price_eur: "0€",
    duration_days: 1,
    start_city: "",
    end_city: "",

    trip_type: "small_group",
    travel_style: "Classic",
    age_range: "all",
    service_level: "Easy",

    operator: "",
    overview: "",

    highlights: [""],

    cover_image: "/media/tours/NEW/cover.jpg",
    route_map_image: "/media/routes/NEW_route.png",

    itinerary: [
      {
        day: 1,
        title: "",
        from_city: "",
        to_city: "",
        description: "",
        image: "/media/tours/NEW/day1.jpg",
      },
    ],

    included: [
      { title: "Accommodation", description: "" },
      { title: "Transportation", description: "" },
      { title: "Meals", description: "" },
      { title: "Guide", description: "" },
    ],

    excluded: [{ title: "", description: "" }],

    gallery_images: ["/media/tours/NEW/gallery1.jpg"],
  };
}

function normalizeSlug(raw: string): string {
  return raw
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");
}

function formatPriceEurInput(raw: string): string {
  const trimmed = raw.trim().replace(/€+/g, "");
  if (!trimmed) return "€";
  return `${trimmed}€`;
}

function tourToErrorText(err: unknown): string {
  if (!(err instanceof Error)) return String(err);
  return err.message;
}

export default function CreateProductEditor() {
  const [step, setStep] = useState<StepKey>("identity");
  const [tour, setTour] = useState<Tour>(() => createEmptyTour());
  const [publishStatus, setPublishStatus] = useState<"idle" | "saving" | "ok" | "error">(
    "idle"
  );
  const [publishMessage, setPublishMessage] = useState<string>("");
  const [published, setPublished] = useState<{ id: string; slug: string } | null>(null);

  const [draftId, setDraftId] = useState<string>("");
  const [drafts, setDrafts] = useState<Array<{ id: string; filename: string }>>([]);
  const [draftStatus, setDraftStatus] = useState<"idle" | "loading" | "saving" | "deleting" | "ok" | "error">(
    "idle"
  );
  const [draftMessage, setDraftMessage] = useState<string>("");

  const stepOrder: Array<{ key: StepKey; label: string }> = useMemo(
    () => [
      { key: "identity", label: "1) Identity" },
      { key: "pricing", label: "2) Pricing & Logistics" },
      { key: "forMe", label: "3) Is this tour for me?" },
      { key: "overview", label: "4) Overview" },
      { key: "highlights", label: "5) Highlights" },
      { key: "media", label: "6) Media" },
      { key: "itinerary", label: "7) Itinerary" },
      { key: "included", label: "8) What's Included" },
      { key: "excluded", label: "9) What's Not Included" },
      { key: "publish", label: "Publish" },
    ],
    []
  );

  function goNext() {
    const idx = stepOrder.findIndex((s) => s.key === step);
    if (idx >= 0 && idx < stepOrder.length - 1) setStep(stepOrder[idx + 1].key);
  }
  function goPrev() {
    const idx = stepOrder.findIndex((s) => s.key === step);
    if (idx > 0) setStep(stepOrder[idx - 1].key);
  }

  async function publish() {
    setPublishStatus("saving");
    setPublishMessage("");
    setPublished(null);

    const parsed = TourSchema.safeParse(tour);
    if (!parsed.success) {
      const pretty = parsed.error.issues
        .map((i) => {
          const p = i.path.length ? i.path.join(".") : "(root)";
          return `• ${p}: ${i.message}`;
        })
        .join("\n");
      setPublishStatus("error");
      setPublishMessage(`Validation failed:\n${pretty}`);
      return;
    }

    try {
      const res = await fetch("/api/tours/write", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify(parsed.data),
      });

      const data = (await res.json()) as PublishResult;
      if (!res.ok || !data.ok) {
        const details = data.ok
          ? ""
          : data.issues?.map((i) => `• ${i.path.join(".")}: ${i.message}`).join("\n") ?? "";
        setPublishStatus("error");
        setPublishMessage([data.ok ? "" : data.error, details].filter(Boolean).join("\n"));
        return;
      }

      setPublishStatus("ok");
      setPublished({ id: data.id, slug: data.slug });
      setPublishMessage(`Published: content/tours/${data.id}.json`);
    } catch (err) {
      setPublishStatus("error");
      setPublishMessage(tourToErrorText(err));
    }
  }

  function draftKeyFromForm(): string {
    const id = tour.id.trim();
    const slug = tour.slug.trim();
    const base = id || slug;
    return (base || "draft").toLowerCase().replace(/[^a-z0-9_-]+/g, "-").replace(/(^-|-$)/g, "") || "draft";
  }

  async function refreshDrafts() {
    setDraftStatus("loading");
    setDraftMessage("");
    try {
      const res = await fetch("/api/drafts", { method: "GET" });
      const data = (await res.json().catch(() => null)) as DraftListResult | null;
      if (!res.ok || !data || ("ok" in data && data.ok === false)) {
        const err = data && "error" in data ? data.error : undefined;
        throw new Error(err || "Failed to load drafts");
      }
      setDrafts(data.drafts);
      setDraftStatus("ok");
    } catch (err) {
      setDraftStatus("error");
      setDraftMessage(tourToErrorText(err));
    }
  }

  async function saveDraft() {
    const key = (draftId.trim() || draftKeyFromForm()).trim();
    if (!key) {
      setDraftStatus("error");
      setDraftMessage("Draft id is required");
      return;
    }

    setDraftStatus("saving");
    setDraftMessage("");

    try {
      const res = await fetch(`/api/drafts/${encodeURIComponent(key)}`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          schema: "searchtour-tour-draft@1",
          savedAt: new Date().toISOString(),
          tour,
        }),
      });

      const data = (await res.json().catch(() => null)) as DraftWriteResult | null;
      if (!res.ok || !data || ("ok" in data && data.ok === false)) {
        const err = data && "error" in data ? data.error : undefined;
        throw new Error(err || `Failed to save draft ${key}`);
      }

      setDraftId(data.id);
      setDraftStatus("ok");
      setDraftMessage(`Draft saved: ${data.id}`);
      await refreshDrafts();
    } catch (err) {
      setDraftStatus("error");
      setDraftMessage(tourToErrorText(err));
    }
  }

  async function loadDraft(id: string) {
    const key = id.trim();
    if (!key) return;
    setDraftStatus("loading");
    setDraftMessage("");
    try {
      const res = await fetch(`/api/drafts/${encodeURIComponent(key)}`, { method: "GET" });
      const data = (await res.json().catch(() => null)) as DraftGetResult | null;
      if (!res.ok || !data || ("ok" in data && data.ok === false)) {
        const err = data && "error" in data ? data.error : undefined;
        throw new Error(err || `Failed to load draft ${key}`);
      }

      const payload = data.draft as any;
      const nextTour = (payload && typeof payload === "object" && "tour" in payload ? (payload.tour as Tour) : payload) as Tour;
      setTour(nextTour);
      setDraftId(key);

      setDraftStatus("ok");
      setDraftMessage(`Draft loaded: ${key}`);
    } catch (err) {
      setDraftStatus("error");
      setDraftMessage(tourToErrorText(err));
    }
  }

  async function deleteDraft(id: string) {
    const key = id.trim();
    if (!key) return;
    const ok = window.confirm(`Delete draft “${key}”? This removes the JSON file from content/drafts.`);
    if (!ok) return;

    setDraftStatus("deleting");
    setDraftMessage("");
    try {
      const res = await fetch(`/api/drafts/${encodeURIComponent(key)}`, { method: "DELETE" });
      const data = (await res.json().catch(() => null)) as DraftWriteResult | null;
      if (!res.ok || !data || ("ok" in data && data.ok === false)) {
        const err = data && "error" in data ? data.error : undefined;
        throw new Error(err || `Failed to delete draft ${key}`);
      }

      if (draftId.trim() === key) setDraftId("");
      setDraftStatus("ok");
      setDraftMessage(`Draft deleted: ${key}`);
      await refreshDrafts();
    } catch (err) {
      setDraftStatus("error");
      setDraftMessage(tourToErrorText(err));
    }
  }

  return (
    <div className={styles.stack}>
      <div className={styles.stepper}>
        {stepOrder.map((s) => (
          <button
            key={s.key}
            type="button"
            className={`${styles.stepPill} ${step === s.key ? styles.stepPillActive : ""}`}
            onClick={() => setStep(s.key)}
          >
            {s.label}
          </button>
        ))}
      </div>

      {step === "identity" && (
        <section className={styles.section}>
          <div className={styles.sectionHeader}>
            <h2 className={styles.h2}>Step 1 – Identity</h2>
            <p className={styles.hint}>Required; ID must be unique.</p>
          </div>

          <div className={styles.grid3}>
            <div className={styles.field}>
              <label className={styles.label}>Tour ID</label>
              <input
                className={styles.input}
                value={tour.id}
                onChange={(e) => setTour((t) => ({ ...t, id: e.target.value.trim() }))}
                placeholder="e.g. AB12C"
              />
            </div>
            <div className={styles.field}>
              <label className={styles.label}>Slug</label>
              <input
                className={styles.input}
                value={tour.slug}
                onChange={(e) => setTour((t) => ({ ...t, slug: normalizeSlug(e.target.value) }))}
                placeholder="e.g. tbilisi-to-yerevan"
              />
            </div>
            <div className={styles.field}>
              <label className={styles.label}>Title</label>
              <input
                className={styles.input}
                value={tour.title}
                onChange={(e) => setTour((t) => ({ ...t, title: e.target.value }))}
                placeholder="Tour title"
              />
            </div>
          </div>
        </section>
      )}

      {step === "pricing" && (
        <section className={styles.section}>
          <div className={styles.sectionHeader}>
            <h2 className={styles.h2}>Step 2 – Pricing & Logistics</h2>
            <p className={styles.hint}>Price is stored as a string and must end with €.</p>
          </div>

          <div className={styles.grid2}>
            <div className={styles.field}>
              <label className={styles.label}>Price (EUR)</label>
              <input
                className={styles.input}
                value={tour.price_eur}
                onChange={(e) => setTour((t) => ({ ...t, price_eur: formatPriceEurInput(e.target.value) }))}
                placeholder="e.g. 1290.00€"
              />
            </div>
            <div className={styles.field}>
              <label className={styles.label}>Duration (days)</label>
              <input
                className={styles.input}
                type="number"
                min={1}
                value={tour.duration_days}
                onChange={(e) => setTour((t) => ({ ...t, duration_days: Number(e.target.value || 1) }))}
              />
            </div>
            <div className={styles.field}>
              <label className={styles.label}>Start city</label>
              <input
                className={styles.input}
                value={tour.start_city}
                onChange={(e) => setTour((t) => ({ ...t, start_city: e.target.value }))}
              />
            </div>
            <div className={styles.field}>
              <label className={styles.label}>End city</label>
              <input
                className={styles.input}
                value={tour.end_city}
                onChange={(e) => setTour((t) => ({ ...t, end_city: e.target.value }))}
              />
            </div>
          </div>
        </section>
      )}

      {step === "forMe" && (
        <section className={styles.section}>
          <div className={styles.sectionHeader}>
            <h2 className={styles.h2}>Step 3 – Is this tour for me?</h2>
            <p className={styles.hint}>These drive badges and filtering later.</p>
          </div>

          <div className={styles.grid2}>
            <div className={styles.field}>
              <label className={styles.label}>Trip type</label>
              <select
                className={styles.select}
                value={tour.trip_type}
                onChange={(e) => setTour((t) => ({ ...t, trip_type: e.target.value as Tour["trip_type"] }))}
              >
                <option value="small_group">small_group</option>
                <option value="large_group">large_group</option>
                <option value="family">family</option>
                <option value="private">private</option>
              </select>
            </div>
            <div className={styles.field}>
              <label className={styles.label}>Travel style</label>
              <select
                className={styles.select}
                value={tour.travel_style}
                onChange={(e) =>
                  setTour((t) => ({ ...t, travel_style: e.target.value as Tour["travel_style"] }))
                }
              >
                <option value="Classic">Classic</option>
                <option value="Adventure">Adventure</option>
                <option value="Active">Active</option>
                <option value="Cultural / Heritage">Cultural / Heritage</option>
                <option value="Nature & Wildlife">Nature & Wildlife</option>
                <option value="Relaxed / Leisure">Relaxed / Leisure</option>
                <option value="Beach / Island Escape">Beach / Island Escape</option>
                <option value="Food & Wine">Food & Wine</option>
                <option value="Food & Wine (Culinary)">Food & Wine (Culinary)</option>
                <option value="Family-Friendly">Family-Friendly</option>
                <option value="Expedition">Expedition</option>
                <option value="Expedition / Off-the-Beaten-Path">
                  Expedition / Off-the-Beaten-Path
                </option>
              </select>
            </div>
            <div className={styles.field}>
              <label className={styles.label}>Age range</label>
              <select
                className={styles.select}
                value={tour.age_range}
                onChange={(e) => setTour((t) => ({ ...t, age_range: e.target.value as Tour["age_range"] }))}
              >
                <option value="all">all</option>
                <option value="+6">+6</option>
                <option value="+12">+12</option>
                <option value="+16">+16</option>
              </select>
            </div>
            <div className={styles.field}>
              <label className={styles.label}>Service level</label>
              <select
                className={styles.select}
                value={tour.service_level}
                onChange={(e) =>
                  setTour((t) => ({ ...t, service_level: e.target.value as Tour["service_level"] }))
                }
              >
                <option value="Easy">Easy</option>
                <option value="Medium">Medium</option>
                <option value="Active">Active</option>
                <option value="Explorer">Explorer</option>
              </select>
            </div>
          </div>
        </section>
      )}

      {step === "overview" && (
        <section className={styles.section}>
          <div className={styles.sectionHeader}>
            <h2 className={styles.h2}>Step 4 – Overview Content</h2>
            <p className={styles.hint}>Operator + overview paragraph shown on the product page.</p>
          </div>

          <div className={styles.grid2}>
            <div className={styles.field}>
              <label className={styles.label}>Operator</label>
              <input
                className={styles.input}
                value={tour.operator}
                onChange={(e) => setTour((t) => ({ ...t, operator: e.target.value }))}
              />
            </div>
            <div className={styles.field}>
              <label className={styles.label}>Overview</label>
              <textarea
                className={styles.textarea}
                value={tour.overview}
                onChange={(e) => setTour((t) => ({ ...t, overview: e.target.value }))}
              />
            </div>
          </div>
        </section>
      )}

      {step === "highlights" && (
        <section className={styles.section}>
          <div className={styles.sectionHeader}>
            <h2 className={styles.h2}>Step 5 – Highlights</h2>
            <p className={styles.hint}>Up to 5 lines.</p>
          </div>

          <div className={styles.rowFields}>
            {tour.highlights.map((h, idx) => (
              <div key={idx} className={styles.row}>
                <div className={styles.rowFields}>
                  <div className={styles.field}>
                    <label className={styles.label}>Highlight #{idx + 1}</label>
                    <input
                      className={styles.input}
                      value={h}
                      onChange={(e) =>
                        setTour((t) => ({
                          ...t,
                          highlights: t.highlights.map((v, i) => (i === idx ? e.target.value : v)),
                        }))
                      }
                    />
                  </div>
                </div>
                <div className={styles.rowActions}>
                  <button
                    type="button"
                    className={`${styles.button} ${styles.buttonDanger}`}
                    onClick={() =>
                      setTour((t) => ({
                        ...t,
                        highlights: t.highlights.filter((_, i) => i !== idx),
                      }))
                    }
                    disabled={tour.highlights.length <= 1}
                  >
                    Remove
                  </button>
                </div>
              </div>
            ))}

            <button
              type="button"
              className={styles.button}
              onClick={() =>
                setTour((t) => ({
                  ...t,
                  highlights: t.highlights.length >= 5 ? t.highlights : [...t.highlights, ""],
                }))
              }
              disabled={tour.highlights.length >= 5}
            >
              Add highlight
            </button>
          </div>
        </section>
      )}

      {step === "media" && (
        <section className={styles.section}>
          <div className={styles.sectionHeader}>
            <h2 className={styles.h2}>Step 6 – Media</h2>
            <p className={styles.hint}>Paths should point to files under frontend/public.</p>
          </div>

          <div className={styles.grid2}>
            <div className={styles.field}>
              <label className={styles.label}>Cover image path</label>
              <input
                className={styles.input}
                value={tour.cover_image}
                onChange={(e) => setTour((t) => ({ ...t, cover_image: e.target.value }))}
              />
            </div>
            <div className={styles.field}>
              <label className={styles.label}>Route map image path</label>
              <input
                className={styles.input}
                value={tour.route_map_image}
                onChange={(e) => setTour((t) => ({ ...t, route_map_image: e.target.value }))}
              />
            </div>
          </div>

          <div style={{ height: 12 }} />

          <div className={styles.sectionHeader}>
            <h2 className={styles.h2}>Gallery images</h2>
            <p className={styles.hint}>Up to 7 image paths.</p>
          </div>

          <div className={styles.rowFields}>
            {tour.gallery_images.map((g, idx) => (
              <div key={idx} className={styles.row}>
                <div className={styles.rowFields}>
                  <div className={styles.field}>
                    <label className={styles.label}>Image #{idx + 1}</label>
                    <input
                      className={styles.input}
                      value={g}
                      onChange={(e) =>
                        setTour((t) => ({
                          ...t,
                          gallery_images: t.gallery_images.map((v, i) => (i === idx ? e.target.value : v)),
                        }))
                      }
                    />
                  </div>
                </div>
                <div className={styles.rowActions}>
                  <button
                    type="button"
                    className={`${styles.button} ${styles.buttonDanger}`}
                    onClick={() =>
                      setTour((t) => ({
                        ...t,
                        gallery_images: t.gallery_images.filter((_, i) => i !== idx),
                      }))
                    }
                    disabled={tour.gallery_images.length <= 1}
                  >
                    Remove
                  </button>
                </div>
              </div>
            ))}

            <button
              type="button"
              className={styles.button}
              onClick={() =>
                setTour((t) => ({
                  ...t,
                  gallery_images:
                    t.gallery_images.length >= 7 ? t.gallery_images : [...t.gallery_images, ""],
                }))
              }
              disabled={tour.gallery_images.length >= 7}
            >
              Add gallery image
            </button>
          </div>
        </section>
      )}

      {step === "itinerary" && (
        <section className={styles.section}>
          <div className={styles.sectionHeader}>
            <h2 className={styles.h2}>Step 7 – Itinerary (Day-by-Day)</h2>
            <p className={styles.hint}>Matches the itinerary accordion on the public page.</p>
          </div>

          <div className={styles.rowFields}>
            {tour.itinerary.map((d, idx) => (
              <div key={idx} className={styles.row}>
                <div className={styles.rowFields}>
                  <div className={styles.grid2}>
                    <div className={styles.field}>
                      <label className={styles.label}>Day</label>
                      <input
                        className={styles.input}
                        type="number"
                        min={1}
                        value={d.day}
                        onChange={(e) =>
                          setTour((t) => ({
                            ...t,
                            itinerary: t.itinerary.map((v, i) =>
                              i === idx ? { ...v, day: Number(e.target.value || 1) } : v
                            ),
                          }))
                        }
                      />
                    </div>
                    <div className={styles.field}>
                      <label className={styles.label}>Day title</label>
                      <input
                        className={styles.input}
                        value={d.title}
                        onChange={(e) =>
                          setTour((t) => ({
                            ...t,
                            itinerary: t.itinerary.map((v, i) => (i === idx ? { ...v, title: e.target.value } : v)),
                          }))
                        }
                      />
                    </div>
                    <div className={styles.field}>
                      <label className={styles.label}>From city</label>
                      <input
                        className={styles.input}
                        value={d.from_city ?? ""}
                        onChange={(e) =>
                          setTour((t) => ({
                            ...t,
                            itinerary: t.itinerary.map((v, i) =>
                              i === idx ? { ...v, from_city: e.target.value } : v
                            ),
                          }))
                        }
                      />
                    </div>
                    <div className={styles.field}>
                      <label className={styles.label}>To city</label>
                      <input
                        className={styles.input}
                        value={d.to_city ?? ""}
                        onChange={(e) =>
                          setTour((t) => ({
                            ...t,
                            itinerary: t.itinerary.map((v, i) =>
                              i === idx ? { ...v, to_city: e.target.value } : v
                            ),
                          }))
                        }
                      />
                    </div>
                    <div className={styles.field}>
                      <label className={styles.label}>Description</label>
                      <textarea
                        className={styles.textarea}
                        value={d.description}
                        onChange={(e) =>
                          setTour((t) => ({
                            ...t,
                            itinerary: t.itinerary.map((v, i) =>
                              i === idx ? { ...v, description: e.target.value } : v
                            ),
                          }))
                        }
                      />
                    </div>
                    <div className={styles.field}>
                      <label className={styles.label}>Image path</label>
                      <input
                        className={styles.input}
                        value={d.image}
                        onChange={(e) =>
                          setTour((t) => ({
                            ...t,
                            itinerary: t.itinerary.map((v, i) => (i === idx ? { ...v, image: e.target.value } : v)),
                          }))
                        }
                      />
                    </div>
                  </div>
                </div>
                <div className={styles.rowActions}>
                  <button
                    type="button"
                    className={`${styles.button} ${styles.buttonDanger}`}
                    onClick={() =>
                      setTour((t) => ({
                        ...t,
                        itinerary: t.itinerary.filter((_, i) => i !== idx),
                      }))
                    }
                    disabled={tour.itinerary.length <= 1}
                  >
                    Remove
                  </button>
                </div>
              </div>
            ))}

            <button
              type="button"
              className={styles.button}
              onClick={() =>
                setTour((t) => ({
                  ...t,
                  itinerary: [
                    ...t.itinerary,
                    {
                      day: t.itinerary.length + 1,
                      title: "",
                      from_city: "",
                      to_city: "",
                      description: "",
                      image: "/media/tours/NEW/dayX.jpg",
                    },
                  ],
                }))
              }
            >
              Add day
            </button>
          </div>
        </section>
      )}

      {step === "included" && (
        <section className={styles.section}>
          <div className={styles.sectionHeader}>
            <h2 className={styles.h2}>Step 8 – What’s Included</h2>
            <p className={styles.hint}>Fixed list: Accommodation, Transportation, Meals, Guide.</p>
          </div>

          <div className={styles.grid2}>
            {tour.included.map((inc, idx) => (
              <div key={inc.title} className={styles.field}>
                <label className={styles.label}>{inc.title}</label>
                <textarea
                  className={styles.textarea}
                  value={inc.description}
                  onChange={(e) =>
                    setTour((t) => ({
                      ...t,
                      included: t.included.map((v, i) =>
                        i === idx ? { ...v, description: e.target.value } : v
                      ),
                    }))
                  }
                />
              </div>
            ))}
          </div>
        </section>
      )}

      {step === "excluded" && (
        <section className={styles.section}>
          <div className={styles.sectionHeader}>
            <h2 className={styles.h2}>Step 9 – What’s Not Included</h2>
            <p className={styles.hint}>Dynamic list: add/remove rows.</p>
          </div>

          <div className={styles.rowFields}>
            {tour.excluded.map((ex, idx) => (
              <div key={idx} className={styles.row}>
                <div className={styles.rowFields}>
                  <div className={styles.field}>
                    <label className={styles.label}>Title</label>
                    <input
                      className={styles.input}
                      value={ex.title}
                      onChange={(e) =>
                        setTour((t) => ({
                          ...t,
                          excluded: t.excluded.map((v, i) => (i === idx ? { ...v, title: e.target.value } : v)),
                        }))
                      }
                    />
                  </div>
                  <div className={styles.field}>
                    <label className={styles.label}>Description</label>
                    <textarea
                      className={styles.textarea}
                      value={ex.description}
                      onChange={(e) =>
                        setTour((t) => ({
                          ...t,
                          excluded: t.excluded.map((v, i) =>
                            i === idx ? { ...v, description: e.target.value } : v
                          ),
                        }))
                      }
                    />
                  </div>
                </div>
                <div className={styles.rowActions}>
                  <button
                    type="button"
                    className={`${styles.button} ${styles.buttonDanger}`}
                    onClick={() =>
                      setTour((t) => ({
                        ...t,
                        excluded: t.excluded.filter((_, i) => i !== idx),
                      }))
                    }
                    disabled={tour.excluded.length <= 1}
                  >
                    Remove
                  </button>
                </div>
              </div>
            ))}

            <button
              type="button"
              className={styles.button}
              onClick={() => setTour((t) => ({ ...t, excluded: [...t.excluded, { title: "", description: "" }] }))}
            >
              Add excluded item
            </button>
          </div>
        </section>
      )}

      {step === "publish" && (
        <section className={styles.section}>
          <div className={styles.sectionHeader}>
            <h2 className={styles.h2}>Final Step – Publish Tour</h2>
            <p className={styles.hint}>
              Validates with <span className={styles.mono}>TourSchema</span> and writes JSON to disk.
            </p>
          </div>

          <div className={styles.grid2}>
            <div style={{ gridColumn: "1 / -1" }}>
              <div className={styles.hint}>
                Drafts are local-only. Saved to <span className={styles.mono}>content/drafts/*.json</span>.
              </div>

              <div className={styles.grid2} style={{ marginTop: 10 }}>
                <div className={styles.field} style={{ gridColumn: "1 / -1" }}>
                  <label className={styles.label}>Draft id</label>
                  <input
                    className={styles.input}
                    value={draftId}
                    placeholder={draftKeyFromForm()}
                    onChange={(e) => setDraftId(e.target.value)}
                  />
                  <div className={styles.hint}>
                    Tip: leave blank to auto-generate from <span className={styles.mono}>id</span> or <span className={styles.mono}>slug</span>.
                  </div>
                </div>

                <button
                  type="button"
                  className={styles.button}
                  onClick={() => void refreshDrafts()}
                  disabled={draftStatus === "loading" || draftStatus === "saving" || draftStatus === "deleting"}
                >
                  Refresh drafts
                </button>

                <button
                  type="button"
                  className={styles.button}
                  onClick={() => void saveDraft()}
                  disabled={draftStatus === "saving" || draftStatus === "deleting"}
                >
                  {draftStatus === "saving" ? "Saving…" : "Save Draft"}
                </button>

                <button
                  type="button"
                  className={styles.button}
                  onClick={() => void loadDraft(draftId)}
                  disabled={!draftId.trim() || draftStatus === "loading" || draftStatus === "saving" || draftStatus === "deleting"}
                >
                  {draftStatus === "loading" ? "Loading…" : "Load Draft"}
                </button>

                <button
                  type="button"
                  className={`${styles.button} ${styles.buttonDanger}`}
                  onClick={() => void deleteDraft(draftId)}
                  disabled={!draftId.trim() || draftStatus === "loading" || draftStatus === "saving" || draftStatus === "deleting"}
                >
                  {draftStatus === "deleting" ? "Deleting…" : "Delete Draft"}
                </button>
              </div>

              {drafts.length ? (
                <div style={{ marginTop: 10 }}>
                  <div className={styles.hint} style={{ marginBottom: 6 }}>
                    Saved drafts:
                  </div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                    {drafts.map((d) => (
                      <button
                        key={d.id}
                        type="button"
                        className={styles.button}
                        onClick={() => void loadDraft(d.id)}
                        disabled={draftStatus === "loading" || draftStatus === "saving" || draftStatus === "deleting"}
                      >
                        {d.id}
                      </button>
                    ))}
                  </div>
                </div>
              ) : null}

              {draftMessage ? (
                <div className={draftStatus === "error" ? styles.msgErr : styles.msgOk} style={{ marginTop: 10 }}>
                  {draftMessage}
                </div>
              ) : null}
            </div>

            <button
              type="button"
              className={`${styles.button} ${styles.buttonPrimary}`}
              onClick={publish}
              disabled={publishStatus === "saving"}
            >
              {publishStatus === "saving" ? "Publishing..." : "Publish Tour"}
            </button>

            <button type="button" className={styles.button} onClick={() => setTour(createEmptyTour())}>
              Reset form
            </button>
          </div>

          {publishStatus === "ok" && (
            <div className={styles.msgOk}>
              <div className={styles.mono}>{publishMessage}</div>
              {published && (
                <div style={{ marginTop: 10 }}>
                  <Link href={`/trips/${published.slug}/${published.id}`}>Open public tour page</Link>
                </div>
              )}
            </div>
          )}

          {publishStatus === "error" && <div className={styles.msgErr}>{publishMessage}</div>}
        </section>
      )}

      <div className={styles.footer}>
        <button type="button" className={styles.button} onClick={goPrev} disabled={step === stepOrder[0].key}>
          Previous
        </button>
        <button
          type="button"
          className={styles.button}
          onClick={goNext}
          disabled={step === stepOrder[stepOrder.length - 1].key}
        >
          Next
        </button>
      </div>
    </div>
  );
}
