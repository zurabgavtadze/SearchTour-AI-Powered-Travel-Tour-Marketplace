// app/page.tsx
import Image from "next/image";
import Link from "next/link";

import TourCard from "src/components/TourCard/TourCard";
import { getAllTours } from "src/lib/tours/loaders";

import styles from "./Home.module.css";

type WhyItem = {
  title: string;
  description: string;
  iconSrc: string;
  iconAlt: string;
};

type TravelStyle = {
  title: string;
  description: string;
  imageSrc: string;
  imageAlt: string;
  href: string;
  cta: string;
};

// NOTE: Featured tours used to be hard-coded here. If you want this section back,
// prefer loading from `content/tours/*` or an API route.

const whyItems: WhyItem[] = [
  {
    title: "Small & Large Group Journeys",
    description:
      "Travel on our small group tours means you'll travel the local way into the world. Large group have affordable travel packages and the experience of a lifetime awaits you.",
    iconSrc: "/media/why-small-big.png",
    iconAlt: "Small and large group icon",
  },
  {
    title: "Active, Enjoyable and Flexible",
    description:
      "Flexible itineraries tailored to your adventure spirit. See the world by cycling, hiking, rafting, horseback riding or encountering rich wildlife in the national parks like Vashlovani. and indulge in local cuisine each day.",
    iconSrc: "/media/activities-icon.png",
    iconAlt: "Travel styles and levels icon",
  },
  {
    title: "Travel with Comfort",
    description:
      "We primarily use private vehicles and designated drivers, which perfectly fit to the needs of small, large groups and families better. More comfortable ride and relative safety features. Include airport transfers and increases space for luggage.",
    iconSrc: "/media/comfort-icon.png",
    iconAlt: "travel with comfort icon",
  },
];

const travelStyles: TravelStyle[] = [
  {
    title: "Family Trips",
    description:
      "Easy logistics, engaging activities, and flexible days built for families who want comfort + discovery.",
    imageSrc: "/media/family_style.png",
    imageAlt: "Family enjoying a trip",
    href: "/trips?style=family",
    cta: "Family Trips",
  },
  {
    title: "Solo Adventures",
    description:
      "Meet new people, travel safely, and explore confidently with itineraries designed for solo travelers.",
    imageSrc: "/media/solo.png",
    imageAlt: "Solo traveler exploring a destination",
    href: "/trips?style=solo",
    cta: "Find Your Solo Trip",
  },
  {
    title: "Travel Moments",
    description:
      "Short, highlight-focused escapes for when you want maximum wow with minimal planning effort.",
    imageSrc: "/media/travel_moments.png",
    imageAlt: "Scenic travel moment landscape",
    href: "/trips?style=moments",
    cta: "Explore Moments",
  },
];

export default async function HomePage() {
  const tours = await getAllTours();

  return (
    <div className={styles.page}>
      <a className="skipLink" href="#main">
        Skip to content
      </a>

      <main id="main" className={styles.main}>
        {/* HERO */}
        <header className={styles.hero} aria-label="SearchTour hero">
          <div className={styles.heroMedia} aria-hidden>
            <Image
              src="/media/hero-cover.jpg"
              alt=""
              fill
              priority
              className={styles.heroImage}
              sizes="100vw"
            />
            <div className={styles.heroOverlay} />
          </div>

          <div className={`container ${styles.heroContent}`}>
            <div className={styles.heroHeader}>
              <h1 className={styles.heroTitle}>Find your next trip in minutes.</h1>
              <p className={styles.heroSubtitle}>Search tours, compare styles, and plan smarter.</p>
              <p className={styles.heroText}>
                Explore curated routes, transparent inclusions, and a growing catalog of travel
                styles—from family trips to small-group adventures. An AI assistant is coming soon
                to help you plan even faster.
              </p>

              <div className={styles.heroButtons}>
                <Link href="/trips" className={styles.primaryButton}>
                  Browse trips
                </Link>
                <Link href="/assistant" className={styles.secondaryButton}>
                  Ask the assistant
                </Link>
              </div>
            </div>
          </div>
        </header>

        {/* TRAVEL */}
        <section className={styles.travelConfidence} aria-labelledby="travel-confidence-title">
          <div className="container">
            <div className={styles.travelConfidenceSplit}>
              <div className={styles.travelConfidenceLeft}>
                <h3 id="travel-confidence-title" className={styles.travelConfidenceTitle}>
                  Travel with Confidence
                </h3>

                <p className={styles.travelConfidenceText}>
                  At SearchTour, we prioritize your safety, ensuring that your journey through any region
                  countries is both enriching and worry-free. Our team of experienced guides and drivers
                  navigates safely, and we meticulously plan our itineraries to align with local
                  regulations. Your Well-being is Our Commitment.
                </p>

                <Link href="/policies" className={styles.travelConfidenceLink}>
                  Learn more
                </Link>
              </div>

              <div className={styles.travelConfidenceRight} aria-hidden />
            </div>
          </div>
        </section>

        {/* FEATURED TOURS */}
        <section className={styles.featured} aria-labelledby="featured-title">
          <div className={`container ${styles.featuredInner}`}>
            <div className={styles.featuredHeader}>
              <hgroup className={styles.featuredTitleGroup}>
                <h2 id="featured-title">Featured tours</h2>
                <p>Hand-picked routes and limited-time offers—scroll to explore.</p>
              </hgroup>

              <Link href="/trips" className={styles.featuredCta}>
                Shop travel deals
              </Link>
            </div>

            <div className={styles.featuredCarousel} aria-label="Featured tours carousel">
              {tours.slice(0, 10).map((tour) => (
                <div key={tour.id} className={styles.featuredItem}>
                  <TourCard tour={tour} headingLevel={3} />
                </div>
              ))}
            </div>
          </div>
        </section>


        {/* WHY */}
        <section id="why-searchtour" className={styles.section} aria-labelledby="why-title">
          <div className="container">
            <div className={styles.sectionHeader}>
              <h4 id="why-title" className={styles.sectionTitle}>
                Why travel with SearchTour
              </h4>
              <p className={styles.sectionSubtitle}>
                We design possibilities for the finest tours for small groups or large groups of like-minded travelers who, like you, seek to enjoy the pleasures that multi-day trips from the capital of countries bring. With local expert guides, you can start experiencing the real World.
              </p>
            </div>

            <div className={styles.whyGrid}>
              {whyItems.map((item) => (
                <article key={item.title} className={styles.whyCard}>
                  <div className={styles.whyIcon} aria-hidden>
                    <Image src={item.iconSrc} alt={item.iconAlt} width={44} height={44} />
                  </div>
                  <h5 className={styles.whyTitle}>{item.title}</h5>
                  <p className={styles.whyDescription}>{item.description}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        {/* TRAVEL STYLES */}
        <section id="travel-styles" className={styles.travelStyles}>
          <div className="container">
            <h6 className={styles.travelStylesHeading}>SearchTour Travel Styles</h6>
            <div className={styles.travelStylesLayout}>
              <div className={styles.travelStylesLeft}>
                <div className={styles.travelStylesGrid}>
                  <Link href="/trips?style=family" className={styles.travelCard}>
                    <div className={styles.travelCardImage}>
                      <Image
                        src="/media/family_style.png"
                        alt="Family Trips"
                        fill
                        className={styles.travelCardImg}
                        sizes="(max-width: 900px) 100vw, 33vw"
                      />
                    </div>
                    <div className={styles.travelCardContent}>
                      <h6 className={styles.travelCardTitle}>Family Trips</h6>
                      <p className={styles.travelCardText}>
                        Save time planning with family-friendly multi-day tours and flexible pacing.
                      </p>
                      <span className={styles.travelCardCta}>Family Trips</span>
                    </div>
                  </Link>

                  <Link href="/trips?style=solo" className={styles.travelCard}>
                    <div className={styles.travelCardImage}>
                      <Image
                        src="/media/solo.png"
                        alt="Empowering Solo Travelers"
                        fill
                        className={styles.travelCardImg}
                        sizes="(max-width: 900px) 100vw, 33vw"
                      />
                    </div>
                    <div className={styles.travelCardContent}>
                      <h6 className={styles.travelCardTitle}>Empowering Solo Travelers</h6>
                      <p className={styles.travelCardText}>
                        With curated itineraries and support, solo trips feel safe, social, and
                        memorable.
                      </p>
                      <span className={styles.travelCardCta}>Find Your Solo Trip</span>
                    </div>
                  </Link>

                  <Link href="/trips?style=moments" className={styles.travelCard}>
                    <div className={styles.travelCardImage}>
                      <Image
                        src="/media/travel_moments.png"
                        alt="Travel Moments"
                        fill
                        className={styles.travelCardImg}
                        sizes="(max-width: 900px) 100vw, 33vw"
                      />
                    </div>
                    <div className={styles.travelCardContent}>
                      <h6 className={styles.travelCardTitle}>Travel Moments</h6>
                      <p className={styles.travelCardText}>
                        Discover bite-sized inspiration from routes, highlights, and local
                        experiences.
                      </p>
                      <span className={styles.travelCardCta}>Explore Moments</span>
                    </div>
                  </Link>
                </div>
              </div>

              <div className={styles.travelStylesRight}>
                <div className={styles.travelUspStack}>
                  <Link href="/policies" className={styles.uspCard}>
                    <div className={styles.uspIcon}>
                      <Image src="/media/secure.png" alt="" width={48} height={48} />
                    </div>
                    <div className={styles.uspContent}>
                      <p className={styles.uspTitle}>Travel Insurance</p>
                      <span className={styles.uspCta}>Learn More</span>
                    </div>
                  </Link>

                  <Link href="/assistant" className={styles.uspCard}>
                    <div className={styles.uspIcon}>
                      <Image src="/media/hand.png" alt="" width={48} height={48} />
                    </div>
                    <div className={styles.uspContent}>
                      <p className={styles.uspTitle}>Travel and Contribute</p>
                      <span className={styles.uspCta}>Learn More</span>
                    </div>
                  </Link>

                  <Link href="/support" className={styles.uspCard}>
                    <div className={styles.uspIcon}>
                      <Image src="/media/support.png" alt="" width={48} height={48} />
                    </div>
                    <div className={styles.uspContent}>
                      <p className={styles.uspTitle}>24/7 Customer Support</p>
                      <span className={styles.uspCta}>Learn More</span>
                    </div>
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}




















