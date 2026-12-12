import { describe, expect, it } from "vitest";
import { errorMessage, getToken, setToken } from "./api/client";
import { formatDate, formatDateTime, formatKzt, formatRooms, formatTime } from "./format";

describe("formatKzt", () => {
  it("groups thousands with non-breaking spaces and appends KZT", () => {
    const nbsp = String.fromCharCode(0xa0);
    expect(formatKzt(250000)).toBe(["250", "000", "KZT"].join(nbsp));
    expect(formatKzt(1234567)).toBe(["1", "234", "567", "KZT"].join(nbsp));
    expect(formatKzt(0)).toBe(`0${nbsp}KZT`);
    expect(formatKzt(250000)).not.toContain(" ");
  });
});

describe("formatRooms", () => {
  it("names studios and pluralises rooms", () => {
    expect(formatRooms(0)).toBe("Studio");
    expect(formatRooms(1)).toBe("1 room");
    expect(formatRooms(3)).toBe("3 rooms");
  });
});

describe("errorMessage", () => {
  it("reads FastAPI string and validation details", () => {
    expect(errorMessage({ detail: "Slot already booked" })).toBe("Slot already booked");
    expect(
      errorMessage({ detail: [{ loc: ["body", "password"], msg: "too short", type: "x" }] }),
    ).toBe("password: too short");
    expect(errorMessage(undefined, "fallback")).toBe("fallback");
  });
});

describe("token storage", () => {
  it("keeps the JWT in sessionStorage, never localStorage", () => {
    setToken("abc");
    expect(getToken()).toBe("abc");
    expect(sessionStorage.getItem("turaq.token")).toBe("abc");
    expect(localStorage.length).toBe(0);
    setToken(null);
    expect(getToken()).toBeNull();
    expect(sessionStorage.getItem("turaq.token")).toBeNull();
  });
});

// Chromium ships no Kazakh date data (it rendered "2026 M12 12"), Node does: so Kazakh dates
// are built by hand and these strings must not depend on the runtime.
describe("Kazakh dates", () => {
  const iso = new Date(2026, 11, 14, 9, 5).toISOString();

  it("uses Kazakh month and weekday names with a 24-hour clock", () => {
    expect(formatDate(iso, "kk")).toBe("2026 ж. 14 желтоқсан");
    expect(formatDateTime(iso, "kk")).toBe("дс, 14 жел., 09:05");
    expect(formatTime(iso, "kk")).toBe("09:05");
  });
});
