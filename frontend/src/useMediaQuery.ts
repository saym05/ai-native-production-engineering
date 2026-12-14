import { useSyncExternalStore } from "react";

/** Whether the screen matches; false where the browser cannot tell (tests). */
export function useMediaQuery(query: string): boolean {
  return useSyncExternalStore(
    (onChange) => {
      if (typeof window.matchMedia !== "function") return () => undefined;
      const list = window.matchMedia(query);
      list.addEventListener("change", onChange);
      return () => {
        list.removeEventListener("change", onChange);
      };
    },
    () =>
      typeof window.matchMedia === "function" &&
      window.matchMedia(query).matches,
  );
}
