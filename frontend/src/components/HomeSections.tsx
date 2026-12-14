import { Link } from "react-router-dom";
import { useI18n } from "../i18n/i18n";

const STEPS = ["search", "compare", "book"] as const;
const PROMISES = ["unknown", "slot", "review", "deposit"] as const;

/** Below the listings on the home page. Every statement here describes what the app does. */
export function HomeSections() {
  const { t } = useI18n();
  return (
    <>
      <section className="home-section split" aria-labelledby="formula-title">
        <div>
          <h2 id="formula-title">{t("home.cost.title")}</h2>
          <p className="lead">{t("home.cost.body")}</p>
        </div>
        <dl className="formula">
          <div>
            <dt>{t("cost.total")}</dt>
            <dd>{t("home.cost.monthly")}</dd>
          </div>
          <div>
            <dt>{t("cost.moveIn")}</dt>
            <dd>{t("home.cost.moveIn")}</dd>
          </div>
        </dl>
      </section>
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
        <h2 id="trust-title">{t("home.trust.title")}</h2>
        <ul>
          {PROMISES.map((key) => (
            <li key={key}>{t(`home.trust.${key}`)}</li>
          ))}
        </ul>
        <p>
          {t("home.lister.lead")} <Link to="/register">{t("home.lister.link")}</Link>
        </p>
      </section>
    </>
  );
}
