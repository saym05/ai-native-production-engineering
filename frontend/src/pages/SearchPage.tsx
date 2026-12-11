import { useEffect, useState } from "react";
import type { SubmitEvent } from "react";
import { useSearchParams } from "react-router-dom";
import { api, errorMessage, type Listing, type SearchQuery } from "../api/client";
import { ListingCard } from "../components/ListingCard";

const SORTS = [
  { value: "total_asc", label: "Monthly total, lowest first" },
  { value: "total_desc", label: "Monthly total, highest first" },
  { value: "newest", label: "Newest first" },
] as const;

type Sort = (typeof SORTS)[number]["value"];

function toQuery(params: URLSearchParams): SearchQuery {
  const q: SearchQuery = {};
  const city = params.get("city");
  const district = params.get("district");
  const maxTotal = params.get("max_total");
  const rooms = params.get("rooms");
  const sort = params.get("sort");
  if (city) q.city = city;
  if (district) q.district = district;
  if (maxTotal) q.max_total = Number(maxTotal);
  if (rooms) q.rooms = Number(rooms);
  if (params.get("complete_only") === "true") q.complete_only = true;
  if (SORTS.some((s) => s.value === sort)) q.sort = sort as Sort;
  return q;
}

type Result =
  | { state: "loading" }
  | { state: "error"; message: string }
  | { state: "ok"; items: Listing[]; total: number };

export function SearchPage() {
  const [params, setParams] = useSearchParams();
  const [result, setResult] = useState<Result>({ state: "loading" });
  const query = params.toString();

  useEffect(() => {
    let active = true;
    void api
      .GET("/api/v1/listings", { params: { query: toQuery(new URLSearchParams(query)) } })
      .then(({ data, error }) => {
        if (!active) return;
        if (data === undefined) setResult({ state: "error", message: errorMessage(error) });
        else setResult({ state: "ok", items: data.items, total: data.total });
      })
      .catch(() => {
        if (active) setResult({ state: "error", message: "Cannot reach the server" });
      });
    return () => {
      active = false;
    };
  }, [query]);

  function onSubmit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const next = new URLSearchParams();
    for (const key of ["city", "district", "max_total", "rooms", "sort"]) {
      const value = form.get(key);
      if (typeof value === "string" && value.trim() !== "") next.set(key, value.trim());
    }
    if (form.get("complete_only") === "on") next.set("complete_only", "true");
    setParams(next);
  }

  return (
    <>
      <h1>Find a long-term rental</h1>
      <p className="lead">
        Every price below is the full monthly cost in KZT: rent plus utilities. Listings where the
        utilities amount is unknown are flagged.
      </p>
      <form className="filters" onSubmit={onSubmit} aria-label="Search filters" key={query}>
        <label>
          City
          <select name="city" defaultValue={params.get("city") ?? ""}>
            <option value="">Any city</option>
            <option value="Almaty">Almaty</option>
            <option value="Astana">Astana</option>
          </select>
        </label>
        <label>
          District
          <input name="district" defaultValue={params.get("district") ?? ""} />
        </label>
        <label>
          Max monthly total, KZT
          <input
            name="max_total"
            type="number"
            min={0}
            step={1000}
            inputMode="numeric"
            defaultValue={params.get("max_total") ?? ""}
          />
        </label>
        <label>
          Rooms
          <select name="rooms" defaultValue={params.get("rooms") ?? ""}>
            <option value="">Any</option>
            <option value="0">Studio</option>
            <option value="1">1</option>
            <option value="2">2</option>
            <option value="3">3</option>
            <option value="4">4</option>
          </select>
        </label>
        <label>
          Sort by
          <select name="sort" defaultValue={params.get("sort") ?? "total_asc"}>
            {SORTS.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>
        </label>
        <label className="checkbox">
          <input
            type="checkbox"
            name="complete_only"
            defaultChecked={params.get("complete_only") === "true"}
          />
          Only listings with a known monthly total
        </label>
        <button type="submit">Search</button>
      </form>

      <section aria-live="polite" aria-busy={result.state === "loading"}>
        {result.state === "loading" ? <p className="muted">Loading listings...</p> : null}
        {result.state === "error" ? (
          <p className="error" role="alert">
            {result.message}
          </p>
        ) : null}
        {result.state === "ok" ? (
          <>
            <p className="muted">
              {result.total} {result.total === 1 ? "listing" : "listings"} found
            </p>
            <div className="results">
              {result.items.map((l) => (
                <ListingCard key={l.id} listing={l} />
              ))}
            </div>
          </>
        ) : null}
      </section>
    </>
  );
}
