// Original vector illustrations drawn for Turaq. Listings have no photos in the data model,
// so every picture here is decorative and is labelled as an illustration, never as the flat.

const TONES = [
  { sky: "#e6ede6", wall: "#1f5a43", trim: "#163f30" },
  { sky: "#f1e8da", wall: "#a9643f", trim: "#7d472b" },
  { sky: "#e3e9ec", wall: "#47606b", trim: "#324650" },
  { sky: "#eee9df", wall: "#8a7a55", trim: "#655839" },
] as const;

type ArtProps = { seed: number; rooms: number; area: number | null; wide?: boolean };

/** A facade that differs by listing: tone and roof from the id, width from rooms, height from area. */
export function ListingArt({ seed, rooms, area, wide = false }: ArtProps) {
  const tone = TONES[seed % TONES.length] ?? TONES[0];
  const cols = Math.min(Math.max(rooms, 1), 4) + 1;
  const width = 62 + cols * 34;
  const x = (400 - width) / 2 + ((seed % 5) - 2) * 14;
  const floors = (area ?? 40) > 60 ? 4 : (area ?? 40) > 35 ? 3 : 2;
  const top = 206 - floors * 40 - 26;
  const lit = seed % (cols * floors);
  return (
    <svg
      viewBox={wide ? "-200 0 800 220" : "0 0 400 220"}
      preserveAspectRatio="xMidYMax slice"
      aria-hidden="true"
    >
      <rect x="-200" width="800" height="220" fill={tone.sky} />
      <path
        d="M-200 190l110-80 90 40 70-58 46 34 58-62 70 70 44-32 112 80 90-60 110 70v28h-800z"
        fill="#fff"
        opacity="0.55"
      />
      <rect x={x} y={top} width={width} height={220 - top} fill={tone.wall} />
      {seed % 3 === 0 ? (
        <path d={`M${x - 8} ${top}l${width / 2 + 8}-22 ${width / 2 + 8} 22z`} fill={tone.trim} />
      ) : (
        <rect x={x - 6} y={top - 6} width={width + 12} height="9" fill={tone.trim} />
      )}
      {seed % 3 === 1 ? (
        <rect x={x + width - 46} y={top - 22} width="28" height="16" fill={tone.trim} />
      ) : null}
      {Array.from({ length: cols * floors }, (_, i) => {
        const wx = x + 24 + (i % cols) * 34;
        const wy = top + 18 + Math.floor(i / cols) * 40;
        return (
          <g key={i}>
            <rect
              x={wx}
              y={wy}
              width="20"
              height="24"
              rx="1.5"
              fill={i === lit ? "#f4c87f" : "#f7f5f0"}
              opacity={i === lit ? 1 : 0.82}
            />
            {(i + seed) % 3 === 0 ? (
              <rect x={wx - 4} y={wy + 20} width="28" height="6" fill={tone.trim} />
            ) : null}
          </g>
        );
      })}
      {[-150, -92, 468, 540, x - 26, x + width + 30].map((tx, i) => (
        <ellipse key={tx} cx={tx} cy={188 + (i % 2) * 4} rx="15" ry={26 - (i % 3) * 3} fill="#2f6b4f" />
      ))}
      <path d="M-200 206h800v14h-800z" fill={tone.trim} opacity="0.35" />
    </svg>
  );
}

const BLOCKS = [
  { x: 40, y: 250, w: 130, fill: "#c9b394" },
  { x: 188, y: 176, w: 150, fill: "#1f5a43" },
  { x: 356, y: 232, w: 118, fill: "#a9643f" },
  { x: 492, y: 282, w: 104, fill: "#47606b" },
];

/** The home page scene: apartment blocks under the mountains south of Almaty. */
export function CityArt() {
  return (
    <svg viewBox="0 0 640 460" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
      <rect width="640" height="460" fill="#e8ede6" />
      <circle cx="520" cy="92" r="38" fill="#e9b97a" opacity="0.8" />
      <path d="M0 250 96 138l58 58 92-122 104 128 62-58 98 104 130-96v308H0z" fill="#b9c9bd" />
      <path d="m246 74 36 44-20-6-16 14-14-12-20 8zM96 138l26 26-14-3-12 9-10-8-12 4z" fill="#f7f5f0" />
      <path d="M0 312c90-58 164-40 236-12s158 22 222-18 130-30 182 4v174H0z" fill="#8fac98" />
      {BLOCKS.map((b, n) => (
        <g key={b.x}>
          <rect x={b.x} y={b.y} width={b.w} height={460 - b.y} fill={b.fill} />
          <rect x={b.x - 5} y={b.y - 8} width={b.w + 10} height="9" fill="#17201c" opacity="0.35" />
          {Array.from({ length: 18 }, (_, i) => (
            <rect
              key={i}
              x={b.x + 16 + (i % 3) * ((b.w - 52) / 2)}
              y={b.y + 20 + Math.floor(i / 3) * 34}
              width="20"
              height="22"
              rx="1.5"
              fill={(i * 7 + n * 3) % 11 === 0 ? "#f4c87f" : "#f7f5f0"}
              opacity="0.85"
            />
          ))}
        </g>
      ))}
      {[20, 176, 344, 480, 612].map((x, i) => (
        <ellipse key={x} cx={x} cy={430 - (i % 2) * 8} rx="22" ry={44 - (i % 3) * 7} fill="#2f6b4f" />
      ))}
      <path d="M0 440h640v20H0z" fill="#163f30" />
    </svg>
  );
}
