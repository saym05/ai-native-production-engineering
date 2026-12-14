import type { CSSProperties } from "react";

/** Position in a choreographed group: each step waits one --stagger longer. */
export const at = (step: number) => ({ "--i": step }) as CSSProperties;

let observer: IntersectionObserver | undefined;

function watch(): IntersectionObserver {
  observer ??= new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        entry.target.setAttribute("data-reveal", "in");
        observer?.unobserve(entry.target);
      }
    },
    { rootMargin: "0px 0px -6% 0px" },
  );
  return observer;
}

/**
 * A ref for anything that should arrive as it is scrolled to. What is already on the first screen
 * is left alone (the page's own entrance covers it), and so is everything when motion is reduced.
 */
export function reveal(element: Element | null) {
  if (element === null || typeof IntersectionObserver === "undefined") return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  // Position in the document, not the viewport: a new page is scrolled to the top after this runs.
  if (element.getBoundingClientRect().top + window.scrollY < window.innerHeight * 0.94) return;
  element.setAttribute("data-reveal", "wait");
  watch().observe(element);
  return () => {
    observer?.unobserve(element);
    element.removeAttribute("data-reveal");
  };
}
