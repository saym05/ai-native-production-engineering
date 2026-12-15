import { usePageTitle } from "../components/states";
import { useI18n } from "../i18n/i18n";
import { cityName, useLocations } from "../locations";
import { cityCredits } from "../photos";

/** Where the licences that ask for an author's name are honoured, one click from every page. */
export function CreditsPage() {
  const { lang, t } = useI18n();
  const cities = useLocations();
  usePageTitle(t("credits.title"));
  return (
    <>
      <h1>{t("credits.title")}</h1>
      <p className="lead">{t("credits.interiors")}</p>
      <p>{t("credits.cities")}</p>
      <ul className="credit-list">
        {cityCredits().map(({ city, credit }) => (
          <li key={city}>
            <strong>{cityName(cities, city, lang)}</strong>
            <span>{credit.author}</span>
            <a href={credit.page} target="_blank" rel="noreferrer">
              {credit.license}
            </a>
          </li>
        ))}
      </ul>
    </>
  );
}
