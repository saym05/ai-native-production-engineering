import type { Cost } from "../api/client";
import { formatKzt } from "../format";

export function UtilitiesFlag({ cost }: { cost: Cost }) {
  if (cost.monthly_total_complete) return null;
  return (
    <p className="flag" role="note">
      <strong>Utilities unknown.</strong> The lister did not state the utilities amount, so the real
      monthly cost will be higher than shown.
    </p>
  );
}

function utilitiesText(cost: Cost): string {
  if (cost.utilities_included) return "Included in rent";
  if (cost.utilities_kzt === null) return "Unknown";
  return formatKzt(cost.utilities_kzt);
}

/** Monthly total first, then every component a renter actually pays. */
export function CostBreakdown({ cost, headingLevel = 3 }: { cost: Cost; headingLevel?: 2 | 3 }) {
  const commissionKzt = cost.move_in_kzt - cost.monthly_total_kzt - cost.deposit_kzt;
  const Heading = headingLevel === 2 ? "h2" : "h3";
  return (
    <section className="cost" aria-label="Cost breakdown">
      <Heading className="visually-hidden">Cost breakdown</Heading>
      <p className="total">
        <span className="total-label">Monthly total</span>
        <span className="total-value" data-testid="monthly-total">
          {formatKzt(cost.monthly_total_kzt)}
          {cost.monthly_total_complete ? "" : " + utilities"}
        </span>
      </p>
      <UtilitiesFlag cost={cost} />
      <dl className="breakdown">
        <div>
          <dt>Rent</dt>
          <dd>{formatKzt(cost.rent_kzt)}</dd>
        </div>
        <div>
          <dt>Utilities</dt>
          <dd>{utilitiesText(cost)}</dd>
        </div>
        <div>
          <dt>Deposit</dt>
          <dd>{formatKzt(cost.deposit_kzt)}</dd>
        </div>
        <div>
          <dt>Commission ({cost.commission_pct}% of rent)</dt>
          <dd>{formatKzt(commissionKzt)}</dd>
        </div>
        <div className="move-in">
          <dt>Move-in cost (first month, deposit, commission)</dt>
          <dd data-testid="move-in">{formatKzt(cost.move_in_kzt)}</dd>
        </div>
      </dl>
    </section>
  );
}
