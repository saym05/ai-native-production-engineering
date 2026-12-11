import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, errorMessage, type Booking } from "../api/client";
import { formatDateTime } from "../format";

async function loadBookings(): Promise<Booking[] | string> {
  const { data, error } = await api.GET("/api/v1/me/bookings");
  return data ?? errorMessage(error, "Could not load bookings");
}

export function BookingsPage() {
  const [bookings, setBookings] = useState<Booking[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void loadBookings().then((r) => {
      if (typeof r === "string") setError(r);
      else setBookings(r);
    });
  }, []);

  async function cancel(bookingId: number) {
    const { error: err } = await api.POST("/api/v1/bookings/{booking_id}/cancel", {
      params: { path: { booking_id: bookingId } },
    });
    if (err !== undefined) setError(errorMessage(err, "Could not cancel"));
    const r = await loadBookings();
    if (typeof r === "string") setError(r);
    else setBookings(r);
  }

  return (
    <section>
      <h1>My bookings</h1>
      {error ? (
        <p className="error" role="alert">
          {error}
        </p>
      ) : null}
      {bookings === null && !error ? <p className="muted">Loading...</p> : null}
      {bookings?.length === 0 ? (
        <p className="muted">
          No bookings yet. <Link to="/">Find a flat</Link> and book a viewing.
        </p>
      ) : null}
      {bookings && bookings.length > 0 ? (
        <table className="table">
          <caption className="visually-hidden">Your viewing bookings</caption>
          <thead>
            <tr>
              <th scope="col">Viewing</th>
              <th scope="col">Listing</th>
              <th scope="col">Status</th>
              <th scope="col">
                <span className="visually-hidden">Actions</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {bookings.map((b) => (
              <tr key={b.id}>
                <td>{formatDateTime(b.starts_at)}</td>
                <td>
                  <Link to={`/listings/${b.listing_id}`}>Listing #{b.listing_id}</Link>
                </td>
                <td>{b.status === "confirmed" ? "Confirmed" : "Cancelled"}</td>
                <td>
                  {b.status === "confirmed" ? (
                    <button type="button" className="secondary" onClick={() => void cancel(b.id)}>
                      Cancel
                    </button>
                  ) : null}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : null}
    </section>
  );
}
