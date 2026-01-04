"use client";

import { useId, useMemo, useState } from "react";

import styles from "./ToggleList.module.css";

export type ToggleListItem = {
  title: string;
  description: string;
};

export type ToggleListProps = {
  title: string;
  items: ToggleListItem[];
};

function splitParagraphs(text: string): string[] {
  return text
    .split(/\n\n+/g)
    .map((p) => p.trim())
    .filter(Boolean);
}

export default function ToggleList({ title, items }: ToggleListProps) {
  const baseId = useId();

  const safeItems = useMemo(() => items ?? [], [items]);

  const [openMap, setOpenMap] = useState<Record<string, boolean>>({});

  if (!safeItems.length) {
    return (
      <section className={styles.wrapper}>
        <h2 className={styles.title}>{title}</h2>
        <p className={styles.empty}>No items listed.</p>
      </section>
    );
  }

  return (
    <section className={styles.wrapper}>
      <h2 className={styles.title}>{title}</h2>

      <div className={styles.list}>
        {safeItems.map((item, idx) => {
          const key = `${idx}-${item.title}`;
          const isOpen = Boolean(openMap[key]);
          const buttonId = `${baseId}-btn-${idx}`;
          const panelId = `${baseId}-panel-${idx}`;

          return (
            <div key={key} className={styles.row}>
              <button
                type="button"
                id={buttonId}
                className={styles.trigger}
                aria-expanded={isOpen}
                aria-controls={panelId}
                onClick={() =>
                  setOpenMap((prev) => ({
                    ...prev,
                    [key]: !prev[key],
                  }))
                }
              >
                <span className={styles.rowTitle}>{item.title}</span>
                <span className={styles.chevron} aria-hidden="true">
                  {isOpen ? "−" : "+"}
                </span>
              </button>

              <div
                id={panelId}
                role="region"
                aria-labelledby={buttonId}
                className={styles.panel}
                hidden={!isOpen}
              >
                {splitParagraphs(item.description).map((p, pIdx) => (
                  <p key={pIdx} className={styles.paragraph}>
                    {p}
                  </p>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
