import type { Cost } from "../api/client";
import { formatKzt } from "../format";
import { useI18n, type Translate } from "../i18n/i18n";

export function UtilitiesFlag({ cost }: { cost: Cost }) {
  const { t } = useI18n();
  if (cost.monthly_total_complete) return null;
  return (
    <p className="flag" role="note">
      <strong>{t("cost.unknownTitle")}</strong> {t("cost.unknownBody")}
    </p>
  );
}

function utilitiesText(cost: Cost, t: Translate): string {
  if (cost.utilities_included) return t("cost.included");
  if (cost.utilities_kzt === null) return t("cost.unknown");
  return formatKzt(cost.utilities_kzt);
}

/** What the move-in money is made of; the rows below are its legend and its text form. */
function MoveInBar({
  cost,
  commissionKzt,
}: {
  cost: Cost;
  commissionKzt: number;
}) {
  const parts = [
    ["rent", cost.rent_kzt],
    ["utilities", cost.monthly_total_kzt - cost.rent_kzt],
    ["deposit", cost.deposit_kzt],
    ["commission", commissionKzt],
  ] as const;
  return (
    <div className="cost-bar" aria-hidden="true">
      {parts.map(([name, kzt]) =>
        kzt > 0 ? (
          <span
            key={name}
            className={`part-${name}`}
            style={{ flexGrow: kzt }}
          />
        ) : null,
      )}
      {cost.monthly_total_complete ? null : <span className="part-unknown" />}
    </div>
  );
}

/** Monthly total first, then every component a renter actually pays. */
export function CostBreakdown({
  cost,
  headingLevel = 3,
}: {
  cost: Cost;
  headingLevel?: 2 | 3;
}) {
  const { t } = useI18n();
  const commissionKzt =
    cost.move_in_kzt - cost.monthly_total_kzt - cost.deposit_kzt;
  const [moveInLabel, moveInParts] = t("cost.moveIn").split(" (");
  const Heading = headingLevel === 2 ? "h2" : "h3";
  return (
    <div className="cost">
      <Heading className="visually-hidden">{t("cost.region")}</Heading>
      <p className="total">
        <span className="total-label">{t("cost.total")}</span>
        <span className="total-value" data-testid="monthly-total">
          {formatKzt(cost.monthly_total_kzt)}
          {cost.monthly_total_complete ? null : (
            <span className="total-suffix">{t("cost.plusUtilities")}</span>
          )}
        </span>
      </p>
      <dl className="breakdown">
        <div className="row-rent">
          <dt>{t("cost.rent")}</dt>
          <dd>{formatKzt(cost.rent_kzt)}</dd>
        </div>
        <div className="row-utilities">
          <dt>{t("cost.utilities")}</dt>
          <dd>{utilitiesText(cost, t)}</dd>
        </div>
        <div className="row-deposit">
          <dt>{t("cost.deposit")}</dt>
          <dd>{formatKzt(cost.deposit_kzt)}</dd>
        </div>
        <div className="row-commission">
          <dt>{t("cost.commission", { pct: cost.commission_pct })}</dt>
          <dd>{formatKzt(commissionKzt)}</dd>
        </div>
        <div className="move-in">
          <dt>
            {moveInLabel}
            {moveInParts ? (
              <span className="move-in-parts"> ({moveInParts}</span>
            ) : null}
          </dt>
          <dd data-testid="move-in">{formatKzt(cost.move_in_kzt)}</dd>
        </div>
      </dl>
      <MoveInBar cost={cost} commissionKzt={commissionKzt} />
      <UtilitiesFlag cost={cost} />
    </div>
  );
}
