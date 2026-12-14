/** Thin line icons drawn for Turaq. All decorative: the text beside them carries the meaning. */
const PATHS = {
  arrow: "M5 12h14M13 6l6 6-6 6",
  search: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14ZM16 16l4.5 4.5",
  compare: "M5 20V9M12 20V4M19 20v-7M3 20h18",
  book: "M4 6h16v14H4zM4 10.5h16M8.5 3v5M15.5 3v5M9 15.5l2 2 4-4",
  unknown:
    "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM9.6 9.4a2.5 2.5 0 1 1 3.6 2.7c-.8.4-1.2.9-1.2 1.9M12 17.2v.1",
  slot: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18ZM12 7v5.4l3.4 2",
  review: "M4 5h16v11H10l-5 4v-4H4zM8.5 9.5h7M8.5 12.5h4.5",
  deposit: "M12 3 4.5 6v5.5c0 4.6 3.1 7.8 7.5 9.5 4.4-1.7 7.5-4.9 7.5-9.5V6zM8.8 12l2.3 2.3 4.2-4.4",
} as const;

export type IconName = keyof typeof PATHS;

export function Icon({ name }: { name: IconName }) {
  return (
    <svg className={`icon icon-${name}`} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path d={PATHS[name]} />
    </svg>
  );
}
