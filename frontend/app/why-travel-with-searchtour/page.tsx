import Image from "next/image";

import styles from "./Why.module.css";

export default function WhySearchTourPage() {
  return (
    <main className={styles.page}>
      {/* A) HERO */}
      <header className={styles.hero} aria-labelledby="why-title" aria-describedby="why-subtitle">
        <div className={styles.heroMedia} aria-hidden="true">
          <Image
            src="/media/why-SearchTour.jpg"
            alt=""
            fill
            priority
            sizes="100vw"
            className={styles.heroImage}
          />
          <div className={styles.heroOverlay} />
        </div>

        <div className={`container ${styles.heroInner}`}>
          <hgroup className={styles.heroText}>
            <h1 id="why-title">Connect world with travel styles</h1>
            <h2 id="why-subtitle">Why Choose SearchTour</h2>
            <p>Many reasons to fall in love with travel using SearchTour because it helps you choose smarter: the vibe, intensity, and group feel are easy to compare before booking.</p>
          </hgroup>
        </div>
      </header>

      <div className={`container ${styles.body}`}>
        {/* B) SECTION 1 */}
        <section className={styles.section} aria-labelledby="what-makes-different">
          <h3 id="what-makes-different">What Makes SearchTour Different</h3>
          <p>
            Built for travelers who want clarity before they commit. Instead of one-size-fits-all
            promises, we make the experience transparent—who you’ll travel with, how the days will
            feel, and what pace to expect. Our tours are designed to match real travel habits, so
            you can choose the right fit quickly and enjoy the journey with fewer surprises and more
            confidence.
          </p>
        </section>

        {/* C) SECTION 2 */}
        <section className={styles.section} aria-labelledby="find-best-fit">
          <h4 id="find-best-fit">Find Your Best Fit</h4>
          <p>
            Use the guides below to see whether this itinerary matches your travel habits, comfort
            level, and crew. Trip Type shows the group size and how you’ll move (small group, large
            group, private, or family). Travel Style explains the vibe—classic sightseeing, active
            days, culture, nature, food, beach, or expedition energy. Age guidance helps set
            expectations for pacing and activities; minors are welcome when eligible, with a
            parent/guardian responsible. Finally, the Service Level (Easy to Explorer) highlights
            the physical demand so you can book with confidence.
          </p>
        </section>

        {/* D) SECTION 3: Trip Type */}
        <section className={styles.section} aria-labelledby="trip-type">
          <h5 id="trip-type">Trip Type</h5>

          <div className={styles.cards}>
            <article className={styles.card} aria-labelledby="trip-type-small">
              <h6 id="trip-type-small">Small Group</h6>
              <p>
                Travel in a small group (usually 6–12 guests) with a guide and shared transport. You
                get a social vibe without feeling crowded, easier access to local spots, and a
                smoother pace than big buses. Great for solo travelers, friends, or colleagues who
                want comfort, flexibility, and better value than private.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="trip-type-large">
              <h6 id="trip-type-large">Large Group</h6>
              <p>
                Large group tours (often 20–50+) follow a fixed itinerary with a tour leader and
                coach transport. They’re efficient for covering highlights, keeping costs low, and
                handling logistics fast. Best for schools, clubs, companies, and budget-focused
                travelers who enjoy structure, shared energy, and clearly planned schedules.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="trip-type-private">
              <h6 id="trip-type-private">Private</h6>
              <p>
                Private tours are tailored experiences for just you and your party, with your own
                guide and vehicle. You choose the pace, stops, and interests—perfect for
                photographers, couples, VIP guests, or colleagues on tight schedules. Benefits:
                maximum flexibility, privacy, comfort, and deeper local focus without group waiting.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="trip-type-family">
              <h6 id="trip-type-family">Family</h6>
              <p>
                Family tours are designed around mixed ages, with a relaxed pace, shorter travel
                legs, and kid-friendly activities. Ideal for parents, grandparents, and
                multi-generational groups who want smooth logistics and shared memories. Benefits:
                safer planning, flexible timing, family rooms/transport options, and experiences
                everyone can enjoy.
              </p>
            </article>
          </div>

          <div className={styles.imageBlock}>
            <Image
              src="/media/trip-types.png"
              alt="Trip types"
              width={1200}
              height={720}
              className={styles.sectionImage}
              sizes="(max-width: 900px) 100vw, 900px"
            />
          </div>
        </section>

        {/* E) SECTION 4: Travel Style */}
        <section className={styles.section} aria-labelledby="travel-style">
          <h5 id="travel-style">Travel Style</h5>

          <div className={styles.cards}>
            <article className={styles.card} aria-labelledby="style-classic">
              <h6 id="style-classic">Classic</h6>
              <p>
                A balanced, “best-of” trip style covering top sights with comfortable pacing and
                reliable logistics. Expect guided highlights, time for photos and cafés, and
                well-planned transport. Ideal for first-time visitors, mixed groups, and travelers
                who want iconic experiences without intense physical demands.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="style-adventure">
              <h6 id="style-adventure">Adventure</h6>
              <p>
                Built for thrill and discovery—off-the-beaten-path routes, rugged landscapes, and
                memorable challenges. Activities may include trekking, rafting, desert drives, or
                remote stays. Great for curious travelers who value stories over comfort and are
                happy with changing conditions and flexible plans.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="style-active">
              <h6 id="style-active">Active</h6>
              <p>
                Movement-first travel focused on hiking, cycling, paddling, or multi-sport days. The
                itinerary is designed around fitness and time outdoors, with practical lodging and
                early starts. Best for travelers who enjoy earning views, staying energized, and
                building the trip around daily activity.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="style-heritage">
              <h6 id="style-heritage">Heritage/Cultural</h6>
              <p>
                Centered on history, traditions, and local life—museums, UNESCO sites, architecture,
                crafts, and community experiences. Often includes guides, storytelling, and meaningful
                context. Ideal for travelers who want deeper understanding, authentic encounters, and
                a strong sense of place.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="style-nature">
              <h6 id="style-nature">Nature/Wildlife</h6>
              <p>
                Designed around landscapes and animals—national parks, safaris, birding, forests, and
                marine life. Expect sunrise outings, respectful viewing rules, and expert naturalist
                guidance. Great for photographers and nature lovers who prefer quiet moments, fresh
                air, and low-impact exploration.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="style-relaxed">
              <h6 id="style-relaxed">Relaxed/Leisured</h6>
              <p>
                Slow-paced trips with more free time, fewer early mornings, and flexible days. Think
                scenic drives, easy walks, spas, cafés, and comfort-focused stays. Best for travelers
                who want to unwind, recharge, and enjoy destinations without rushing from one
                highlight to the next.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="style-beach">
              <h6 id="style-beach">Beach/Island Escape</h6>
              <p>
                Sun, sea, and simple joy—coastal resorts, island hops, snorkel days, and sunset
                dinners. The focus is downtime with optional water activities and light excursions.
                Ideal for couples, friends, and families looking for warm weather, easy rhythms, and
                stress-free travel.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="style-food">
              <h6 id="style-food">Food/Wine (Culinary)</h6>
              <p>
                A taste-led journey featuring local markets, cooking classes, chef spots, vineyards,
                and regional specialties. Expect curated tastings and cultural context through
                cuisine. Perfect for travelers who plan days around meals, enjoy social dining, and
                want to “know” a place by flavor.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="style-family-friendly">
              <h6 id="style-family-friendly">Family-Friendly</h6>
              <p>
                Trips designed for all ages with kid-safe logistics, shorter drives, flexible timing,
                and interactive activities. Includes family rooms, easy meals, and breaks built in.
                Great for parents and multi-generational groups who want smooth planning, shared fun,
                and happy energy.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="style-expedition">
              <h6 id="style-expedition">Expedition</h6>
              <p>
                Remote, immersive travel to hard-to-reach regions (polar, desert, deep jungle, high
                mountains). Often includes specialist leaders, small teams, and expedition-style
                operations. Best for experienced travelers seeking rare destinations, real
                conditions, and serious learning with strong safety planning.
              </p>
            </article>
          </div>

          <div className={styles.imageBlock}>
            <Image
              src="/media/travel-style.png"
              alt="Travel styles"
              width={1200}
              height={720}
              className={styles.sectionImage}
              sizes="(max-width: 900px) 100vw, 900px"
            />
          </div>
        </section>

        {/* F) SECTION 5: AGES */}
        <section className={styles.section} aria-labelledby="ages">
          <h5 id="ages">AGES:</h5>

          <div className={styles.cards}>
            <article className={styles.card} aria-labelledby="age-all">
              <h6 id="age-all">All ages</h6>
              <p>
                Open to everyone. Kids are welcome when the itinerary suits them. Parents/guardians
                are responsible for minors at all times, including safety, behavior, and supervision
                during activities.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="age-6">
              <h6 id="age-6">6+</h6>
              <p>
                Best for school-age kids who can handle longer days and basic instructions. A guardian
                must accompany anyone under 18 and stay responsible for supervision, comfort, and
                safety throughout the tour.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="age-12">
              <h6 id="age-12">12+</h6>
              <p>
                Designed for teens and adults with more walking, earlier starts, and fuller
                schedules. Under-18 travelers must be with a parent/guardian who remains responsible
                for decisions, safety, and participation limits.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="age-16">
              <h6 id="age-16">16+</h6>
              <p>
                A grown-up pace with fewer kid-focused breaks and activities that may require
                maturity. Guests under 18 must travel with a parent/guardian, who is responsible for
                supervision and meeting any activity requirements.
              </p>
            </article>
          </div>

          <div className={styles.imageBlock}>
            <Image
              src="/media/ages.jpeg"
              alt="Age guidance"
              width={1200}
              height={720}
              className={styles.sectionImage}
              sizes="(max-width: 900px) 100vw, 900px"
            />
          </div>
        </section>

        {/* G) SECTION 6: SERVICE LEVEL */}
        <section className={styles.section} aria-labelledby="service-level">
          <h5 id="service-level">SERVICE LEVEL:</h5>

          <div className={styles.cards}>
            <article className={styles.card} aria-labelledby="level-easy">
              <h6 id="level-easy">Easy</h6>
              <p>
                Relaxed pace with minimal physical effort. Expect short walks on mostly flat ground,
                plenty of breaks, and comfortable transport between highlights. Great if you prefer
                sightseeing over exercise, are new to guided tours, or want a smooth trip with
                low-impact days.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="level-medium">
              <h6 id="level-medium">Medium</h6>
              <p>
                A balanced level with regular walking and some stairs, uneven streets, or gentle
                hills. Days may feel full but include rest stops. Ideal for most travelers with
                average fitness who can stay active for several hours and enjoy a mix of guided
                visits and free time.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="level-active">
              <h6 id="level-active">Active</h6>
              <p>
                For travelers who like to move. Expect longer walking days, faster pacing, early
                starts, and occasional challenging terrain. Some activities may be optional but the
                overall itinerary is physical. Best if you’re comfortable being on your feet for
                much of the day and can handle hills and varied surfaces.
              </p>
            </article>

            <article className={styles.card} aria-labelledby="level-explorer">
              <h6 id="level-explorer">Explorer</h6>
              <p>
                The most demanding level—big days, remote areas, and conditions that can change.
                Expect long distances, early mornings, fewer comfort breaks, and more rugged routes.
                Designed for strong fitness and adventurous mindset. Ideal if you want deeper access,
                don’t mind effort, and can adapt to unpredictable schedules.
              </p>
            </article>
          </div>

          <div className={styles.imageBlock}>
            <Image
              src="/media/level.jpg"
              alt="Service levels"
              width={1200}
              height={720}
              className={styles.sectionImage}
              sizes="(max-width: 900px) 100vw, 900px"
            />
          </div>
        </section>
      </div>
    </main>
  );
}
