import styles from "./TermsConditions.module.css";

export default function TermsConditionsPage() {
  return (
    <main className={styles.page}>
      <div className="container">
        <article className={styles.article}>
          <header className={styles.header}>
            <h1 className={styles.title}>Terms &amp; Conditions (SearchTour — Demo)</h1>
            <p className={styles.meta}>
              <strong>Effective date:</strong> 2025-12-31
              <br />
              <strong>Last updated:</strong> 2026-01-02
            </p>

            <p className={styles.intro}>
              These Terms &amp; Conditions (“Terms”) govern your access to and use of SearchTour (the “Platform”).
              SearchTour is a <strong>study/demo project</strong>. Any “booking,” “payment,” and “operator” concepts
              are simulated to support learning and reviewer testing.
            </p>

            <blockquote className={styles.notice}>
              Demo notice: This document is designed to be easy for an AI assistant to reference (RAG) and for reviewers
              to test. It is not legal advice and is not intended for real-world commercial launch.
            </blockquote>
          </header>

          <section className={styles.section}>
            <h2>1) What SearchTour is</h2>
            <p>
              SearchTour is a tour discovery and tour-management web app. Users can browse tours, view itineraries and
              policies, and (optionally) ask an AI assistant for planning help.
            </p>
          </section>

          <section className={styles.section}>
            <h2>2) Definitions</h2>
            <ul>
              <li>
                <strong>Tour</strong>: a multi-day travel product shown in the app.
              </li>
              <li>
                <strong>Operator</strong>: a hypothetical tour provider used for examples (not a real company).
              </li>
              <li>
                <strong>Booking request</strong>: user submits details to request a spot (demo).
              </li>
              <li>
                <strong>Deposit</strong>: partial payment to reserve a spot (demo).
              </li>
              <li>
                <strong>Departure date</strong>: the tour start date.
              </li>
            </ul>
          </section>

          <section className={styles.section}>
            <h2>3) Eligibility and use</h2>
            <ul>
              <li>You must be 18+ to submit booking requests (demo) or create an account (if enabled).</li>
              <li>You agree not to misuse the Platform (spam, abuse, hacking attempts, scraping, prompt injection).</li>
              <li>You are responsible for keeping any login credentials secure (if accounts are enabled).</li>
            </ul>
          </section>

          <section className={styles.section}>
            <h2>4) Tour listings and accuracy</h2>
            <ul>
              <li>Tour listings, prices, availability, and itineraries may change in the demo dataset.</li>
              <li>We aim for accuracy, but mistakes can happen. We may correct errors when found.</li>
              <li>Photos/maps are illustrative. Actual experiences can vary due to constraints.</li>
            </ul>
          </section>

          <section className={styles.section}>
            <h2>5) How booking works (demo flow)</h2>
            <ul>
              <li>You browse a tour and request a quote or submit a booking request.</li>
              <li>The Platform returns a quote with a price breakdown and rules (demo).</li>
              <li>A booking is “confirmed” (demo) when the Platform returns a confirmation and required payment is met.</li>
              <li>You must check confirmations and report errors promptly (names should match passports in real travel).</li>
            </ul>
          </section>

          <section className={styles.section}>
            <h2>6) Pricing, quote validity, and payment schedule (demo rules)</h2>
            <ul>
              <li><strong>Quote validity:</strong> 48 hours (demo).</li>
              <li><strong>Deposit:</strong> 20% due at confirmation (demo).</li>
              <li><strong>Balance due:</strong> 80% due 30 days before departure (demo).</li>
              <li>If booking within 30 days of departure: <strong>100% due immediately</strong> (demo).</li>
            </ul>
          </section>

          <section className={styles.section}>
            <h2>7) Changes requested by the traveler (demo rules)</h2>
            <ul>
              <li><strong>Name corrections:</strong> free within 24 hours, then €25 per traveler (demo).</li>
              <li><strong>Date change:</strong> allowed up to 14 days before departure if available; €50 change fee (demo).</li>
              <li><strong>Add-ons:</strong> may be added up to 7 days before departure if available (demo).</li>
            </ul>
          </section>

          <section className={styles.section}>
            <h2>8) Cancellation and refunds (demo rules)</h2>
            <p>Refunds are calculated from the <strong>total amount paid</strong> at the time you cancel.</p>
            <ul>
              <li><strong>30+ days before departure:</strong> 90% refund</li>
              <li><strong>15–29 days before departure:</strong> 50% refund</li>
              <li><strong>8–14 days before departure:</strong> 25% refund</li>
              <li><strong>0–7 days before departure or no-show:</strong> 0% refund</li>
            </ul>

            <p>
              <strong>Refund processing time (demo):</strong> refunds are processed within 5–10 business days after approval.
              Your bank/card may take additional time to show the refund.
            </p>

            <p><strong>Examples (demo):</strong></p>
            <ul>
              <li>Cancel 40 days before departure → 90% refund.</li>
              <li>Cancel 20 days before departure → 50% refund.</li>
              <li>Cancel 10 days before departure → 25% refund.</li>
              <li>Cancel 5 days before departure → 0% refund.</li>
            </ul>

            <p>
              <strong>Non-refundable items (demo):</strong> service fees (if shown), third-party tickets issued in your name,
              and add-ons already used before cancellation.
            </p>
          </section>

          <section className={styles.section}>
            <h2>9) Operator or itinerary changes (demo)</h2>
            <p>
              Minor changes may occur (activity order, similar accommodations). A <strong>major change</strong> (demo) includes
              date or destination changes, or a price increase above 20%.
            </p>
            <p>If a major change occurs, you may choose:</p>
            <ul>
              <li>accept the change, or</li>
              <li>request a full refund of amounts paid, or</li>
              <li>accept platform credit (demo).</li>
            </ul>
          </section>

          <section className={styles.section}>
            <h2>10) Force majeure (demo)</h2>
            <p>
              Force majeure includes events outside reasonable control (natural disasters, war, major transport shutdowns).
              If it prevents the tour, you may receive credit or a partial refund depending on non-recoverable costs (demo).
            </p>
          </section>

          <section className={styles.section}>
            <h2>11) AI assistant terms (if enabled)</h2>
            <ul>
              <li>The assistant provides informational help based on the Platform’s content and tool outputs.</li>
              <li>It may be wrong. Verify critical details with official sources in real life.</li>
              <li>Do not submit sensitive personal data into chat.</li>
            </ul>
          </section>

          <section className={styles.section}>
            <h2>12) Disclaimers and limitation of liability (demo)</h2>
            <ul>
              <li>The Platform is provided “as is” and “as available.”</li>
              <li>Travel involves risk. Content may be incomplete or outdated in a demo dataset.</li>
              <li>To the maximum extent permitted by law, liability is limited to amounts paid to SearchTour (if any).</li>
            </ul>
          </section>

          <section className={styles.section}>
            <h2>13) Governing law (demo)</h2>
            <p>
              These Terms are governed by the laws of Finland (demo), with disputes typically handled in Helsinki, Finland,
              unless mandatory consumer laws apply.
            </p>
          </section>

          <section className={styles.section}>
            <h2>14) Contact (demo)</h2>
            <p>
              Privacy: policy@searchtour.example
              <br />
              Support: support@searchtour.example
              <br />
              Office: Helsinki, Finland
            </p>
          </section>
        </article>
      </div>
    </main>
  );
}
