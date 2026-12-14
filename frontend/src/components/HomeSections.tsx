import { Link } from "react-router-dom";
import type { Listing } from "../api/client";
import { formatKzt } from "../format";
import { useI18n } from "../i18n/i18n";
import { AERIAL, buildingPhoto } from "../photos";
import { cityName } from "./ListingCard";

const STEPS = ["search", "compare", "book"] as const;
const PROMISES = ["unknown", "slot", "review", "deposit"] as const;

/** Only districts that the loaded listings actually contain, with their real counts. */
export function Districts({ listings }: { listings: Listing[] }) {
  const { t } = useI18n();
  const groups = new Map<string, { city: string; district: string; ids: number[] }>();
  for (const l of listings) {
    if (!l.district) continue;
    const key = `${l.city}|${l.district}`;
    const group = groups.get(key) ?? { city: l.city, district: l.district, ids: [] };
    group.ids.push(l.id);
    groups.set(key, group);
  }
  const top = [...groups.values()].sort((a, b) => b.ids.length - a.ids.length).slice(0, 3);
  if (top.length < 2) return null;
  return (
    <section className="home-section" aria-labelledby="districts-title">
      <h2 id="districts-title">{t("home.districts.title")}</h2>
      <ul className="districts">
        {top.map((d, i) => {
          const picture = buildingPhoto(i);
          const query = new URLSearchParams({ city: d.city, district: d.district });
          return (
            <li key={`${d.city}-${d.district}`}>
              <Link to={`/?${query.toString()}`}>
                <img src={picture.src} srcSet={picture.srcSet} sizes="420px" alt="" loading="lazy" />
                <span>
                  <strong>{d.district}</strong>
                  {cityName(d.city, t)}. {t("home.districts.count", { n: d.ids.length })}
                </span>
              </Link>
            </li>
          );
        })}
      </ul>
      <p className="gallery-note">{t("footer.art")}</p>
    </section>
  );
}

/** A worked example taken from a real listing on the page, never invented figures. */
function Sample({ listing }: { listing: Listing }) {
  const { t } = useI18n();
  const { cost } = listing;
  const commission = cost.move_in_kzt - cost.monthly_total_kzt - cost.deposit_kzt;
  let utilities = formatKzt(cost.monthly_total_kzt - cost.rent_kzt);
  if (cost.utilities_included) utilities = t("cost.included");
  else if (!cost.monthly_total_complete) utilities = t("cost.unknown");
  const rows = [
    ["rent", t("cost.rent"), formatKzt(cost.rent_kzt)],
    ["utilities", t("cost.utilities"), utilities],
    ["deposit", t("cost.deposit"), formatKzt(cost.deposit_kzt)],
    ["commission", t("cost.commission", { pct: cost.commission_pct }), formatKzt(commission)],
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

/** Below the listings on the home page. Every statement here describes what the app does. */
export function HomeSections({ sample }: { sample: Listing | null }) {
  const { t } = useI18n();
  return (
    <>
      {sample ? (
        <section className="home-section story" aria-labelledby="formula-title">
          <div>
            <h2 id="formula-title">{t("home.sample.title")}</h2>
            <p className="lead">
              {t("home.cost.body")} {t("home.sample.body")}
            </p>
          </div>
          <Sample listing={sample} />
        </section>
      ) : null}
      <section className="home-section" aria-labelledby="how-title">
        <h2 id="how-title">{t("home.how.title")}</h2>
        <ol className="steps">
          {STEPS.map((step) => (
            <li key={step}>
              <h3>{t(`home.how.${step}.title`)}</h3>
              <p>{t(`home.how.${step}.body`)}</p>
            </li>
          ))}
        </ol>
      </section>
      <section className="home-section trust" aria-labelledby="trust-title">
        <div className="trust-photo">
          <img
            src={AERIAL.src}
            srcSet={AERIAL.srcSet}
            sizes="(max-width: 860px) 100vw, 600px"
            alt=""
            loading="lazy"
          />
          <span className="art-tag">{t("art.tag")}</span>
        </div>
        <div>
          <h2 id="trust-title">{t("home.trust.title")}</h2>
          <ul>
            {PROMISES.map((key) => (
              <li key={key}>{t(`home.trust.${key}`)}</li>
            ))}
          </ul>
          <p>
            {t("home.lister.lead")} <Link to="/register">{t("home.lister.link")}</Link>
          </p>
        </div>
      </section>
    </>
  );
}
