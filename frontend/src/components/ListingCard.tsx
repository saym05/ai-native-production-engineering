import { Link } from "react-router-dom";
import type { Listing } from "../api/client";
import { formatRooms } from "../format";
import { CostBreakdown } from "./CostBreakdown";

export function ListingCard({ listing }: { listing: Listing }) {
  const place = [listing.city, listing.district].filter(Boolean).join(", ");
  return (
    <article className="card" aria-labelledby={`listing-${listing.id}-title`}>
      <h2 id={`listing-${listing.id}-title`} className="card-title">
        <Link to={`/listings/${listing.id}`}>{listing.title}</Link>
      </h2>
      <p className="muted">
        {place} · {formatRooms(listing.rooms)}
        {listing.area_m2 !== null ? ` · ${listing.area_m2} m²` : ""}
        {listing.distance_km !== null && listing.distance_km !== undefined
          ? ` · ${listing.distance_km} km away`
          : ""}
      </p>
      <CostBreakdown cost={listing.cost} />
    </article>
  );
}
