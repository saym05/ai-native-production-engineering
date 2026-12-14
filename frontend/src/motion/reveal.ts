import type { CSSProperties } from "react";

/** Position in a choreographed group: each step waits one --stagger longer. */
export const at = (step: number) => ({ "--i": step }) as CSSProperties;

let observer: IntersectionObserver | undefined;

// The observer's first report says where each element is, so nothing is measured while the page
// is being built (measuring there forced a layout per element and slowed the first screen).
function watch(): IntersectionObserver {
  observer ??= new IntersectionObserver(
    (entries) => {
      for (const { target, isIntersecting, boundingClientRect } of entries) {
        if (!target.hasAttribute("data-reveal")) {
          // Already on the first screen, or scrolled past: leave it as it is.
          if (boundingClientRect.top < window.innerHeight) observer?.unobserve(target);
          else target.setAttribute("data-reveal", "wait");
        } else if (isIntersecting) {
          target.setAttribute("data-reveal", "in");
          observer?.unobserve(target);
        }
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
  watch().observe(element);
  return () => {
    observer?.unobserve(element);
    element.removeAttribute("data-reveal");
  };
}
