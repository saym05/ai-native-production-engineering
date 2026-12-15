import { Link } from "react-router-dom";
import mark from "../assets/favicon.svg";

// The winter hat is on unless the build is told otherwise with VITE_HOLIDAY=0.
const holiday = import.meta.env.VITE_HOLIDAY !== "0";

function SantaHat() {
  return (
    <svg className="santa-hat" viewBox="0 0 24 20" aria-hidden="true" focusable="false">
      <path d="M4 14C5.5 7.5 9 3 13.5 3c3.6 0 5.6 2.6 6.6 6.8-1.7-1.3-3-1.7-4.3-1.3L18 14z" fill="#a3261f" />
      <path d="M11.5 4.2C9 6.4 7.6 9.6 7.2 14" fill="none" stroke="#fff" strokeOpacity=".18" />
      <rect x="2.6" y="13" width="16.8" height="4.2" rx="2.1" fill="#f6efe2" />
      <circle cx="20.4" cy="11" r="2.4" fill="#f6efe2" />
    </svg>
  );
}

export function Brand() {
  return (
    <Link to="/" className="brand">
      <span className="brand-mark">
        <img src={mark} alt="" width="30" height="30" />
        {holiday ? <SantaHat /> : null}
      </span>
      Turaq
    </Link>
  );
}
