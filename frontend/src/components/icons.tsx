/** One icon set (Lucide), drawn thin. All decorative: the text beside them carries the meaning. */
import {
  ArrowRight,
  CalendarCheck,
  CalendarClock,
  ChartColumn,
  CircleQuestionMark,
  Copy,
  KeyRound,
  Phone,
  Search,
  UserCheck,
  Wallet,
} from "lucide-react";

const ICONS = {
  arrow: ArrowRight,
  search: Search,
  compare: ChartColumn,
  book: CalendarCheck,
  unknown: CircleQuestionMark,
  monthly: Wallet,
  moveIn: KeyRound,
  times: CalendarClock,
  slot: UserCheck,
  phone: Phone,
  copy: Copy,
} as const;

export type IconName = keyof typeof ICONS;

export function Icon({ name }: { name: IconName }) {
  const Drawing = ICONS[name];
  return (
    <Drawing
      className={`icon icon-${name}`}
      strokeWidth={1.25}
      aria-hidden="true"
      focusable="false"
    />
  );
}
