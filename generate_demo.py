"""Generate a deterministic, fictional six-month restaurant sales dataset."""
import csv
from datetime import date, timedelta
from pathlib import Path
import random


ROOT = Path(__file__).resolve().parent
PRODUCTS = [
    ("Filtre kahve", 28, 125.00), ("Latte", 22, 149.00), ("Americano", 17, 105.00),
    ("Tavuklu sandviç", 18, 215.00), ("Cheesecake", 13, 179.00), ("Çay", 25, 45.00),
]


def main():
    rng = random.Random(42)
    start = date(2026, 1, 1)
    rows = []
    for index in range(181):
        day = start + timedelta(days=index)
        weekday = [0.88, 0.92, 0.97, 1.02, 1.17, 1.37, 1.21][day.weekday()]
        trend = 1 + index / 420
        for product, base, price in PRODUCTS:
            promotion = 1.12 if index % 30 in (0, 1, 2) else 1
            quantity = max(1, round(base * weekday * trend * promotion + rng.gauss(0, 3)))
            current_price = price if index < 120 else round(price * 1.05, 2)
            rows.append([f"S{len(rows)+1:05d}", day.isoformat(), product, quantity, f"{current_price:.2f}"])
    # Deliberate example errors demonstrate preprocessing in the interface.
    rows.append(rows[5].copy())
    rows.append(["BAD001", "2026-03-04", "Latte", -4, "149.00"])
    rows.append(["BAD002", "2026-02-30", "", 12, "125.00"])
    rows.append(["BAD003", "2026-05-01", "Çay", 10, "hatalı"])
    rows.append(["CLASH", "2026-04-12", "Latte", 4, "149.00"])
    rows.append(["CLASH", "2026-04-12", "Latte", 8, "149.00"])
    directory = ROOT / "data"
    directory.mkdir(exist_ok=True)
    with (directory / "demo_sales.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["satis_id", "tarih", "urun", "adet", "birim_fiyat"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
