import Image from "next/image";
import Link from "next/link";

import styles from "./SiteHeader.module.css";

export default function SiteHeader() {
  return (
    <header className={styles.siteHeader}>
      <div className={`${styles.container} ${styles.headerInner}`}>
        <div className={styles.brand}>
          <Link href="/" className={styles.logoLink} aria-label="SearchTour home">
            <Image
              src="/media/SearchTour-logo.png"
              alt="SearchTour logo"
              width={140}
              height={36}
              priority
            />
          </Link>
        </div>

        <nav className={styles.nav} aria-label="Primary">
          <a className={styles.navLink} href="#travel-styles">
            Travel Style
          </a>
          <a className={styles.navLink} href="#destinations">
            Destinations
          </a>
          <Link href="/why-travel-with-searchtour/" className={styles.navLink}>
            Why SearchTour
          </Link>
        </nav>

        <div className={styles.headerActions}>
          <Link href="/support" className={styles.iconButton} aria-label="Support" title="Support">
            <Image src="/media/phone.png" alt="" width={22} height={22} />
          </Link>

          <Link href="/account" className={styles.iconButton} aria-label="Account" title="Account">
            <Image src="/media/profile.png" alt="" width={22} height={22} />
          </Link>

          <Link href="/assistant" className={styles.assistantCta}>
            Assistant
          </Link>
        </div>
      </div>
    </header>
  );
}
