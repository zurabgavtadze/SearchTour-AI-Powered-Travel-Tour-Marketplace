import Link from "next/link";

import styles from "./Dashboard.module.css";

export const dynamic = "force-dynamic";
export const revalidate = 0;

export default function DashboardLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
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
          <Link
            className={styles.navButton}
            href="/dashboard/create"
          >
            Create Product
          </Link>
          <Link
            className={styles.navButton}
            href="/dashboard/listed"
          >
            Listed Tours
          </Link>
        </nav>
      </aside>

      <main className={styles.main}>
        <div className={styles.panel}>
          <div className={styles.card}>{children}</div>
        </div>
      </main>
    </div>
  );
}
