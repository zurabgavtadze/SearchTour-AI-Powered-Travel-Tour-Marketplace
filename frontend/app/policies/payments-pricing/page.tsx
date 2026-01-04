import Link from "next/link";
import styles from "./PaymentsPricing.module.css";

export default function PaymentsPricingPage() {
  return (
    <main className={styles.container}>
      <header className={styles.header}>
        <h1 className={styles.title}>Payments &amp; Pricing</h1>
        <p className={styles.meta}>Last updated: 2026-01-02</p>
      </header>

      <section className={styles.note} aria-label="Important notice">
        <p>
          Important: SearchTour is a study project. Payment features are simulated for reviewer
          testing; nothing is charged. Do not enter real card numbers or sensitive info.
        </p>
      </section>

      <section className={styles.section} aria-labelledby="pricing-you-see">
        <h2 id="pricing-you-see" className={styles.sectionTitle}>
          1) Pricing you see
        </h2>
        <ul className={styles.list}>
          <li>Prices are examples and may be rounded.</li>
          <li>Currency is EUR unless stated otherwise.</li>
          <li>
            A quote may include base tour price, add-ons, and an optional platform/service fee.
          </li>
          <li>Taxes/fees may be shown as separate lines; if shown, they are estimates.</li>
        </ul>
      </section>

      <section className={styles.section} aria-labelledby="quotes-and-changes">
        <h2 id="quotes-and-changes" className={styles.sectionTitle}>
          2) Quotes and price changes
        </h2>
        <ul className={styles.list}>
          <li>
            Quotes expire after 48 hours. If a quote expires, the platform may recalculate the total.
          </li>
          <li>
            After a booking is confirmed, the total stays the same unless you change dates,
            travelers, or add-ons, or the platform fixes a clear pricing error.
          </li>
        </ul>
      </section>

      <section className={styles.section} aria-labelledby="payment-methods">
        <h2 id="payment-methods" className={styles.sectionTitle}>
          3) Payment methods (simulated)
        </h2>
        <ul className={styles.list}>
          <li>“Pay by card” and “bank transfer” actions create a receipt record in the UI.</li>
          <li>Card data is not collected and no real payment processor is connected.</li>
        </ul>
      </section>

      <section className={styles.section} aria-labelledby="payment-timeline">
        <h2 id="payment-timeline" className={styles.sectionTitle}>
          4) Payment timeline
        </h2>
        <ul className={styles.list}>
          <li>
            Standard: a 20% deposit is due at confirmation; the remaining balance is due 30 days
            before departure.
          </li>
          <li>If you book within 30 days of departure, full payment is due at confirmation.</li>
          <li>Late payment: reservations may be released after a 48-hour grace period.</li>
        </ul>
      </section>

      <section className={styles.section} aria-labelledby="discounts-fees-refunds">
        <h2 id="discounts-fees-refunds" className={styles.sectionTitle}>
          5) Discounts, fees, and refunds
        </h2>
        <ul className={styles.list}>
          <li>Promo codes (if available) apply once per booking and only to eligible items.</li>
          <li>Service fees (if shown) are non-refundable.</li>
          <li>
            Refund amounts follow the{" "}
            <Link className={styles.inlineLink} href="/policies/booking-cancellations">
              Booking &amp; Cancellations
            </Link>{" "}
            rules; approved refunds are usually processed within 5–10 business days, plus any
            bank/card posting time.
          </li>
        </ul>
      </section>

      <section className={styles.section} aria-labelledby="receipts">
        <h2 id="receipts" className={styles.sectionTitle}>
          6) Receipts
        </h2>
        <ul className={styles.list}>
          <li>The confirmation screen shows a line-by-line breakdown and a reference ID.</li>
          <li>If you provide an email, a copy may be sent for testing and recordkeeping.</li>
        </ul>
      </section>

      <hr className={styles.divider} />

      <section className={styles.contact} aria-label="Contact">
        <p>
          Contact:{" "}
          <a className={styles.inlineLink} href="mailto:support@searchtour.example">
            support@searchtour.example
          </a>{" "}
          |{" "}
          <a className={styles.inlineLink} href="mailto:policy@searchtour.example">
            policy@searchtour.example
          </a>
        </p>
      </section>
    </main>
  );
}
