"""Data access tools for the agent."""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional


class DataTools:
    """Tools for the agent to access data."""

    def __init__(
        self,
        inbox_dir: str = "inbox",
        data_dir: str = "data",
    ):
        """Initialize data tools.

        Args:
            inbox_dir: Directory containing claims
            data_dir: Directory containing policy and reference data
        """
        self.inbox_dir = Path(inbox_dir)
        self.data_dir = Path(data_dir)

    def read_claim(self, claim_id: str) -> str:
        """Read a claim from inbox.

        Tool description: Retrieve full details of a specific claim by ID.
        Used to get the employee, amount, vendor, and description.

        Args:
            claim_id: The claim identifier (e.g., CLM-2024-12-ABC123)

        Returns:
            JSON string of claim data or error message
        """
        try:
            claim_path = self.inbox_dir / f"{claim_id}.json"
            if not claim_path.exists():
                return f"ERROR: Claim {claim_id} not found in inbox"

            with open(claim_path, "r") as f:
                claim = json.load(f)
            return json.dumps(claim, indent=2)
        except Exception as e:
            return f"ERROR reading claim: {str(e)}"

    def lookup_employee(self, employee_name: str) -> str:
        """Look up an employee by name.

        Tool description: Find an employee's information including grade, manager,
        monthly spending cap, current month spending, and any pre-approvals.

        Args:
            employee_name: Full name of employee

        Returns:
            JSON string of employee data or error message
        """
        try:
            employees_path = self.data_dir / "employees.json"
            with open(employees_path, "r") as f:
                data = json.load(f)

            # Case-insensitive search
            for emp in data.get("employees", []):
                if emp["name"].lower() == employee_name.lower():
                    return json.dumps(emp, indent=2)

            return f"ERROR: Employee '{employee_name}' not found in directory"
        except Exception as e:
            return f"ERROR looking up employee: {str(e)}"

    def lookup_past_claims(self, employee_id: str) -> str:
        """Look up past claims by an employee.

        Tool description: Get list of claims already reviewed and processed
        for this employee. Used to check for duplicates and spending patterns.

        Args:
            employee_id: The employee ID (e.g., EMP001)

        Returns:
            JSON string of past claims or error message
        """
        try:
            past_claims_path = self.data_dir / "past_claims.json"
            with open(past_claims_path, "r") as f:
                data = json.load(f)

            # Filter to this employee
            claims = [
                c for c in data.get("past_claims", [])
                if c.get("employee_id") == employee_id
            ]

            return json.dumps(claims, indent=2)
        except Exception as e:
            return f"ERROR looking up past claims: {str(e)}"

    def lookup_policy_article(self, category: str) -> str:
        """Look up policy article for a category.

        Tool description: Get the full policy rules for a specific expense category
        (Meals, Travel, Equipment, Professional Development, etc.).

        Args:
            category: Expense category name

        Returns:
            Text of the policy article or error message
        """
        try:
            # Map category names to KB file names
            category_map = {
                "meals": "meals.md",
                "travel": "travel.md",
                "equipment": "equipment.md",
                "professional development": "professional_development.md",
                "prohibited": "prohibited_items.md",
                "currency": "currency.md",
            }

            # Try exact match first, then case-insensitive
            kb_file = None
            for key, value in category_map.items():
                if key.lower() == category.lower():
                    kb_file = value
                    break

            if not kb_file:
                # Try to guess from partial match
                for key, value in category_map.items():
                    if key in category.lower() or category.lower() in key:
                        kb_file = value
                        break

            if not kb_file:
                return f"ERROR: No policy article found for category '{category}'"

            kb_path = self.data_dir / "kb" / kb_file
            if not kb_path.exists():
                return f"ERROR: Policy file not found: {kb_file}"

            with open(kb_path, "r") as f:
                content = f.read()
            return content
        except Exception as e:
            return f"ERROR looking up policy: {str(e)}"

    def check_fx_rate(self, currency: str) -> str:
        """Get exchange rate for a currency.

        Tool description: Get the current exchange rate from the given currency
        to USD. Use this to convert foreign expenses to home currency.

        Args:
            currency: Currency code (e.g., EUR, GBP, JPY)

        Returns:
            JSON with rate and conversion info or error message
        """
        try:
            fx_path = self.data_dir / "fx_rates.json"
            with open(fx_path, "r") as f:
                data = json.load(f)

            rate = data["rates"].get(currency.upper())
            if rate is None:
                available = ", ".join(data["rates"].keys())
                return f"ERROR: Currency {currency} not supported. Available: {available}"

            return json.dumps({
                "currency": currency.upper(),
                "rate": rate,
                "base": data["base_currency"],
                "note": "Multiply amount in foreign currency by this rate to get USD",
            }, indent=2)
        except Exception as e:
            return f"ERROR checking FX rate: {str(e)}"

    def verify_preapproval(self, pa_number: str, employee_id: str) -> str:
        """Verify a pre-approval number.

        Tool description: Check if a pre-approval number is valid for the employee,
        what amount it covers, and what category it applies to.

        Args:
            pa_number: Pre-approval number (e.g., PA-2024-12-00001)
            employee_id: Employee ID (e.g., EMP001)

        Returns:
            JSON with pre-approval details or error message
        """
        try:
            employees_path = self.data_dir / "employees.json"
            with open(employees_path, "r") as f:
                data = json.load(f)

            # Find employee
            employee = None
            for emp in data.get("employees", []):
                if emp["employee_id"] == employee_id:
                    employee = emp
                    break

            if not employee:
                return f"ERROR: Employee {employee_id} not found"

            # Find pre-approval
            for pa in employee.get("pre_approvals", []):
                if pa["pa_number"] == pa_number:
                    return json.dumps(pa, indent=2)

            return f"ERROR: Pre-approval {pa_number} not found for employee {employee_id}"
        except Exception as e:
            return f"ERROR verifying pre-approval: {str(e)}"

    def get_all_employees(self) -> str:
        """Get list of all employees (for validation).

        Tool description: Get list of all employees in the directory.
        Useful for validating if an employee name exists.

        Returns:
            JSON list of employees or error message
        """
        try:
            employees_path = self.data_dir / "employees.json"
            with open(employees_path, "r") as f:
                data = json.load(f)

            # Return just names and IDs for quick lookup
            simplified = [
                {
                    "employee_id": emp["employee_id"],
                    "name": emp["name"],
                    "grade": emp["grade"],
                }
                for emp in data.get("employees", [])
            ]
            return json.dumps(simplified, indent=2)
        except Exception as e:
            return f"ERROR getting employees: {str(e)}"

    def read_expense_policy(self) -> str:
        """Read the main expense policy.

        Tool description: Get the full expense policy including decision types,
        order of checks, hard stops, and decision requirements.

        Returns:
            Text of the policy or error message
        """
        try:
            policy_path = self.data_dir / "expense_policy.md"
            if not policy_path.exists():
                return "ERROR: Expense policy not found"

            with open(policy_path, "r") as f:
                content = f.read()
            return content
        except Exception as e:
            return f"ERROR reading policy: {str(e)}"
