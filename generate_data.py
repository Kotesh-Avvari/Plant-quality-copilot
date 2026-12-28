"""Generate data/quality_records.csv — EXACT port of the dashboard's buildDataRows()
in index.html, so the repo CSV and the site's 12,960-row explorer are one dataset.
180 days x 4 lines x 3 shifts x 6 defect types = 12,960 rows. Synthetic data.
"""
import csv, math, os
from datetime import date, timedelta

def build_rows():
    seed = 42
    def rnd():
        nonlocal seed
        # JS: seed=(seed*1103515245+12345)%2147483648 with float64 arithmetic
        seed = int((float(seed) * 1103515245 + 12345) % 2147483648)
        return seed / 2147483648
    base = {'SPR4.1': 1.18, 'SPR8': 1.03, 'FS1': 0.95, 'ESA4.0': 0.69}
    shares = {'scratch': .34, 'torque_failure': .24, 'misalignment': .15,
              'contamination': .12, 'dent': .09, 'crack': .06}
    rows = []
    for d in range(180):
        day = (date(2026, 7, 1) + timedelta(days=d)).isoformat()
        for line in base:
            for shift in ('A', 'B', 'C'):
                units = 800 + math.floor(rnd() * 601)
                total = base[line] * (0.85 + rnd() * 0.3)
                if line == 'FS1' and d > 150:
                    total = 0.95 + (d - 150) / 29 * (2.81 - 0.95)
                if shift == 'C': total *= 1.15
                if shift == 'B': total *= 1.07
                for defect, share in shares.items():
                    if line == 'FS1' and defect == 'scratch' and d > 150:
                        share = .55
                    defects = max(0, math.floor(units * total / 100 * share * (0.7 + rnd() * 0.6) + 0.5))
                    rows.append([day, line, shift, defect, units, defects])
    return rows

if __name__ == "__main__":
    rows = build_rows()
    os.makedirs("data", exist_ok=True)
    with open("data/quality_records.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["day", "line", "shift", "defect", "units_produced", "defects"])
        w.writerows(rows)
    print(len(rows), "rows,", sum(r[5] for r in rows), "defects")
