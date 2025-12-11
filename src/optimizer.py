# src/optimizer.py
from pulp import LpProblem, LpVariable, lpSum, LpMinimize, LpStatus
import pandas as pd

def time_in_range(start_str, end_str, hour):
    """
    Check simple hour inclusion. start/end like '08:00'
    """
    s = int(start_str.split(":")[0])
    e = int(end_str.split(":")[0])
    # handle overnight not required here
    return s <= hour < e

def build_schedule(forecast_df, employees_df, capacity_per_employee=1):
    """
    forecast_df: DataFrame with 'datetime' and 'expected_requests' (24 rows)
    employees_df: DataFrame with employee_id, availability_start, availability_end, efficiency_score
    returns assignments dict: datetime -> list(employee_id)
    """
    hours = list(forecast_df["datetime"])
    emp_ids = employees_df["employee_id"].astype(str).tolist()

    prob = LpProblem("workforce_scheduling", LpMinimize)

    # binary decision x_e_i: employee e at hour index i
    x = LpVariable.dicts("x", (emp_ids, range(len(hours))), cat="Binary")

    # objective: prefer higher efficiency (minimize cost = sum (1-eff)*x)
    cost_terms = []
    eff_map = employees_df.set_index("employee_id")["efficiency_score"].to_dict()
    for e in emp_ids:
        eff = float(eff_map.get(e, 0.75))
        for i in range(len(hours)):
            cost_terms.append((1.0 - eff) * x[e][i])
    prob += lpSum(cost_terms)

    # demand constraints
    for i in range(len(hours)):
        required = float(forecast_df.iloc[i]["expected_requests"])
        prob += lpSum([x[e][i] for e in emp_ids]) * capacity_per_employee >= required

    # availability constraints
    for e in emp_ids:
        row = employees_df[employees_df["employee_id"]==e].iloc[0]
        start = row["availability_start"]
        end = row["availability_end"]
        for i,h in enumerate(hours):
            hh = h.hour
            if not time_in_range(start, end, hh):
                prob += x[e][i] == 0

    prob.solve()

    status = LpStatus[prob.status]
    assignments = {}
    for i,dt in enumerate(hours):
        assigned = [e for e in emp_ids if x[e][i].value() == 1]
        assignments[dt] = assigned

    return assignments, status
