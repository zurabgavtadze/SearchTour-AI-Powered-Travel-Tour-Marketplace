import { getAllTours } from "src/lib/tours/loaders";
import type { Tour } from "src/lib/tours/schema";

import TourCard from "src/components/TourCard/TourCard";

import styles from "./TripsPage.module.css";

export const dynamic = "force-dynamic";
export const revalidate = 0;

export default async function TripsPage() {
  const tours = await getAllTours();

  return (
    <main className={styles.container}>
      <header className={styles.header}>
        <h1 className={styles.title}>Trips</h1>
        <p className={styles.subtitle}>Browse all SearchTour trips and travel styles.</p>
      </header>

      <section className={styles.grid} aria-label="Trips catalog">
        {tours.map((tour: Tour) => (
          <TourCard key={tour.id} tour={tour} />
        ))}
      </section>
    </main>
  );
}
