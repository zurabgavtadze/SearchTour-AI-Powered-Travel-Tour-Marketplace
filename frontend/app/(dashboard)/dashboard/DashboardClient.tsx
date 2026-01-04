"use client";

import { useMemo, useState } from "react";

import styles from "./Dashboard.module.css";

type ViewKey = "create" | "list";

type Props = {
  create: React.ReactNode;
  list: React.ReactNode;
};

export default function DashboardClient({ create, list }: Props) {
  const [view, setView] = useState<ViewKey>("create");

  const header = useMemo(() => {
    if (view === "create") {
      return { title: "Create Product", subtitle: "ACF-style tour editor (local-only)" };
    }
    return { title: "Listed Tours", subtitle: "Published tours (from content/tours/*.json)" };
  }, [view]);

  return (
    <div className={styles.page}>
      <aside className={styles.sidebar}>
        <div className={styles.brand}>SearchTour Admin</div>
        <div className={styles.note}>
          Demo Admin Dashboard – Local Content Editor
          <br />
          No auth. Writes directly to <code>content/tours</code>.
        </div>

        <nav className={styles.nav} aria-label="Dashboard">
          <button
            type="button"
            className={`${styles.navButton} ${view === "create" ? styles.navButtonActive : ""}`}
            onClick={() => setView("create")}
          >
            Create Product
          </button>
          <button
            type="button"
            className={`${styles.navButton} ${view === "list" ? styles.navButtonActive : ""}`}
            onClick={() => setView("list")}
          >
            Listed Tours
          </button>
        </nav>
      </aside>

      <main className={styles.main}>
        <div className={styles.panel}>
          <header className={styles.panelHeader}>
            <div>
              <h1 className={styles.h1}>{header.title}</h1>
              <p className={styles.subtitle}>{header.subtitle}</p>
            </div>
          </header>

          <section className={styles.card}>{view === "create" ? create : list}</section>
        </div>
      </main>
    </div>
  );
}
