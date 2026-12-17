"""Generate one day of ShopKart online orders as newline-delimited JSON.

Writes two files next to this script:
  orders_online_<date>.json   the source file, with problems built in on purpose
  answer_key_<date>.json      the counts a correct pipeline must produce
"""
import json
import random
from datetime import date, datetime, timedelta
from pathlib import Path

SEED = 7
RUN_DATE = date(2026, 12, 14)          # the day the file "arrives"
N_ORDERS = 200
OUT_DIR = Path(__file__).parent

random.seed(SEED)
day = RUN_DATE - timedelta(days=1)     # orders are for yesterday


def make_order(n: int, order_day: date) -> dict:
    ts = datetime(order_day.year, order_day.month, order_day.day,
                  random.randint(0, 23), random.randint(0, 59), random.randint(0, 59))
    items = [
        {"product_id": random.randint(1, 112),
         "qty": random.randint(1, 4),
         "unit_price": round(random.uniform(99, 4999), 2)}
        for _ in range(random.randint(1, 4))
    ]
    total = round(sum(i["qty"] * i["unit_price"] for i in items), 2)
    return {
        "order_id": f"WEB-{n:06d}",
        "order_ts": ts.isoformat(),
        "customer": {"customer_id": random.randint(1, 2000),
                     "email": f"customer{n}@example.com"},
        "items": items,
        "payment": {"method": random.choice(["UPI", "CARD", "COD", "WALLET"]),
                    "amount": total},
    }


orders = [make_order(n, day) for n in range(1, N_ORDERS + 1)]

# --- problems, on purpose -------------------------------------------------
late_ids = [o["order_id"] for o in random.sample(orders, 4)]
for o in orders:
    if o["order_id"] in late_ids:                       # late: 5 days old
        o["order_ts"] = o["order_ts"].replace(str(day), str(day - timedelta(days=5)))

bad_date = random.sample([o for o in orders if o["order_id"] not in late_ids], 2)
for o in bad_date:                                      # invalid month 13
    o["order_ts"] = "2026-13-" + o["order_ts"][8:]

neg_qty = random.sample([o for o in orders if o not in bad_date
                         and o["order_id"] not in late_ids], 2)
for o in neg_qty:                                       # negative quantity
    o["items"][0]["qty"] = -o["items"][0]["qty"]

empty = random.choice([o for o in orders if o not in bad_date and o not in neg_qty
                       and o["order_id"] not in late_ids])
empty["items"] = []                                     # order with no items

lines = [json.dumps(o) for o in orders]
resent = random.sample([o for o in orders if o not in bad_date and o not in neg_qty
                        and o is not empty], 3)
lines += [json.dumps(o) for o in resent]                # duplicates: resent orders
lines += ['{"order_id": "WEB-900001", "order_ts": "2026-12-13T10:00:00", "items": [',
          '{"order_id": "WEB-900002" "customer": {}}',
          'NOT JSON AT ALL']                            # malformed lines
random.shuffle(lines)

# --- write files ----------------------------------------------------------
stamp = RUN_DATE.strftime("%Y%m%d")
src = OUT_DIR / f"orders_online_{stamp}.json"
src.write_text("\n".join(lines) + "\n", encoding="utf-8")

rejected = {o["order_id"] for o in bad_date + neg_qty} | {empty["order_id"]}
good = [o for o in orders if o["order_id"] not in rejected]
key = {
    "lines_in_file": len(lines),
    "malformed_lines": 3,
    "duplicate_lines": 3,
    "rejected_orders": {"invalid_date": 2, "negative_qty": 2, "no_items": 1},
    "valid_orders": len(good),
    "valid_order_lines": sum(len(o["items"]) for o in good),
    "late_orders": 4,
    "valid_revenue": round(sum(o["payment"]["amount"] for o in good), 2),
}
(OUT_DIR / f"answer_key_{stamp}.json").write_text(json.dumps(key, indent=2), encoding="utf-8")
print(f"Wrote {src.name}: {len(lines)} lines")
print(json.dumps(key, indent=2))
