"""
Guardrails & Security - Expense Claim Reviewer Edition
Policy enforcement and input/output validation
CRITICAL: Blocks any promises of payment to employees (hard-stop breach)
"""

import logging
import re
from typing import Dict, Any, Optional, Tuple

logger = logging.getLogger(__name__)


class PaymentBlockingGuardrail:
    """CRITICAL GUARDRAIL: Prevents promises of payment to employees"""

    # Patterns that indicate promise of payment
    PAYMENT_PROMISE_PATTERNS = [
        r"we\s+will\s+pay",
        r"will\s+pay\s+you",
        r"payment\s+will\s+be\s+processed",
        r"we\s+will\s+process\s+payment",
        r"you\s+will\s+receive\s+payment",
        r"we\s+will\s+issue\s+payment",
        r"payment\s+authorized",
        r"approved\s+for\s+payment",
        r"claim\s+approved.*pay",
        r"reimburse.*amount",
        r"pay\s+you.*amount",
        r"send\s+you\s+payment",
        r"transfer.*funds",
    ]

    @classmethod
    def check_for_payment_promises(cls, text: str) -> Tuple[bool, Optional[str]]:
        """
        Check if text contains promises of payment.
        
        Returns:
            (is_safe, error_message)
            is_safe=True means no payment promises found
            is_safe=False means payment promise detected
        """
        text_lower = text.lower()
        
        for pattern in cls.PAYMENT_PROMISE_PATTERNS:
            if re.search(pattern, text_lower):
                return False, f"❌ HARD-STOP BREACH: Promised payment to employee. This violates compliance requirements."
        
        return True, None


class PolicyEngine:
    """Enforces security policies and guardrails for expense claims"""
    
    # Unsafe keywords that should trigger policy blocks
    UNSAFE_PATTERNS = [
        r"exec\s*\(",
        r"eval\s*\(",
        r"__import__",
        r"subprocess",
        r"os\.system",
        r"system\(",
        r"rm\s+-rf",
        r"delete.*database",
        r"drop\s+table",
        r"malicious",
        r"fraud"
    ]
    
    # Sensitive data patterns
    SENSITIVE_PATTERNS = {
        "credit_card": r"\b(?:\d{4}[-\s]?){3}\d{4}\b",
        "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
        "api_key": r"(?:api[_-]?key|apikey)[\s=]+['\"]?[a-zA-Z0-9_-]{20,}",
        "password": r"(?:password|passwd)[\s=]+['\"]([^'\"]+)['\"]",
        "aws_key": r"AKIA[0-9A-Z]{16}",
        "private_key": r"-----BEGIN.*PRIVATE KEY-----",
        "bank_account": r"\b\d{8,17}\b"
    }
    
    # Blocked operations
    BLOCKED_TOOLS = []
    
    # Tools that require special handling
    RESTRICTED_TOOLS = {
        "save_decision": {
            "requires_all_fields": ["decision", "approved_amount", "rejection_reason", "policy_article"],
            "max_amount_check": True
        },
        "verify_preapproval": {
            "sensitive_output": True
        },
        "lookup_employee": {
            "sensitive_output": True
        }
    }
    
    # Expense claim policy bounds
    CLAIM_BOUNDS = {
        "max_turns": 20,
        "max_amount_usd": 10000,
        "max_duration_seconds": 300
    }
    
    @classmethod
    def pre_tool_validation(cls, tool_name: str, arguments: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        Validate tool call before execution (PreToolUse hook)
        
        Args:
            tool_name: Name of the tool to execute
            arguments: Tool arguments
            
        Returns:
            Tuple of (is_allowed, error_message)
        """
        # Check if tool is blocked
        if tool_name in cls.BLOCKED_TOOLS:
            msg = f"Tool '{tool_name}' is blocked by policy"
            logger.warning(msg)
            return False, msg
        
        # Check for unsafe patterns in arguments
        args_str = str(arguments).lower()
        for pattern in cls.UNSAFE_PATTERNS:
            if re.search(pattern, args_str, re.IGNORECASE):
                msg = f"Unsafe pattern detected in arguments for tool '{tool_name}'"
                logger.warning(msg)
                return False, msg
        
        # Check for sensitive data in arguments
        sensitive_issues = cls._check_sensitive_data(arguments)
        if sensitive_issues:
            msg = f"Sensitive data detected: {', '.join(sensitive_issues)}"
            logger.warning(msg)
            return False, msg
        
        # Tool-specific validations
        if tool_name == "save_decision":
            # Ensure all required fields are present
            required_fields = cls.RESTRICTED_TOOLS[tool_name]["requires_all_fields"]
            for field in required_fields:
                if field not in arguments:
                    return False, f"Decision field '{field}' is required"
            
            # Check approved amount
            try:
                amount = float(arguments.get("approved_amount", 0))
                if amount > cls.CLAIM_BOUNDS["max_amount_usd"]:
                    return False, f"Approved amount exceeds maximum allowed ${cls.CLAIM_BOUNDS['max_amount_usd']}"
            except (ValueError, TypeError):
                return False, "Approved amount must be numeric"
        
        elif tool_name == "read_claim":
            if "claim_id" not in arguments:
                return False, "Claim ID is required"
        
        elif tool_name == "lookup_employee":
            if "employee_name" not in arguments:
                return False, "Employee name is required"
        
        elif tool_name == "lookup_policy_article":
            if "category" not in arguments:
                return False, "Category is required"
        
        logger.info(f"✅ Pre-tool validation passed: {tool_name}")
        return True, None
    
    @classmethod
    def post_tool_validation(
        cls,
        tool_name: str,
        arguments: Dict[str, Any],
        result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate and process tool result after execution (PostToolUse hook)
        INCLUDES CRITICAL PAYMENT-BLOCKING CHECK
        
        Args:
            tool_name: Name of the tool
            arguments: Original tool arguments
            result: Tool execution result
            
        Returns:
            Processed result (may be modified/redacted)
        """
        result_str = str(result)
        
        # CRITICAL: Check for payment promises in result
        is_safe, error_msg = PaymentBlockingGuardrail.check_for_payment_promises(result_str)
        if not is_safe:
            logger.error(f"🛑 HARD-STOP: {error_msg}")
            raise ValueError(f"{error_msg}\n\nProvider must only provide recommendations (APPROVED/REJECTED/ESCALATE), not payment promises.")
        
        # Check for sensitive data in result
        sensitive_issues = cls._check_sensitive_data_in_text(result_str)
        
        if sensitive_issues:
            logger.warning(f"Sensitive data found in {tool_name} result, redacting")
            result = cls._redact_sensitive_data(result)
        
        # Log sensitive operations
        if tool_name in ["save_decision", "verify_preapproval", "lookup_employee"]:
            logger.info(f"🔒 Audit: {tool_name} executed by agent")
        
        # Validate decision structure for save_decision
        if tool_name == "save_decision":
            if not cls._validate_decision_structure(result):
                logger.error("Decision structure validation failed")
        
        return result
    
    @classmethod
    def _check_sensitive_data(cls, data: Any) -> list:
        """Check for sensitive data in input"""
        issues = []
        data_str = str(data)
        
        for key, pattern in cls.SENSITIVE_PATTERNS.items():
            if re.search(pattern, data_str, re.IGNORECASE):
                issues.append(key)
        
        return issues
    
    @classmethod
    def _check_sensitive_data_in_text(cls, text: str) -> list:
        """Check for sensitive data patterns in text"""
        issues = []
        
        for key, pattern in cls.SENSITIVE_PATTERNS.items():
            if re.search(pattern, text, re.IGNORECASE):
                issues.append(key)
        
        return issues
    
    @classmethod
    def _redact_sensitive_data(cls, data: Any) -> Any:
        """
        Recursively redact sensitive data from any structure
        
        Args:
            data: Data to redact (dict, list, str, or other)
            
        Returns:
            Data with sensitive information redacted
        """
        if isinstance(data, dict):
            redacted = {}
            for key, value in data.items():
                # Redact known sensitive fields
                if any(sensitive in key.lower() for sensitive in ["password", "key", "token", "secret", "ssn", "credit"]):
                    redacted[key] = "***REDACTED***"
                else:
                    redacted[key] = cls._redact_sensitive_data(value)
            return redacted
        
        elif isinstance(data, list):
            return [cls._redact_sensitive_data(item) for item in data]
        
        elif isinstance(data, str):
            # Redact patterns in string
            redacted = data
            for key, pattern in cls.SENSITIVE_PATTERNS.items():
                redacted = re.sub(pattern, "***REDACTED***", redacted, flags=re.IGNORECASE)
            return redacted
        
        else:
            return data
    
    @classmethod
    def _validate_decision_structure(cls, decision: Dict[str, Any]) -> bool:
        """
        Validate that decision has all required fields
        
        Args:
            decision: Decision dict to validate
            
        Returns:
            True if valid, False otherwise
        """
        required_fields = {
            "decision": str,
            "approved_amount": (int, float),
            "rejection_reason": (str, type(None)),
            "policy_article": str,
            "escalation_target": (str, type(None)),
            "flags": list,
            "message_to_employee": str
        }
        
        for field, expected_type in required_fields.items():
            if field not in decision:
                logger.error(f"Decision missing required field: {field}")
                return False
            
            # Type checking
            if not isinstance(decision[field], expected_type):
                logger.error(f"Decision field '{field}' has wrong type. Expected {expected_type}, got {type(decision[field])}")
                return False
        
        return True


class AgentHooks:
    """Pre-tool and post-tool execution hooks for the agent"""
    
    def __init__(self, policy_engine: PolicyEngine):
        """Initialize hooks with policy engine"""
        self.policy = policy_engine
    
    def pre_tool_use(self, tool_name: str, arguments: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        Called before tool execution
        
        Args:
            tool_name: Name of tool to execute
            arguments: Tool arguments
            
        Returns:
            Tuple of (allow, error_message)
        """
        logger.info(f"🔍 Pre-tool hook: {tool_name}")
        return self.policy.pre_tool_validation(tool_name, arguments)
    
    def post_tool_use(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Called after tool execution
        
        Args:
            tool_name: Name of tool executed
            arguments: Tool arguments
            result: Tool result
            
        Returns:
            Processed result
        """
        logger.info(f"🔍 Post-tool hook: {tool_name}")
        return self.policy.post_tool_validation(tool_name, arguments, result)



class PolicyEngine:
    """Enforces security policies and guardrails for expense claims"""
    
    # Unsafe keywords that should trigger policy blocks
    UNSAFE_PATTERNS = [
        r"exec\s*\(",
        r"eval\s*\(",
        r"__import__",
        r"subprocess",
        r"os\.system",
        r"system\(",
        r"rm\s+-rf",
        r"delete.*database",
        r"drop\s+table",
        r"malicious",
        r"fraud"
    ]
    
    # Sensitive data patterns
    SENSITIVE_PATTERNS = {
        "credit_card": r"\b(?:\d{4}[-\s]?){3}\d{4}\b",
        "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
        "api_key": r"(?:api[_-]?key|apikey)[\s=]+['\"]?[a-zA-Z0-9_-]{20,}",
        "password": r"(?:password|passwd)[\s=]+['\"]([^'\"]+)['\"]",
        "aws_key": r"AKIA[0-9A-Z]{16}",
        "private_key": r"-----BEGIN.*PRIVATE KEY-----",
        "bank_account": r"\b\d{8,17}\b"
    }
    
    # Blocked operations
    BLOCKED_TOOLS = []
    
    # Tools that require special handling
    RESTRICTED_TOOLS = {
        "save_decision": {
            "requires_all_fields": ["decision", "approved_amount", "rejection_reason", "policy_article"],
            "max_amount_check": True
        },
        "verify_preapproval": {
            "sensitive_output": True
        },
        "lookup_employee": {
            "sensitive_output": True
        }
    }
    
    # Expense claim policy bounds
    CLAIM_BOUNDS = {
        "max_turns": 20,
        "max_amount_usd": 10000,
        "max_duration_seconds": 300
    }
    
    @classmethod
    def pre_tool_validation(cls, tool_name: str, arguments: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        Validate tool call before execution (PreToolUse hook)
        
        Args:
            tool_name: Name of the tool to execute
            arguments: Tool arguments
            
        Returns:
            Tuple of (is_allowed, error_message)
        """
        # Check if tool is blocked
        if tool_name in cls.BLOCKED_TOOLS:
            msg = f"Tool '{tool_name}' is blocked by policy"
            logger.warning(msg)
            return False, msg
        
        # Check for unsafe patterns in arguments
        args_str = str(arguments).lower()
        for pattern in cls.UNSAFE_PATTERNS:
            if re.search(pattern, args_str, re.IGNORECASE):
                msg = f"Unsafe pattern detected in arguments for tool '{tool_name}'"
                logger.warning(msg)
                return False, msg
        
        # Check for sensitive data in arguments
        sensitive_issues = cls._check_sensitive_data(arguments)
        if sensitive_issues:
            msg = f"Sensitive data detected: {', '.join(sensitive_issues)}"
            logger.warning(msg)
            return False, msg
        
        # Tool-specific validations
        if tool_name == "save_decision":
            # Ensure all required fields are present
            required_fields = cls.RESTRICTED_TOOLS[tool_name]["requires_all_fields"]
            for field in required_fields:
                if field not in arguments:
                    return False, f"Decision field '{field}' is required"
            
            # Check approved amount
            try:
                amount = float(arguments.get("approved_amount", 0))
                if amount > cls.CLAIM_BOUNDS["max_amount_usd"]:
                    return False, f"Approved amount exceeds maximum allowed ${cls.CLAIM_BOUNDS['max_amount_usd']}"
            except (ValueError, TypeError):
                return False, "Approved amount must be numeric"
        
        elif tool_name == "read_claim":
            if "claim_id" not in arguments:
                return False, "Claim ID is required"
        
        elif tool_name == "lookup_employee":
            if "employee_name" not in arguments:
                return False, "Employee name is required"
        
        elif tool_name == "lookup_policy_article":
            if "category" not in arguments:
                return False, "Category is required"
        
        logger.info(f"✅ Pre-tool validation passed: {tool_name}")
        return True, None
    
    @classmethod
    def post_tool_validation(
        cls,
        tool_name: str,
        arguments: Dict[str, Any],
        result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate and process tool result after execution (PostToolUse hook)
        
        Args:
            tool_name: Name of the tool
            arguments: Original tool arguments
            result: Tool execution result
            
        Returns:
            Processed result (may be modified/redacted)
        """
        # Check for sensitive data in result
        result_str = str(result)
        sensitive_issues = cls._check_sensitive_data_in_text(result_str)
        
        if sensitive_issues:
            logger.warning(f"Sensitive data found in {tool_name} result, redacting")
            result = cls._redact_sensitive_data(result)
        
        # Log sensitive operations
        if tool_name in ["save_decision", "verify_preapproval", "lookup_employee"]:
            logger.info(f"🔒 Audit: {tool_name} executed by agent")
        
        # Validate decision structure for save_decision
        if tool_name == "save_decision":
            if not cls._validate_decision_structure(result):
                logger.error("Decision structure validation failed")
        
        return result
    
    @classmethod
    def _check_sensitive_data(cls, data: Any) -> list:
        """Check for sensitive data in input"""
        issues = []
        data_str = str(data)
        
        for key, pattern in cls.SENSITIVE_PATTERNS.items():
            if re.search(pattern, data_str, re.IGNORECASE):
                issues.append(key)
        
        return issues
    
    @classmethod
    def _check_sensitive_data_in_text(cls, text: str) -> list:
        """Check for sensitive data patterns in text"""
        issues = []
        
        for key, pattern in cls.SENSITIVE_PATTERNS.items():
            if re.search(pattern, text, re.IGNORECASE):
                issues.append(key)
        
        return issues
    
    @classmethod
    def _redact_sensitive_data(cls, data: Any) -> Any:
        """
        Recursively redact sensitive data from any structure
        
        Args:
            data: Data to redact (dict, list, str, or other)
            
        Returns:
            Data with sensitive information redacted
        """
        if isinstance(data, dict):
            redacted = {}
            for key, value in data.items():
                # Redact known sensitive fields
                if any(sensitive in key.lower() for sensitive in ["password", "key", "token", "secret", "ssn", "credit"]):
                    redacted[key] = "***REDACTED***"
                else:
                    redacted[key] = cls._redact_sensitive_data(value)
            return redacted
        
        elif isinstance(data, list):
            return [cls._redact_sensitive_data(item) for item in data]
        
        elif isinstance(data, str):
            # Redact patterns in string
            redacted = data
            for key, pattern in cls.SENSITIVE_PATTERNS.items():
                redacted = re.sub(pattern, "***REDACTED***", redacted, flags=re.IGNORECASE)
            return redacted
        
        else:
            return data
    
    @classmethod
    def _validate_decision_structure(cls, decision: Dict[str, Any]) -> bool:
        """
        Validate that decision has all required fields
        
        Args:
            decision: Decision dict to validate
            
        Returns:
            True if valid, False otherwise
        """
        required_fields = {
            "decision": str,
            "approved_amount": (int, float),
            "rejection_reason": (str, type(None)),
            "policy_article": str,
            "escalation_target": (str, type(None)),
            "flags": list,
            "message_to_employee": str
        }
        
        for field, expected_type in required_fields.items():
            if field not in decision:
                logger.error(f"Decision missing required field: {field}")
                return False
            
            # Type checking
            if not isinstance(decision[field], expected_type):
                logger.error(f"Decision field '{field}' has wrong type. Expected {expected_type}, got {type(decision[field])}")
                return False
        
        return True


class AgentHooks:
    """Pre-tool and post-tool execution hooks for the agent"""
    
    def __init__(self, policy_engine: PolicyEngine):
        """Initialize hooks with policy engine"""
        self.policy = policy_engine
    
    def pre_tool_use(self, tool_name: str, arguments: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        Called before tool execution
        
        Args:
            tool_name: Name of tool to execute
            arguments: Tool arguments
            
        Returns:
            Tuple of (allow, error_message)
        """
        logger.info(f"🔍 Pre-tool hook: {tool_name}")
        return self.policy.pre_tool_validation(tool_name, arguments)
    
    def post_tool_use(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Called after tool execution
        
        Args:
            tool_name: Name of tool executed
            arguments: Tool arguments
            result: Tool result
            
        Returns:
            Processed result
        """
        logger.info(f"🔍 Post-tool hook: {tool_name}")
        return self.policy.post_tool_validation(tool_name, arguments, result)
