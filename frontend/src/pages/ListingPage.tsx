import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, errorMessage, fetchSlots, type Listing, type Nearby, type Slot } from "../api/client";
import { useAuth } from "../auth";
import { CostBreakdown } from "../components/CostBreakdown";
import { SlotList, type SlotMessage } from "../components/SlotList";
import { formatDistance, formatRooms } from "../format";

export const SLOT_TAKEN_MESSAGE = "This slot was just taken. Please pick another time.";

function NearbyPlaces({ nearby }: { nearby: Nearby | null | "error" }) {
  if (nearby === null) return <p className="muted">Loading nearby places...</p>;
  if (nearby === "error" || !nearby.available) {
    return (
      <p className="muted" role="note">
        Nearby places are unavailable right now. The listing and its costs are not affected.
      </p>
    );
  }
  if (nearby.places.length === 0) return <p className="muted">No places found nearby.</p>;
  return (
    <ul className="nearby">
      {nearby.places.map((p) => (
        <li key={`${p.kind}-${p.name}-${p.distance_m}`}>
          {p.name} <span className="muted">({p.kind.replace(/_/g, " ")})</span>,{" "}
          {formatDistance(p.distance_m)}
        </li>
      ))}
    </ul>
  );
}

function AlertButton({ listingId }: { listingId: number }) {
  const [state, setState] = useState<"idle" | "saving" | SlotMessage>("idle");
  async function create() {
    setState("saving");
    const { response, error } = await api.POST("/api/v1/listings/{listing_id}/alerts", {
      params: { path: { listing_id: listingId } },
    });
    if (response.status === 201) {
      setState({ kind: "ok", text: "Alert set. We will notify you when the monthly total drops." });
    } else if (response.status === 409) {
      setState({ kind: "ok", text: "You are already watching this listing for price drops." });
    } else {
      setState({ kind: "error", text: errorMessage(error, "Could not set the alert") });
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
        Alert me when the price drops
      </button>
      {typeof state === "object" ? (
        <p className={state.kind === "error" ? "error" : "success"} role="status">
          {state.text}
        </p>
      ) : null}
    </div>
  );
}

export function ListingPage() {
  const { id } = useParams();
  const listingId = Number(id);
  const { user } = useAuth();
  const [listing, setListing] = useState<Listing | null | "missing">(null);
  const [nearby, setNearby] = useState<Nearby | null | "error">(null);
  const [slots, setSlots] = useState<Slot[] | null>(null);
  const [bookingSlotId, setBookingSlotId] = useState<number | null>(null);
  const [messages, setMessages] = useState<Record<number, SlotMessage | undefined>>({});

  useEffect(() => {
    const path = { listing_id: listingId };
    void api.GET("/api/v1/listings/{listing_id}", { params: { path } }).then(({ data }) => {
      setListing(data ?? "missing");
    });
    void api
      .GET("/api/v1/listings/{listing_id}/nearby", { params: { path } })
      .then(({ data }) => {
        setNearby(data ?? "error");
      })
      .catch(() => {
        setNearby("error");
      });
    void fetchSlots(listingId).then(setSlots);
  }, [listingId]);

  async function book(slotId: number) {
    setBookingSlotId(slotId);
    const { response, error } = await api.POST("/api/v1/slots/{slot_id}/bookings", {
      params: { path: { slot_id: slotId } },
    });
    let message: SlotMessage;
    if (response.status === 201) {
      message = { kind: "ok", text: "Viewing booked. See it under My bookings." };
    } else if (response.status === 409) {
      message = { kind: "error", text: SLOT_TAKEN_MESSAGE };
    } else {
      message = { kind: "error", text: errorMessage(error, "Could not book this slot") };
    }
    setMessages((m) => ({ ...m, [slotId]: message }));
    setBookingSlotId(null);
    setSlots(await fetchSlots(listingId));
  }

  if (listing === null) return <p className="muted">Loading listing...</p>;
  if (listing === "missing") {
    return (
      <>
        <h1>Listing not found</h1>
        <p>
          <Link to="/">Back to search</Link>
        </p>
      </>
    );
  }

  const isOwner = user?.id === listing.owner_id;
  const canBook = user?.role === "renter";
  return (
    <article className="detail">
      <p>
        <Link to="/">Back to search</Link>
      </p>
      <h1>{listing.title}</h1>
      <p className="muted">
        {[listing.city, listing.district, listing.address].filter(Boolean).join(", ")} ·{" "}
        {formatRooms(listing.rooms)}
        {listing.area_m2 !== null ? ` · ${listing.area_m2} m²` : ""}
        {listing.available_from ? ` · available from ${listing.available_from}` : ""}
      </p>
      {listing.status === "archived" ? (
        <p className="flag">This listing is archived and no longer available.</p>
      ) : null}

      <div className="detail-grid">
        <div className="panel">
          <h2>What you will pay</h2>
          <CostBreakdown cost={listing.cost} />
          {user ? (
            <AlertButton listingId={listing.id} />
          ) : (
            <p className="muted">
              <Link to="/login">Log in</Link> to get a price-drop alert.
            </p>
          )}
        </div>
        <div>
          {listing.description ? (
            <section>
              <h2>Description</h2>
              <p className="pre-line">{listing.description}</p>
            </section>
          ) : null}
          <section>
            <h2>Viewing slots</h2>
            {isOwner ? (
              <p>
                <Link to={`/lister/listings/${listing.id}`}>Manage viewing slots</Link>
              </p>
            ) : null}
            {!user ? (
              <p className="muted">
                <Link to="/login">Log in as a renter</Link> to book a viewing.
              </p>
            ) : null}
            {user && !canBook && !isOwner ? (
              <p className="muted">Only renter accounts can book viewings.</p>
            ) : null}
            {slots === null ? (
              <p className="muted">Loading slots...</p>
            ) : (
              <SlotList
                slots={slots}
                onBook={canBook ? (slotId) => void book(slotId) : undefined}
                bookingSlotId={bookingSlotId}
                messages={messages}
              />
            )}
          </section>
          <section>
            <h2>Nearby places</h2>
            <NearbyPlaces nearby={nearby} />
          </section>
        </div>
      </div>
    </article>
  );
}
