#!/usr/bin/env python3
"""Validate offboarding report output for schema compliance and arithmetic consistency."""

import json
import sys
import os
import csv


def validate(output_dir: str) -> list[str]:
    errors = []

    # Check summary JSON exists
    summary_path = os.path.join(output_dir, "offboarding_summary.json")
    if not os.path.exists(summary_path):
        errors.append(f"Missing: {summary_path}")
        return errors

    with open(summary_path) as f:
        data = json.load(f)

    # Check top-level structure
    for key in ["employees", "summary"]:
        if key not in data:
            errors.append(f"Missing top-level key: {key}")

    if "employees" not in data:
        return errors

    # Validate each employee record
    for emp in data["employees"]:
        eid = emp.get("employee_id", "UNKNOWN")

        # Check required fields
        for field in ["employee_id", "full_name", "department", "termination_type",
                       "last_working_day", "final_pay_breakdown", "cobra", "checklist_status"]:
            if field not in emp:
                errors.append(f"[{eid}] Missing field: {field}")

        # Validate arithmetic consistency
        if "final_pay_breakdown" in emp:
            fpb = emp["final_pay_breakdown"]
            expected_total = round(
                fpb.get("prorated_salary", 0)
                + fpb.get("pto_payout", 0)
                + fpb.get("severance", 0),
                2
            )
            actual_total = fpb.get("total_final_pay", 0)
            if abs(expected_total - actual_total) > 0.01:
                errors.append(
                    f"[{eid}] total_final_pay mismatch: "
                    f"expected {expected_total}, got {actual_total}"
                )

        # Validate COBRA
        if "cobra" in emp:
            cobra = emp["cobra"]
            expected_cobra = round(cobra.get("monthly_cost", 0) * 18, 2)
            actual_cobra = cobra.get("total_potential_cost", 0)
            if abs(expected_cobra - actual_cobra) > 0.01:
                errors.append(
                    f"[{eid}] COBRA total mismatch: "
                    f"expected {expected_cobra}, got {actual_cobra}"
                )

    # Check letters directory
    letters_dir = os.path.join(output_dir, "letters")
    if not os.path.isdir(letters_dir):
        errors.append(f"Missing directory: {letters_dir}")
    else:
        for emp in data["employees"]:
            eid = emp.get("employee_id", "")
            letter_path = os.path.join(letters_dir, f"{eid}.md")
            if not os.path.exists(letter_path):
                errors.append(f"Missing letter: {letter_path}")

    # Check department summary CSV
    dept_csv = os.path.join(output_dir, "department_summary.csv")
    if not os.path.exists(dept_csv):
        errors.append(f"Missing: {dept_csv}")
    else:
        with open(dept_csv) as f:
            reader = csv.DictReader(f)
            required_cols = {"department", "headcount_reduction", "total_final_pay",
                             "total_cobra_cost", "avg_tenure_years"}
            if not required_cols.issubset(set(reader.fieldnames or [])):
                missing = required_cols - set(reader.fieldnames or [])
                errors.append(f"department_summary.csv missing columns: {missing}")

    return errors


if __name__ == "__main__":
    output_dir = sys.argv[1] if len(sys.argv) > 1 else "/app/output"
    errors = validate(output_dir)
    if errors:
        print("VALIDATION FAILED:")
        for e in errors:
            print(f"  ✗ {e}")
        sys.exit(1)
    else:
        print("✓ All validations passed")
        sys.exit(0)
