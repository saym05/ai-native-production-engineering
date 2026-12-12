import { useCallback, useEffect, useState } from "react";
import type { SubmitEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, fetchSlots, type Listing, type ListingIn, type Slot } from "../api/client";
import { useAuth } from "../auth";
import { CostBreakdown } from "../components/CostBreakdown";
import { SlotList } from "../components/SlotList";
import { ErrorState, Skeleton, usePageTitle } from "../components/states";
import { apiError, invalidField } from "../i18n/errors";
import { useI18n } from "../i18n/i18n";
import type { Key } from "../i18n/messages";

const FIELD_LABELS: Record<string, Key> = {
  title: "form.title",
  district: "form.district",
  address: "form.address",
  rooms: "form.rooms",
  area_m2: "form.area",
  rent_kzt: "form.rent",
  utilities_kzt: "form.utilities",
  deposit_kzt: "form.deposit",
  commission_pct: "form.commission",
  description: "form.description",
};

function text(form: FormData, name: string): string {
  const v = form.get(name);
  return typeof v === "string" ? v.trim() : "";
}

function optionalNumber(form: FormData, name: string): number | null {
  const v = text(form, name);
  return v === "" ? null : Number(v);
}

/** Marks and focuses the input the API rejected. */
function flagInvalid(formElement: HTMLFormElement, error: unknown): void {
  const field = invalidField(error);
  const input = field === null ? null : formElement.elements.namedItem(field);
  if (input instanceof HTMLElement) {
    input.setAttribute("aria-invalid", "true");
    input.focus();
  }
}

function clearInvalid(formElement: HTMLFormElement): void {
  for (const el of formElement.querySelectorAll("[aria-invalid]")) {
    el.removeAttribute("aria-invalid");
  }
}

/** The price fields, shared by "new listing" and "edit listing". */
function PriceFields({ listing }: { listing?: Listing }) {
  const { t } = useI18n();
  const cost = listing?.cost;
  const [included, setIncluded] = useState(cost?.utilities_included ?? false);
  return (
    <>
      <label>
        {t("form.rent")}
        <input
          name="rent_kzt"
          type="number"
          min={1}
          required
          inputMode="numeric"
          defaultValue={cost?.rent_kzt}
        />
      </label>
      <label className="checkbox">
        <input
          type="checkbox"
          name="utilities_included"
          checked={included}
          onChange={(e) => {
            setIncluded(e.target.checked);
          }}
        />
        {t("form.included")}
      </label>
      {included ? null : (
        <label>
          {t("form.utilities")}
          <input
            name="utilities_kzt"
            type="number"
            min={0}
            inputMode="numeric"
            defaultValue={cost?.utilities_kzt ?? undefined}
          />
        </label>
      )}
      <div className="row">
        <label>
          {t("form.deposit")}
          <input name="deposit_kzt" type="number" min={0} defaultValue={cost?.deposit_kzt ?? 0} />
        </label>
        <label>
          {t("form.commission")}
          <input
            name="commission_pct"
            type="number"
            min={0}
            max={100}
            step="0.5"
            defaultValue={cost?.commission_pct ?? 0}
          />
        </label>
      </div>
    </>
  );
}

function prices(form: FormData) {
  const included = form.get("utilities_included") === "on";
  return {
    rent_kzt: Number(text(form, "rent_kzt")),
    utilities_included: included,
    utilities_kzt: included ? null : optionalNumber(form, "utilities_kzt"),
    deposit_kzt: optionalNumber(form, "deposit_kzt") ?? 0,
    commission_pct: optionalNumber(form, "commission_pct") ?? 0,
  };
}

export function NewListingPage() {
  const navigate = useNavigate();
  const { t } = useI18n();
  const [failure, setFailure] = useState<{ error: unknown } | "offline" | null>(null);
  const [busy, setBusy] = useState(false);
  usePageTitle(t("form.new.title"));

  async function onSubmit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    const element = e.currentTarget;
    const form = new FormData(element);
    const body: ListingIn = {
      title: text(form, "title"),
      description: text(form, "description"),
      city: text(form, "city"),
      district: text(form, "district"),
      address: text(form, "address"),
      rooms: Number(text(form, "rooms")),
      area_m2: optionalNumber(form, "area_m2"),
      ...prices(form),
    };
    clearInvalid(element);
    setFailure(null);
    setBusy(true);
    try {
      const { data, error } = await api.POST("/api/v1/listings", { body });
      if (data !== undefined) {
        void navigate(`/lister/listings/${data.id}`);
        return;
      }
      setFailure({ error });
      flagInvalid(element, error);
    } catch {
      setFailure("offline");
    }
    setBusy(false);
  }

  return (
    <section className="narrow">
      <h1>{t("form.new.title")}</h1>
      <p className="lead">{t("form.new.lead")}</p>
      <form onSubmit={(e) => void onSubmit(e)} className="panel stack">
        <label>
          {t("form.title")}
          <input name="title" required minLength={3} maxLength={140} />
        </label>
        <label>
          {t("form.city")}
          <select name="city" required defaultValue="Almaty">
            <option value="Almaty">{t("city.Almaty")}</option>
            <option value="Astana">{t("city.Astana")}</option>
          </select>
        </label>
        <label>
          {t("form.district")}
          <input name="district" maxLength={80} />
        </label>
        <label>
          {t("form.address")}
          <input name="address" required minLength={3} maxLength={200} />
        </label>
        <div className="row">
          <label>
            {t("form.rooms")}
            <input name="rooms" type="number" min={0} max={20} required defaultValue={1} />
          </label>
          <label>
            {t("form.area")}
            <input name="area_m2" type="number" min={1} max={2000} step="0.1" />
          </label>
        </div>
        <PriceFields />
        <label>
          {t("form.description")}
          <textarea name="description" rows={4} maxLength={4000} />
        </label>
        {failure !== null ? (
          <p className="notice notice-error" role="alert">
            {failure === "offline"
              ? t("error.server")
              : apiError(t, failure.error, "form.publishFailed", FIELD_LABELS)}
          </p>
        ) : null}
        <button type="submit" disabled={busy}>
          {busy ? t("form.saving") : t("form.publish")}
        </button>
      </form>
    </section>
  );
}

type Message = { kind: "ok" | "error"; key: Key; error?: unknown };

export function ManageListingPage() {
  const { id } = useParams();
  const listingId = Number(id);
  const { user } = useAuth();
  const { t } = useI18n();
  const [listing, setListing] = useState<Listing | null | "failed">(null);
  const [slots, setSlots] = useState<Slot[] | null | "failed">(null);
  const [message, setMessage] = useState<Message | null>(null);
  const [editing, setEditing] = useState(false);
  usePageTitle(t("form.manage.title"));

  const loadListing = useCallback(
    () =>
      api
        .GET("/api/v1/listings/{listing_id}", { params: { path: { listing_id: listingId } } })
        .then(({ data }) => {
          setListing(data ?? "failed");
        })
        .catch(() => {
          setListing("failed");
        }),
    [listingId],
  );

  const loadSlots = useCallback(
    () =>
      fetchSlots(listingId).then((result) => {
        setSlots(result ?? "failed");
      }),
    [listingId],
  );

  useEffect(() => {
    void loadListing();
    void loadSlots();
  }, [loadListing, loadSlots]);

  async function patch(
    body: Partial<ReturnType<typeof prices>> & {
      title?: string;
      description?: string;
      status?: Listing["status"];
    },
    element?: HTMLFormElement,
  ) {
    setMessage(null);
    try {
      const { data, error } = await api.PATCH("/api/v1/listings/{listing_id}", {
        params: { path: { listing_id: listingId } },
        body,
      });
      if (data === undefined) {
        setMessage({ kind: "error", key: "form.edit.failed", error });
        if (element) flagInvalid(element, error);
        return;
      }
      setListing(data);
      setEditing(false);
      setMessage({ kind: "ok", key: "form.edit.saved" });
    } catch {
      setMessage({ kind: "error", key: "error.server" });
    }
  }

  async function addSlot(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const local = text(form, "starts_at");
    const minutes = Number(text(form, "duration") || "30");
    if (local === "") return;
    const start = new Date(local); // datetime-local is local time; send it with a timezone
    const end = new Date(start.getTime() + minutes * 60_000);
    setMessage(null);
    try {
      const { error } = await api.POST("/api/v1/listings/{listing_id}/slots", {
        params: { path: { listing_id: listingId } },
        body: { starts_at: start.toISOString(), ends_at: end.toISOString() },
      });
      if (error !== undefined) {
        setMessage({ kind: "error", key: "form.slot.failed", error });
        return;
      }
      setMessage({ kind: "ok", key: "form.slot.added" });
      await loadSlots();
    } catch {
      setMessage({ kind: "error", key: "error.server" });
    }
  }

  if (listing === null) return <Skeleton label={t("common.loading")} />;
  if (listing === "failed") {
    return (
      <>
        <h1>{t("form.manage.title")}</h1>
        <ErrorState message={t("detail.failed")} onRetry={() => void loadListing()} />
      </>
    );
  }
  if (listing.owner_id !== user?.id) {
    return (
      <>
        <h1>{t("form.manage.title")}</h1>
        <ErrorState message={t("form.notOwner")} />
      </>
    );
  }

  const archived = listing.status === "archived";

  return (
    <section className="stack">
      <h1>{t("form.manage.title")}</h1>
      <div className="panel">
        <h2>
          <Link to={`/listings/${listing.id}`}>{listing.title}</Link>
        </h2>
        {archived ? <p className="flag">{t("detail.archived")}</p> : null}
        <CostBreakdown cost={listing.cost} />
        <div className="actions">
          <button
            type="button"
            className="secondary"
            aria-expanded={editing}
            onClick={() => {
              setEditing((v) => !v);
              setMessage(null);
            }}
          >
            {t(editing ? "form.edit.close" : "form.edit.open")}
          </button>
          <button
            type="button"
            className="secondary"
            onClick={() => {
              if (archived) void patch({ status: "active" });
              else if (window.confirm(t("form.archive.confirm"))) {
                void patch({ status: "archived" });
              }
            }}
          >
            {t(archived ? "form.restore" : "form.archive")}
          </button>
        </div>
      </div>

      {editing ? (
        <form
          className="panel stack"
          aria-label={t("form.edit.open")}
          onSubmit={(e) => {
            e.preventDefault();
            const element = e.currentTarget;
            const form = new FormData(element);
            clearInvalid(element);
            void patch(
              {
                title: text(form, "title"),
                description: text(form, "description"),
                ...prices(form),
              },
              element,
            );
          }}
        >
          <label>
            {t("form.title")}
            <input
              name="title"
              required
              minLength={3}
              maxLength={140}
              defaultValue={listing.title}
            />
          </label>
          <PriceFields listing={listing} />
          <label>
            {t("form.description")}
            <textarea
              name="description"
              rows={4}
              maxLength={4000}
              defaultValue={listing.description}
            />
          </label>
          <button type="submit">{t("form.edit.save")}</button>
        </form>
      ) : null}

      {message ? (
        <p
          className={`notice ${message.kind === "error" ? "notice-error" : "notice-ok"}`}
          role="status"
        >
          {apiError(t, message.error, message.key, FIELD_LABELS)}
        </p>
      ) : null}

      <div className="panel">
        <h2>{t("form.slot.title")}</h2>
        <form
          onSubmit={(e) => void addSlot(e)}
          className="row align-end"
          aria-label={t("form.slot.aria")}
        >
          <label>
            {t("form.slot.start")}
            <input name="starts_at" type="datetime-local" required />
          </label>
          <label>
            {t("form.slot.length")}
            <select name="duration" defaultValue="30">
              <option value="30">{t("form.slot.30")}</option>
              <option value="60">{t("form.slot.60")}</option>
            </select>
          </label>
          <button type="submit">{t("form.slot.add")}</button>
        </form>
      </div>

      <div className="panel">
        <h2>{t("form.slot.upcoming")}</h2>
        {slots === null ? <p className="muted">{t("slots.loading")}</p> : null}
        {slots === "failed" ? (
          <ErrorState message={t("slots.error")} onRetry={() => void loadSlots()} />
        ) : null}
        {Array.isArray(slots) ? <SlotList slots={slots} /> : null}
      </div>
    </section>
  );
}
