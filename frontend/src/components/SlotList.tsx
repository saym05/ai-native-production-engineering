import type { Slot } from "../api/client";
import { formatDateTime, formatTime } from "../format";

export type SlotMessage = { kind: "ok" | "error"; text: string };

type Props = {
  slots: Slot[];
  /** When undefined, no Book buttons are rendered (e.g. the lister's own view). */
  onBook?: (slotId: number) => void;
  bookingSlotId?: number | null;
  messages?: Record<number, SlotMessage | undefined>;
};

export function SlotList({ slots, onBook, bookingSlotId = null, messages = {} }: Props) {
  if (slots.length === 0) return <p className="muted">No upcoming viewing slots.</p>;
  return (
    <ul className="slots" aria-label="Viewing slots">
      {slots.map((slot) => {
        const message = messages[slot.id];
        const label = formatDateTime(slot.starts_at);
        return (
          <li key={slot.id} className="slot">
            <span>
              {label} to {formatTime(slot.ends_at)}
            </span>
            {slot.booked ? (
              <span className="badge">Booked</span>
            ) : onBook ? (
              <button
                type="button"
                onClick={() => {
                  onBook(slot.id);
                }}
                disabled={bookingSlotId !== null}
                aria-label={`Book viewing on ${label}`}
              >
                {bookingSlotId === slot.id ? "Booking..." : "Book"}
              </button>
            ) : (
              <span className="badge badge-free">Free</span>
            )}
            {message ? (
              <p className={message.kind === "error" ? "error" : "success"} role="status">
                {message.text}
              </p>
            ) : null}
          </li>
        );
      })}
    </ul>
  );
}
