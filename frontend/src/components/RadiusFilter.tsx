import { useEffect, useRef, useState } from "react";
import { useI18n } from "../i18n/i18n";
import "./radius.css";

// Viewport defaults from backend/app/locations.py. CityOut contains names only.
const defaultCenter: [number, number] = [43.238, 76.889];
const centers: Record<string, [number, number]> = {
  Almaty: defaultCenter, Astana: [51.128, 71.430], Shymkent: [42.315, 69.590],
  Karaganda: [49.806, 73.085], Aktobe: [50.283, 57.167],
  Pavlodar: [52.287, 76.967], Kaskelen: [43.199, 76.627],
};
const rad = Math.PI / 180;
const radii = [0.5, 1, 2, 3, 5, 10];

export function readArea(params: URLSearchParams) {
  const values = ["near_lat", "near_lng", "radius_km"].map(k => params.get(k)?.trim());
  if (!values.every(Boolean)) return undefined;
  const lat = Number(values[0]), lng = Number(values[1]), km = Number(values[2]);
  if (!(Math.abs(lat) <= 85 && Math.abs(lng) < 180 && radii.includes(km))) return undefined;
  return { near_lat: lat, near_lng: lng, radius_km: km };
}

// Web Mercator world pixels at a fixed zoom. Click offsets move the centre.
export function project(lat: number, lng: number, zoom: number) {
  const size = 256 * 2 ** zoom;
  const x = (lng + 180) / 360 * size;
  const y = (1 - Math.asinh(Math.tan(lat * rad)) / Math.PI) * size / 2;
  return { x, y, size };
}

export function RadiusFilter({ city, initial }: {
  city: string; initial?: ReturnType<typeof readArea>;
}) {
  const { t } = useI18n();
  const [lat0, lng0] = (Object.hasOwn(centers, city) && centers[city]) || defaultCenter;
  const [lat, setLat] = useState(initial?.near_lat ?? lat0);
  const [lng, setLng] = useState(initial?.near_lng ?? lng0);
  const [km, setKm] = useState(initial?.radius_km ?? 3);
  const [enabled, enable] = useState(Boolean(initial));
  const [open, setOpen] = useState(false);
  const [offset, setOffset] = useState(0);
  const [failed, setFailed] = useState(false);
  const viewport = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);

  useEffect(() => {
    if (!open || !viewport.current) return;
    const observer = new ResizeObserver(entries => {
      const entry = entries[0];
      if (entry) setWidth(entry.contentRect.width);
    });
    observer.observe(viewport.current);
    return () => { observer.disconnect(); };
  }, [open]);

  const circumference = 40075 * Math.cos(lat * rad);
  const zoom = Math.max(5, Math.min(17, Math.floor(Math.log2(circumference * Math.min(130, width * 0.42) / (256 * km))) + offset));
  const { x, y, size } = project(lat, lng, zoom);
  const diameter = 2 * km * size / circumference;
  const left = x - width / 2, top = y - 160;
  const tiles = [];
  if (open && width) {
    for (let i = Math.floor(left / 256); i * 256 < left + width; i++) {
      for (let j = Math.floor(top / 256); j * 256 < top + 320; j++) {
        if (j < 0 || j >= 2 ** zoom) continue;
        const col = (i + 2 ** zoom) % 2 ** zoom;
        const src = `https://tile.openstreetmap.org/${zoom}/${col}/${j}.png`;
        tiles.push(<img key={src} src={src} referrerPolicy="origin" alt="" draggable={false}
          style={{ left: i * 256 - left, top: j * 256 - top }}
          onError={() => { setFailed(true); }} />);
      }
    }
  }
  function move(dx: number, dy: number) {
    setLng(((x + dx) / size * 360 + 360) % 360 - 180);
    const next = Math.atan(Math.sinh(Math.PI * (1 - 2 * (y + dy) / size))) / rad;
    setLat(Math.min(85, Math.max(-85, next)));
    enable(true);
  }
  return <div className="radius">
    <div className="radius-row">
      <button type="button" className="secondary" aria-expanded={open} onClick={() => { setOpen(!open); }}>
        {t(open ? "map.close" : "map.open")}{enabled && " · " + t("map.km", { km })}
      </button>
      {enabled && <>
        <input type="hidden" name="near_lat" value={lat.toFixed(6)} />
        <input type="hidden" name="near_lng" value={lng.toFixed(6)} />
        <input type="hidden" name="radius_km" value={km} />
        <button type={initial ? "submit" : "button"} value="clear-area" className="link-button" onClick={() => {
          if (!initial) {
            enable(false);
            setOpen(false);
          }
        }}>{t("map.clear")}</button>
      </>}
    </div>
    {open && <>
      <p>{t("map.help")}</p>
      <div className="radius-frame">
        <div className="radius-map" ref={viewport} role="group" aria-label={t("map.help")} tabIndex={0}
          onClick={e => {
            const box = e.currentTarget.getBoundingClientRect();
            move(e.clientX - box.left - box.width / 2, e.clientY - box.top - box.height / 2);
          }}
          onKeyDown={e => {
            const arrows: Record<string, [number,number]> = {
              ArrowUp: [0,-40], ArrowDown: [0,40], ArrowLeft: [-40,0], ArrowRight: [40,0],
            };
            const delta = Object.hasOwn(arrows, e.key) && arrows[e.key];
            if (delta) { e.preventDefault(); move(...delta); }
          }}>
          {tiles}
          <span className="radius-circle" style={{ width: diameter, height: diameter }} />
        </div>
        <div className="radius-zoom">
          <button type="button" aria-label={t("map.in")} disabled={zoom >= 17} onClick={() => { setOffset(offset + 1); }}>+</button>
          <button type="button" aria-label={t("map.out")} disabled={zoom <= 5} onClick={() => { setOffset(offset - 1); }}>−</button>
        </div>
        <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap contributors</a>
      </div>
      {failed && <p role="status">{t("map.failure")}</p>}
      <div className="radius-row">
        <strong>{t("map.radius")}</strong>
        {radii.map(r => <button type="button" key={r} className="secondary" aria-pressed={r === km}
          onClick={() => { setKm(r); setOffset(0); enable(true); }}>{t("map.km", { km: r })}</button>)}
        <button type="submit" onClick={() => { enable(true); }}>{t("map.apply")}</button>
      </div>
    </>}
  </div>;
}
