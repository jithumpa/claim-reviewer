"""Session management for persistent agent conversations."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


class SessionManager:
    """Manages agent conversation sessions for follow-ups."""

    def __init__(self, sessions_dir: str = "sessions"):
        """Initialize session manager.

        Args:
            sessions_dir: Directory to store session files
        """
        self.sessions_dir = Path(sessions_dir)
        self.sessions_dir.mkdir(exist_ok=True)

    def create_session(self, claim_id: str, claim_data: Dict[str, Any]) -> None:
        """Create a new conversation session for a claim.

        Args:
            claim_id: The claim identifier
            claim_data: The claim object
        """
        session = {
            "claim_id": claim_id,
            "claim_data": claim_data,
            "created_at": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat(),
            "messages": [],  # Conversation history
            "tool_calls": [],  # All tools called
            "current_decision": None,  # Latest decision
            "turn_count": 0,
        }
        self._save_session(claim_id, session)

    def get_session(self, claim_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a session by claim ID.

        Args:
            claim_id: The claim identifier

        Returns:
            Session dict or None if not found
        """
        session_path = self.sessions_dir / f"{claim_id}.json"
        if not session_path.exists():
            return None

        with open(session_path, "r") as f:
            return json.load(f)

    def add_message(
        self,
        claim_id: str,
        role: str,
        content: str,
    ) -> None:
        """Add a message to a session.

        Args:
            claim_id: The claim identifier
            role: "user" or "assistant"
            content: Message content
        """
        session = self.get_session(claim_id)
        if not session:
            return

        session["messages"].append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        })
        session["last_updated"] = datetime.now().isoformat()
        self._save_session(claim_id, session)

    def add_tool_call(
        self,
        claim_id: str,
        tool_name: str,
        tool_input: Dict[str, Any],
        tool_result: str,
    ) -> None:
        """Add a tool call to session history.

        Args:
            claim_id: The claim identifier
            tool_name: Name of tool called
            tool_input: Input to the tool
            tool_result: Result from the tool
        """
        session = self.get_session(claim_id)
        if not session:
            return

        session["tool_calls"].append({
            "tool_name": tool_name,
            "input": tool_input,
            "result": tool_result[:500],  # Truncate long results
            "timestamp": datetime.now().isoformat(),
        })
        session["last_updated"] = datetime.now().isoformat()
        self._save_session(claim_id, session)

    def set_decision(
        self,
        claim_id: str,
        decision: Dict[str, Any],
    ) -> None:
        """Save the current decision in the session.

        Args:
            claim_id: The claim identifier
            decision: The decision object (7 fields)
        """
        session = self.get_session(claim_id)
        if not session:
            return

        session["current_decision"] = decision
        session["last_updated"] = datetime.now().isoformat()
        self._save_session(claim_id, session)

    def get_conversation_history(self, claim_id: str) -> List[Dict[str, Any]]:
        """Get all messages in a session for context.

        Args:
            claim_id: The claim identifier

        Returns:
            List of message dicts with role and content
        """
        session = self.get_session(claim_id)
        if not session:
            return []
        return session.get("messages", [])

    def increment_turn(self, claim_id: str) -> int:
        """Increment and return the turn count for a session.

        Args:
            claim_id: The claim identifier

        Returns:
            New turn count
        """
        session = self.get_session(claim_id)
        if not session:
            return 0

        session["turn_count"] = session.get("turn_count", 0) + 1
        self._save_session(claim_id, session)
        return session["turn_count"]

    def _save_session(self, claim_id: str, session: Dict[str, Any]) -> None:
        """Save session to file.

        Args:
            claim_id: The claim identifier
            session: Session object
        """
        session_path = self.sessions_dir / f"{claim_id}.json"
        with open(session_path, "w") as f:
            json.dump(session, f, indent=2)
