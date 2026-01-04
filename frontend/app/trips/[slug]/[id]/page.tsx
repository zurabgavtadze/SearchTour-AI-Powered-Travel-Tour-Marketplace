import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";

import { getTourBySlugAndId } from "src/lib/tours/loaders";
import ItineraryAccordion from "src/components/ItineraryAccordion/ItineraryAccordion";
import ToggleList from "src/components/ToggleList/ToggleList";

import styles from "./TourPage.module.css";

export const dynamic = "force-dynamic";
export const revalidate = 0;

function tripTypeLabel(
  tripType: "small_group" | "large_group" | "family" | "private"
): string {
  switch (tripType) {
    case "small_group":
      return "Small group";
    case "large_group":
      return "Large group";
    case "family":
      return "Family";
    case "private":
      return "Private";
    default:
      return tripType;
  }
}

export default async function TourPage(props: {
  params: Promise<{ slug: string; id: string }>;
}) {
  const { slug, id } = await props.params;

  const tour = await getTourBySlugAndId(slug, id);
  if (!tour) notFound();

  return (
    <main className={styles.container}>
      {/* A) Hero */}
      <header className={styles.hero}>
        <div className={styles.heroImage}>
          <Image
            src={tour.cover_image}
            alt={tour.title}
            fill
            priority
            sizes="100vw"
            className={styles.heroImg}
          />
          <div className={styles.heroOverlay} />
        </div>

        <div className={styles.heroContent}>
          <h1 className={styles.title}>{tour.title}</h1>

          <div className={styles.factsRow}>
            <span className={styles.fact}>{tour.duration_days} days</span>
            <span className={styles.fact}>
              {tour.start_city} → {tour.end_city}
            </span>
            <span className={styles.badge}>{tripTypeLabel(tour.trip_type)}</span>
            <span className={styles.price}>{tour.price_eur}</span>
          </div>

          <div className={styles.ctaRow}>
            <Link
              className={styles.primaryCta}
              href={`/assistant?tourId=${encodeURIComponent(tour.id)}`}
            >
              Ask about this tour
            </Link>
            <Link className={styles.secondaryCta} href="/trips">
              View all trips
            </Link>
          </div>
        </div>
      </header>

      {/* B) Overview */}
      <section className={styles.section} aria-labelledby="overview">
        <h2 id="overview" className={styles.h2}>
          Overview
        </h2>
        <p className={styles.text}>{tour.overview}</p>
        <p className={styles.operator}>
          <span className={styles.operatorLabel}>Operator:</span> {tour.operator}
        </p>
      </section>

      {/* C) Is this tour for me? */}
      <section className={styles.section} aria-labelledby="for-me">
        <h2 id="for-me" className={styles.h2}>
          Is this tour for me?
        </h2>
        <div className={styles.badgesGrid}>
          <div className={styles.badgeBlock}>
            <div className={styles.badgeLabel}>Trip type</div>
            <div className={styles.badgeValue}>{tripTypeLabel(tour.trip_type)}</div>
          </div>
          <div className={styles.badgeBlock}>
            <div className={styles.badgeLabel}>Travel style</div>
            <div className={styles.badgeValue}>{tour.travel_style}</div>
          </div>
          <div className={styles.badgeBlock}>
            <div className={styles.badgeLabel}>Age range</div>
            <div className={styles.badgeValue}>{tour.age_range}</div>
          </div>
          <div className={styles.badgeBlock}>
            <div className={styles.badgeLabel}>Service level</div>
            <div className={styles.badgeValue}>{tour.service_level}</div>
          </div>
        </div>
      </section>

      {/* D) Highlights */}
      {tour.highlights.length > 0 && (
        <section className={styles.section} aria-labelledby="highlights">
          <h2 id="highlights" className={styles.h2}>
            Highlights
          </h2>
          <ul className={styles.bullets}>
            {tour.highlights.map((h) => (
              <li key={h} className={styles.bulletItem}>
                {h}
              </li>
            ))}
          </ul>
        </section>
      )}

      {/* E) Itinerary */}
      <section className={styles.section} aria-labelledby="itinerary">
        <h2 id="itinerary" className={styles.h2}>
          Day by day itinerary
        </h2>
        <ItineraryAccordion items={tour.itinerary} />
      </section>

      {/* F) Route map */}
      <section className={styles.section} aria-labelledby="route-map">
        <h2 id="route-map" className={styles.h2}>
          Route map
        </h2>
        <div className={styles.mediaBlock}>
          <div className={styles.mediaAspect}>
            <Image
              src={tour.route_map_image}
              alt={`${tour.title} route map`}
              fill
              sizes="(max-width: 900px) 100vw, 900px"
              className={styles.mediaImage}
            />
          </div>
        </div>
      </section>

      {/* G) Included */}
      <section className={styles.section} aria-labelledby="included">
        <h2 id="included" className={styles.h2}>
          Included
        </h2>
        <ToggleList title="What's included" items={tour.included} />
      </section>

      {/* H) Not included */}
      <section className={styles.section} aria-labelledby="not-included">
        <h2 id="not-included" className={styles.h2}>
          Not included
        </h2>
        <ToggleList title="What's not included" items={tour.excluded} />
      </section>

      {/* I) Gallery */}
      {tour.gallery_images.length > 0 && (
        <section className={styles.section} aria-labelledby="gallery">
          <h4 id="gallery" className={styles.h4}>
            More of {tour.title}
          </h4>
          <div className={styles.galleryGrid}>
            {tour.gallery_images.slice(0, 7).map((src) => (
              <div key={src} className={styles.galleryItem}>
                <Image
                  src={src}
                  alt={`${tour.title} photo`}
                  fill
                  sizes="(max-width: 700px) 100vw, (max-width: 1100px) 50vw, 33vw"
                  className={styles.galleryImage}
                />
              </div>
            ))}
          </div>
        </section>
      )}
    </main>
  );
}



















