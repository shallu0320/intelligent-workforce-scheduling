# src/scoring.py
import pandas as pd

def compute_efficiency_scores(df_employees):
    df = df_employees.copy()
    # normalize or clip existing efficiency score
    if "efficiency_score" in df.columns:
        df["efficiency_score"] = pd.to_numeric(df["efficiency_score"], errors="coerce").fillna(0.75)
        df["efficiency_score"] = df["efficiency_score"].clip(0,1)
    else:
        df["efficiency_score"] = 0.75
    return df
