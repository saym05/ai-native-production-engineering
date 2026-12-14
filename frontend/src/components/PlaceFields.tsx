import { useId, useState } from "react";
import { useI18n } from "../i18n/i18n";
import { areaKey, districtName, findCity, nameIn, useLocations } from "../locations";

/** City and district together: the district suggestions follow the chosen city. */
export function PlaceFields({
  anyCity = false,
  city: initialCity,
  district: initialDistrict = "",
  onCityChange,
}: {
  anyCity?: boolean;
  city?: string;
  district?: string;
  onCityChange?: (city: string) => void;
}) {
  const { lang, t } = useI18n();
  const cities = useLocations();
  const listId = useId();
  const [chosen, setChosen] = useState<string | null>(null);
  // null until the visitor types, so the shown name follows the language and the loaded list.
  const [typed, setTyped] = useState<string | null>(null);
  const city = chosen ?? initialCity ?? (anyCity ? "" : (cities[0]?.key ?? ""));
  const current = findCity(cities, city);
  const district = typed ?? districtName(cities, city, initialDistrict, lang);

  function changeCity(next: string) {
    // A district of the old city means nothing in the new one.
    const kept = findCity(cities, next)?.areas.some(
      (a) => a.key === areaKey(cities, next, district),
    );
    setTyped(kept ? district : "");
    setChosen(next);
    onCityChange?.(next);
  }

  return (
    <>
      <label>
        {t(anyCity ? "search.city" : "form.city")}
        <select
          name="city"
          required={!anyCity}
          value={city}
          onChange={(e) => {
            changeCity(e.target.value);
          }}
        >
          {anyCity ? <option value="">{t("search.anyCity")}</option> : null}
          {cities.map((c) => (
            <option key={c.key} value={c.key}>
              {nameIn(c, lang)}
            </option>
          ))}
          {city !== "" && !current ? <option value={city}>{city}</option> : null}
        </select>
      </label>
      <label>
        {t(current?.area_kind === "area" ? "place.area" : "place.district")}
        <input
          name="district"
          maxLength={80}
          autoComplete="off"
          list={listId}
          value={district}
          onChange={(e) => {
            setTyped(e.target.value);
          }}
        />
      </label>
      <datalist id={listId}>
        {current?.areas.map((a) => <option key={a.key} value={nameIn(a, lang)} />)}
      </datalist>
    </>
  );
}
