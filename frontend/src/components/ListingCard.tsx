import { Link, useLocation } from "react-router-dom";
import type { Listing } from "../api/client";
import { formatDate, formatRooms } from "../format";
import { useI18n, type Translate } from "../i18n/i18n";
import { photosFor } from "../photos";
import { CostBreakdown } from "./CostBreakdown";
import { Icon } from "./icons";

export function cityName(city: string, t: Translate): string {
  if (city === "Almaty") return t("city.Almaty");
  if (city === "Astana") return t("city.Astana");
  return city;
}

export function ListingCard({
  listing,
  lead = false,
}: {
  listing: Listing;
  lead?: boolean;
}) {
  const { lang, t } = useI18n();
  const { search } = useLocation();
  const place = [cityName(listing.city, t), listing.district]
    .filter(Boolean)
    .join(", ");
  const cover = photosFor(listing.id)[0];
  return (
    <article className="card" aria-labelledby={`listing-${listing.id}-title`}>
      <div className="art">
        {cover ? (
          <img
            src={cover.src}
            srcSet={cover.srcSet}
            sizes={
              lead
                ? "(max-width: 700px) 100vw, 720px"
                : "(max-width: 700px) 100vw, 420px"
            }
            alt=""
            width="1400"
            height="933"
            loading="lazy"
            decoding="async"
          />
        ) : null}
        <span className="art-tag">{t("art.tag")}</span>
      </div>
      <div className="card-body">
        <h2 id={`listing-${listing.id}-title`} className="card-title">
          <Link to={`/listings/${listing.id}`} state={{ from: search }}>
            {listing.title}
          </Link>
        </h2>
        <p className="meta">
          {place} · {formatRooms(listing.rooms, lang)}
          {listing.area_m2 !== null ? ` · ${listing.area_m2} m²` : ""}
          {listing.distance_km !== null && listing.distance_km !== undefined
            ? ` · ${t("listing.distance", { km: listing.distance_km })}`
            : ""}
          {listing.available_from
            ? ` · ${t("listing.availableFrom", { date: formatDate(listing.available_from, lang) })}`
            : ""}
        </p>
        <CostBreakdown cost={listing.cost} />
        <p className="card-cta" aria-hidden="true">
          {t("card.details")}
          <span className="round">
            <Icon name="arrow" />
          </span>
        </p>
      </div>
    </article>
  );
}
