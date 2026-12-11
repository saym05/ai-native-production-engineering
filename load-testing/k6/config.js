// Tier configuration and Little's Law conversion (docs/load-testing/METHOD.md).
// Active users -> arrival rate -> concurrent users -> target RPS.
export const TIERS = { "1K": 1000, "5K": 5000, "10K": 10000, "25K": 25000, "50K": 50000, "75K": 75000, "100K": 100000 };

export function plan(env) {
  const tier = env.TIER || "1K";
  const users = TIERS[tier];
  if (!users) throw new Error(`unknown TIER ${tier}`);
  const peakShare = Number(env.PEAK_HOUR_SHARE || 0.1); // share of users who start a session in the peak hour
  const sessionSec = Number(env.SESSION_SEC || 300);     // W: average session length
  const lambda = (users * peakShare) / 3600;             // arrivals per second
  const concurrent = Math.max(1, Math.round(lambda * sessionSec)); // L = lambda * W
  const scale = Number(env.SCALE || 1);                 // < 1 to run a scaled-down share on one laptop
  return {
    tier, users, peakShare, sessionSec, lambda, concurrent,
    vus: Math.max(1, Math.round(concurrent * scale)),
    browserVus: Math.max(1, Math.round(Number(env.BROWSER_VUS || 1))),
    rampSec: Number(env.RAMP_SEC || 60),
    holdSec: Number(env.HOLD_SEC || 120),
    weights: {
      browse: Number(env.W_BROWSE || 0.60),
      mutate: Number(env.W_MUTATE || 0.25),
      search: Number(env.W_SEARCH || 0.10),
      async: Number(env.W_ASYNC || 0.05),
    },
  };
}
