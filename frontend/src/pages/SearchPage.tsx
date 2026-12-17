import { addTransitionType, startTransition, useEffect, useState, ViewTransition } from "react";
import type { SubmitEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, type Listing, type SearchQuery } from "../api/client";
import { CatalogAdvisor } from "../components/CatalogAdvisor";
import { CityBackdrop } from "../components/CityBackdrop";
import { Disclosure } from "../components/Disclosure";
import { Districts, Story, Why } from "../components/HomeSections";
import { Icon } from "../components/icons";
import { ListingCard } from "../components/ListingCard";
import { RadiusFilter, readArea } from "../components/RadiusFilter";
import { PlaceFields } from "../components/PlaceFields";
import {
  EmptyState,
  ErrorState,
  Skeleton,
  usePageTitle,
} from "../components/states";
import { track } from "../funnel";
import { formatKzt } from "../format";
import { useMediaQuery } from "../useMediaQuery";
import { apiError } from "../i18n/errors";
import { plural, useI18n } from "../i18n/i18n";
import { areaKey, nameIn, useLocations } from "../locations";
import { lastSearch, rememberSearch, type Found } from "../motion/cache";
import { buildingPhoto, preloadCities } from "../photos";

// The first-screen sequence plays once per visit; coming back to the home page must be quick.
let introPlayed = false;

const SORTS = ["total_asc", "total_desc", "newest"] as const;
type Sort = (typeof SORTS)[number];

const PAGE_SIZE = 20;
// One lead listing and four beside it.
const HOME_CARDS = 5;

function toQuery(params: URLSearchParams): SearchQuery {
  const q: SearchQuery = { ...readArea(params) };
  const city = params.get("city");
  const district = params.get("district");
  const maxTotal = params.get("max_total");
  const rooms = params.get("rooms");
  const sort = params.get("sort");
  const page = Number(params.get("page") ?? "1");
  if (city) q.city = city;
  if (district) q.district = district;
  if (maxTotal) q.max_total = Number(maxTotal);
  if (rooms) q.rooms = Number(rooms);
  if (params.get("complete_only") === "true") q.complete_only = true;
  if (SORTS.includes(sort as Sort)) q.sort = sort as Sort;
  if (Number.isInteger(page) && page > 1) q.page = page;
  return q;
}

// `query` says which search a result answers; an older one stays on screen while the next loads.
type Result =
  | { state: "loading" }
  | { state: "error"; query: string; error: unknown; offline: boolean }
  | ({ state: "ok"; query: string } & Found);

/** The search the advisor is asked about, in the shape its endpoint takes. */
function advisorFilters(params: URLSearchParams) {
  const { city, district, rooms, max_total, complete_only } = toQuery(params);
  return { city, district, rooms, max_total, complete_only };
}

export function SearchPage() {
  const [params, setParams] = useSearchParams();
  const { lang, t } = useI18n();
  const cities = useLocations();
  const [attempt, setAttempt] = useState(0);
  const [moreFilters, setMoreFilters] = useState(false);
  const query = params.toString();
  // The home hero follows the city picked in the form, before any search is made.
  const [choice, setChoice] = useState({ query, city: params.get("city") ?? "" });
  if (choice.query !== query) setChoice({ query, city: params.get("city") ?? "" });
  const picked = choice.city;
  const [stored, setResult] = useState<Result>(() => {
    const known = lastSearch(query);
    return known ? { state: "ok", query, ...known } : { state: "loading" };
  });
  const stale = stored.state !== "loading" && stored.query !== query;
  const result: Result = stale && stored.state === "error" ? { state: "loading" } : stored;
  const busy = result.state === "loading" || stale;
  // Without a search in the URL this is the home page; with one it is the catalogue.
  const home = query === "";
  const phone = useMediaQuery("(max-width: 600px)");
  usePageTitle(t("app.title"));
  const [intro] = useState(() => !introPlayed);
  useEffect(() => {
    if (home) introPlayed = true;
  }, [home]);

  useEffect(() => {
    let active = true;
    void api
      .GET("/api/v1/listings", {
        params: { query: toQuery(new URLSearchParams(query)) },
      })
      .then(({ data, error }) => {
        if (!active) return;
        if (data === undefined)
          setResult({ state: "error", query, error, offline: false });
        else {
          const found = { items: data.items, total: data.total, page: data.page };
          rememberSearch(query, found);
          // A transition, so cards travel to their new places instead of jumping.
          startTransition(() => {
            addTransitionType("results");
            setResult({ state: "ok", query, ...found });
          });
        }
      })
      .catch(() => {
        if (active) setResult({ state: "error", query, error: null, offline: true });
      });
    return () => {
      active = false;
    };
  }, [query, attempt]);

  function onSubmit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const next = new URLSearchParams();
    for (const key of ["city", "district", "max_total", "rooms", "sort", "near_lat", "near_lng", "radius_km"]) {
      const value = form.get(key);
      if (typeof value === "string" && value.trim() !== "")
        next.set(key, value.trim());
    }
    if (e.nativeEvent.submitter?.getAttribute("value") === "clear-area") {
      for (const key of ["near_lat", "near_lng", "radius_km"]) next.delete(key);
    }
    const district = next.get("district");
    if (district) next.set("district", areaKey(cities, next.get("city") ?? "", district));
    if (form.get("complete_only") === "on") next.set("complete_only", "true");
    track("search");
    setParams(next);
  }

  function goTo(page: number) {
    const next = new URLSearchParams(params);
    next.set("page", String(page));
    setParams(next);
  }

  const pages = result.state === "ok" ? Math.ceil(result.total / PAGE_SIZE) : 0;
  let shown: Listing[] = result.state === "ok" ? result.items : [];
  if (home) shown = shown.slice(0, HOME_CARDS);
  // The default order is by monthly total, so the first item is the lowest one.
  const cheapest = result.state === "ok" ? (result.items[0] ?? null) : null;
  const total = result.state === "ok" ? result.total : 0;

  const story = (
    <Story sample={result.state === "ok" ? (result.items[0] ?? null) : null} />
  );

  return (
    <>
      <ViewTransition key={home ? "home" : "catalogue"} default="none" enter="page-in" exit="page-out">
      {home ? (
        <div className={intro ? "hero intro" : "hero"}>
          <CityBackdrop city={picked} />
          <div className="hero-intro">
            <p>{t("search.lead")}</p>
            <ul>
              {cities.map((c) => (
                <li key={c.key}>
                  <Link to={`/?city=${c.key}`}>{nameIn(c, lang)}</Link>
                </li>
              ))}
              <li>
                <Link to="/?rooms=0">{t("home.studios")}</Link>
              </li>
            </ul>
            <Link className="pill" to="/?sort=total_asc">
              {t("home.browse")}
              <span>
                <Icon name="arrow" />
              </span>
            </Link>
          </div>
          <h1>
            <span className="hero-word">{t("home.word")}</span>
            <span className="hero-sub">{t("home.title")}</span>
          </h1>
          {cheapest ? (
            <Link className="hero-card" to="/?sort=total_asc">
              <img src={buildingPhoto(2).src} alt="" width="96" height="96" />
              <span>
                <strong>{plural(lang, "found", total)}</strong>
                {t("home.from", {
                  price: formatKzt(cheapest.cost.monthly_total_kzt),
                })}
                {cheapest.cost.monthly_total_complete
                  ? ""
                  : ` ${t("cost.plusUtilities")}`}
              </span>
              <span className="round">
                <Icon name="arrow" />
              </span>
            </Link>
          ) : null}
        </div>
      ) : (
        <div className={params.get("city") ? "page-head city-head" : "page-head"}>
          {params.get("city") ? <CityBackdrop city={params.get("city") ?? ""} /> : null}
          <h1>{t("search.title")}</h1>
          <p className="lead">{t("search.lead")}</p>
        </div>
      )}
      </ViewTransition>
      <form
        className={`filters${moreFilters ? " open" : ""}${home ? " docked" : ""}${home && intro ? " intro" : ""}`}
        onSubmit={onSubmit}
        aria-label={t("search.filters")}
        onFocus={preloadCities}
        onPointerEnter={preloadCities}
        key={query}
      >
        <PlaceFields
          anyCity
          city={params.get("city") ?? ""}
          district={params.get("district") ?? ""}
          onCityChange={city => { setChoice({ query, city }); }}
        />
        <label>
          {t("search.maxTotal")}
          <input
            name="max_total"
            type="number"
            min={0}
            step={1000}
            inputMode="numeric"
            defaultValue={params.get("max_total") ?? ""}
          />
        </label>
        <label className="extra">
          {t("search.rooms")}
          <select name="rooms" defaultValue={params.get("rooms") ?? ""}>
            <option value="">{t("search.anyRooms")}</option>
            <option value="0">{t("rooms.studio")}</option>
            <option value="1">1</option>
            <option value="2">2</option>
            <option value="3">3</option>
            <option value="4">4</option>
          </select>
        </label>
        <label className="extra">
          {t("search.sort")}
          <select name="sort" defaultValue={params.get("sort") ?? "total_asc"}>
            {SORTS.map((value) => (
              <option key={value} value={value}>
                {t(`search.sort.${value}`)}
              </option>
            ))}
          </select>
        </label>
        <label className="checkbox extra">
          <input
            type="checkbox"
            name="complete_only"
            defaultChecked={params.get("complete_only") === "true"}
          />
          {t("search.completeOnly")}
        </label>
        <button
          type="button"
          className="secondary filters-toggle"
          aria-expanded={moreFilters}
          onClick={() => {
            setMoreFilters((open) => !open);
          }}
        >
          {t(moreFilters ? "search.fewer" : "search.more")}
        </button>
        <button type="submit">{t("search.submit")}</button>
        <RadiusFilter key={picked} city={picked}
          initial={picked === (params.get("city") ?? "") ? readArea(params) : undefined} />
      </form>

      {home && !phone ? story : null}

      <section
        className={home ? "listing-feed featured" : "listing-feed"}
        aria-live="polite"
        aria-busy={busy}
      >
        {result.state === "loading" ? (
          <Skeleton label={t("search.loading")} cards={3} />
        ) : null}
        {result.state === "error" ? (
          <ErrorState
            message={
              result.offline ? t("error.server") : apiError(t, result.error)
            }
            onRetry={() => {
              setResult({ state: "loading" });
              setAttempt((n) => n + 1);
            }}
          />
        ) : null}
        {result.state === "ok" ? (
          <>
            <div className="feed-head">
              {home ? <h2>{t("home.featured")}</h2> : null}
              <p className="count">{plural(lang, "found", result.total)}</p>
            </div>
            <Disclosure show={result.items.some((i) => i.demo)} />
            {result.items.length === 0 ? (
              <EmptyState title={t("search.empty.title")}>
                <p>{t("search.empty.body")}</p>
                <button
                  type="button"
                  className="secondary"
                  onClick={() => {
                    setParams(new URLSearchParams());
                  }}
                >
                  {t("search.clear")}
                </button>
              </EmptyState>
            ) : null}
            <div className="results">
              {shown.map((l, i) => (
                // Cards move only when results arrive, not on every navigation around them.
                <ViewTransition
                  key={l.id}
                  default="none"
                  update={{ results: "card-move", default: "none" }}
                  enter={{ results: "card-in", default: "none" }}
                  exit={{ results: "card-out", default: "none" }}
                >
                  <ListingCard listing={l} lead={home && i === 0} step={i % 4} />
                </ViewTransition>
              ))}
            </div>
            {home && result.total > shown.length ? (
              <p className="see-all">
                <Link className="button-link" to="/?sort=total_asc">
                  {t("home.all", { n: result.total })}
                </Link>
              </p>
            ) : null}
            {!home && pages > 1 ? (
              <nav className="pager" aria-label={t("search.pages")}>
                <button
                  type="button"
                  className="secondary"
                  disabled={result.page <= 1}
                  onClick={() => {
                    goTo(result.page - 1);
                  }}
                >
                  {t("search.prev")}
                </button>
                <span>{t("search.page", { page: result.page, pages })}</span>
                <button
                  type="button"
                  className="secondary"
                  disabled={result.page >= pages}
                  onClick={() => {
                    goTo(result.page + 1);
                  }}
                >
                  {t("search.next")}
                </button>
              </nav>
            ) : null}
            {!readArea(params) && <CatalogAdvisor key={query} filters={advisorFilters(params)} />}
          </>
        ) : null}
      </section>
      {home && phone ? story : null}
      {home && result.state === "ok" ? (
        <Districts listings={result.items} />
      ) : null}
      {home ? <Why /> : null}
    </>
  );
}
