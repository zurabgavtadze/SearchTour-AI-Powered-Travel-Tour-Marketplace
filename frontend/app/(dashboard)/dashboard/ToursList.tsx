import Link from "next/link";

import styles from "./ToursList.module.css";
import { getAllTours } from "src/lib/tours/loaders";
import type { Tour } from "src/lib/tours/schema";
import ToursTableClient from "./ToursTableClient";

export default async function ToursList() {
  const tours = await getAllTours();

  return (
    <div className={styles.wrap}>
      <div className={styles.headerRow}>
        <div>
          <h2 className={styles.h2}>Published tours</h2>
          <p className={styles.sub}>Loaded from <code>content/tours/*.json</code>.</p>
        </div>
        <Link className={styles.primaryLink} href="/dashboard">
          Create new
        </Link>
      </div>

      <ToursTableClient tours={tours as Tour[]} />

      <p className={styles.note}>
        Tip: you can edit by publishing again with the same <code>id</code> (the JSON file will be
        overwritten).
      </p>
    </div>
  );
}
