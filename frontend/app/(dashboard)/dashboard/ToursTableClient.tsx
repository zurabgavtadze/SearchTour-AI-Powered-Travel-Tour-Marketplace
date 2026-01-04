"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";

import styles from "./ToursList.module.css";
import type { Tour } from "../../../src/lib/tours/schema";

type Props = {
  tours: Tour[];
};

type Message =
  | { kind: "success"; text: string }
  | { kind: "error"; text: string }
  | null;

export default function ToursTableClient({ tours }: Props) {
  const router = useRouter();

  const [busyId, setBusyId] = useState<string | null>(null);
  const [message, setMessage] = useState<Message>(null);

  const rows = useMemo(() => tours ?? [], [tours]);

  async function handleDelete(tour: Tour) {
    const ok = window.confirm(
      `Delete tour “${tour.title}”? This removes the JSON file.`
    );
    if (!ok) return;

    setMessage(null);
    setBusyId(tour.id);

    try {
      const res = await fetch(`/api/tours/${encodeURIComponent(tour.id)}`, {
        method: "DELETE",
      });

      const data = (await res.json().catch(() => null)) as
        | { ok: true; id: string }
        | { ok: false; error?: string }
        | null;

      if (!res.ok || !data || ("ok" in data && data.ok === false)) {
        const err = data && "error" in data ? data.error : undefined;
        throw new Error(err || `Failed to delete ${tour.id}`);
      }

      setMessage({ kind: "success", text: `Deleted ${tour.id}` });

      // Refresh server components on this route so the deleted row disappears.
      router.refresh();
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      setMessage({ kind: "error", text: msg });
    } finally {
      setBusyId(null);
    }
  }

  return (
    <>
      {message ? (
        <div
          className={
            message.kind === "success" ? styles.noticeSuccess : styles.noticeError
          }
          role={message.kind === "error" ? "alert" : "status"}
        >
          {message.text}
        </div>
      ) : null}

      <div className={styles.tableWrap}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th>Title</th>
              <th>ID</th>
              <th>Slug</th>
              <th>Trip type</th>
              <th>Price</th>
              <th>Status</th>
              <th style={{ textAlign: "right" }}>Open</th>
              <th style={{ textAlign: "right" }}>Delete</th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={8} className={styles.empty}>
                  No tours found in <code>content/tours</code>.
                </td>
              </tr>
            ) : (
              rows.map((t) => (
                <tr key={t.id}>
                  <td>
                    <div className={styles.titleCell}>{t.title}</div>
                    <div className={styles.muted}>
                      {t.start_city} → {t.end_city} • {t.duration_days} days
                    </div>
                  </td>
                  <td className={styles.mono}>{t.id}</td>
                  <td className={styles.mono}>{t.slug}</td>
                  <td className={styles.mono}>{t.trip_type}</td>
                  <td className={styles.mono}>{t.price_eur}</td>
                  <td>
                    <span className={styles.badgePublished}>Stored</span>
                  </td>
                  <td style={{ textAlign: "right" }}>
                    <Link className={styles.link} href={`/trips/${t.slug}/${t.id}`}>
                      View →
                    </Link>
                  </td>
                  <td style={{ textAlign: "right" }}>
                    <button
                      type="button"
                      className={styles.deleteButton}
                      onClick={() => void handleDelete(t)}
                      disabled={busyId === t.id}
                    >
                      {busyId === t.id ? "Deleting…" : "Delete tour"}
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </>
  );
}
