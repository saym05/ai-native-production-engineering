import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { components, paths } from "../api/schema";
import { useAuth } from "../auth";
import { PilotPanel, DailyChart } from "./PilotPanel";
import "./analytics.css";

type Report = components["schemas"]["AnalyticsOut"];
type Days = NonNullable<NonNullable<paths["/api/v1/admin/analytics"]["get"]["parameters"]["query"]>["days"]>;
const labels = {
  visit: "Визиты", first_visit: "Новые браузеры", search: "Поиск", detail: "Просмотр жилья",
  signup: "Регистрация", booking: "Запись на просмотр", alert: "Подписка на цену", share: "Поделились",
};
function rate(n: number, d: number) {
  return d ? (n / d).toLocaleString("ru-RU", { style: "percent", maximumFractionDigits: 1 }) : "Нет данных";
}

export function AnalyticsPage() {
  const { user } = useAuth();
  const [version, bump] = useState(0);
  const [days, setDays] = useState<Days>("30");
  return <section className="analytics" lang="ru">
    <header><h1>Аналитика</h1>
      <div role="group" aria-label="Период">
        {(["7","30","90"] as const).map(d =>
          <button type="button" key={d} aria-pressed={d === days} onClick={() => { setDays(d); }}>{d} дней</button>)}
      </div>
    </header>
    {user && <Results refresh={() => { bump(v => v+1); }} key={String(version) + "/" + `${user.id}/${days}`} days={days} />}
  </section>;
}

function Results({ days, refresh }: { days: Days; refresh: () => void }) {
  const [report, setReport] = useState<Report>();
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    void api.GET("/api/v1/admin/analytics", { params: { query: { days } }, signal })
      .then(({ data, response }) => {
        if (signal.aborted) return;
        if (data) setReport(data);
        else setError(response.status === 403 ? "Нет доступа к аналитике." :
          response.status === 401 ? "Войдите заново." : "Не удалось загрузить отчёт.");
      }).catch(() => { if (!signal.aborted) setError("Не удалось загрузить отчёт."); });
    return () => { controller.abort(); };
  }, [days]);
  if (error) return <p role="alert">{error}</p>;
  if (!report) return <p role="status">Загружаем отчёт…</p>;
  return <><PilotPanel report={report} refresh={refresh} /><Summary report={report} /><DailyChart report={report} /></>;
}

export function Summary({ report }: { report: Report }) {
  const f = report.funnel;
  const sources = Object.entries(f.steps);
  const sum = (key: string) => sources.reduce((n, [, row]) => n + (row[key] ?? 0), 0);
  const max = Math.max(1, ...Object.keys(labels).map(sum));
  return <>
    <p>{report.start} — {report.end} · UTC</p>
    <dl>{[
      ["Создано аккаунтов", report.accounts_created],
      ["Визиты", sum("visit")],
      ["Регистрации / визиты", rate(sum("signup"), sum("visit"))],
      ["Возврат на 7–13-й день", rate(f.returned_d7, f.first_visits_in_mature_cohorts)],
    ].map(([label,value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
    <p>Аккаунты включают тестовые записи. Остальные показатели основаны на событиях браузера.
    По ним нельзя подтвердить число участников вне курса.</p>
    <article><h2>Воронка · доля от визитов</h2>
      <p>Сравнение общих чисел за период. Шаги не связаны с конкретными людьми и могут идти в другом порядке.</p>
      {(["visit", "signup", "booking", "alert"] as const).map(key =>
        <div className="metric" key={key}>{labels[key]}
          <meter aria-label={labels[key]} value={sum(key)} max={Math.max(1,sum("visit"),sum(key))} />
          <strong>{sum("visit") ? rate(sum(key),sum("visit")) : "—"}</strong>
        </div>)}
    </article>
    <article><h2>Действия во вкладках</h2>
      <p>Каждое действие учитывается один раз за сеанс вкладки. Отношение регистраций к визитам приблизительное.</p>
      {sources.length === 0 ? <p>За этот период событий нет.</p> :
        Object.entries(labels).map(([key,label]) => <div className="metric" key={key}>
          {label}<meter aria-label={label} value={sum(key)} max={max} /> <strong>{sum(key)}</strong>
        </div>)}
    </article>
    {sources.length > 0 && <article><h2>Источники</h2>
      <div className="scroll"><table><thead><tr><th>Канал</th><th>Визиты</th><th>Регистрации</th><th>Записи на просмотр</th></tr></thead>
      <tbody>{sources.map(([name,row]) => <tr key={name}><th scope="row">{name}</th>
        <td>{row.visit ?? 0}</td><td>{row.signup ?? 0}</td><td>{row.booking ?? 0}</td></tr>)}</tbody></table></div>
    </article>}
    <p>Вернулись на 7–13-й день {f.returned_d7} из {f.first_visits_in_mature_cohorts} браузеров.
    Учитываем первые визиты за выбранный период, с которых прошло минимум 14 дней.</p>
  </>;
}
