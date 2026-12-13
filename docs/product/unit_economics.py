"""Unit economics of Turaq at 1K, 10K and 100K monthly active users.

Run: python docs/product/unit_economics.py  (prints the tables in unit-economics.md)

PRICE  = published price, see SOURCES in unit-economics.md (read 2026-12-13).
ASSUME = a hypothesis that nothing has validated. There are no customers and no revenue.
"""

HOURS = 720  # hours per month in the Yandex Cloud calculator
KZT_PER_USD = 469.33  # PRICE: National Bank of Kazakhstan, 2026-12-12

# PRICE: Yandex Cloud, Kazakhstan region, VAT included
MASTER_VCPU_H, MASTER_GB_H = 14.6188531335, 3.8202577875
# derived from the calculator example on the same page (Ice Lake, 100% vCPU)
NODE_VCPU_H, NODE_GB_H = 12_528.00 / (2 * HOURS), 3_355.71 / (2 * HOURS)
DISK_MONTH = 1_551.09

# ASSUME: cluster shape per tier. Not load tested on these machines.
TIERS = {
    #          nodes, vCPU, GB, masters, database (vCPU, GB)
    1_000: (2, 2, 8, 1, (2, 8)),
    10_000: (3, 2, 8, 1, (2, 8)),
    100_000: (8, 4, 16, 3, (8, 32)),
}

PRICE_PER_LISTER = 3_000  # ASSUME, KZT per month (Krisha "Plus" is 3,350 in the App Store)
PAYING_SHARE = 0.05  # ASSUME: share of active users who are listers that pay
CAC = 600  # ASSUME, KZT per acquired active user


def vm(vcpu: int, gb: int) -> float:
    return HOURS * (vcpu * NODE_VCPU_H + gb * NODE_GB_H) + DISK_MONTH


def costs(users: int) -> dict[str, float]:
    nodes, vcpu, gb, masters, database = TIERS[users]
    return {
        "Kubernetes master": masters * HOURS * (2 * MASTER_VCPU_H + 8 * MASTER_GB_H),
        "Worker nodes": nodes * vm(vcpu, gb),
        "PostgreSQL (priced as one VM)": vm(*database),
        # Free public geocoding forbids heavy use: at 100K, run our own on two more nodes.
        "Self-hosted geocoding": 2 * vm(4, 16) if users >= 100_000 else 0.0,
        "Telegram, Google sign-in": 0.0,  # PRICE: free at this volume
        "LLM tokens per user": 0.0,  # the product calls no model at run time
    }


def economics(users: int, price: float, share: float, cac: float) -> tuple[float, ...]:
    total = sum(costs(users).values())
    per_user = total / users
    arpu = price * share
    margin = (arpu - per_user) / arpu
    payback = cac / (arpu * margin) if margin > 0 else float("inf")
    return total, per_user, arpu, margin, payback


def months(value: float) -> str:
    return "never" if value == float("inf") else f"{value:.1f}"


def main() -> None:
    sizes = list(TIERS)
    print("| KZT per month | 1K | 10K | 100K |\n|---|---|---|---|")
    for line in costs(1_000):
        print(f"| {line} | " + " | ".join(f"{costs(u)[line]:,.0f}" for u in sizes) + " |")
    rows = [economics(u, PRICE_PER_LISTER, PAYING_SHARE, CAC) for u in sizes]
    print("| **Total** | " + " | ".join(f"**{r[0]:,.0f}**" for r in rows) + " |")
    print("| Total in USD | " + " | ".join(f"{r[0] / KZT_PER_USD:,.0f}" for r in rows) + " |")
    print("| Cost per active user | " + " | ".join(f"{r[1]:,.1f}" for r in rows) + " |")
    print("| ARPU (assumed) | " + " | ".join(f"{r[2]:,.0f}" for r in rows) + " |")
    print("| Gross margin | " + " | ".join(f"{r[3]:.0%}" for r in rows) + " |")
    print("| CAC payback, months | " + " | ".join(months(r[4]) for r in rows) + " |")
    print("\n| One input changed | Margin 1K / 10K / 100K | Payback months 1K / 10K / 100K |")
    print("|---|---|---|")
    base = (PRICE_PER_LISTER, PAYING_SHARE, CAC)
    for label, args in [
        ("base case", base),
        ("price 2,000", (2_000, PAYING_SHARE, CAC)),
        ("price 5,000", (5_000, PAYING_SHARE, CAC)),
        ("1% pay", (PRICE_PER_LISTER, 0.01, CAC)),
        ("10% pay", (PRICE_PER_LISTER, 0.10, CAC)),
        ("CAC 2,000", (PRICE_PER_LISTER, PAYING_SHARE, 2_000)),
    ]:
        got = [economics(u, *args) for u in sizes]
        print(
            f"| {label} | "
            + " / ".join(f"{g[3]:.0%}" for g in got)
            + " | "
            + " / ".join(months(g[4]) for g in got)
            + " |"
        )


if __name__ == "__main__":
    main()
