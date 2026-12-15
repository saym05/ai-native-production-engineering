import type { Translate } from "./i18n";
import type { Key } from "./messages";

// The API answers in English; the UI maps the answers it knows and never shows raw server text.
const KNOWN_DETAILS: Partial<Record<string, Key>> = {
  "Invalid email or password": "error.invalidCredentials",
  "This link is invalid or has expired": "reset.invalid",
  "Too many requests": "error.tooMany",
  "Email already registered": "error.emailTaken",
  "Slot already exists": "error.slotExists",
  "Slot must be in the future and end after it starts": "error.slotTime",
  "Slot is in the past": "error.slotPast",
  "Slot already booked": "booking.taken",
  "Listing is archived": "error.archived",
  "Listing not found": "detail.missing",
  "Not authenticated": "error.session",
  "The viewing has not started yet": "error.notStarted",
  "The viewing has already started": "error.alreadyStarted",
  "This viewing can no longer be changed": "error.changed",
  "This deposit cannot change that way now": "error.changed",
  "A deposit already exists": "error.changed",
  "You have already reviewed this viewing": "error.alreadyReviewed",
  "The review window has closed": "error.reviewClosed",
  "This listing asks for no deposit": "deposit.noneRequired",
};

/** The request field named by the first FastAPI validation error, if any. */
export function invalidField(error: unknown): string | null {
  if (typeof error !== "object" || error === null || !("detail" in error)) return null;
  const detail: unknown = error.detail;
  if (!Array.isArray(detail)) return null;
  const first = (detail[0] ?? {}) as { loc?: unknown };
  const last: unknown = Array.isArray(first.loc) ? first.loc[first.loc.length - 1] : undefined;
  return typeof last === "string" ? last : null;
}

export function apiError(
  t: Translate,
  error: unknown,
  fallback: Key = "error.generic",
  fieldLabels: Partial<Record<string, Key>> = {},
): string {
  const field = invalidField(error);
  if (field !== null) {
    const label = fieldLabels[field];
    return label === undefined ? t(fallback) : t("error.field", { field: t(label) });
  }
  const detail: unknown =
    typeof error === "object" && error !== null && "detail" in error ? error.detail : undefined;
  const known = typeof detail === "string" ? KNOWN_DETAILS[detail] : undefined;
  return t(known ?? fallback);
}
