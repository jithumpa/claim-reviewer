"""Audit logging and guardrails hooks."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional


class AuditLogger:
    """Logs all tool calls and decisions for audit trail."""

    def __init__(self, log_file: str = "audit.log"):
        """Initialize audit logger.

        Args:
            log_file: Path to audit log file
        """
        self.log_file = Path(log_file)
        # Create or append to log
        self.log_file.touch(exist_ok=True)

    def log_tool_call(
        self,
        claim_id: str,
        tool_name: str,
        tool_input: Dict[str, Any],
        tool_result: str,
    ) -> None:
        """Log a tool call made by the agent.

        Args:
            claim_id: The claim being reviewed
            tool_name: Name of the tool called
            tool_input: Input parameters to the tool
            tool_result: Result returned by the tool
        """
        entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": "tool_call",
            "claim_id": claim_id,
            "tool_name": tool_name,
            "tool_input": tool_input,
            "tool_result": tool_result[:200],  # Truncate result for log
        }
        self._write_log(entry)

    def log_decision(
        self,
        claim_id: str,
        decision: Dict[str, Any],
    ) -> None:
        """Log a final decision for a claim.

        Args:
            claim_id: The claim being decided
            decision: The decision object (7 fields)
        """
        entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": "decision",
            "claim_id": claim_id,
            "decision": decision["decision"],
            "approved_amount": decision.get("approved_amount", 0),
            "has_all_fields": self._check_decision_fields(decision),
        }
        self._write_log(entry)

    def log_violation(
        self,
        claim_id: str,
        violation_type: str,
        details: str,
    ) -> None:
        """Log a potential policy violation or guardrail hit.

        Args:
            claim_id: The claim involved
            violation_type: Type of violation (e.g., "hard_stop", "over_budget")
            details: Description of the violation
        """
        entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": "violation_flag",
            "claim_id": claim_id,
            "violation_type": violation_type,
            "details": details,
        }
        self._write_log(entry)

    def log_session_restored(self, claim_id: str) -> None:
        """Log when a session is restored after restart.

        Args:
            claim_id: The claim session being resumed
        """
        entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": "session_restored",
            "claim_id": claim_id,
        }
        self._write_log(entry)

    def _check_decision_fields(self, decision: Dict[str, Any]) -> bool:
        """Check that decision has all 7 required fields.

        Args:
            decision: Decision object to validate

        Returns:
            True if all 7 fields present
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

    def _write_log(self, entry: Dict[str, Any]) -> None:
        """Write entry to audit log.

        Args:
            entry: Log entry dict
        """
        with open(self.log_file, "a") as f:
            f.write(json.dumps(entry) + "\n")

    def read_logs(self, claim_id: Optional[str] = None) -> list[Dict[str, Any]]:
        """Read audit logs, optionally filtered by claim_id.

        Args:
            claim_id: Optional claim ID to filter logs

        Returns:
            List of log entries
        """
        logs = []
        if not self.log_file.exists():
            return logs

        with open(self.log_file, "r") as f:
            for line in f:
                if line.strip():
                    entry = json.loads(line)
                    if claim_id is None or entry.get("claim_id") == claim_id:
                        logs.append(entry)
        return logs
