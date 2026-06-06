import Image from "next/image";

import styles from "./Why.module.css";

import { loadMdCard } from "@/lib/docs/loadMdCard";
import type { MdCard } from "@/lib/docs/parseMdCard";


// (optional) if you have a batch loader:
// import { loadMdCards } from "@/lib/docs/loadMdCards";

export default async function WhySearchTourPage() {
const [
  findBestFit,

  tripTypeInfo,
  smallGroup,
  largeGroup,
  privateTour,
  familyTour,

  travelStyleInfo,
  styleClassic,
  styleAdventure,
  styleActive,
  styleHeritage,
  styleNature,
  styleRelaxed,
  styleFood,
  styleFamilyFriendly,
  styleExpedition,

  agesInfo,
  ageAll,
  age6,
  age12,
  age16,

  serviceLevelInfo,
  levelEasy,
  levelMedium,
  levelActive,
  levelExplorer,
] = await Promise.all([
  loadMdCard("guides/why/find-best-fit.md"),

  loadMdCard("guides/why/trip-types/trip-type-info.md"),
  loadMdCard("guides/why/trip-types/small-group.md"),
  loadMdCard("guides/why/trip-types/large-group.md"),
  loadMdCard("guides/why/trip-types/private.md"),
  loadMdCard("guides/why/trip-types/family.md"),

  loadMdCard("guides/why/travel-style/travel-style-info.md"),
  loadMdCard("guides/why/travel-style/classic.md"),
  loadMdCard("guides/why/travel-style/adventure.md"),
  loadMdCard("guides/why/travel-style/active.md"),
  loadMdCard("guides/why/travel-style/heritage-cultural.md"),
  loadMdCard("guides/why/travel-style/nature-wildlife.md"),
  loadMdCard("guides/why/travel-style/relaxed-leisured.md"),
  loadMdCard("guides/why/travel-style/food-wine-culinary.md"),
  loadMdCard("guides/why/travel-style/family-friendly.md"),
  loadMdCard("guides/why/travel-style/expedition.md"),

  loadMdCard("guides/why/ages/ages-info.md"),
  loadMdCard("guides/why/ages/all-ages.md"),
  loadMdCard("guides/why/ages/6-plus.md"),
  loadMdCard("guides/why/ages/12-plus.md"),
  loadMdCard("guides/why/ages/16-plus.md"),

  loadMdCard("guides/why/service-level/service-level-info.md"),
  loadMdCard("guides/why/service-level/easy.md"),
  loadMdCard("guides/why/service-level/medium.md"),
  loadMdCard("guides/why/service-level/active.md"),
  loadMdCard("guides/why/service-level/explorer.md"),
]);


const tripTypes = {
  small: smallGroup,
  large: largeGroup,
  private: privateTour,
  family: familyTour,
};

const travelStyles: Array<{ id: string; card: MdCard }> = [
  { id: "style-classic", card: styleClassic },
  { id: "style-adventure", card: styleAdventure },
  { id: "style-active", card: styleActive },
  { id: "style-heritage", card: styleHeritage },
  { id: "style-nature", card: styleNature },
  { id: "style-relaxed", card: styleRelaxed },
  { id: "style-food", card: styleFood },
  { id: "style-family-friendly", card: styleFamilyFriendly },
  { id: "style-expedition", card: styleExpedition },
];

const ages: Array<{ id: string; card: MdCard }> = [
  { id: "age-all", card: ageAll },
  { id: "age-6", card: age6 },
  { id: "age-12", card: age12 },
  { id: "age-16", card: age16 },
];

const serviceLevels: Array<{ id: string; card: MdCard }> = [
  { id: "level-easy", card: levelEasy },
  { id: "level-medium", card: levelMedium },
  { id: "level-active", card: levelActive },
  { id: "level-explorer", card: levelExplorer },
];

const renderParagraphs = (text?: string) => {
  if (!text) return null;

  return text
    .trim()
    .split(/\n\s*\n/g) // split by blank lines
    .map((p, i) => (
      <p key={i}>{p.replace(/\n/g, " ").trim()}</p>
    ));
};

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


        {/* C) SECTION 2 (from markdown) */}
        <section className={styles.section} aria-labelledby="find-best-fit">
          <h4 id="find-best-fit">{findBestFit.title}</h4>
          {findBestFit.subtitle && <p>{findBestFit.subtitle}</p>}
          {findBestFit.body && <p>{findBestFit.body}</p>}
        </section>

        {/* D) SECTION 3: Trip Type (from markdown) */}
        <section className={styles.section} aria-labelledby="trip-type">
          <h5 id="trip-type">{tripTypeInfo.title}</h5>

          {/* section text */}
          {tripTypeInfo.subtitle && <p>{tripTypeInfo.subtitle}</p>}
          {tripTypeInfo.body && <p>{tripTypeInfo.body}</p>}

          <div className={styles.cards}>
            <article className={styles.card} aria-labelledby="trip-type-small">
              <h6 id="trip-type-small">{tripTypes.small.title}</h6>
              {tripTypes.small.subtitle && <p>{tripTypes.small.subtitle}</p>}
              {renderParagraphs(tripTypes.small.body)}
            </article>

            <article className={styles.card} aria-labelledby="trip-type-large">
              <h6 id="trip-type-large">{tripTypes.large.title}</h6>
              {tripTypes.large.subtitle && <p>{tripTypes.large.subtitle}</p>}
              {renderParagraphs(tripTypes.large.body)}
            </article>

            <article className={styles.card} aria-labelledby="trip-type-private">
              <h6 id="trip-type-private">{tripTypes.private.title}</h6>
              {tripTypes.private.subtitle && <p>{tripTypes.private.subtitle}</p>}
              {renderParagraphs(tripTypes.private.body)}
            </article>

            <article className={styles.card} aria-labelledby="trip-type-family">
              <h6 id="trip-type-family">{tripTypes.family.title}</h6>
              {tripTypes.family.subtitle && <p>{tripTypes.family.subtitle}</p>}
              {renderParagraphs(tripTypes.family.body)}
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


        {/* E) SECTION 4: Travel Style (from markdown) */}
        <section className={styles.section} aria-labelledby="travel-style">
          <h5 id="travel-style">{travelStyleInfo.title}</h5>
          {travelStyleInfo.subtitle && <p>{travelStyleInfo.subtitle}</p>}
          {renderParagraphs(travelStyleInfo.body)}

          <div className={styles.cards}>
            {travelStyles.map(({ id, card }) => (
              <article key={id} className={styles.card} aria-labelledby={id}>
                <h6 id={id}>{card.title}</h6>
                {card.subtitle && <p>{card.subtitle}</p>}
                {renderParagraphs(card.body)}
              </article>
            ))}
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


        {/* F) SECTION 5: AGES (from markdown) */}
        <section className={styles.section} aria-labelledby="ages">
          <h5 id="ages">{agesInfo.title}</h5>
          {agesInfo.subtitle && <p>{agesInfo.subtitle}</p>}
          {renderParagraphs(agesInfo.body)}

          <div className={styles.cards}>
            {ages.map(({ id, card }) => (
              <article key={id} className={styles.card} aria-labelledby={id}>
                <h6 id={id}>{card.title}</h6>
                {card.subtitle && <p>{card.subtitle}</p>}
                {renderParagraphs(card.body)}
              </article>
            ))}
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


        {/* G) SECTION 6: SERVICE LEVEL (from markdown) */}
        <section className={styles.section} aria-labelledby="service-level">
          <h5 id="service-level">{serviceLevelInfo.title}</h5>
          {serviceLevelInfo.subtitle && <p>{serviceLevelInfo.subtitle}</p>}
          {renderParagraphs(serviceLevelInfo.body)}

          <div className={styles.cards}>
            {serviceLevels.map(({ id, card }) => (
              <article key={id} className={styles.card} aria-labelledby={id}>
                <h6 id={id}>{card.title}</h6>
                {card.subtitle && <p>{card.subtitle}</p>}
                {renderParagraphs(card.body)}
              </article>
            ))}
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
