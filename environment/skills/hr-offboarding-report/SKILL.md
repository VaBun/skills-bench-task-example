---
name: hr-offboarding-report
description: >
  Generates compliant employee offboarding report packages including final pay
  calculations, COBRA benefit estimates, and notification letters. Use when asked
  to "process offboarding", "calculate final pay", "generate termination report",
  "create offboarding package", or "prepare separation documents".
---

# HR Offboarding Report Generator

## When to Use

Use this skill when you need to process employee terminations and generate
the associated financial and compliance documents. This covers voluntary
resignations, involuntary terminations, layoffs, and retirements.

## Core Calculation Rules

### Final Pay Components

**Prorated salary**: Calculate based on working days in the final pay period.
```
prorated_salary = (annual_salary / 260) × working_days_in_final_period
```
Use 260 working days per year (52 weeks × 5 days). The final period runs
from the first of the month through the last working day (inclusive).

**PTO payout**: All accrued, unused PTO is paid at termination.
```
pto_payout = pto_balance_hours × (annual_salary / 2080)
```
Use 2080 hours per year (52 weeks × 40 hours).

**Severance**: Depends on termination type and tenure.

| Termination Type     | Severance Formula                              |
|----------------------|------------------------------------------------|
| voluntary_resignation| 0 (no severance)                               |
| involuntary          | 2 weeks base pay per year of service (rounded) |
| layoff               | 3 weeks base pay per year of service (rounded) |
| retirement           | 0 (no severance, but full PTO payout applies)  |

"Weeks of base pay" = `annual_salary / 52`. Years of service are rounded
to the nearest whole year (0.5 rounds up).

### COBRA Benefit Continuation

Employees are eligible for 18 months of COBRA continuation coverage.
Monthly cost = the employer's monthly contribution to the employee's
benefits (from benefits data). Total potential COBRA liability is
`monthly_employer_contribution × 18`.

## Step-by-Step Process

### Step 1: Load and validate input data
Read employees.csv, benefits.json, and company_policy.md. Verify that
every employee in the CSV has a corresponding benefits record. Flag any
mismatches before proceeding.

### Step 2: Calculate final pay for each employee
Apply the formulas above. All monetary values should be rounded to
2 decimal places. Parse dates as YYYY-MM-DD format.

### Step 3: Generate the JSON summary report
Follow the exact schema specified in the task. Include per-employee
breakdowns AND the aggregate summary section with department and
termination-type rollups.

### Step 4: Generate notification letters
Use the template in [assets/report_template.md](assets/report_template.md).
One letter per employee. Include their specific dollar amounts.

### Step 5: Generate department summary CSV
Aggregate by department. Calculate average tenure in years (to 1 decimal).

### Step 6: Validate outputs
Run the validation script: `python scripts/validate_report.py /app/output/`
This checks schema compliance and arithmetic consistency.

For the full offboarding checklist and compliance requirements, see
[references/offboarding-checklist.md](references/offboarding-checklist.md).

## Common Pitfalls

- **Do not** use 365 days for prorated salary — use 260 working days
- **Do not** forget that voluntary resignations get zero severance but still get PTO payout
- **Do not** round intermediate calculations — only round the final dollar amounts
- Ensure `total_final_pay` = `prorated_salary + pto_payout + severance` exactly
- COBRA costs are a *liability estimate*, not part of final pay
