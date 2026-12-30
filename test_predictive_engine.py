import pandas as pd
import numpy as np
from predictive_engine import train_and_compare

rng = np.random.default_rng(42)

n = 1000

df = pd.DataFrame({
    "Advertising": rng.integers(1000, 50000, n),
    "Customers": rng.integers(50, 1000, n),
    "Discount": rng.integers(0, 30, n),
    "Region": rng.choice(
        ["Mumbai", "Pune", "Delhi", "Surat"], n
    )
})

df["Revenue"] = (
    2.5 * df["Advertising"]
    + 150 * df["Customers"]
    - 300 * df["Discount"]
    + rng.normal(0, 5000, n)
)

df.to_csv("sample_ml_sales.csv", index=False)

features = [
    "Advertising",
    "Customers",
    "Discount",
    "Region"
]

print("\nTraining started...\n")

model, report = train_and_compare(
    df,
    features,
    "Revenue",
    "regression"
)

print("\n===== MODEL COMPARISON =====")

for result in report["model_comparison"]:
    print(
        result["model"],
        "| Validation MAE:",
        round(result["cv_mean"], 2)
    )

print("\nBest Model:", report["best_model"])
print("Baseline MAE:", round(report["baseline_cv_score"], 2))
print("Beats Baseline:", report["beats_baseline"])

print("\n===== FINAL TEST RESULTS =====")

for key, value in report["test_metrics"].items():
    print(key, ":", value)

print("\nML TRAINING COMPLETED")
