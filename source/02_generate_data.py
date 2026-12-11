"""
ShopKart source data generator.

Fills the ShopKartOLTP database on your local SQL Server with about two years
of realistic retail data: customers, products, stores, orders, order lines and
monthly targets per store.

Run it from the repo root in Jupyter:
    %run source/02_generate_data.py

It is safe to run again: it empties the tables first, then reloads them.
The same SEED always produces exactly the same data.
"""

from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------
# Settings: change SERVER if your SQL Server instance has a different name
# --------------------------------------------------------------------------
SERVER = r"LAPTOP-NFTRBF2G\SQL2025"
DATABASE = "ShopKartOLTP"
SEED = 42                      # same seed = same data every run
START = date(2025, 1, 1)       # first order date
END = date(2026, 12, 10)       # last order date
N_CUSTOMERS = 2000

rng = np.random.default_rng(SEED)

REGIONS = {
    "North": ["Delhi", "Jaipur", "Lucknow", "Chandigarh"],
    "South": ["Bengaluru", "Chennai", "Hyderabad", "Kochi"],
    "East":  ["Kolkata", "Bhubaneswar", "Patna", "Guwahati"],
    "West":  ["Mumbai", "Pune", "Ahmedabad", "Indore"],
}

CATALOG = {   # category: {subcategory: (min_cost, max_cost)}
    "Electronics": {"Mobiles": (6000, 40000), "Laptops": (25000, 80000), "Audio": (500, 8000)},
    "Home":        {"Kitchen": (300, 6000), "Furniture": (2500, 30000), "Decor": (200, 3000)},
    "Fashion":     {"Men": (300, 3000), "Women": (300, 4000), "Footwear": (500, 5000)},
    "Grocery":     {"Staples": (50, 800), "Snacks": (20, 300), "Beverages": (30, 500)},
    "Sports":      {"Fitness": (300, 15000), "Outdoor": (500, 12000)},
}
MARKUP = {"Electronics": 1.18, "Home": 1.45, "Fashion": 1.80, "Grocery": 1.15, "Sports": 1.50}

FIRST = ["Asha", "Ravi", "Meera", "John", "Kiran", "Priya", "Arjun", "Sneha", "Vikram", "Ananya",
         "Rahul", "Divya", "Karan", "Pooja", "Amit", "Neha", "Suresh", "Lakshmi", "Farhan", "Riya"]
LAST = ["Sharma", "Iyer", "Reddy", "Das", "Patel", "Singh", "Nair", "Gupta", "Khan", "Mehta",
        "Rao", "Banerjee", "Joshi", "Menon", "Verma"]


def build_data():
    """Create every table as a pandas DataFrame. No database needed."""

    # ---- stores: 3 per region --------------------------------------------
    store_rows = []
    for region, cities in REGIONS.items():
        for city in cities[:3]:
            store_rows.append((len(store_rows) + 1, f"ShopKart {city}", city, region))
    stores = pd.DataFrame(store_rows, columns=["store_id", "store_name", "city", "region"])

    # ---- products: 8 per subcategory --------------------------------------
    product_rows = []
    for category, subs in CATALOG.items():
        for sub, (lo, hi) in subs.items():
            for i in range(1, 9):
                cost = round(float(rng.uniform(lo, hi)), 2)
                product_rows.append((len(product_rows) + 1, f"{sub} Item {i:02d}", sub, category, cost))
    products = pd.DataFrame(product_rows,
                            columns=["product_id", "product_name", "subcategory", "category", "unit_cost"])
    products["modified_at"] = datetime(2024, 12, 1)
    list_price = (products["unit_cost"] * products["category"].map(MARKUP)).round(2)
    popularity = rng.gamma(2.0, 1.0, len(products))
    popularity = popularity / popularity.sum()

    # ---- customers ---------------------------------------------------------
    region_names = list(REGIONS)
    cust_region = rng.choice(region_names, N_CUSTOMERS, p=[0.30, 0.28, 0.17, 0.25])
    customers = pd.DataFrame({
        "customer_id": np.arange(1, N_CUSTOMERS + 1),
        "name": [f"{rng.choice(FIRST)} {rng.choice(LAST)}" for _ in range(N_CUSTOMERS)],
        "region": cust_region,
    })
    customers["city"] = [rng.choice(REGIONS[r]) for r in customers["region"]]
    signup_offsets = rng.integers(0, (END - date(2023, 1, 1)).days - 30, N_CUSTOMERS)
    customers["signup_date"] = [date(2023, 1, 1) + timedelta(days=int(d)) for d in signup_offsets]
    customers["modified_at"] = [datetime.combine(d, datetime.min.time()) for d in customers["signup_date"]]
    customers = customers[["customer_id", "name", "city", "region", "signup_date", "modified_at"]]

    # ---- orders: growth, weekends and a festive peak (Oct-Nov) -----------
    days = pd.date_range(START, END, freq="D")
    t = np.arange(len(days)) / len(days)
    base = 45 * (1 + 0.35 * t)                                   # business grows ~35%
    weekend = np.where(days.dayofweek >= 5, 1.25, 1.0)
    festive = np.where(days.month.isin([10, 11]), 1.6, 1.0)
    daily_orders = rng.poisson(base * weekend * festive)

    order_dates = np.repeat(days.date, daily_orders)
    n_orders = len(order_dates)
    store_ids = stores["store_id"].to_numpy()
    orders = pd.DataFrame({
        "order_id": np.arange(100001, 100001 + n_orders),
        "customer_id": rng.integers(1, N_CUSTOMERS + 1, n_orders),
        "store_id": rng.choice(store_ids, n_orders),
        "order_date": order_dates,
    })
    age_days = np.array([(END - d).days for d in orders["order_date"]])
    status = np.where(rng.random(n_orders) < 0.03, "Cancelled",
             np.where(rng.random(n_orders) < 0.02, "Returned", "Delivered"))
    status = np.where((age_days <= 3) & (status == "Delivered"),
                      np.where(age_days <= 1, "Processing", "Shipped"), status)
    orders["status"] = status
    ship_lag = rng.integers(1, 6, n_orders)
    orders["ship_date"] = [None if s in ("Processing", "Cancelled") else d + timedelta(days=int(l))
                           for d, s, l in zip(orders["order_date"], orders["status"], ship_lag)]
    orders["modified_at"] = [datetime.combine(sd or d, datetime.min.time()) + timedelta(hours=int(h))
                             for d, sd, h in zip(orders["order_date"], orders["ship_date"],
                                                 rng.integers(8, 20, n_orders))]
    orders = orders[["order_id", "customer_id", "store_id", "order_date", "ship_date", "status", "modified_at"]]

    # ---- order lines: 1-5 products per order --------------------------------
    lines_per_order = rng.integers(1, 6, n_orders)
    n_lines = int(lines_per_order.sum())
    line_order_idx = np.repeat(np.arange(n_orders), lines_per_order)
    product_idx = rng.choice(len(products), n_lines, p=popularity)
    is_grocery = (products["category"].to_numpy()[product_idx] == "Grocery")
    quantity = np.where(is_grocery, rng.integers(1, 6, n_lines), rng.integers(1, 3, n_lines))
    line_month = pd.to_datetime(orders["order_date"].to_numpy()[line_order_idx]).month
    festive_line = np.isin(line_month, [10, 11])
    discount = np.where(festive_line,
                        rng.choice([0.00, 0.05, 0.10, 0.20], n_lines, p=[0.30, 0.30, 0.25, 0.15]),
                        rng.choice([0.00, 0.05, 0.10, 0.20], n_lines, p=[0.60, 0.25, 0.10, 0.05]))
    order_lines = pd.DataFrame({
        "order_line_id": np.arange(1, n_lines + 1),
        "order_id": orders["order_id"].to_numpy()[line_order_idx],
        "product_id": products["product_id"].to_numpy()[product_idx],
        "quantity": quantity,
        "unit_price": list_price.to_numpy()[product_idx],
        "discount": discount,
        "modified_at": orders["modified_at"].to_numpy()[line_order_idx],
    })

    # ---- targets: per store per month, set around actual sales -------------
    sales = order_lines.merge(orders[["order_id", "store_id", "order_date", "status"]], on="order_id")
    sales = sales[sales["status"] != "Cancelled"]
    sales["revenue"] = sales["quantity"] * sales["unit_price"] * (1 - sales["discount"])
    sales["month_start"] = pd.to_datetime(sales["order_date"]).dt.to_period("M").dt.to_timestamp().dt.date
    monthly = sales.groupby(["store_id", "month_start"], as_index=False)["revenue"].sum()
    # The last month is only partly over: scale its sales up to a full month
    last_month = date(END.year, END.month, 1)
    days_in_month = pd.Period(last_month, "M").days_in_month
    is_last = monthly["month_start"] == last_month
    monthly.loc[is_last, "revenue"] *= days_in_month / END.day
    stretch = rng.uniform(0.92, 1.12, len(monthly))   # some stores beat target, some miss
    targets = pd.DataFrame({
        "store_id": monthly["store_id"],
        "month_start": monthly["month_start"],
        "target_revenue": (monthly["revenue"] * stretch / 1000).round(0) * 1000,
    })

    return {
        "customers": customers,
        "products": products,
        "stores": stores,
        "orders": orders,
        "order_lines": order_lines,
        "targets": targets,
    }


def to_python(value):
    """Turn pandas and numpy values into plain Python ones the SQL driver understands."""
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return None
    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()
    if hasattr(value, "item"):          # numpy int64 / float64 -> int / float
        return value.item()
    return value


def load(tables):
    """Empty the SQL Server tables, then insert every DataFrame."""
    import pyodbc

    conn_str = (
        r"DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={SERVER};DATABASE={DATABASE};"
        r"Trusted_Connection=yes;TrustServerCertificate=yes;"
    )
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()
    cursor.fast_executemany = True   # sends rows in large batches instead of one by one

    # Delete children before parents (foreign keys), insert parents before children
    for name in ["targets", "order_lines", "orders", "customers", "products", "stores"]:
        cursor.execute(f"DELETE FROM {name}")
    conn.commit()

    for name in ["stores", "products", "customers", "orders", "order_lines", "targets"]:
        df = tables[name]
        cols = ", ".join(df.columns)
        marks = ", ".join("?" * len(df.columns))
        rows = [tuple(to_python(v) for v in row) for row in df.itertuples(index=False, name=None)]
        cursor.executemany(f"INSERT INTO {name} ({cols}) VALUES ({marks})", rows)
        conn.commit()
        print(f"{name:<12} {len(rows):>8,} rows loaded")

    conn.close()


if __name__ == "__main__":
    data = build_data()
    load(data)
    print("Done: ShopKartOLTP is ready.")