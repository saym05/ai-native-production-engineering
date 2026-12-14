import { useEffect, useState } from "react";
import type { SubmitEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api, type Listing, type SearchQuery } from "../api/client";
import { Districts, Story, Why } from "../components/HomeSections";
import { Icon } from "../components/icons";
import { ListingCard } from "../components/ListingCard";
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
import { buildingPhoto, HERO } from "../photos";

const SORTS = ["total_asc", "total_desc", "newest"] as const;
type Sort = (typeof SORTS)[number];

const PAGE_SIZE = 20;
// One lead listing and four beside it.
const HOME_CARDS = 5;

function toQuery(params: URLSearchParams): SearchQuery {
  const q: SearchQuery = {};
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

type Result =
  | { state: "loading" }
  | { state: "error"; error: unknown; offline: boolean }
  | { state: "ok"; items: Listing[]; total: number; page: number };

export function SearchPage() {
  const [params, setParams] = useSearchParams();
  const { lang, t } = useI18n();
  const [result, setResult] = useState<Result>({ state: "loading" });
  const [attempt, setAttempt] = useState(0);
  const [moreFilters, setMoreFilters] = useState(false);
  const query = params.toString();
  // Without a search in the URL this is the home page; with one it is the catalogue.
  const home = query === "";
  const phone = useMediaQuery("(max-width: 600px)");
  usePageTitle(t("app.title"));

  useEffect(() => {
    let active = true;
    void api
      .GET("/api/v1/listings", {
        params: { query: toQuery(new URLSearchParams(query)) },
      })
      .then(({ data, error }) => {
        if (!active) return;
        if (data === undefined)
          setResult({ state: "error", error, offline: false });
        else
          setResult({
            state: "ok",
            items: data.items,
            total: data.total,
            page: data.page,
          });
      })
      .catch(() => {
        if (active) setResult({ state: "error", error: null, offline: true });
      });
    return () => {
      active = false;
    };
  }, [query, attempt]);

  function onSubmit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const next = new URLSearchParams();
    for (const key of ["city", "district", "max_total", "rooms", "sort"]) {
      const value = form.get(key);
      if (typeof value === "string" && value.trim() !== "")
        next.set(key, value.trim());
    }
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
      {home ? (
        <div className="hero">
          <img
            className="hero-photo"
            src={HERO.src}
            srcSet={HERO.srcSet}
            sizes="100vw"
            alt=""
            width="1400"
            height="933"
            fetchPriority="high"
          />
          <div className="hero-intro">
            <p>{t("search.lead")}</p>
            <ul>
              <li>
                <Link to="/?city=Almaty">{t("city.Almaty")}</Link>
              </li>
              <li>
                <Link to="/?city=Astana">{t("city.Astana")}</Link>
              </li>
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
          <span className="art-tag">{t("art.tag")}</span>
        </div>
      ) : (
        <div className="page-head">
          <h1>{t("search.title")}</h1>
          <p className="lead">{t("search.lead")}</p>
        </div>
      )}
      <form
        className={`filters${moreFilters ? " open" : ""}${home ? " docked" : ""}`}
        onSubmit={onSubmit}
        aria-label={t("search.filters")}
        key={query}
      >
        <label>
          {t("search.city")}
          <select name="city" defaultValue={params.get("city") ?? ""}>
            <option value="">{t("search.anyCity")}</option>
            <option value="Almaty">{t("city.Almaty")}</option>
            <option value="Astana">{t("city.Astana")}</option>
          </select>
        </label>
        <label>
          {t("search.district")}
          <input name="district" defaultValue={params.get("district") ?? ""} />
        </label>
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
      </form>

      {home && !phone ? story : null}

      <section
        className={home ? "listing-feed featured" : "listing-feed"}
        aria-live="polite"
        aria-busy={result.state === "loading"}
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
                <ListingCard key={l.id} listing={l} lead={home && i === 0} />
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
