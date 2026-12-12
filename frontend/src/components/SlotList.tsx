import type { Slot } from "../api/client";
import { formatDateTime, formatTime } from "../format";
import { useI18n } from "../i18n/i18n";

export type SlotMessage = { kind: "ok" | "error"; text: string };

type Props = {
  slots: Slot[];
  /** When undefined, no Book buttons are rendered (e.g. the lister's own view). */
  onBook?: (slotId: number) => void;
  bookingSlotId?: number | null;
  messages?: Record<number, SlotMessage | undefined>;
};

export function SlotList({ slots, onBook, bookingSlotId = null, messages = {} }: Props) {
  const { lang, t } = useI18n();
  if (slots.length === 0) return <p className="muted">{t("slots.empty")}</p>;
  return (
    <ul className="slots" aria-label={t("detail.slots")}>
      {slots.map((slot) => {
        const message = messages[slot.id];
        const label = formatDateTime(slot.starts_at, lang);
        return (
          <li key={slot.id} className="slot">
            <span>{t("slots.range", { start: label, end: formatTime(slot.ends_at, lang) })}</span>
            {slot.booked ? (
              <span className="badge">{t("slots.booked")}</span>
            ) : onBook ? (
              <button
                type="button"
                onClick={() => {
                  onBook(slot.id);
                }}
                disabled={bookingSlotId !== null}
                aria-label={t("slots.bookAria", { date: label })}
              >
                {bookingSlotId === slot.id ? t("slots.booking") : t("slots.book")}
              </button>
            ) : (
              <span className="badge badge-free">{t("slots.free")}</span>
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
