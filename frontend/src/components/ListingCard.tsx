import { Link } from "react-router-dom";
import type { Listing } from "../api/client";
import { formatDate, formatRooms } from "../format";
import { useI18n, type Translate } from "../i18n/i18n";
import { ListingArt } from "./Art";
import { CostBreakdown } from "./CostBreakdown";

export function cityName(city: string, t: Translate): string {
  if (city === "Almaty") return t("city.Almaty");
  if (city === "Astana") return t("city.Astana");
  return city;
}

export function ListingCard({ listing }: { listing: Listing }) {
  const { lang, t } = useI18n();
  const place = [cityName(listing.city, t), listing.district].filter(Boolean).join(", ");
  return (
    <article className="card" aria-labelledby={`listing-${listing.id}-title`}>
      <div className="art">
        <ListingArt seed={listing.id} rooms={listing.rooms} />
        <span className="art-tag">{t("art.tag")}</span>
      </div>
      <div className="card-body">
        <h2 id={`listing-${listing.id}-title`} className="card-title">
          <Link to={`/listings/${listing.id}`}>{listing.title}</Link>
        </h2>
        <p className="meta">
          {place} · {formatRooms(listing.rooms, lang)}
          {listing.area_m2 !== null ? ` · ${listing.area_m2} m²` : ""}
          {listing.distance_km !== null && listing.distance_km !== undefined
            ? ` · ${t("listing.distance", { km: listing.distance_km })}`
            : ""}
        </p>
        {listing.available_from ? (
          <p className="meta">
            {t("listing.availableFrom", { date: formatDate(listing.available_from, lang) })}
          </p>
        ) : null}
        <CostBreakdown cost={listing.cost} />
        <p className="card-cta" aria-hidden="true">
          {t("card.details")}
        </p>
      </div>
    </article>
  );
}
