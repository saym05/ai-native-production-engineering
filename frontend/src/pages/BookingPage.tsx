import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, type Booking, type Deposit, type DepositAction, type Reviews } from "../api/client";
import type { Listing } from "../api/client";
import { ACTION_KEYS, moveBooking, STATUS_KEYS } from "../components/bookingStatus";
import { DepositView } from "../components/Deposit";
import { ReviewsView } from "../components/Reviews";
import { ErrorState, Skeleton, usePageTitle } from "../components/states";
import { formatDateTime } from "../format";
import { apiError } from "../i18n/errors";
import { useI18n } from "../i18n/i18n";
import type { Key } from "../i18n/messages";
import { newIdempotencyKey } from "../idempotency";

type Loaded = {
  booking: Booking;
  listing: Listing | null;
  reviews: Reviews | null;
  deposit: Deposit | null;
};

async function load(bookingId: number): Promise<Loaded | "missing" | "failed"> {
  const path = { booking_id: bookingId };
  try {
    const found = await api.GET("/api/v1/bookings/{booking_id}", { params: { path } });
    if (found.data === undefined) return found.response.status < 500 ? "missing" : "failed";
    const booking = found.data;
    const completed = booking.status === "completed";
    const [listing, reviews, deposit] = await Promise.all([
      api.GET("/api/v1/listings/{listing_id}", {
        params: { path: { listing_id: booking.listing_id } },
      }),
      completed ? api.GET("/api/v1/bookings/{booking_id}/reviews", { params: { path } }) : null,
      completed ? api.GET("/api/v1/bookings/{booking_id}/deposit", { params: { path } }) : null,
    ]);
    // 404 means "no deposit yet"; any other failure must not look like that.
    if (deposit && deposit.data === undefined && deposit.response.status !== 404) return "failed";
    if (reviews && reviews.data === undefined) return "failed";
    return {
      booking,
      listing: listing.data ?? null,
      reviews: reviews?.data ?? null,
      deposit: deposit?.data ?? null,
    };
  } catch {
    return "failed";
  }
}

export function BookingPage() {
  const bookingId = Number(useParams().id);
  const { lang, t } = useI18n();
  const [state, setState] = useState<Loaded | null | "missing" | "failed">(null);
  const [failure, setFailure] = useState<{ key: Key; error?: unknown } | null>(null);
  const [busy, setBusy] = useState(false);
  // One key per intended change, kept until the server answers, so a retry cannot repeat it.
  const keys = useRef<Partial<Record<string, string>>>({});
  usePageTitle(t("booking.title"));

  const reload = useCallback(() => load(bookingId).then(setState), [bookingId]);
  useEffect(() => {
    void reload();
  }, [reload]);

  /** `send` resolves to the API error, or null on success. */
  async function run(key: Key, send: () => Promise<unknown>) {
    setBusy(true);
    setFailure(null);
    try {
      const error = await send();
      if (error !== null) setFailure({ key, error });
      await reload();
    } catch {
      setFailure({ key: "error.server" });
    }
    setBusy(false);
  }

  async function sendDeposit(action: DepositAction | "initiate"): Promise<unknown> {
    const key = (keys.current[action] ??= newIdempotencyKey());
    const params = { path: { booking_id: bookingId }, header: { "Idempotency-Key": key } };
    const { error } =
      action === "initiate"
        ? await api.POST("/api/v1/bookings/{booking_id}/deposit", { params })
        : await api.POST("/api/v1/bookings/{booking_id}/deposit/transitions", {
            params,
            body: { action },
          });
    keys.current[action] = undefined;
    return error ?? null;
  }

  if (state === null) return <Skeleton label={t("common.loading")} />;
  if (state === "missing" || state === "failed") {
    return (
      <>
        <h1>{t("booking.title")}</h1>
        <ErrorState
          message={t(state === "missing" ? "booking.missing" : "bookings.loadFailed")}
          onRetry={state === "failed" ? () => void reload() : undefined}
        />
        <p>
          <Link to="/bookings">{t("booking.back")}</Link>
        </p>
      </>
    );
  }

  const { booking, listing, reviews, deposit } = state;
  return (
    <section className="stack">
      <p>
        <Link to="/bookings">{t("booking.back")}</Link>
      </p>
      <h1>{t("booking.title")}</h1>
      <div className="panel">
        <h2>
          <Link to={`/listings/${booking.listing_id}`}>
            {listing?.title ?? t("bookings.listingRef", { id: booking.listing_id })}
          </Link>
        </h2>
        <p>
          {formatDateTime(booking.starts_at, lang)} · {t(STATUS_KEYS[booking.status])}
        </p>
        {booking.allowed_actions.length > 0 ? (
          <div className="actions">
            {booking.allowed_actions.map((action) => (
              <button
                key={action}
                type="button"
                className="secondary"
                disabled={busy}
                onClick={() => {
                  if (action === "no_show" && !window.confirm(t("bookings.noShowConfirm"))) return;
                  void run("bookings.actionFailed", () => moveBooking(booking.id, action));
                }}
              >
                {t(ACTION_KEYS[action])}
              </button>
            ))}
          </div>
        ) : null}
        {booking.status !== "completed" ? (
          <p className="muted">{t("booking.afterCompletion")}</p>
        ) : null}
      </div>

      {failure ? (
        <p className="notice notice-error" role="alert">
          {apiError(t, failure.error, failure.key)}
        </p>
      ) : null}

      {reviews ? (
        <section className="panel" aria-labelledby="reviews-title">
          <h2 id="reviews-title">{t("reviews.title")}</h2>
          <ReviewsView
            reviews={reviews}
            busy={busy}
            onSubmit={(rating, text) =>
              void run("reviews.failed", async () => {
                const { error } = await api.POST("/api/v1/bookings/{booking_id}/reviews", {
                  params: { path: { booking_id: booking.id } },
                  body: { rating, text },
                });
                return error ?? null;
              })
            }
          />
        </section>
      ) : null}

      {booking.status === "completed" ? (
        <section className="panel" aria-labelledby="deposit-title">
          <h2 id="deposit-title">{t("deposit.title")}</h2>
          <DepositView
            deposit={deposit}
            canStart={booking.side === "renter"}
            amount={listing?.cost.deposit_kzt}
            busy={busy}
            onStart={() => void run("deposit.failed", () => sendDeposit("initiate"))}
            onAction={(action) => void run("deposit.failed", () => sendDeposit(action))}
          />
        </section>
      ) : null}
    </section>
  );
}
