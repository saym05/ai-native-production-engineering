import { useEffect, useState } from "react";
import { api, type PriceInsight } from "../api/client";
import { formatKzt } from "../format";
import { useI18n } from "../i18n/i18n";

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
          <div>
            <dt>{t("insight.range")}</dt>
            <dd>
              {formatKzt(low)} – {formatKzt(high)}
            </dd>
          </div>
        ) : null}
      </dl>
      <p>
        {percentile === null
          ? t("insight.noPercentile")
          : t("insight.percentile", { pct: percentile })}
      </p>
      <p className="muted">{t("insight.note")}</p>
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
