#!/bin/bash
# Oracle solution for hr-offboarding-report task
# This must pass 100% of tests

python3 << 'PYTHON_SCRIPT'
import csv
import json
import os
from datetime import date, timedelta
from pathlib import Path

OUTPUT_DIR = Path("/app/output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
(OUTPUT_DIR / "letters").mkdir(exist_ok=True)

# --- Load data ---
employees = []
with open("/app/data/employees.csv") as f:
    reader = csv.DictReader(f)
    for row in reader:
        row["annual_salary"] = float(row["annual_salary"])
        row["pto_balance_hours"] = float(row["pto_balance_hours"])
        employees.append(row)

with open("/app/data/benefits.json") as f:
    benefits = json.load(f)


def count_working_days(start: date, end: date) -> int:
    """Count Mon-Fri days from start to end, inclusive."""
    count = 0
    current = start
    while current <= end:
        if current.weekday() < 5:  # Mon=0 .. Fri=4
            count += 1
        current += timedelta(days=1)
    return count


def years_of_service(hire_date: date, end_date: date) -> int:
    """Years of service, rounded to nearest whole year (0.5 rounds up)."""
    delta_days = (end_date - hire_date).days
    exact_years = delta_days / 365.25
    return round(exact_years)


# --- Process each employee ---
results = []
for emp in employees:
    eid = emp["employee_id"]
    salary = emp["annual_salary"]
    last_day = date.fromisoformat(emp["last_working_day"])
    hire = date.fromisoformat(emp["hire_date"])
    term_type = emp["termination_type"]
    pto_hours = emp["pto_balance_hours"]

    # Prorated salary: from 1st of the month to last_working_day
    period_start = last_day.replace(day=1)
    working_days = count_working_days(period_start, last_day)
    daily_rate = salary / 260
    prorated_salary = round(daily_rate * working_days, 2)

    # PTO payout
    hourly_rate = salary / 2080
    pto_payout = round(pto_hours * hourly_rate, 2)

    # Severance
    yos = years_of_service(hire, last_day)
    weekly_rate = salary / 52
    if term_type == "involuntary":
        weeks = 2 * yos
        weeks = max(weeks, 2)
        weeks = min(weeks, 26)
        severance = round(weekly_rate * weeks, 2)
    elif term_type == "layoff":
        weeks = 3 * yos
        weeks = max(weeks, 4)
        weeks = min(weeks, 52)
        severance = round(weekly_rate * weeks, 2)
    else:  # voluntary_resignation, retirement
        severance = 0.0

    total_final_pay = round(prorated_salary + pto_payout + severance, 2)

    # COBRA
    b = benefits[eid]
    monthly_cobra = (
        b["monthly_employer_contribution"]
        + b["dental_employer_contribution"]
        + b["vision_employer_contribution"]
    )
    total_cobra = round(monthly_cobra * 18, 2)

    record = {
        "employee_id": eid,
        "full_name": f"{emp['first_name']} {emp['last_name']}",
        "department": emp["department"],
        "termination_type": term_type,
        "last_working_day": emp["last_working_day"],
        "final_pay_breakdown": {
            "prorated_salary": prorated_salary,
            "pto_payout": pto_payout,
            "severance": severance,
            "total_final_pay": total_final_pay,
        },
        "cobra": {
            "monthly_cost": monthly_cobra,
            "eligibility_months": 18,
            "total_potential_cost": total_cobra,
        },
        "checklist_status": {
            "it_access_revoked": False,
            "equipment_returned": False,
            "exit_interview_scheduled": False,
            "final_pay_processed": False,
        },
    }
    results.append(record)

    # --- Generate notification letter ---
    term_display = {
        "voluntary_resignation": "Voluntary Resignation",
        "involuntary": "Involuntary Termination",
        "layoff": "Layoff (Reduction in Force)",
        "retirement": "Retirement",
    }
    letter = f"""# Separation Notice

**Date:** 2026-03-24

**To:** {emp['first_name']} {emp['last_name']}
**Employee ID:** {eid}
**Department:** {emp['department']}

---

Dear {emp['first_name']},

This letter confirms the details of your separation from **TechCorp Inc.**
effective **{emp['last_working_day']}**.

**Separation Type:** {term_display.get(term_type, term_type)}

## Final Compensation

| Component        | Amount       |
|------------------|-------------|
| Prorated Salary  | ${prorated_salary:,.2f} |
| PTO Payout ({pto_hours:.0f} hours) | ${pto_payout:,.2f} |
| Severance        | ${severance:,.2f} |
| **Total Final Pay** | **${total_final_pay:,.2f}** |

Your final payment will be processed within 3 business days of your last
working day and deposited to your account on file.

## Benefits Continuation (COBRA)

You are eligible for up to **18 months** of continued health benefits
coverage under COBRA. Your estimated monthly cost will be **${monthly_cobra:,.2f}**.
You will receive detailed COBRA election information from our benefits
administrator within 14 days.

## Next Steps

- [ ] Return all company equipment to IT department
- [ ] Complete exit interview with HR
- [ ] Update your mailing address for tax documents (W-2)

If you have questions about your final compensation or benefits, please
contact HR at hr@techcorp.example.com.

Sincerely,
**Human Resources Department**
TechCorp Inc.
"""
    with open(OUTPUT_DIR / "letters" / f"{eid}.md", "w") as f:
        f.write(letter)


# --- Build summary ---
total_final_pay_liability = sum(r["final_pay_breakdown"]["total_final_pay"] for r in results)
total_cobra_liability = sum(r["cobra"]["total_potential_cost"] for r in results)

by_department = {}
dept_tenures = {}
for r, emp in zip(results, employees):
    dept = r["department"]
    cost = r["final_pay_breakdown"]["total_final_pay"]
    if dept not in by_department:
        by_department[dept] = {"count": 0, "total_cost": 0.0}
        dept_tenures[dept] = []
    by_department[dept]["count"] += 1
    by_department[dept]["total_cost"] = round(by_department[dept]["total_cost"] + cost, 2)

    hire = date.fromisoformat(emp["hire_date"])
    last = date.fromisoformat(emp["last_working_day"])
    tenure_years = round((last - hire).days / 365.25, 1)
    dept_tenures[dept].append(tenure_years)

by_termination_type = {}
for r in results:
    tt = r["termination_type"]
    cost = r["final_pay_breakdown"]["total_final_pay"]
    if tt not in by_termination_type:
        by_termination_type[tt] = {"count": 0, "total_cost": 0.0}
    by_termination_type[tt]["count"] += 1
    by_termination_type[tt]["total_cost"] = round(by_termination_type[tt]["total_cost"] + cost, 2)

output = {
    "employees": results,
    "summary": {
        "total_employees": len(results),
        "total_final_pay_liability": round(total_final_pay_liability, 2),
        "total_cobra_liability": round(total_cobra_liability, 2),
        "by_department": by_department,
        "by_termination_type": by_termination_type,
    },
}

with open(OUTPUT_DIR / "offboarding_summary.json", "w") as f:
    json.dump(output, f, indent=2)


# --- Department summary CSV ---
with open(OUTPUT_DIR / "department_summary.csv", "w", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "department", "headcount_reduction", "total_final_pay",
            "total_cobra_cost", "avg_tenure_years",
        ],
    )
    writer.writeheader()
    for dept in sorted(by_department.keys()):
        cobra_sum = sum(
            r["cobra"]["total_potential_cost"]
            for r in results
            if r["department"] == dept
        )
        avg_tenure = round(
            sum(dept_tenures[dept]) / len(dept_tenures[dept]), 1
        )
        writer.writerow({
            "department": dept,
            "headcount_reduction": by_department[dept]["count"],
            "total_final_pay": by_department[dept]["total_cost"],
            "total_cobra_cost": cobra_sum,
            "avg_tenure_years": avg_tenure,
        })

print("Oracle solution complete. Output written to /app/output/")
PYTHON_SCRIPT
