import Link from "next/link";
import styles from "./PoliciesIndex.module.css";

const POLICY_LINKS = [
  {
    title: "Privacy Policy",
    href: "/policies/privacy-policy",
    description: "What data is collected in this demo, how it’s used, retention, and AI/RAG notes.",
  },
  {
    title: "Terms & Conditions",
    href: "/policies/terms-conditions",
    description: "Demo terms, definitions, platform rules, liability limits, and governing law.",
  },
  {
    title: "Booking & Cancellations",
    href: "/policies/booking-cancellations",
    description: "How booking works, payment timeline, cancellation brackets, and refund timing.",
  },
  {
    title: "Payments & Pricing",
    href: "/policies/payments-pricing",
    description: "Pricing basics, quote validity, payment methods (simulated), receipts, and fees.",
  },
];

export default function PoliciesIndexPage() {
  return (
    <main className={styles.container}>
      <header className={styles.header}>
        <h1 className={styles.title}>Policies</h1>
        <p className={styles.subtitle}>
          Quick links to policy pages used for reviewer testing and AI assistant (RAG) references.
        </p>
      </header>

      <section className={styles.grid} aria-label="Policy links">
        {POLICY_LINKS.map((item) => (
          <Link key={item.href} href={item.href} className={styles.card}>
            <div className={styles.cardTop}>
              <h2 className={styles.cardTitle}>{item.title}</h2>
              <span className={styles.cardArrow} aria-hidden="true">
                →
              </span>
            </div>
            <p className={styles.cardDesc}>{item.description}</p>
            <p className={styles.cardUrl}>{item.href}</p>
          </Link>
        ))}
      </section>
    </main>
  );
}
