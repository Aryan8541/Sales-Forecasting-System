import pandas as pd
import numpy as np 
from pathlib import Path

#make product reproducable
np.random.seed(42)

BASE_DIR = Path (__file__).resolve().parent
OUTPUT_FILE = BASE_DIR / "sample-data.csv"

Products = {
    "P101": {
        "name": "Laptop",
        "price": 50000,
        "category": "Electronics",
        "base_sales": 50
    },

    "P102": {
        "name": "Smartphone",
        "price": 35000,
        "category": "Electronics",
        "base_sales": 10
    },

    "P103": {
        "name": "Headphones",
        "price": 2000,
        "category": "Accessories",
        "base_sales": 5
    }

}
dates = pd.date_range(
    start = "2023-01-01",
    end = "2023-12-31",
    freq = "D"
)
records = []

for products_id, details in Products.items():
    for date in dates:
        seasonal_factor = 1 + 0.25 * np.sin(
            2 * np.pi * (date.month - 1)/12
        )

        days_elapsed = (date - dates[0]).days
        growth_factor = 1 + (days_elapsed / 730) * 0.15

        weekend_factor = 1.5 if date.weekday() >= 5 else 1.0

        promotion = np.random.choice([0, 1], p=[0.85, 0.15])
        promotion_factor = 1.30 if promotion == 1 else 1.0

        
        expected_sales = (
            details["base_sales"]
            * seasonal_factor
            * growth_factor
            * weekend_factor
            * promotion_factor
        )

        
        quantity_sold = max(
            0,
            int(round(np.random.normal(expected_sales, 2)))
        )

        inventory_level = np.random.randint(40, 201)
        lead_time = np.random.randint(4, 15)

        records.append({
            "date": date,
            "product_id": products_id,
            "product_name": details["name"],
            "category": details["category"],
            "quantity_sold": quantity_sold,
            "unit_price": details["price"],
            "inventory_level": inventory_level,
            "supplier_lead_time_days": lead_time,
            "promotion": promotion
        })

df = pd.DataFrame(records)


df.loc[[10, 100], "inventory_level"] = np.nan


df = pd.concat([df, df.iloc[[5, 50]]], ignore_index=True)


df.to_csv(OUTPUT_FILE, index=False)

print("Sample sales dataset created successfully!")
print("Dataset location:", OUTPUT_FILE)
print("Total records:", len(df))
print(df.head())