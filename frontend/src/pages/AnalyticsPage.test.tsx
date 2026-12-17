import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { Summary } from "./AnalyticsPage";

const report = {
  start: "2026-11-01", end: "2026-11-30", accounts_created: 8, daily: [], external: { member_ids: [], activated: 0, eligible: 0, returned: 0 },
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
  expect(screen.getAllByText(/20\s*%/)).toHaveLength(2);
  expect(screen.getByText(/25\s*%/)).toBeDefined();
});
import { csv } from "./PilotPanel";

it("exports aggregate counts without pilot identifiers", () => {
  const output = csv({...report, external:{...report.external, member_ids:[12345678]}});
  expect(output).toContain("verified,1");
  expect(output).not.toContain("12345678");
});
