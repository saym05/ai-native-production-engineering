import type { components } from "../api/schema";
import type { Reviews } from "../api/client";
import { formatDate } from "../format";
import { useI18n } from "../i18n/i18n";

type Review = components["schemas"]["ReviewOut"];

function OneReview({ title, review }: { title: string; review: Review }) {
  const { t } = useI18n();
  return (
    <div className="review">
      <h3>{title}</h3>
      <p className="meta">{t("reviews.score", { n: review.rating })}</p>
      <p className="pre-line">{review.text}</p>
    </div>
  );
}

type Props = {
  reviews: Reviews;
  onSubmit: (rating: number, text: string) => void;
  busy?: boolean;
};

export function ReviewsView({ reviews, onSubmit, busy = false }: Props) {
  const { lang, t } = useI18n();
  const ends = reviews.window_ends_at;
  return (
    <>
      {reviews.mine ? <OneReview title={t("reviews.mine")} review={reviews.mine} /> : null}
      {reviews.theirs ? (
        <OneReview title={t("reviews.theirs")} review={reviews.theirs} />
      ) : ends !== null ? (
        <p className="muted">{t("reviews.hidden", { date: formatDate(ends, lang) })}</p>
      ) : null}
      {reviews.can_review ? (
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault();
            const form = new FormData(e.currentTarget);
            const comment = form.get("text");
            onSubmit(Number(form.get("rating")), typeof comment === "string" ? comment : "");
          }}
        >
          <label>
            {t("reviews.rating")}
            <select name="rating" required defaultValue="">
              <option value="" disabled>
                {t("reviews.choose")}
              </option>
              {[5, 4, 3, 2, 1].map((n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </select>
          </label>
          <label>
            {t("reviews.text")}
            <textarea name="text" rows={3} required maxLength={500} />
          </label>
          <button type="submit" disabled={busy}>
            {t("reviews.submit")}
          </button>
        </form>
      ) : null}
    </>
  );
}
