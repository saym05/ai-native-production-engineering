import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { Summary } from "./AnalyticsPage";

const report = {
  start: "2026-11-01", end: "2026-11-30", accounts_created: 8,
  funnel: { steps: {}, first_visits_in_mature_cohorts: 0, returned_d7: 0,
    renters_d7: 0, renters_d7_with_alert: 0 },
};
it("distinguishes missing denominators from zero returns", () => {
  render(<Summary report={report} />);
  expect(screen.getAllByText("Нет данных")).toHaveLength(2);
});
it("combines sources and keeps registrations separate from account counts", () => {
  render(<Summary report={{ ...report, funnel: { ...report.funnel,
    steps: { direct: { visit: 3 }, telegram: { visit: 7, signup: 2 } },
    first_visits_in_mature_cohorts: 4, returned_d7: 1 } }} />);
  expect(screen.getByText("8")).toBeDefined();
  expect(screen.getByText(/20\s*%/)).toBeDefined();
  expect(screen.getByText(/25\s*%/)).toBeDefined();
});
