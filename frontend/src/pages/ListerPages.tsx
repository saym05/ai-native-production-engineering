import { useEffect, useState } from "react";
import type { SubmitEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  api,
  errorMessage,
  fetchSlots,
  type Listing,
  type ListingIn,
  type Slot,
} from "../api/client";
import { CostBreakdown } from "../components/CostBreakdown";
import { SlotList } from "../components/SlotList";

function text(form: FormData, name: string): string {
  const v = form.get(name);
  return typeof v === "string" ? v.trim() : "";
}

function optionalNumber(form: FormData, name: string): number | null {
  const v = text(form, name);
  return v === "" ? null : Number(v);
}

export function NewListingPage() {
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [utilitiesIncluded, setUtilitiesIncluded] = useState(false);

  async function onSubmit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const body: ListingIn = {
      title: text(form, "title"),
      description: text(form, "description"),
      city: text(form, "city"),
      district: text(form, "district"),
      address: text(form, "address"),
      rooms: Number(text(form, "rooms")),
      area_m2: optionalNumber(form, "area_m2"),
      rent_kzt: Number(text(form, "rent_kzt")),
      utilities_included: utilitiesIncluded,
      utilities_kzt: utilitiesIncluded ? null : optionalNumber(form, "utilities_kzt"),
      deposit_kzt: optionalNumber(form, "deposit_kzt") ?? 0,
      commission_pct: optionalNumber(form, "commission_pct") ?? 0,
    };
    setBusy(true);
    const { data, error: err } = await api.POST("/api/v1/listings", { body });
    setBusy(false);
    if (data === undefined) setError(errorMessage(err, "Could not create the listing"));
    else void navigate(`/lister/listings/${data.id}`);
  }

  return (
    <section className="narrow">
      <h1>New listing</h1>
      <p className="muted">
        Renters see the monthly total (rent plus utilities) first. If you leave utilities empty, the
        listing is flagged as having an unknown monthly total.
      </p>
      <form onSubmit={(e) => void onSubmit(e)} className="stack">
        <label>
          Title
          <input name="title" required minLength={3} maxLength={140} />
        </label>
        <label>
          City
          <select name="city" required defaultValue="Almaty">
            <option value="Almaty">Almaty</option>
            <option value="Astana">Astana</option>
          </select>
        </label>
        <label>
          District
          <input name="district" maxLength={80} />
        </label>
        <label>
          Address
          <input name="address" required minLength={3} maxLength={200} />
        </label>
        <div className="row">
          <label>
            Rooms (0 for studio)
            <input name="rooms" type="number" min={0} max={20} required defaultValue={1} />
          </label>
          <label>
            Area, m²
            <input name="area_m2" type="number" min={1} max={2000} step="0.1" />
          </label>
        </div>
        <label>
          Rent per month, KZT
          <input name="rent_kzt" type="number" min={1} required inputMode="numeric" />
        </label>
        <label className="checkbox">
          <input
            type="checkbox"
            name="utilities_included"
            checked={utilitiesIncluded}
            onChange={(e) => {
              setUtilitiesIncluded(e.target.checked);
            }}
          />
          Utilities are included in the rent
        </label>
        {utilitiesIncluded ? null : (
          <label>
            Utilities per month, KZT (leave empty if unknown)
            <input name="utilities_kzt" type="number" min={0} inputMode="numeric" />
          </label>
        )}
        <div className="row">
          <label>
            Deposit, KZT
            <input name="deposit_kzt" type="number" min={0} defaultValue={0} />
          </label>
          <label>
            Agent commission, % of rent
            <input name="commission_pct" type="number" min={0} max={100} step="0.5" defaultValue={0} />
          </label>
        </div>
        <label>
          Description
          <textarea name="description" rows={4} maxLength={4000} />
        </label>
        {error ? (
          <p className="error" role="alert">
            {error}
          </p>
        ) : null}
        <button type="submit" disabled={busy}>
          Publish listing
        </button>
      </form>
    </section>
  );
}

export function ManageListingPage() {
  const { id } = useParams();
  const listingId = Number(id);
  const [listing, setListing] = useState<Listing | null>(null);
  const [slots, setSlots] = useState<Slot[]>([]);
  const [message, setMessage] = useState<{ kind: "ok" | "error"; text: string } | null>(null);

  useEffect(() => {
    void api
      .GET("/api/v1/listings/{listing_id}", { params: { path: { listing_id: listingId } } })
      .then(({ data }) => {
        setListing(data ?? null);
      });
    void fetchSlots(listingId).then(setSlots);
  }, [listingId]);

  async function addSlot(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const local = text(form, "starts_at");
    const minutes = Number(text(form, "duration") || "30");
    if (local === "") return;
    const start = new Date(local); // datetime-local is local time; send it with a timezone
    const end = new Date(start.getTime() + minutes * 60_000);
    const { error } = await api.POST("/api/v1/listings/{listing_id}/slots", {
      params: { path: { listing_id: listingId } },
      body: { starts_at: start.toISOString(), ends_at: end.toISOString() },
    });
    if (error !== undefined) {
      setMessage({ kind: "error", text: errorMessage(error, "Could not add the slot") });
      return;
    }
    setMessage({ kind: "ok", text: "Viewing slot added." });
    setSlots(await fetchSlots(listingId));
  }

  return (
    <section>
      <h1>Manage listing</h1>
      {listing ? (
        <div className="panel">
          <h2>
            <Link to={`/listings/${listing.id}`}>{listing.title}</Link>
          </h2>
          <CostBreakdown cost={listing.cost} />
        </div>
      ) : null}
      <h2>Add a viewing slot</h2>
      <form onSubmit={(e) => void addSlot(e)} className="row filters" aria-label="Add viewing slot">
        <label>
          Starts at
          <input name="starts_at" type="datetime-local" required />
        </label>
        <label>
          Length
          <select name="duration" defaultValue="30">
            <option value="30">30 minutes</option>
            <option value="60">1 hour</option>
          </select>
        </label>
        <button type="submit">Add slot</button>
      </form>
      {message ? (
        <p className={message.kind === "error" ? "error" : "success"} role="status">
          {message.text}
        </p>
      ) : null}
      <h2>Upcoming slots</h2>
      <SlotList slots={slots} />
    </section>
  );
}
