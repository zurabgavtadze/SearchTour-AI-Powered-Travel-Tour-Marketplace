"use client";

import Image from "next/image";
import { useId, useMemo, useState } from "react";

import styles from "./ItineraryAccordion.module.css";

export type ItineraryItem = {
  day: number;
  title: string;
  from_city?: string;
  to_city?: string;
  description: string;
  image?: string;
};

export type ItineraryAccordionProps = {
  items: ItineraryItem[];
};

function routeLine(item: ItineraryItem): string | null {
  const from = item.from_city?.trim();
  const to = item.to_city?.trim();
  if (!from && !to) return null;
  if (from && to) return `${from} → ${to}`;
  return from ?? to ?? null;
}

function splitParagraphs(text: string): string[] {
  return text
    .split(/\n\n+/g)
    .map((p) => p.trim())
    .filter(Boolean);
}

export default function ItineraryAccordion({ items }: ItineraryAccordionProps) {
  const baseId = useId();

  const normalized = useMemo(() => {
    // Keep stable and predictable order (day 1..N) even if data is unsorted.
    return [...items].sort((a, b) => a.day - b.day);
  }, [items]);

  const [openDay, setOpenDay] = useState<number | null>(() => (normalized[0]?.day ?? null));

  if (normalized.length === 0) {
    return <p className={styles.empty}>No itinerary available yet.</p>;
  }

  return (
    <div className={styles.accordion}>
      {normalized.map((item) => {
        const isOpen = openDay === item.day;
        const buttonId = `${baseId}-btn-${item.day}`;
        const panelId = `${baseId}-panel-${item.day}`;
        const route = routeLine(item);

        return (
          <section key={item.day} className={styles.item}>
            <h3 className={styles.heading}>
              <button
                type="button"
                id={buttonId}
                className={styles.trigger}
                aria-expanded={isOpen}
                aria-controls={panelId}
                onClick={() => setOpenDay((prev) => (prev === item.day ? null : item.day))}
              >
                <span className={styles.dayPill}>Day {item.day}</span>
                <span className={styles.triggerTitle}>{item.title}</span>
                <span className={styles.chevron} aria-hidden="true">
                  {isOpen ? "−" : "+"}
                </span>
              </button>
            </h3>

            <div
              id={panelId}
              role="region"
              aria-labelledby={buttonId}
              className={styles.panel}
              hidden={!isOpen}
            >
              {route && <div className={styles.routeLine}>{route}</div>}

              <div className={styles.panelGrid}>
                <div className={styles.textCol}>
                  {splitParagraphs(item.description).map((p, idx) => (
                    <p key={idx} className={styles.paragraph}>
                      {p}
                    </p>
                  ))}
                </div>

                <div className={styles.imageCol}>
                  {item.image?.trim() ? (
                    <div className={styles.imageWrap}>
                      <Image
                        src={item.image}
                        alt={`Day ${item.day}: ${item.title}`}
                        fill
                        sizes="(max-width: 900px) 100vw, 420px"
                        className={styles.image}
                      />
                    </div>
                  ) : (
                    <div className={styles.imageWrap} aria-hidden="true" />
                  )}
                </div>
              </div>
            </div>
          </section>
        );
      })}
    </div>
  );
}
