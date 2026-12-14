import { useEffect, useState } from "react";
import { api, type PriceInsight } from "../api/client";
import { formatKzt } from "../format";
import { useI18n } from "../i18n/i18n";

function DynamicRentView({ dynamic }: { dynamic: NonNullable<PriceInsight["dynamic"]> }) {
  const { t } = useI18n();
  return (
    <>
      <h3>{t("insight.dynamic.title")}</h3>
      <p>
        <strong>{formatKzt(dynamic.suggested_rent_kzt)}</strong>{" "}
        {dynamic.adjustments.length === 0
          ? t("insight.dynamic.none")
          : t("insight.dynamic.from", { base: formatKzt(dynamic.base_rent_kzt) })}
      </p>
      {dynamic.adjustments.length > 0 ? (
        <ul>
          {dynamic.adjustments.map((a) => (
            <li key={a.factor}>
              {t(`insight.dynamic.${a.factor}`)}: {a.percent > 0 ? "+" : ""}
              {a.percent}%
            </li>
          ))}
        </ul>
      ) : null}
      <p className="muted">{t("insight.dynamic.note")}</p>
    </>
  );
}

export function PriceInsightView({ insight }: { insight: PriceInsight }) {
  const { t } = useI18n();
  if (insight.status === "not_enough_data") {
    return (
      <p className="muted">
        {t("insight.notEnough", { n: insight.sample_size, min: insight.min_sample })}
      </p>
    );
  }
  const { median_total_kzt: median, percentile } = insight;
  const { suggested_rent_min_kzt: low, suggested_rent_max_kzt: high } = insight;
  return (
    <>
      <p>
        {t(insight.scope === "district" ? "insight.scope.district" : "insight.scope.city", {
          n: insight.sample_size,
        })}
      </p>
      <dl className="breakdown">
        {median !== null ? (
          <div>
            <dt>{t("insight.median")}</dt>
            <dd>{formatKzt(median)}</dd>
          </div>
        ) : null}
        {low !== null && high !== null ? (
          <div className="range">
            <dt>{t("insight.range")}</dt>
            <dd>{low === high ? formatKzt(low) : `${formatKzt(low)} – ${formatKzt(high)}`}</dd>
          </div>
        ) : null}
      </dl>
      <p>
        {percentile === null
          ? t("insight.noPercentile")
          : percentile === 0
              ? t("insight.cheapest")
              : t("insight.percentile", { pct: percentile })}
      </p>
      <p className="muted">{t("insight.note")}</p>
      {insight.dynamic ? <DynamicRentView dynamic={insight.dynamic} /> : null}
    </>
  );
}

export function PriceInsightPanel({ listingId }: { listingId: number }) {
  const { t } = useI18n();
  const [insight, setInsight] = useState<PriceInsight | null | "failed">(null);
  useEffect(() => {
    void api
      .GET("/api/v1/listings/{listing_id}/price-insight", {
        params: { path: { listing_id: listingId } },
      })
      .then(({ data }) => {
        setInsight(data ?? "failed");
      })
      .catch(() => {
        setInsight("failed");
      });
  }, [listingId]);

  return (
    <section className="panel" aria-labelledby="insight-title">
      <h2 id="insight-title">{t("insight.title")}</h2>
      {insight === null ? <p className="muted">{t("common.loading")}</p> : null}
      {insight === "failed" ? <p className="muted">{t("insight.unavailable")}</p> : null}
      {insight !== null && insight !== "failed" ? <PriceInsightView insight={insight} /> : null}
    </section>
  );
}
