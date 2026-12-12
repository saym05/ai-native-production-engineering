import type { Deposit, DepositAction } from "../api/client";
import { formatDateTime, formatKzt } from "../format";
import { useI18n } from "../i18n/i18n";

type Props = {
  deposit: Deposit | null;
  /** True for the renter: only they can start one. */
  canStart: boolean;
  onStart: () => void;
  onAction: (action: DepositAction) => void;
  busy?: boolean;
  /** The listing's deposit, shown before a record exists. */
  amount?: number;
};

export function DepositView({ deposit, canStart, onStart, onAction, busy, amount }: Props) {
  const { lang, t } = useI18n();
  const banner = <p className="flag">{t("deposit.sandbox")}</p>;
  if (deposit === null) {
    return (
      <>
        {banner}
        {amount === 0 ? (
          <p className="muted">{t("deposit.noneRequired")}</p>
        ) : canStart ? (
          <button type="button" onClick={onStart} disabled={busy}>
            {t("deposit.start", { amount: amount === undefined ? "" : formatKzt(amount) })}
          </button>
        ) : (
          <p className="muted">{t("deposit.waiting")}</p>
        )}
      </>
    );
  }
  return (
    <>
      {banner}
      <p>
        <strong>{t(`deposit.state.${deposit.state}`)}</strong> · {formatKzt(deposit.amount_kzt)}
        {deposit.resolution ? ` · ${t(`deposit.state.${deposit.resolution}`)}` : ""}
      </p>
      {deposit.allowed_actions.length > 0 ? (
        <div className="actions">
          {deposit.allowed_actions.map((action) => (
            <button
              key={action}
              type="button"
              className="secondary"
              disabled={busy}
              onClick={() => {
                onAction(action);
              }}
            >
              {t(`deposit.action.${action}`)}
            </button>
          ))}
        </div>
      ) : null}
      {deposit.events.length > 0 ? (
        <>
          <h3>{t("deposit.history")}</h3>
          <ol className="history">
            {deposit.events.map((e) => (
              <li key={`${e.created_at}-${e.action}`}>
                {formatDateTime(e.created_at, lang)}: {t(`deposit.state.${e.to_state}`)} (
                {t(e.actor_side === "lister" ? "role.lister" : "role.renter")})
              </li>
            ))}
          </ol>
        </>
      ) : null}
    </>
  );
}
