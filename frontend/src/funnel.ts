// First-party funnel (docs/product/GROWTH.md): no third parties, no identifiers. Each step is sent
// at most once per tab session. Nothing is sent or stored when the browser asks not to be tracked.
import { api } from "./api/client";
import type { components } from "./api/schema";

type FunnelEvent = components["schemas"]["FunnelEventIn"];
export type Step = Exclude<FunnelEvent["event"], "return_d7">;
type Utm = Pick<FunnelEvent, "utm_source" | "utm_medium" | "utm_campaign">;

const SOURCES = ["direct", "share", "telegram", "other"] as const;
const MEDIUMS = ["none", "copy", "native", "telegram", "other"] as const;
const CAMPAIGNS = ["none", "listing_cost", "other"] as const;

const UTM_KEY = "turaq.utm";
const SENT_PREFIX = "turaq.funnel.";
const FIRST_SEEN_KEY = "turaq.firstSeen";
const RETURN_SENT_KEY = "turaq.returnedD7";
const DAY_MS = 24 * 3600 * 1000;

export function optedOut(): boolean {
  const nav = navigator as Navigator & { globalPrivacyControl?: boolean };
  return nav.doNotTrack === "1" || nav.globalPrivacyControl === true;
}

function known<T extends string>(value: string | null, allowed: readonly T[], missing: T): T {
  if (value === null) return missing;
  return allowed.includes(value as T) ? (value as T) : ("other" as T);
}

/** Remembers the landing UTM tags for this tab, then removes them from the address bar. */
export function captureUtm(url = new URL(window.location.href)): void {
  const params = url.searchParams;
  if (![...params.keys()].some((k) => k.startsWith("utm_"))) return;
  const utm: Utm = {
    utm_source: known(params.get("utm_source"), SOURCES, "direct"),
    utm_medium: known(params.get("utm_medium"), MEDIUMS, "none"),
    utm_campaign: known(params.get("utm_campaign"), CAMPAIGNS, "none"),
  };
  if (!optedOut()) sessionStorage.setItem(UTM_KEY, JSON.stringify(utm));
  for (const key of [...params.keys()]) {
    if (key.startsWith("utm_")) params.delete(key);
  }
  window.history.replaceState(window.history.state, "", url.pathname + url.search + url.hash);
}

function currentUtm(): Utm {
  const stored = sessionStorage.getItem(UTM_KEY);
  return stored === null
    ? { utm_source: "direct", utm_medium: "none", utm_campaign: "none" }
    : (JSON.parse(stored) as Utm);
}

function send(event: FunnelEvent["event"], cohort?: string): void {
  const body: FunnelEvent = { event, ...currentUtm(), ...(cohort ? { cohort } : {}) };
  // Analytics must never break or slow the product, so failures are ignored.
  void api.POST("/api/v1/events", { body, keepalive: true }).catch(() => undefined);
}

export function track(step: Step): void {
  if (optedOut() || sessionStorage.getItem(SENT_PREFIX + step) !== null) return;
  sessionStorage.setItem(SENT_PREFIX + step, "1");
  send(step);
}

/** Landing: counts the visit, the first visit of this browser, and one return a week later. */
export function trackLanding(now = new Date()): void {
  if (optedOut()) return;
  const today = now.toISOString().slice(0, 10);
  const firstSeen = localStorage.getItem(FIRST_SEEN_KEY);
  track("visit");
  if (firstSeen === null) {
    localStorage.setItem(FIRST_SEEN_KEY, today);
    track("first_visit");
    return;
  }
  const age = Math.round((Date.parse(today) - Date.parse(firstSeen)) / DAY_MS);
  if (age >= 7 && age <= 13 && localStorage.getItem(RETURN_SENT_KEY) === null) {
    localStorage.setItem(RETURN_SENT_KEY, "1");
    send("return_d7", firstSeen);
  }
}

/** The public link to a listing, tagged so that a visit from it is counted as a share. */
export function shareLink(listingId: number, medium: "copy" | "native" | "telegram"): string {
  const url = new URL(`/listings/${listingId}`, window.location.origin);
  url.searchParams.set("utm_source", medium === "telegram" ? "telegram" : "share");
  url.searchParams.set("utm_medium", medium);
  url.searchParams.set("utm_campaign", "listing_cost");
  return url.toString();
}
