import { useCallback, useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import {
  api,
  fetchSlots,
  type Listing,
  type Nearby,
  type Slot,
} from "../api/client";
import { useAuth } from "../auth";
import { Advisor } from "../components/Advisor";
import { ContactSection } from "../components/Contact";
import { CostBreakdown } from "../components/CostBreakdown";
import { Gallery } from "../components/Gallery";
import { PriceInsightPanel } from "../components/PriceInsight";
import { cityName, districtName, useLocations } from "../locations";
import { ShareButton } from "../components/ShareButton";
import { SlotList, type SlotMessage } from "../components/SlotList";
import { ErrorState, Skeleton, usePageTitle } from "../components/states";
import { formatDate, formatDistance, formatKzt, formatRooms } from "../format";
import { track } from "../funnel";
import { apiError } from "../i18n/errors";
import { useI18n } from "../i18n/i18n";
import { seenListing } from "../motion/cache";
import { en, type Key } from "../i18n/messages";

export const SLOT_TAKEN_MESSAGE = en["booking.taken"];

/** A message kept as data, so it follows a later language switch. */
type Outcome = { kind: "ok" | "error"; key: Key; error?: unknown };

const NEARBY_KINDS: Partial<Record<string, Key>> = {
  university: "nearby.kind.university",
  transit: "nearby.kind.transit",
  grocery: "nearby.kind.grocery",
  pharmacy: "nearby.kind.pharmacy",
};

function NearbyPlaces({ nearby }: { nearby: Nearby | null | "error" }) {
  const { lang, t } = useI18n();
  if (nearby === null) return <p className="muted">{t("nearby.loading")}</p>;
  if (nearby === "error" || !nearby.available) {
    return (
      <p className="muted" role="note">
        {t("nearby.unavailable")}
      </p>
    );
  }
  if (nearby.places.length === 0)
    return <p className="muted">{t("nearby.empty")}</p>;
  return (
    <ul className="nearby">
      {nearby.places.map((p) => {
        const kind = NEARBY_KINDS[p.kind];
        return (
          <li key={`${p.kind}-${p.name}-${p.distance_m}`}>
            {p.name} <span className="muted">({kind ? t(kind) : p.kind})</span>,{" "}
            {formatDistance(p.distance_m, lang)}
          </li>
        );
      })}
    </ul>
  );
}

function AlertButton({ listingId }: { listingId: number }) {
  const { t } = useI18n();
  const [state, setState] = useState<"idle" | "saving" | Outcome>("idle");
  async function create() {
    setState("saving");
    try {
      const { response, error } = await api.POST(
        "/api/v1/listings/{listing_id}/alerts",
        {
          params: { path: { listing_id: listingId } },
        },
      );
      if (response.status === 201) {
        track("alert");
        setState({ kind: "ok", key: "alert.ok" });
      } else if (response.status === 409)
        setState({ kind: "ok", key: "alert.already" });
      else setState({ kind: "error", key: "alert.failed", error });
    } catch {
      setState({ kind: "error", key: "error.server" });
    }
  }
  return (
    <div className="alert-box">
      <button
        type="button"
        className="secondary"
        onClick={() => void create()}
        disabled={state === "saving"}
      >
        {t("alert.button")}
      </button>
      {typeof state === "object" ? (
        <p
          className={state.kind === "error" ? "error" : "success"}
          role="status"
        >
          {apiError(t, state.error, state.key)}
        </p>
      ) : null}
    </div>
  );
}

export function ListingPage() {
  const { id } = useParams();
  const listingId = Number(id);
  const state = useLocation().state as { from?: string } | null;
  const backTo = `/${state?.from ?? ""}`;
  const { user } = useAuth();
  const { lang, t } = useI18n();
  const cities = useLocations();
  // Seen on the search page already: draw it at once, then refresh it below.
  const [listing, setListing] = useState<Listing | null | "missing" | "failed">(
    () => seenListing(listingId) ?? null,
  );
  const [nearby, setNearby] = useState<Nearby | null | "error">(null);
  const [slots, setSlots] = useState<Slot[] | null | "failed">(null);
  const [bookingSlotId, setBookingSlotId] = useState<number | null>(null);
  const [outcomes, setOutcomes] = useState<Record<number, Outcome | undefined>>(
    {},
  );
  usePageTitle(
    typeof listing === "object" && listing ? listing.title : t("detail.pay"),
  );

  const loadSlots = useCallback(
    () =>
      fetchSlots(listingId).then((result) => {
        setSlots(result ?? "failed");
      }),
    [listingId],
  );

  const loadListing = useCallback(
    () =>
      api
        .GET("/api/v1/listings/{listing_id}", {
          params: { path: { listing_id: listingId } },
        })
        .then(({ data, response }) => {
          if (data !== undefined) {
            setListing(data);
            track("detail");
          } else setListing(response.status < 500 ? "missing" : "failed");
        })
        .catch(() => {
          setListing("failed");
        }),
    [listingId],
  );

  useEffect(() => {
    void loadListing();
    void api
      .GET("/api/v1/listings/{listing_id}/nearby", {
        params: { path: { listing_id: listingId } },
      })
      .then(({ data }) => {
        setNearby(data ?? "error");
      })
      .catch(() => {
        setNearby("error");
      });
    void loadSlots();
  }, [listingId, loadListing, loadSlots]);

  async function book(slotId: number) {
    setBookingSlotId(slotId);
    let outcome: Outcome;
    try {
      const { response, error } = await api.POST(
        "/api/v1/slots/{slot_id}/bookings",
        {
          params: { path: { slot_id: slotId } },
        },
      );
      if (response.status === 201) {
        track("booking");
        outcome = { kind: "ok", key: "booking.ok" };
      } else outcome = { kind: "error", key: "booking.failed", error };
    } catch {
      outcome = { kind: "error", key: "error.server" };
    }
    setOutcomes((m) => ({ ...m, [slotId]: outcome }));
    setBookingSlotId(null);
    await loadSlots();
  }

  if (listing === null) return <Skeleton label={t("detail.loading")} />;
  if (listing === "missing" || listing === "failed") {
    return (
      <>
        <h1>{t(listing === "missing" ? "detail.missing" : "detail.failed")}</h1>
        {listing === "failed" ? (
          <ErrorState
            message={t("error.server")}
            onRetry={() => {
              setListing(null);
              void loadListing();
            }}
          />
        ) : null}
        <p>
          <Link to="/">{t("common.back")}</Link>
        </p>
      </>
    );
  }

  const isOwner = user?.id === listing.owner_id;
  const archived = listing.status === "archived";
  const canBook = user?.role === "renter" && !archived;
  const messages: Record<number, SlotMessage | undefined> = {};
  for (const [slotId, o] of Object.entries(outcomes)) {
    if (o)
      messages[Number(slotId)] = {
        kind: o.kind,
        text: apiError(t, o.error, o.key),
      };
  }

  return (
    <article className="detail">
      <p>
        <Link to={backTo}>{t("common.back")}</Link>
      </p>
      <h1>{listing.title}</h1>
      <p className="meta">
        {[
          cityName(cities, listing.city, lang),
          listing.district && districtName(cities, listing.city, listing.district, lang),
          listing.address,
        ]
          .filter(Boolean)
          .join(", ")}
      </p>
      <dl className="facts">
        <div className="fact-total">
          <dt>{t("cost.total")}</dt>
          <dd>
            {formatKzt(listing.cost.monthly_total_kzt)}
            {!listing.cost.monthly_total_complete && (
              <>
                {" "}
                <span className="keep">{t("cost.plusUtilities").trim()}</span>
              </>
            )}
          </dd>
        </div>
        <div>
          <dt>{t("search.rooms")}</dt>
          <dd>{formatRooms(listing.rooms, lang)}</dd>
        </div>
        {listing.area_m2 !== null ? (
          <div>
            <dt>{t("detail.area")}</dt>
            <dd>{listing.area_m2} m²</dd>
          </div>
        ) : null}
        {listing.available_from ? (
          <div>
            <dt>{t("detail.from")}</dt>
            <dd>{formatDate(listing.available_from, lang)}</dd>
          </div>
        ) : null}
      </dl>
      {archived ? <p className="flag">{t("detail.archived")}</p> : null}

      <Gallery listing={listing} />

      <div className="detail-grid">
        <section className="panel cost-panel" aria-labelledby="pay-title">
          <h2 id="pay-title">{t("detail.pay")}</h2>
          <CostBreakdown cost={listing.cost} />
          {archived ? null : <ShareButton listing={listing} />}
          {user ? (
            <AlertButton listingId={listing.id} />
          ) : (
            <p className="muted">
              <Link to="/login">{t("nav.login")}</Link>
              {t("detail.loginToAlert.rest")}
            </p>
          )}
        </section>
        <div className="detail-main" data-stagger>
          {listing.description ? (
            <section className="panel">
              <h2>{t("detail.description")}</h2>
              <p className="pre-line">{listing.description}</p>
            </section>
          ) : null}
          {isOwner ? null : <ContactSection listingId={listing.id} signedIn={user !== null} />}
          <section className="panel" id="viewings">
            <h2>{t("detail.slots")}</h2>
            {isOwner ? (
              <p>
                <Link to={`/lister/listings/${listing.id}`}>
                  {t("detail.manage")}
                </Link>
              </p>
            ) : null}
            {!user ? (
              <p className="muted">
                <Link to="/login">{t("detail.loginToBook")}</Link>
                {t("detail.loginToBook.rest")}
              </p>
            ) : null}
            {user && user.role !== "renter" && !isOwner ? (
              <p className="muted">{t("detail.onlyRenters")}</p>
            ) : null}
            {slots === null ? (
              <p className="muted">{t("slots.loading")}</p>
            ) : slots === "failed" ? (
              <ErrorState
                message={t("slots.error")}
                onRetry={() => void loadSlots()}
              />
            ) : (
              <SlotList
                slots={slots}
                onBook={canBook ? (slotId) => void book(slotId) : undefined}
                bookingSlotId={bookingSlotId}
                messages={messages}
              />
            )}
          </section>
          {archived ? null : <Advisor listingId={listing.id} />}
          <PriceInsightPanel listingId={listing.id} />
          <section className="panel">
            <h2>{t("nearby.title")}</h2>
            <NearbyPlaces nearby={nearby} />
          </section>
        </div>
      </div>
      {archived || !Array.isArray(slots) || slots.length === 0 ? null : (
        <div className="book-bar">
          <p>
            <span>{t("cost.total")}</span>
            <strong>
              {formatKzt(listing.cost.monthly_total_kzt)}
              {!listing.cost.monthly_total_complete && (
                <>
                  {" "}
                  <span className="keep">{t("cost.plusUtilities").trim()}</span>
                </>
              )}
            </strong>
          </p>
          <a className="button-link primary" href="#viewings">
            {t("detail.seeTimes")}
          </a>
        </div>
      )}
    </article>
  );
}
