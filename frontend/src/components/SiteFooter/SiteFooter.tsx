import Link from "next/link";
import Image from "next/image";
import styles from "./SiteFooter.module.css";

const POLICY_LINKS = [
  { label: "Policies (index)", href: "/policies" },
  { label: "Privacy Policy", href: "/policies/privacy-policy" },
  { label: "Terms & Conditions", href: "/policies/terms-conditions" },
  { label: "Booking & Cancellations", href: "/policies/booking-cancellations" },
  { label: "Payments & Pricing", href: "/policies/payments-pricing" },
];

export default function SiteFooter() {
  return (
    <footer className={styles.footer} role="contentinfo">
      <div className={styles.inner}>
        <div className={styles.brand}>
          <Link href="/" className={styles.logoLink} aria-label="Go to homepage">
            <Image
              src="/media/SearchTour-logo.png"
              alt="SearchTour"
              width={160}
              height={40}
              className={styles.logo}
              priority={false}
            />
          </Link>
          <p className={styles.tagline}>
            Study/demo project — policy pages are written for reviewer testing and AI assistant (RAG)
            references.
          </p>
        </div>

        <nav className={styles.nav} aria-label="Footer navigation">
          <div className={styles.col}>
            <h3 className={styles.colTitle}>Explore</h3>
            <ul className={styles.list}>
              <li>
                <Link className={styles.link} href="/trips">
                  Trips
                </Link>
              </li>
              <li>
                <Link className={styles.link} href="/why-travel-with-searchtour">
                  Why SearchTour
                </Link>
              </li>
            </ul>
          </div>

          <div className={styles.col}>
            <h3 className={styles.colTitle}>Policy pages</h3>
            <ul className={styles.list}>
              {POLICY_LINKS.map((item) => (
                <li key={item.href}>
                  <Link className={styles.link} href={item.href}>
                    {item.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          <div className={styles.col}>
            <h3 className={styles.colTitle}>Demo contacts</h3>
            <ul className={styles.list}>
              <li className={styles.muted}>Support: support@searchtour.example</li>
              <li className={styles.muted}>Policy: policy@searchtour.example</li>
              <li className={styles.muted}>Helsinki, Finland (demo)</li>
            </ul>
          </div>
        </nav>
      </div>

      <div className={styles.bottom}>
        <p className={styles.bottomText}>
          © {new Date().getFullYear()} SearchTour — demo content only (not legal advice).
        </p>
      </div>
    </footer>
  );
}
