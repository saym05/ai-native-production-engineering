import { beforeEach, expect, test } from "vitest";
import { getToken, setToken } from "./api/client";
import { consumeGoogleRedirect, googleFailure } from "./google";

beforeEach(() => {
  setToken(null);
  sessionStorage.clear();
});

test("accepts the token only for a sign-in this tab started", () => {
  window.history.replaceState(null, "", "/login#google_token=abc");
  consumeGoogleRedirect();
  expect(getToken()).toBeNull();
  expect(window.location.hash).toBe("");

  sessionStorage.setItem("turaq.google.pending", "1");
  window.history.replaceState(null, "", "/login#google_token=abc");
  consumeGoogleRedirect();
  expect(getToken()).toBe("abc");
  expect(window.location.hash).toBe("");
});

test("reports a known error and ignores anything else", () => {
  window.history.replaceState(null, "", "/login#google_error=account_exists");
  consumeGoogleRedirect();
  expect(googleFailure()).toBe("account_exists");

  window.history.replaceState(null, "", "/login#google_error=<script>");
  consumeGoogleRedirect();
  expect(googleFailure()).toBeNull();
});
