import { Link } from "react-router-dom";
import type { Listing } from "../api/client";
import { formatKzt } from "../format";
import { useI18n } from "../i18n/i18n";
import { cityName, districtName, useLocations } from "../locations";
import { at, reveal } from "../motion/reveal";
import { AERIAL, buildingPhoto, CITY } from "../photos";
import { Icon } from "./icons";

const STEPS = ["search", "compare", "book"] as const;
const PROMISES = ["unknown", "slot", "review", "deposit"] as const;

/** Only districts that the loaded listings actually contain. */
export function Districts({ listings }: { listings: Listing[] }) {
  const { lang, t } = useI18n();
  const cities = useLocations();
  const groups = new Map<
    string,
    { city: string; district: string; ids: number[] }
  >();
  for (const l of listings) {
    if (!l.district) continue;
    const key = `${l.city}|${l.district}`;
    const group = groups.get(key) ?? {
      city: l.city,
      district: l.district,
      ids: [],
    };
    group.ids.push(l.id);
    groups.set(key, group);
  }
  const top = [...groups.values()]
    .sort((a, b) => b.ids.length - a.ids.length)
    .slice(0, 3);
  if (top.length < 2) return null;
  return (
    <section className="home-section districts-section">
      <h2 ref={reveal}>{t("home.districts.title")}</h2>
      <ul className="districts">
        {top.map((d, i) => {
          const picture = buildingPhoto(i);
          const query = new URLSearchParams({
            city: d.city,
            district: d.district,
          });
          return (
            <li key={`${d.city}-${d.district}`} ref={reveal} style={at(i)}>
              <Link to={`/?${query.toString()}`}>
                <img
                  src={picture.src}
                  srcSet={picture.srcSet}
                  sizes="420px"
                  alt=""
                  loading="lazy"
                />
                <span className="district-label">
                  <span>
                    <strong>{districtName(cities, d.city, d.district, lang)}</strong>
                    {cityName(cities, d.city, lang)}
                  </span>
                  <span className="round">
                    <Icon name="arrow" />
                  </span>
                </span>
              </Link>
            </li>
          );
        })}
      </ul>
      <p className="gallery-note">{t("home.districts.art")}</p>
    </section>
  );
}

/** A worked example taken from a real listing on the page, never invented figures. */
function Sample({ listing }: { listing: Listing }) {
  const { t } = useI18n();
  const { cost } = listing;
  const commission =
    cost.move_in_kzt - cost.monthly_total_kzt - cost.deposit_kzt;
  let utilities = formatKzt(cost.monthly_total_kzt - cost.rent_kzt);
  if (cost.utilities_included) utilities = t("cost.included");
  else if (!cost.monthly_total_complete) utilities = t("cost.unknown");
  const rows = [
    ["rent", t("cost.rent"), formatKzt(cost.rent_kzt)],
    ["utilities", t("cost.utilities"), utilities],
    ["deposit", t("cost.deposit"), formatKzt(cost.deposit_kzt)],
    [
      "commission",
      t("cost.commission", { pct: cost.commission_pct }),
      formatKzt(commission),
    ],
  ] as const;
  return (
    <div className="ledger">
      <p className="ledger-title">
        <Link to={`/listings/${listing.id}`}>{listing.title}</Link>
      </p>
      <dl>
        {rows.map(([key, label, value]) => (
          <div key={key}>
            <dt>{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
        <div className="ledger-sum">
          <dt>{t("cost.total")}</dt>
          <dd>
            {formatKzt(cost.monthly_total_kzt)}
            {cost.monthly_total_complete ? "" : ` ${t("cost.plusUtilities")}`}
          </dd>
        </div>
        <div className="ledger-sum">
          <dt>{t("cost.moveIn")}</dt>
          <dd>{formatKzt(cost.move_in_kzt)}</dd>
        </div>
      </dl>
    </div>
  );
}

/** Two panels under the search. Every statement here describes what the app does. */
export function Story({ sample }: { sample: Listing | null }) {
  const { t } = useI18n();
  return (
    <div className="bento bento-story">
      {sample ? (
        <section className="home-section story" aria-labelledby="formula-title" ref={reveal}>
          <div>
            <h2 id="formula-title">{t("home.sample.title")}</h2>
            <p className="lead">
              {t("home.cost.body")} {t("home.sample.body")}
            </p>
          </div>
          <Sample listing={sample} />
        </section>
      ) : null}
      <section
        className="home-section how grows"
        aria-labelledby="how-title"
        ref={reveal}
        style={at(1)}
      >
        <img
          src={CITY.src}
          srcSet={CITY.srcSet}
          sizes="(max-width: 960px) 100vw, 820px"
          alt=""
          loading="lazy"
        />
        <h2 id="how-title">{t("home.how.title")}</h2>
        <ol className="steps">
          {STEPS.map((step, i) => (
            <li key={step} ref={reveal} style={at(i)}>
              <Icon
                name={
                  step === "search"
                    ? "search"
                    : step === "compare"
                      ? "compare"
                      : "book"
                }
              />
              <h3>{t(`home.how.${step}.title`)}</h3>
              <p>{t(`home.how.${step}.body`)}</p>
            </li>
          ))}
        </ol>
      </section>
    </div>
  );
}

export function Why() {
  const { t } = useI18n();
  return (
    <div className="bento bento-why">
      <section className="home-section trust" aria-labelledby="trust-title" ref={reveal}>
        <h2 id="trust-title">{t("home.trust.title")}</h2>
        <ul>
          {PROMISES.map((key, i) => (
            <li key={key} ref={reveal} style={at(i)}>
              <Icon name={key} />
              {t(`home.trust.${key}`)}
            </li>
          ))}
        </ul>
      </section>
      <section
        className="home-section lister grows"
        aria-labelledby="lister-title"
        ref={reveal}
        style={at(1)}
      >
        <img
          src={AERIAL.src}
          srcSet={AERIAL.srcSet}
          sizes="(max-width: 960px) 100vw, 520px"
          alt=""
          loading="lazy"
        />
        <h2 id="lister-title">{t("home.lister.lead")}</h2>
        <Link className="pill" to="/register">
          {t("home.lister.link")}
          <span>
            <Icon name="arrow" />
          </span>
        </Link>
        <span className="art-tag">{t("art.tag")}</span>
      </section>
    </div>
  );
}
