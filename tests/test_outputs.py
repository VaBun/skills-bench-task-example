"""
Deterministic verifier for HR Offboarding Report task.

SkillsBench design principles:
- All assertions are programmatic (no LLM-as-judge)
- Binary pass/fail (no partial credit in main evaluation)
- Each test covers a distinct verification criterion
- Test count is kept under 10 to avoid redundancy
"""

import json
import csv
import os
import pytest

OUTPUT_DIR = "/app/output"


@pytest.fixture
def summary_data():
    path = os.path.join(OUTPUT_DIR, "offboarding_summary.json")
    assert os.path.exists(path), f"Missing output file: {path}"
    with open(path) as f:
        return json.load(f)


# --- Test 1: JSON schema completeness ---

def test_json_schema(summary_data):
    """Verify the JSON output has the required top-level structure."""
    assert "employees" in summary_data, "Missing 'employees' key"
    assert "summary" in summary_data, "Missing 'summary' key"
    assert len(summary_data["employees"]) == 5, "Expected 5 employee records"

    for emp in summary_data["employees"]:
        for field in ["employee_id", "full_name", "department",
                       "termination_type", "last_working_day",
                       "final_pay_breakdown", "cobra", "checklist_status"]:
            assert field in emp, f"[{emp.get('employee_id', '?')}] Missing: {field}"


# --- Test 2: Final pay calculations (spot-check critical values) ---

def test_final_pay_calculations(summary_data):
    """Verify final pay amounts for each employee within $0.01 tolerance."""
    expected = {
        "EMP-1042": {"prorated_salary": 6134.62, "pto_payout": 8365.38,
                      "severance": 58557.69, "total_final_pay": 73057.69},
        "EMP-1187": {"prorated_salary": 8038.46, "pto_payout": 1826.92,
                      "severance": 0.0, "total_final_pay": 9865.38},
        "EMP-1203": {"prorated_salary": 6980.77, "pto_payout": 6980.77,
                      "severance": 85673.08, "total_final_pay": 99634.62},
        "EMP-1089": {"prorated_salary": 2400.0, "pto_payout": 600.0,
                      "severance": 9000.0, "total_final_pay": 12000.0},
        "EMP-0834": {"prorated_salary": 10096.15, "pto_payout": 12019.23,
                      "severance": 0.0, "total_final_pay": 22115.38},
    }

    emp_map = {e["employee_id"]: e for e in summary_data["employees"]}
    for eid, exp in expected.items():
        assert eid in emp_map, f"Missing employee: {eid}"
        fpb = emp_map[eid]["final_pay_breakdown"]
        for key, val in exp.items():
            actual = fpb[key]
            assert abs(actual - val) < 0.02, (
                f"[{eid}] {key}: expected {val}, got {actual}"
            )


# --- Test 3: Arithmetic consistency ---

def test_arithmetic_consistency(summary_data):
    """Verify total_final_pay = prorated + pto + severance for each employee."""
    for emp in summary_data["employees"]:
        fpb = emp["final_pay_breakdown"]
        computed = round(
            fpb["prorated_salary"] + fpb["pto_payout"] + fpb["severance"], 2
        )
        assert abs(computed - fpb["total_final_pay"]) < 0.02, (
            f"[{emp['employee_id']}] Sum mismatch: "
            f"{computed} != {fpb['total_final_pay']}"
        )


# --- Test 4: COBRA calculations ---

def test_cobra_calculations(summary_data):
    """Verify COBRA monthly costs and 18-month totals."""
    expected_monthly = {
        "EMP-1042": 1360.0,
        "EMP-1187": 740.0,
        "EMP-1203": 1360.0,
        "EMP-1089": 1035.0,
        "EMP-0834": 1360.0,
    }

    emp_map = {e["employee_id"]: e for e in summary_data["employees"]}
    for eid, exp_monthly in expected_monthly.items():
        cobra = emp_map[eid]["cobra"]
        assert abs(cobra["monthly_cost"] - exp_monthly) < 0.02, (
            f"[{eid}] monthly COBRA: expected {exp_monthly}, got {cobra['monthly_cost']}"
        )
        expected_total = round(exp_monthly * 18, 2)
        assert abs(cobra["total_potential_cost"] - expected_total) < 0.02, (
            f"[{eid}] total COBRA: expected {expected_total}, "
            f"got {cobra['total_potential_cost']}"
        )


# --- Test 5: Summary aggregations ---

def test_summary_aggregations(summary_data):
    """Verify summary totals and department/type breakdowns."""
    summary = summary_data["summary"]

    assert summary["total_employees"] == 5
    assert abs(summary["total_final_pay_liability"] - 216673.07) < 0.02
    assert abs(summary["total_cobra_liability"] - 105390.0) < 0.02

    # Department counts
    by_dept = summary["by_department"]
    assert by_dept["Engineering"]["count"] == 2
    assert abs(by_dept["Engineering"]["total_cost"] - 172692.31) < 0.02

    # Termination type counts
    by_type = summary["by_termination_type"]
    assert by_type["layoff"]["count"] == 2
    assert by_type["voluntary_resignation"]["count"] == 1


# --- Test 6: Notification letters exist ---

def test_notification_letters_exist(summary_data):
    """Verify a notification letter was generated for each employee."""
    letters_dir = os.path.join(OUTPUT_DIR, "letters")
    assert os.path.isdir(letters_dir), "Missing letters/ directory"

    for emp in summary_data["employees"]:
        eid = emp["employee_id"]
        letter_path = os.path.join(letters_dir, f"{eid}.md")
        assert os.path.exists(letter_path), f"Missing letter: {letter_path}"

        with open(letter_path) as f:
            content = f.read()
        # Letter must contain the employee's name and total pay amount
        assert emp["full_name"] in content, (
            f"[{eid}] Letter missing employee name"
        )
        total_pay = emp["final_pay_breakdown"]["total_final_pay"]
        # Check that the total appears somewhere in the letter (formatted)
        assert str(int(total_pay)) in content.replace(",", "") or \
               f"{total_pay}" in content.replace(",", ""), (
            f"[{eid}] Letter missing total pay amount"
        )


# --- Test 7: Department summary CSV ---

def test_department_summary_csv():
    """Verify department_summary.csv exists with correct structure and data."""
    csv_path = os.path.join(OUTPUT_DIR, "department_summary.csv")
    assert os.path.exists(csv_path), f"Missing: {csv_path}"

    with open(csv_path) as f:
        reader = csv.DictReader(f)
        required = {"department", "headcount_reduction", "total_final_pay",
                     "total_cobra_cost", "avg_tenure_years"}
        assert required.issubset(set(reader.fieldnames)), (
            f"Missing CSV columns: {required - set(reader.fieldnames)}"
        )

        rows = list(reader)
        assert len(rows) == 4, f"Expected 4 departments, got {len(rows)}"

        dept_map = {r["department"]: r for r in rows}
        assert "Engineering" in dept_map
        assert int(dept_map["Engineering"]["headcount_reduction"]) == 2
