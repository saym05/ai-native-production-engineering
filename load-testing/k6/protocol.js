// Protocol-level virtual users for one tier. Run: k6 run -e TIER=1K -e BASE_URL=http://... protocol.js
import http from "k6/http";
import { check, sleep } from "k6";
import { Trend, Counter } from "k6/metrics";
import { plan } from "./config.js";

const P = plan(__ENV);
const BASE = __ENV.BASE_URL || "http://localhost:8000";
const HOST = __ENV.HOST_HEADER; // e.g. api.turaq.local behind the kind ingress
const THINK = Number(__ENV.THINK_SEC || 3);
const bookingConflicts = new Counter("booking_conflicts");
const searchLatency = new Trend("search_latency", true);

export const options = {
  scenarios: {
    users: {
      executor: "ramping-vus",
      startVUs: 0,
      stages: [
        { duration: `${P.rampSec}s`, target: P.vus },
        { duration: `${P.holdSec}s`, target: P.vus },
        { duration: "15s", target: 0 },
      ],
      gracefulRampDown: "10s",
    },
  },
  thresholds: {
    http_req_failed: ["rate<0.01"],
    "http_req_duration{name:search}": ["p(95)<500"],
  },
  summaryTrendStats: ["avg", "p(50)", "p(95)", "p(99)", "max"],
  tags: { tier: P.tier },
};

const CITIES = ["Almaty"];
const DISTRICTS = ["Bostandyk", "Almaly", "Medeu", "Auezov"];

function params(name, token) {
  const headers = { "Content-Type": "application/json" };
  if (HOST) headers.Host = HOST;
  if (token) headers.Authorization = `Bearer ${token}`;
  return { headers, tags: { name } };
}

function account(role, i) {
  const email = `load-${role}-${i}-${Date.now()}@example.com`;
  const body = JSON.stringify({ email, password: "load-test-password", display_name: "load", role });
  http.post(`${BASE}/api/v1/auth/register`, body, params("register"));
  const r = http.post(`${BASE}/api/v1/auth/login`, JSON.stringify({ email, password: "load-test-password" }), params("login"));
  return r.json("access_token");
}

export function setup() {
  console.log(`tier=${P.tier} users=${P.users} lambda=${P.lambda.toFixed(3)}/s W=${P.sessionSec}s L=${P.concurrent} running_vus=${P.vus}`);
  const lister = account("lister", 0);
  const listingIds = [];
  for (let i = 0; i < 30; i++) {
    const body = JSON.stringify({
      title: `Load test listing ${i}`, city: "Almaty", district: DISTRICTS[i % 4], address: `Load street ${i}`,
      lat: 43.2 + (i % 10) * 0.01, lng: 76.9 + (i % 7) * 0.01, rooms: 1 + (i % 3),
      rent_kzt: 150000 + i * 5000, utilities_kzt: i % 3 === 0 ? null : 25000, deposit_kzt: 150000, commission_pct: i % 2 ? 50 : 0,
    });
    const r = http.post(`${BASE}/api/v1/listings`, body, params("create_listing", lister));
    if (r.status === 201) listingIds.push(r.json("id"));
  }
  return { lister, listingIds };
}

function browse(d) {
  const r = http.get(`${BASE}/api/v1/listings?city=Almaty&max_total=${200000 + Math.floor(Math.random() * 150000)}&sort=total_asc`, params("search"));
  searchLatency.add(r.timings.duration);
  check(r, { "search 200": (x) => x.status === 200 });
  const id = d.listingIds[Math.floor(Math.random() * d.listingIds.length)];
  check(http.get(`${BASE}/api/v1/listings/${id}`, params("get_listing")), { "detail 200": (x) => x.status === 200 });
  http.get(`${BASE}/api/v1/listings/${id}/slots`, params("list_slots"));
}

function powerSearch() {
  const q = `near_lat=43.23&near_lng=76.93&radius_km=${2 + Math.floor(Math.random() * 6)}&rooms=${1 + Math.floor(Math.random() * 3)}&sort=distance&page=${1 + Math.floor(Math.random() * 2)}`;
  check(http.get(`${BASE}/api/v1/listings?${q}`, params("geo_search")), { "geo 200": (x) => x.status === 200 });
  check(http.get(`${BASE}/api/v1/listings?city=Almaty&district=${DISTRICTS[Math.floor(Math.random() * 4)]}&complete_only=true`, params("search")), { "filter 200": (x) => x.status === 200 });
}

function mutate(d) {
  // Lister publishes a slot; a renter books it (exercises the booking lock).
  const id = d.listingIds[Math.floor(Math.random() * d.listingIds.length)];
  const start = new Date(Date.now() + (1 + Math.random() * 500) * 3600e3);
  start.setUTCMinutes(Math.floor(Math.random() * 60), Math.floor(Math.random() * 60), Math.floor(Math.random() * 1000));
  const end = new Date(start.getTime() + 1800e3);
  const s = http.post(`${BASE}/api/v1/listings/${id}/slots`, JSON.stringify({ starts_at: start.toISOString(), ends_at: end.toISOString() }), { ...params("create_slot", d.lister), responseCallback: http.expectedStatuses(201, 409) }); // 409: overlaps an existing slot
  if (s.status !== 201) return;
  if (!globalThis.renterToken) globalThis.renterToken = account("renter", __VU);
  const b = http.post(`${BASE}/api/v1/slots/${s.json("id")}/bookings`, null, { ...params("book_slot", globalThis.renterToken), responseCallback: http.expectedStatuses(201, 409) }); // 409: taken, or already two viewings
  if (b.status === 409) bookingConflicts.add(1);
  check(b, { "book 201/409": (x) => x.status === 201 || x.status === 409 });
}

function asyncFlow(d) {
  // Watch a listing, then the lister lowers the price: writes outbox rows off the request path.
  if (!globalThis.renterToken) globalThis.renterToken = account("renter", __VU);
  const id = d.listingIds[Math.floor(Math.random() * d.listingIds.length)];
  http.post(`${BASE}/api/v1/listings/${id}/alerts`, null, params("create_alert", globalThis.renterToken));
  const rent = 140000 + Math.floor(Math.random() * 60000);
  check(http.patch(`${BASE}/api/v1/listings/${id}`, JSON.stringify({ rent_kzt: rent }), params("update_price", d.lister)), { "patch 200": (x) => x.status === 200 });
}

export default function (d) {
  const w = P.weights, x = Math.random();
  if (x < w.browse) browse(d);
  else if (x < w.browse + w.mutate) mutate(d);
  else if (x < w.browse + w.mutate + w.search) powerSearch();
  else asyncFlow(d);
  sleep(THINK * (0.5 + Math.random()));
}
