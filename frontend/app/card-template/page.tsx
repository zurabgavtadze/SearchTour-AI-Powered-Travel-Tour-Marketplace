import Link from "next/link";

import { getAllTours } from "src/lib/tours/loaders";
import type { Tour } from "src/lib/tours/schema";

import TourCard from "src/components/TourCard/TourCard";

import styles from "./CardTemplate.module.css";

export const dynamic = "force-dynamic";
export const revalidate = 0;

type SearchParams = Record<string, string | string[] | undefined>;

function firstParamValue(value: string | string[] | undefined): string | undefined {
  if (typeof value === "string") return value;
  if (Array.isArray(value)) return value[0];
  return undefined;
}

export default async function CardTemplatePage({
  searchParams,
}: {
  searchParams?: Promise<SearchParams>;
}) {
  const tours = await getAllTours();

  const params = searchParams ? await searchParams : undefined;

  const idParam = firstParamValue(params?.id);
  const slugParam = firstParamValue(params?.slug);

  let warning: string | null = null;

  const firstTour = tours[0];
  let selectedTour: Tour | undefined = firstTour;

  if (idParam) {
    const foundById = tours.find((t) => t.id === idParam);
    if (foundById) {
      selectedTour = foundById;
    } else {
      warning = `No tour found with id "${idParam}". Showing the first tour instead.`;
      selectedTour = firstTour;
    }
  } else if (slugParam) {
    const foundBySlug = tours.find((t) => t.slug === slugParam);
    if (foundBySlug) selectedTour = foundBySlug;
  }

  return (
    <main className={styles.page}>
      <div className={styles.container}>
        <header className={styles.header}>
          <h1 className={styles.title}>Tour Card Template</h1>
          <p className={styles.subtitle}>
            This is a design sandbox page for tweaking the Tour Card styling in isolation.
          </p>
          <p className={styles.tip}>
            Tip: use <code>/card-template?id=YOUR_ID</code> to preview a specific tour.
          </p>
        </header>

        {tours.length === 0 ? (
          <section className={styles.empty} aria-label="No tours">
            <p className={styles.emptyText}>
              No tours found. Create one in the dashboard to preview cards.
            </p>
            <Link href="/dashboard/create" className={styles.emptyLink}>
              Go to Create Tour
            </Link>
          </section>
        ) : (
          <section className={styles.grid} aria-label="Tour card preview">
            {warning ? <p className={styles.warning}>{warning}</p> : null}
            {selectedTour ? <TourCard key={selectedTour.id} tour={selectedTour} /> : null}
          </section>
        )}
      </div>
    </main>
  );
}
