import createClient, { type Middleware } from "openapi-fetch";
import type { components, paths } from "./schema";

export type Listing = components["schemas"]["ListingOut"];
export type Cost = components["schemas"]["CostBreakdown"];
export type Slot = components["schemas"]["SlotOut"];
export type Booking = components["schemas"]["BookingOut"];
export type BookingAction = components["schemas"]["BookingAction"];
export type DepositAction = components["schemas"]["DepositAction"];
export type Deposit = components["schemas"]["DepositOut"];
export type Reviews = components["schemas"]["ReviewsOut"];
export type PriceInsight = components["schemas"]["PriceInsightOut"];
export type User = components["schemas"]["UserOut"];
export type Role = components["schemas"]["Role"];
export type ListingIn = components["schemas"]["ListingIn"];
export type Nearby = components["schemas"]["NearbyOut"];
export type SearchQuery = NonNullable<
  paths["/api/v1/listings"]["get"]["parameters"]["query"]
>;

const TOKEN_KEY = "turaq.token";

// JWT lives in memory and in sessionStorage (cleared when the tab closes), never localStorage.
let memoryToken: string | null = null;

export function getToken(): string | null {
  if (memoryToken === null) memoryToken = sessionStorage.getItem(TOKEN_KEY);
  return memoryToken;
}

export function setToken(token: string | null): void {
  memoryToken = token;
  if (token === null) sessionStorage.removeItem(TOKEN_KEY);
  else sessionStorage.setItem(TOKEN_KEY, token);
}

const authMiddleware: Middleware = {
  onRequest({ request, schemaPath }) {
    // Funnel events are anonymous: the session token must never travel with them.
    if (schemaPath === "/api/v1/events") return request;
    const token = getToken();
    if (token !== null) request.headers.set("Authorization", `Bearer ${token}`);
    return request;
  },
};

const env = import.meta.env as Record<string, string | undefined>;
export const API_BASE_URL = env.VITE_API_URL ?? "/";

export const api = createClient<paths>({ baseUrl: API_BASE_URL });
api.use(authMiddleware);

/** null means the slots could not be loaded, which is not the same as "no slots". */
export async function fetchSlots(listingId: number): Promise<Slot[] | null> {
  try {
    const { data } = await api.GET("/api/v1/listings/{listing_id}/slots", {
      params: { path: { listing_id: listingId } },
    });
    return data ?? null;
  } catch {
    return null;
  }
}

/** Extracts a readable message from a FastAPI error body ({detail: string | ValidationError[]}). */
export function errorMessage(error: unknown, fallback = "Something went wrong"): string {
  if (typeof error === "object" && error !== null && "detail" in error) {
    const detail = error.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      const first: unknown = detail[0];
      if (typeof first !== "object" || first === null) return fallback;
      const { msg, loc } = first as { msg?: unknown; loc?: unknown };
      const last: unknown = Array.isArray(loc) ? loc[loc.length - 1] : undefined;
      const field = typeof last === "string" || typeof last === "number" ? String(last) : "";
      const text = typeof msg === "string" ? msg : fallback;
      return field ? `${field}: ${text}` : text;
    }
  }
  return fallback;
}
