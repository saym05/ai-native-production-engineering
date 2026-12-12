import type { Booking, BookingAction } from "../api/client";
import { api } from "../api/client";
import type { Key } from "../i18n/messages";

export const STATUS_KEYS: Record<Booking["status"], Key> = {
  confirmed: "bookings.confirmed",
  cancelled: "bookings.cancelled",
  completed: "bookings.completed",
  no_show: "bookings.noShow",
};

export const ACTION_KEYS: Record<BookingAction, Key> = {
  cancel: "bookings.cancel",
  complete: "bookings.complete",
  no_show: "bookings.markNoShow",
};

const PATHS = {
  cancel: "/api/v1/bookings/{booking_id}/cancel",
  complete: "/api/v1/bookings/{booking_id}/complete",
  no_show: "/api/v1/bookings/{booking_id}/no-show",
} as const;

/** Returns the API error, or null when the viewing changed. */
export async function moveBooking(bookingId: number, action: BookingAction): Promise<unknown> {
  const { error } = await api.POST(PATHS[action], { params: { path: { booking_id: bookingId } } });
  return error ?? null;
}
