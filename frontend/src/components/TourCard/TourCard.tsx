import Image from "next/image";
import Link from "next/link";

import type { Tour } from "src/lib/tours/schema";

import styles from "./TourCard.module.css";

type HeadingLevel = 2 | 3 | 4 | 5 | 6;

type TourCardProps = {
  tour: Tour;
  headingLevel?: HeadingLevel;
  className?: string;
  priorityImage?: boolean;
  titleMaxChars?: number;
};


function RouteValue({ tour }: { tour: Tour }) {
  if (tour.start_city === tour.end_city) {
    return <>Start and end in {tour.start_city}</>;
  }

  return (
    <>
      From {tour.start_city} to {tour.end_city}
    </>
  );
}

function getDurationLabel(tour: Tour): string {
  return `${tour.duration_days} DAY TOUR`;
}

function splitEurPrice(value: string): { currency: "€"; number: string } {
  const trimmed = value.trim();
  // Price is stored like "1129€" in JSON; we display with a separate € symbol.
  const number = trimmed.replace(/€/g, "").trim();
  return { currency: "€", number: number || trimmed };
}

function truncateTitle(text: string, maxChars = 20): string {
  const clean = text.trim().replace(/\s+/g, " ");
  if (clean.length <= maxChars) return clean;

  // Prefer cutting at a word boundary, but don't cut too short.
  const slice = clean.slice(0, maxChars);
  const lastSpace = slice.lastIndexOf(" ");
  const cutoff = lastSpace >= Math.floor(maxChars * 0.6) ? lastSpace : maxChars;

  return clean.slice(0, cutoff).trimEnd() + "...";
}

export default function TourCard({
  tour,
  headingLevel = 3,
  className,
  priorityImage = false,
  titleMaxChars = 20,
}: TourCardProps) {
  const HeadingTag = (`h${headingLevel}` as const);

  const href = `/trips/${tour.slug}/${tour.id}`;
  const durationLabel = getDurationLabel(tour);
  const { currency, number } = splitEurPrice(tour.price_eur);

  const fullTitle = tour.title;
  const shortTitle = truncateTitle(fullTitle, titleMaxChars);

  return (
    <article
      className={[styles.card, className].filter(Boolean).join(" ")}
      aria-label={`${fullTitle} — view trip`}
    >
      <Link href={href} className={styles.mediaLink} aria-label={`Open ${fullTitle}`}>
        <div className={styles.imageWrapper}>
          <Image
            src={tour.cover_image}
            alt={fullTitle}
            fill
            sizes="(max-width: 700px) 100vw, (max-width: 1100px) 50vw, 33vw"
            className={styles.cardImage}
            priority={priorityImage}
          />
        </div>
      </Link>

      <div className={styles.body}>
        <header className={styles.cardHeader}>
          <p className={styles.kicker}>{durationLabel}</p>
          <HeadingTag className={styles.title} title={fullTitle}>
            {shortTitle}
          </HeadingTag>

          <p className={styles.route}>
            <RouteValue tour={tour} />
          </p>
          <p className={styles.serviceLevel}>{tour.service_level}</p>
        </header>

        <div className={styles.meta}>
          <p className={styles.priceRow}>
            <span className={styles.currency}>{currency}</span>
            <span className={styles.priceNumber}>{number}</span>
            <span className={styles.priceSuffix}>/ per person</span>
          </p>
        </div>

        <footer className={styles.cardFooter}>
          <Link href={href} className={styles.ctaButton}>
            View itinerary
          </Link>
        </footer>
      </div>
    </article>
  );
}
