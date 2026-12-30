import pandas as pd
import numpy as np
from predictive_engine import train_and_compare

rng = np.random.default_rng(42)
n = 1000

df = pd.DataFrame({
    "Monthly_Spending": rng.integers(500, 10000, n),
    "Complaints": rng.integers(0, 10, n),
    "Tenure": rng.integers(1, 60, n),
    "Plan": rng.choice(
        ["Basic", "Standard", "Premium"], n
    )
})

risk = (
    df["Complaints"] * 2
    - df["Tenure"] * 0.15
    + rng.normal(0, 3, n)
)

df["Churn"] = np.where(risk > 5, "Yes", "No")

df.to_csv("sample_ml_churn.csv", index=False)

model, report = train_and_compare(
    df,
    ["Monthly_Spending", "Complaints", "Tenure", "Plan"],
    "Churn",
    "classification"
)

print("\n===== MODEL COMPARISON =====")

for result in report["model_comparison"]:
    print(
        result["model"],
        "| F1:", round(result["cv_mean"], 4)
    )

print("\nBest Model:", report["best_model"])
print("Beats Baseline:", report["beats_baseline"])

print("\n===== FINAL TEST RESULTS =====")

for key, value in report["test_metrics"].items():
    print(key, ":", value)

print("\nCLASSIFICATION TRAINING COMPLETED")
