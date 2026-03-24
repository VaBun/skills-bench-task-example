Process the employee offboarding data and generate a compliant offboarding report package.

1. Read the employee records from `/app/data/employees.csv` and benefits data from `/app/data/benefits.json`
2. Read company offboarding policy from `/app/data/company_policy.md`
3. For each employee being offboarded, calculate:
   - Final pay including prorated salary through their last working day
   - Accrued but unused PTO payout (PTO is paid out at termination per company policy)
   - Severance amount based on tenure and termination type
   - COBRA benefit continuation cost (monthly employer contribution × 18 months eligibility)
4. Generate a JSON summary report at `/app/output/offboarding_summary.json` with the following structure for each employee:
   ```
   {
     "employees": [
       {
         "employee_id": "...",
         "full_name": "...",
         "department": "...",
         "termination_type": "...",
         "last_working_day": "...",
         "final_pay_breakdown": {
           "prorated_salary": ...,
           "pto_payout": ...,
           "severance": ...,
           "total_final_pay": ...
         },
         "cobra": {
           "monthly_cost": ...,
           "eligibility_months": 18,
           "total_potential_cost": ...
         },
         "checklist_status": {
           "it_access_revoked": false,
           "equipment_returned": false,
           "exit_interview_scheduled": false,
           "final_pay_processed": false
         }
       }
     ],
     "summary": {
       "total_employees": ...,
       "total_final_pay_liability": ...,
       "total_cobra_liability": ...,
       "by_department": {
         "<dept_name>": {"count": ..., "total_cost": ...}
       },
       "by_termination_type": {
         "<type>": {"count": ..., "total_cost": ...}
       }
     }
   }
   ```
5. Generate individual notification letters at `/app/output/letters/<employee_id>.md` for each employee, including their specific final pay details and COBRA information
6. Generate a department-level summary CSV at `/app/output/department_summary.csv` with columns: department, headcount_reduction, total_final_pay, total_cobra_cost, avg_tenure_years
