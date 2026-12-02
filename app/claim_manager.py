"""Claim intake and file management."""

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional


class ClaimManager:
    """Manages claim intake and storage."""

    def __init__(self, inbox_dir: str = "inbox"):
        """Initialize claim manager.
        
        Args:
            inbox_dir: Directory to store incoming claims
        """
        self.inbox_dir = Path(inbox_dir)
        self.inbox_dir.mkdir(exist_ok=True)

    def create_claim(
        self,
        employee_name: str,
        expense_date: str,
        category: str,
        vendor: str,
        amount: float,
        currency: str,
        receipt_attached: bool,
        description: str,
        pre_approval_number: Optional[str] = None,
    ) -> str:
        """Create a new claim and save it to inbox.

        Args:
            employee_name: Name of employee submitting claim
            expense_date: Date of expense (YYYY-MM-DD)
            category: Expense category
            vendor: Vendor/merchant name
            amount: Amount in original currency
            currency: Currency code (USD, EUR, etc.)
            receipt_attached: Whether receipt is attached
            description: Free-text description
            pre_approval_number: Optional pre-approval number

        Returns:
            claim_id: Unique claim identifier
        """
        # Generate unique claim ID
        claim_id = f"CLM-{datetime.now().strftime('%Y-%m-%d')}-{str(uuid.uuid4())[:8].upper()}"

        # Build claim object
        claim = {
            "claim_id": claim_id,
            "employee_name": employee_name,
            "expense_date": expense_date,
            "category": category,
            "vendor": vendor,
            "amount": amount,
            "currency": currency,
            "receipt_attached": receipt_attached,
            "pre_approval_number": pre_approval_number,
            "description": description,
            "submitted_date": datetime.now().isoformat(),
            "status": "pending",
        }

        # Save to inbox
        claim_path = self.inbox_dir / f"{claim_id}.json"
        with open(claim_path, "w") as f:
            json.dump(claim, f, indent=2)

        return claim_id

    def get_claim(self, claim_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a claim by ID.

        Args:
            claim_id: The claim identifier

        Returns:
            Claim dict or None if not found
        """
        claim_path = self.inbox_dir / f"{claim_id}.json"
        if not claim_path.exists():
            return None

        with open(claim_path, "r") as f:
            return json.load(f)

    def list_pending_claims(self) -> list[str]:
        """List all pending claim IDs.

        Returns:
            List of claim IDs in inbox
        """
        claim_ids = []
        for claim_file in self.inbox_dir.glob("CLM-*.json"):
            claim_ids.append(claim_file.stem)
        return sorted(claim_ids)

    def mark_reviewed(self, claim_id: str) -> None:
        """Mark a claim as reviewed.

        Args:
            claim_id: The claim identifier
        """
        claim = self.get_claim(claim_id)
        if claim:
            claim["status"] = "reviewed"
            claim_path = self.inbox_dir / f"{claim_id}.json"
            with open(claim_path, "w") as f:
                json.dump(claim, f, indent=2)
