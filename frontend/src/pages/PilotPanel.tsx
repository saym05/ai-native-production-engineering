import { useState } from "react";
import { api } from "../api/client";
import type { components } from "../api/schema";

type Report = components["schemas"]["AnalyticsOut"];

export function csv(report: Report) {
  const p = report.external;
  const rows = [
    ["scope", "start_utc", "end_utc", "metric", "count"],
    ["period", report.start, report.end, "accounts_created", report.accounts_created],
    ...Object.entries({ verified: p.member_ids.length, goal: 20, activated: p.activated,
      d7_eligible: p.eligible, d7_returned: p.returned }).map(([name,n]) =>
      ["pilot", "", report.end, name, n]),
    ...report.daily.flatMap(d => (["visits","details","signups","bookings"] as const)
      .map(key => ["tabs",d.day,d.day,key,d[key]])),
  ];
  return rows.map(row => row.join(",")).join("\r\n");
}

function download(report: Report) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob(["\ufeff",csv(report)], { type:"text/csv;charset=utf-8" }));
  a.download = "turaq-" + report.start + "-" + report.end + ".csv";
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); }, 1000);
}

export function PilotPanel({ report, refresh }: { report: Report; refresh: () => void }) {
  const [id,setId] = useState("");
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState("");
  const p = report.external;
  const n = p.member_ids.length;
  const remove = p.member_ids.includes(Number(id));
  async function save() {
    setBusy(true);
    setError("");
    try {
      const { response } = await api.PUT("/api/v1/admin/analytics/member", {
        body: { account_id: Number(id), confirmed: !remove },
      });
      if (response.ok) refresh();
      else setError(response.status === 404 ? "Проверьте ID. Аккаунт недоступен." : "Не удалось сохранить.");
    } catch { setError("Ошибка сети. Обновите страницу и проверьте список."); }
    finally { setBusy(false); }
  }
  return <article>
    <header><h2>Внешние участники · за всё время</h2>
      <button onClick={() => { download(report); }}>Скачать CSV без ID</button></header>
    <h3>{n} / 20 подтверждено вручную</h3>
    <progress aria-label="Цель пилота" max={20} value={Math.min(n,20)} />
    <p>Из них создали запись на просмотр или имеют подписку на цену — {p.activated}.
      Доля активации — {n ? String(Math.round(100*p.activated/n)) + "%" : "пока нет данных"}.</p>
    <p>D7 аккаунтов — {p.eligible ? String(Math.round(100*p.returned/p.eligible)) + "% (" + String(p.returned) + " из " + String(p.eligible) + ")" : "пока нет завершённых наблюдений"}.
      Считаем открытие сайта с авторизацией на 7-й день по UTC. В расчёт входят подтверждённые до начала этого дня участники, у которых он уже завершился.</p>
    <details><summary>Управление участниками</summary>
      <p>Подтверждённые ID — {n ? p.member_ids.join(", ") : "список пуст"}.</p>
      <p>Запросите у участника номер рядом с его именем. Проверьте, что человек вне курса, согласен на учёт возврата и ещё не внесён. Исключите тестовые записи и дубликаты.</p>
      <form onSubmit={e => { e.preventDefault(); void save(); }}>
        <label>ID аккаунта <input required type="number" min="1" max="2147483647" value={id} disabled={busy}
          onChange={e => { setId(e.target.value); setError(""); }} /></label>
        <label key={id}><input type="checkbox" required disabled={busy} /> {remove ? "Удалить участника и его отметку D7" : "Проверка проведена, согласие получено"}</label>
        <button disabled={busy}>{remove ? "Исключить" : "Подтвердить участника"}</button>
      </form>
      {error && <p role="alert">{error}</p>}
    </details>
  </article>;
}

export function DailyChart({ report }: { report: Report }) {
  const [metric,setMetric] = useState<"visits"|"signups"|"details"|"bookings">("visits");
  const days = report.daily;
  const max = Math.max(1,...days.map(d => d[metric]));
  return <article>
    <h2>Активность по дням · сеансы вкладок</h2>
    <header>{(["visits","signups","details","bookings"] as const).map((key,i) =>
      <button key={key} aria-pressed={metric===key} onClick={() => { setMetric(key); }}>
        {["Визиты","Регистрации","Карточки","Записи"][i]}</button>)}</header>
    <div className="bars">{days.map(d =>
      <div key={d.day} title={d.day + " · " + String(d[metric])} style={{height:String(100*d[metric]/max)+"%"}} />)}</div>
    <header><small>{report.start}</small><small>Максимум за день · {Math.max(0,...days.map(d=>d[metric]))}</small><small>{report.end}</small></header>
    <details><summary>Значения по дням</summary>
      <table><tbody>{days.map(d => <tr key={d.day}><th scope="row">{d.day}</th><td>{d[metric]}</td></tr>)}</tbody></table>
    </details>
  </article>;
}
