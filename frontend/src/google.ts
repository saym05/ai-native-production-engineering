import { setToken } from "./api/client";

// Set when this tab starts a Google sign-in. A token in the URL is accepted only then, so a
// link crafted by someone else cannot sign the visitor into that person's account.
const PENDING = "turaq.google.pending";
const ERRORS = ["account_exists", "expired", "refused", "unavailable"] as const;
export type GoogleError = (typeof ERRORS)[number];

let failure: GoogleError | null = null;

export function googleFailure(): GoogleError | null {
  return failure;
}

export function startGoogle(role: "renter" | "lister" = "renter"): void {
  sessionStorage.setItem(PENDING, "1");
  window.location.assign(`/api/v1/auth/google/start?role=${role}`);
}

/** Read the result of a Google sign-in from the URL fragment, then remove it. */
export function consumeGoogleRedirect(): void {
  const params = new URLSearchParams(window.location.hash.slice(1));
  const token = params.get("google_token");
  const error = params.get("google_error");
  if (token === null && error === null) return;
  const pending = sessionStorage.getItem(PENDING) !== null;
  sessionStorage.removeItem(PENDING);
  if (token !== null && pending) setToken(token);
  failure = ERRORS.find((e) => e === error) ?? null;
  window.history.replaceState(null, "", window.location.pathname + window.location.search);
}
