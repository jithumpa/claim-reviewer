"""Decision formatting and output."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional


class DecisionWriter:
    """Formats and saves claim decisions to outbox."""

    def __init__(self, outbox_dir: str = "outbox"):
        """Initialize decision writer.

        Args:
            outbox_dir: Directory to store reviewed decisions
        """
        self.outbox_dir = Path(outbox_dir)
        self.outbox_dir.mkdir(exist_ok=True)

    def save_decision(
        self,
        claim_id: str,
        decision: Dict[str, Any],
        claim_data: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Save a decision to outbox.

        Args:
            claim_id: The claim identifier
            decision: Decision object with 7 fields
            claim_data: Optional original claim for reference

        Returns:
            Path to saved decision file
        """
        # Validate decision has all 7 fields
        if not self._validate_decision(decision):
            raise ValueError("Decision missing required fields")

        # Build output object
        output = {
            "claim_id": claim_id,
            "original_claim": claim_data,
            "decision": decision,
            "reviewed_at": datetime.now().isoformat(),
        }

        # Save to outbox
        decision_path = self.outbox_dir / f"{claim_id}.json"
        with open(decision_path, "w") as f:
            json.dump(output, f, indent=2)

        return str(decision_path)

    def get_decision(self, claim_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a saved decision.

        Args:
            claim_id: The claim identifier

        Returns:
            Decision dict or None if not found
        """
        decision_path = self.outbox_dir / f"{claim_id}.json"
        if not decision_path.exists():
            return None

        with open(decision_path, "r") as f:
            output = json.load(f)
            return output.get("decision")

    def format_decision_for_display(self, decision: Dict[str, Any]) -> str:
        """Format a decision for console display.

        Args:
            decision: Decision object

        Returns:
            Formatted string for display
        """
        lines = [
            "=" * 70,
            "CLAIM DECISION",
            "=" * 70,
            f"Decision: {decision.get('decision', 'N/A')}",
            f"Approved Amount: ${decision.get('approved_amount', 0.00):.2f}",
        ]

        if decision.get("rejection_reason"):
            lines.append(f"Rejection Reason: {decision['rejection_reason']}")

        lines.append(f"Policy Article(s): {decision.get('policy_article', 'N/A')}")

        if decision.get("escalation_target"):
            lines.append(f"Escalate To: {decision['escalation_target']}")

        if decision.get("flags"):
            lines.append(f"Flags: {', '.join(decision['flags'])}")

        lines.append("")
        lines.append("MESSAGE TO EMPLOYEE:")
        lines.append("-" * 70)
        lines.append(decision.get("message_to_employee", "No message"))
        lines.append("=" * 70)

        return "\n".join(lines)

    def _validate_decision(self, decision: Dict[str, Any]) -> bool:
        """Validate decision has all 7 required fields.

        Args:
            decision: Decision object to validate

        Returns:
            True if valid
        """
        required_fields = {
            "decision",
            "approved_amount",
            "rejection_reason",
            "policy_article",
            "escalation_target",
            "flags",
            "message_to_employee",
        }
        return required_fields.issubset(decision.keys())
