import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, type Booking } from "../api/client";
import { EmptyState, ErrorState, Skeleton, usePageTitle } from "../components/states";
import { formatDateTime } from "../format";
import { useI18n } from "../i18n/i18n";

async function loadBookings(): Promise<Booking[] | null> {
  try {
    const { data } = await api.GET("/api/v1/me/bookings");
    return data ?? null;
  } catch {
    return null;
  }
}

export function BookingsPage() {
  const { lang, t } = useI18n();
  const [bookings, setBookings] = useState<Booking[] | null | "failed">(null);
  const [cancelFailed, setCancelFailed] = useState(false);
  usePageTitle(t("bookings.title"));

  const reload = useCallback(
    () =>
      loadBookings().then((r) => {
        setBookings(r ?? "failed");
      }),
    [],
  );

  useEffect(() => {
    void reload();
  }, [reload]);

  async function cancel(bookingId: number) {
    setCancelFailed(false);
    try {
      const { error } = await api.POST("/api/v1/bookings/{booking_id}/cancel", {
        params: { path: { booking_id: bookingId } },
      });
      if (error !== undefined) setCancelFailed(true);
    } catch {
      setCancelFailed(true);
    }
    await reload();
  }

  return (
    <section>
      <h1>{t("bookings.title")}</h1>
      {cancelFailed ? <ErrorState message={t("bookings.cancelFailed")} /> : null}
      {bookings === null ? <Skeleton label={t("common.loading")} /> : null}
      {bookings === "failed" ? (
        <ErrorState message={t("bookings.loadFailed")} onRetry={() => void reload()} />
      ) : null}
      {Array.isArray(bookings) && bookings.length === 0 ? (
        <EmptyState title={t("bookings.empty.title")}>
          <p>
            <Link to="/">{t("bookings.empty.link")}</Link>
            {t("bookings.empty.rest")}
          </p>
        </EmptyState>
      ) : null}
      {Array.isArray(bookings) && bookings.length > 0 ? (
        <div className="panel">
          <table className="table" role="table">
            <caption className="visually-hidden">{t("bookings.caption")}</caption>
            <thead role="rowgroup">
              <tr role="row">
                <th scope="col" role="columnheader">{t("bookings.viewing")}</th>
                <th scope="col" role="columnheader">{t("bookings.listing")}</th>
                <th scope="col" role="columnheader">{t("bookings.status")}</th>
                <th scope="col" role="columnheader">
                  <span className="visually-hidden">{t("bookings.actions")}</span>
                </th>
              </tr>
            </thead>
            <tbody role="rowgroup">
              {bookings.map((b) => (
                <tr key={b.id} role="row">
                  <td role="cell">{formatDateTime(b.starts_at, lang)}</td>
                  <td role="cell">
                    <Link to={`/listings/${b.listing_id}`}>
                      {t("bookings.listingRef", { id: b.listing_id })}
                    </Link>
                  </td>
                  <td role="cell">
                    {t(b.status === "confirmed" ? "bookings.confirmed" : "bookings.cancelled")}
                  </td>
                  <td role="cell">
                    {b.status === "confirmed" ? (
                      <button type="button" className="secondary" onClick={() => void cancel(b.id)}>
                        {t("bookings.cancel")}
                      </button>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </section>
  );
}
