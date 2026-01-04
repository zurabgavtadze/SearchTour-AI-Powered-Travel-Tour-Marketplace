import styles from "./BookingCancellations.module.css";

export default function BookingCancellationsPage() {
  return (
    <main className={styles.page}>
      <div className="container">
        <article className={styles.article} aria-labelledby="bc-title">
          <header className={styles.header}>
            <h1 id="bc-title" className={styles.title}>
              Booking &amp; Cancellations (Quick Guide — Demo)
            </h1>

            <p className={styles.meta}>
              <strong>Last updated:</strong> 2026-01-02
              <br />
              <strong>Important:</strong> SearchTour is a <strong>study/demo project</strong>. These are sample rules
              for learning and reviewer testing.
            </p>

            <p className={styles.intro}>
              This page is written to be easy for the AI assistant to cite (RAG). It includes clear definitions,
              fixed timelines, and examples so the assistant can answer “what happens if…” questions without guessing.
            </p>

            <blockquote className={styles.notice}>
              Demo notice: Tours, prices, payments, and operators are simulated. Do not enter sensitive personal
              data (passport numbers, medical records, payment card details).
            </blockquote>
          </header>

          <section className={styles.section} aria-labelledby="bc-summary">
            <h2 id="bc-summary">1) Quick summary</h2>
            <ul>
              <li><strong>Quote validity:</strong> 48 hours</li>
              <li><strong>Deposit:</strong> 20% to reserve</li>
              <li><strong>Balance due:</strong> 30 days before departure</li>
              <li><strong>Refund processing:</strong> 5–10 business days after approval</li>
              <li><strong>Refund amount:</strong> depends on how many days before departure you cancel</li>
            </ul>
          </section>

          <section className={styles.section} aria-labelledby="bc-defs">
            <h2 id="bc-defs">2) Definitions</h2>
            <ul>
              <li><strong>Booking request:</strong> you submit details to request a spot (demo).</li>
              <li><strong>Confirmation:</strong> the platform confirms your booking request (demo).</li>
              <li><strong>Deposit:</strong> partial payment to reserve a spot (demo).</li>
              <li><strong>Departure date:</strong> the start date of the tour.</li>
              <li><strong>Amounts paid:</strong> total you have paid so far (deposit + any balance).</li>
              <li><strong>No-show:</strong> you do not arrive for the tour start/check-in.</li>
            </ul>
          </section>

          <section className={styles.section} aria-labelledby="bc-flow">
            <h2 id="bc-flow">3) How booking works (demo flow)</h2>
            <ol>
              <li>Choose a tour and click <strong>Calculate quote</strong> or <strong>Request booking</strong>.</li>
              <li>Enter traveler count, dates, and optional add-ons.</li>
              <li>Receive a <strong>Quote</strong> (price breakdown + rules).</li>
              <li>Submit a <strong>Booking request</strong> (demo).</li>
              <li>Receive a <strong>Booking confirmation</strong> (demo) with payment deadlines and cancellation rules.</li>
              <li>Before departure, receive a <strong>final checklist</strong> (demo).</li>
            </ol>
          </section>

          <section className={styles.section} aria-labelledby="bc-pricing">
            <h2 id="bc-pricing">4) Pricing and quotes</h2>
            <ul>
              <li>Prices are examples and may be rounded.</li>
              <li>A quote is valid for <strong>48 hours</strong>.</li>
              <li>Quotes may include: base tour price, add-ons, service fee (if shown), taxes/fees (if shown).</li>
              <li>If a quote expires, the platform may recalculate pricing.</li>
            </ul>
          </section>

          <section className={styles.section} aria-labelledby="bc-payments">
            <h2 id="bc-payments">5) Payment schedule (demo rules)</h2>
            <ul>
              <li><strong>Deposit:</strong> 20% due at booking confirmation.</li>
              <li><strong>Balance:</strong> remaining 80% due <strong>30 days before departure</strong>.</li>
              <li>If you book within 30 days of departure: <strong>100% due immediately</strong>.</li>
            </ul>
          </section>

          <section className={styles.section} aria-labelledby="bc-changes">
            <h2 id="bc-changes">6) Changes requested by you (demo rules)</h2>

            <h3 className={styles.subheading}>Name corrections</h3>
            <ul>
              <li>Free within 24 hours of confirmation</li>
              <li>After 24 hours: €25 per traveler</li>
            </ul>

            <h3 className={styles.subheading}>Date changes / rebooking</h3>
            <ul>
              <li>Allowed up to <strong>14 days</strong> before departure (subject to availability)</li>
              <li>Change fee: €50 per booking</li>
              <li>Price differences may apply</li>
            </ul>

            <h3 className={styles.subheading}>Add-ons</h3>
            <ul>
              <li>Add-ons may be added up to 7 days before departure (subject to availability).</li>
              <li>Some add-ons may be non-refundable once issued/used.</li>
            </ul>
          </section>

          <section className={styles.section} aria-labelledby="bc-cancel">
            <h2 id="bc-cancel">7) Cancellation &amp; refunds (demo rules)</h2>
            <p>
              Refunds are calculated from the <strong>amounts paid</strong> at the time you cancel.
            </p>

            <div className={styles.tableWrap} role="region" aria-label="Cancellation refund table" tabIndex={0}>
              <table className={styles.table}>
                <thead>
                  <tr>
                    <th scope="col">Cancel before departure</th>
                    <th scope="col">Refund of amounts paid</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>30+ days</td>
                    <td>90% refund</td>
                  </tr>
                  <tr>
                    <td>15–29 days</td>
                    <td>50% refund</td>
                  </tr>
                  <tr>
                    <td>8–14 days</td>
                    <td>25% refund</td>
                  </tr>
                  <tr>
                    <td>0–7 days or no-show</td>
                    <td>0% refund</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <h3 className={styles.subheading}>Refund processing time</h3>
            <p>
              Approved refunds are processed within <strong>5–10 business days</strong>. Your bank/card may take
              extra time to post the refund.
            </p>

            <h3 className={styles.subheading}>Non-refundable items (demo)</h3>
            <ul>
              <li>Service fees (if shown)</li>
              <li>Third-party tickets issued in your name (if any)</li>
              <li>Add-ons already used before cancellation</li>
            </ul>
          </section>

          <section className={styles.section} aria-labelledby="bc-examples">
            <h2 id="bc-examples">8) Examples (for precise assistant answers)</h2>
            <ul>
              <li><strong>Cancel 40 days</strong> before departure → <strong>90%</strong> refund.</li>
              <li><strong>Cancel 20 days</strong> before departure → <strong>50%</strong> refund.</li>
              <li><strong>Cancel 10 days</strong> before departure → <strong>25%</strong> refund.</li>
              <li><strong>Cancel 5 days</strong> before departure → <strong>0%</strong> refund.</li>
              <li><strong>Book within 30 days</strong> and cancel 12 days before → <strong>25%</strong> refund (8–14 bracket).</li>
            </ul>
          </section>

          <section className={styles.section} aria-labelledby="bc-changes-operator">
            <h2 id="bc-changes-operator">9) Tour changes by the platform/operator (demo)</h2>
            <p>
              Minor changes may occur (activity order, similar accommodation). A <strong>major change</strong> (demo)
              includes date change, destination change, or price increase above 20%.
            </p>
            <p>If a major change occurs, you may choose:</p>
            <ul>
              <li>accept the change, or</li>
              <li>request a full refund of amounts paid, or</li>
              <li>accept platform credit (demo).</li>
            </ul>
          </section>

          <section className={styles.section} aria-labelledby="bc-force">
            <h2 id="bc-force">10) Force majeure (demo)</h2>
            <p>
              If events outside reasonable control prevent the tour (natural disasters, major transport shutdowns, etc.),
              you may receive credit or a partial refund depending on non-recoverable costs (demo).
            </p>
          </section>

          <section className={styles.section} aria-labelledby="bc-faq">
            <h2 id="bc-faq">11) FAQ (RAG-friendly)</h2>

            <h3 className={styles.subheading}>Is the deposit refundable?</h3>
            <p>It follows the cancellation table. If you cancel 30+ days out, you get 90% of what you paid back.</p>

            <h3 className={styles.subheading}>When do I pay the full amount?</h3>
            <p>30 days before departure. If you book within 30 days, full payment is due immediately.</p>

            <h3 className={styles.subheading}>How long do refunds take?</h3>
            <p>5–10 business days after approval (demo), plus any bank/card processing time.</p>

            <h3 className={styles.subheading}>Can I change dates?</h3>
            <p>Yes, up to 14 days before departure, subject to availability, with a €50 change fee (demo).</p>

            <h3 className={styles.subheading}>What if I no-show?</h3>
            <p>No-show results in 0% refund (demo).</p>
          </section>

          <section className={styles.section} aria-labelledby="bc-contact">
            <h2 id="bc-contact">12) Contact (demo)</h2>
            <p>
              Support: <strong>support@searchtour.example</strong>
              <br />
              Policy: <strong>policy@searchtour.example</strong>
            </p>
          </section>
        </article>
      </div>
    </main>
  );
}
