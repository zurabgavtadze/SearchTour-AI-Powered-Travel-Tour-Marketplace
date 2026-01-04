import styles from "./PrivacyPolicy.module.css";

export default function PrivacyPolicyPage() {
  return (
    <main className={styles.page}>
      <div className={`container ${styles.container}`}>
        <article className={styles.article} aria-labelledby="privacy-title">
          <header className={styles.header}>
            <h1 id="privacy-title" className={styles.title}>
              Privacy Policy (SearchTour — Demo)
            </h1>

            <p className={styles.meta}>
              <strong>Effective date:</strong> 2025-12-31
              <br />
              <strong>Last updated:</strong> 2026-01-02
            </p>
          </header>

          <p>
            SearchTour is a <strong>study/demo project</strong> that presents example tours and (optionally)
            an AI assistant. This Privacy Policy explains what data may be collected, how it is used,
            and what choices you have in this demo.
          </p>

          <blockquote className={styles.important}>
            Demo notice: SearchTour is not a real travel agency. Do not enter sensitive personal data
            (passport numbers, medical records, payment card details). This policy is designed to be
            clear and testable for reviewers and for the AI assistant’s RAG knowledge base.
          </blockquote>

          <section className={styles.section} aria-labelledby="section-1">
            <h2 id="section-1">1) Who we are</h2>
            <ul>
              <li>Controller / Operator (demo): SearchTour</li>
              <li>Office address (demo): Helsinki, Finland</li>
              <li>Privacy contact (demo): policy@searchtour.example</li>
              <li>Support (demo): support@searchtour.example</li>
            </ul>
          </section>

          <section className={styles.section} aria-labelledby="section-2">
            <h2 id="section-2">2) What we collect</h2>
            <p>
              We collect data in three ways: (A) data you provide, (B) data collected automatically, and
              (C) data from partners (only if integrations are enabled).
            </p>

            <h3 className={styles.subheading}>A) Data you provide</h3>
            <ul>
              <li>Messages you type (assistant chat, support messages, feedback).</li>
              <li>Trip preferences (destinations, dates, budget, group size, accessibility notes).</li>
              <li>Optional contact details (name/nickname, email) if you choose to provide them.</li>
            </ul>

            <p>If demo “booking request” features are enabled, you may also provide:</p>
            <ul>
              <li>Traveler details needed to simulate a booking (traveler count, dates, preferences).</li>
              <li>
                For realism testing only (optional): traveler names and ages. We recommend NOT entering
                real passport/ID numbers or medical information in this demo.
              </li>
            </ul>

            <h3 className={styles.subheading}>B) Data collected automatically</h3>
            <ul>
              <li>Device and log data: IP address, browser type, timestamps, diagnostic logs.</li>
              <li>Usage data: pages viewed, clicks, searches, feature usage.</li>
              <li>Cookies/local storage (see Section 8).</li>
            </ul>

            <h3 className={styles.subheading}>C) Data from partners (optional)</h3>
            <p>
              If third-party services are connected (for example: hosting, analytics, AI model provider),
              they may process data on our behalf to operate the site. In a real system, contractual and
              security controls would apply.
            </p>
          </section>

          <section className={styles.section} aria-labelledby="section-3">
            <h2 id="section-3">3) How we use your data</h2>
            <ul>
              <li>Operate the website and features (pages, tours, assistant experience).</li>
              <li>Answer questions (including retrieving tour/policy content for RAG).</li>
              <li>Generate quotes and rule-based outputs (calculations/tools).</li>
              <li>Debug issues, improve performance, and prevent abuse (rate limiting, monitoring).</li>
              <li>Optional communications (if you provide email and request support).</li>
            </ul>
          </section>

          <section className={styles.section} aria-labelledby="section-4">
            <h2 id="section-4">4) AI assistant and RAG (important)</h2>
            <p>
              If the AI assistant is enabled, it generates responses by combining (1) your input, (2)
              recent chat context, and (3) relevant knowledge base content (tour descriptions, policies,
              terms) retrieved using embeddings.
            </p>
            <ul>
              <li>Your message text may be processed by an AI model to generate an answer.</li>
              <li>
                The system may store short-term conversation history for continuity and debugging
                (see Section 7).
              </li>
              <li>
                The system may use embeddings to retrieve relevant documents. Embeddings are numeric
                vectors used for similarity search; they are not intended to be human-readable.
              </li>
              <li>
                Do not include sensitive information in the assistant chat. Treat chat as public-grade
                input for this demo.
              </li>
            </ul>

            <h3 className={styles.subheading}>What we embed vs. what we do not embed (RAG clarity)</h3>
            <ul>
              <li>
                <strong>Embedded:</strong> tour overviews, itineraries, inclusions/exclusions, policies,
                terms, and demo guides.
              </li>
              <li>
                <strong>Not embedded:</strong> payment card details (not collected), passwords (not collected),
                passport numbers (not required), medical records (not required).
              </li>
            </ul>
          </section>

          <section className={styles.section} aria-labelledby="section-5">
            <h2 id="section-5">5) When we share your data</h2>
            <p>We do not sell your personal data.</p>
            <p>We may share limited data only when necessary to run the demo:</p>

            <h3 className={styles.subheading}>A) Vendors (hosting, logging, analytics)</h3>
            <p>
              We may use vendors to host the app and collect error logs. Vendors should process data only
              under our instructions.
            </p>

            <h3 className={styles.subheading}>B) AI model provider (assistant)</h3>
            <p>
              If the assistant is enabled, your message may be sent to an AI provider to generate a response.
              In a real system this would be governed by provider terms and data protections.
            </p>

            <h3 className={styles.subheading}>C) Legal/safety</h3>
            <p>
              We may disclose data if required to comply with law or to protect the security of the service.
            </p>
          </section>

          <section className={styles.section} aria-labelledby="section-6">
            <h2 id="section-6">6) International transfers</h2>
            <p>
              Some vendors (including AI providers) may process data outside your country. In a real service,
              safeguards would apply (for example contractual protections).
            </p>
          </section>

          <section className={styles.section} aria-labelledby="section-7">
            <h2 id="section-7">7) Data retention (demo rules)</h2>
            <p>We keep data only as long as needed for the demo and its evaluation.</p>
            <ul>
              <li><strong>Assistant chat logs:</strong> up to 30 days (for debugging and evaluation).</li>
              <li><strong>Booking request data (demo):</strong> up to 90 days.</li>
              <li><strong>Security logs (rate limiting):</strong> up to 30 days.</li>
            </ul>
            <p>
              We may delete data sooner during development resets or if you request deletion (see Section 9).
            </p>
          </section>

          <section className={styles.section} aria-labelledby="section-8">
            <h2 id="section-8">8) Cookies and tracking</h2>
            <p>We may use cookies/local storage to:</p>
            <ul>
              <li>keep sessions working,</li>
              <li>remember UI preferences,</li>
              <li>understand usage and improve performance (optional analytics).</li>
            </ul>
            <p>You can control cookies through browser settings and (if implemented) consent controls.</p>
          </section>

          <section className={styles.section} aria-labelledby="section-9">
            <h2 id="section-9">9) Your choices and rights (demo)</h2>
            <p>Depending on your location, you may request:</p>
            <ul>
              <li>access to data we store about you,</li>
              <li>correction,</li>
              <li>deletion,</li>
              <li>restriction/objection (where applicable).</li>
            </ul>
            <p>
              Contact: <strong>policy@searchtour.example</strong>. We may ask for basic verification before
              completing requests.
            </p>
          </section>

          <section className={styles.section} aria-labelledby="section-10">
            <h2 id="section-10">10) Security</h2>
            <p>
              We use reasonable measures for a demo project (server-side API keys, input validation, rate
              limiting, and logging). No system is 100% secure. Do not share sensitive information.
            </p>
          </section>

          <section className={styles.section} aria-labelledby="section-11">
            <h2 id="section-11">11) Children</h2>
            <p>
              This demo is not intended for children under 13. If we learn we collected data from a child in
              a way that requires consent we did not obtain, we will delete it.
            </p>
          </section>

          <section className={styles.section} aria-labelledby="section-12">
            <h2 id="section-12">12) Third-party links</h2>
            <p>
              We may link to third-party websites (operators, resources). Their privacy practices are
              governed by their own policies, not ours.
            </p>
          </section>

          <section className={styles.section} aria-labelledby="section-13">
            <h2 id="section-13">13) Changes to this policy</h2>
            <p>
              We may update this policy. We will change the “Last updated” date and may provide additional
              notice for material changes.
            </p>
          </section>

          <section className={styles.section} aria-labelledby="section-14">
            <h2 id="section-14">14) Contact</h2>
            <ul>
              <li>Privacy: policy@searchtour.example</li>
              <li>Support: support@searchtour.example</li>
              <li>Office address (demo): Helsinki, Finland</li>
            </ul>
          </section>
        </article>
      </div>
    </main>
  );
}
