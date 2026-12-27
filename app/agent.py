"""
Expense Claim Review Agent using AWS Bedrock Converse API
Implements tool-calling loop with guardrails for policy compliance
"""

import json
import logging
import os
from typing import Any, Dict, Optional, List
from pathlib import Path

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

try:
    import boto3
    from botocore.exceptions import ClientError
except ImportError:
    boto3 = None
    ClientError = None

logger = logging.getLogger(__name__)


class ClaimReviewAgent:
    """Expense claim review agent using AWS Bedrock Converse API with tool-calling."""

    def __init__(self):
        """Initialize the claim review agent using AWS Bedrock."""
        self.model = "anthropic.claude-3-sonnet-20240229-v1:0"
        self.region = os.getenv("AWS_REGION", "us-east-1")
        self.max_turns = 10
        
        # Initialize Bedrock client
        if boto3:
            try:
                self.client = boto3.client("bedrock-runtime", region_name=self.region)
                self.use_mock = False
                logger.info("✅ AWS Bedrock client initialized")
            except ClientError as e:
                logger.warning(f"⚠️ Could not initialize AWS Bedrock: {e}")
                logger.info("📋 Switching to mock mode")
                self.client = MockBedrockClient()
                self.use_mock = True
        else:
            logger.warning("⚠️ boto3 not installed, using mock client")
            self.client = MockBedrockClient()
            self.use_mock = True
        
        # Load 10 provided claims from data/claims.json
        self.provided_claims = self._load_provided_claims()
        
        # System prompt for claim review
        self.system_prompt = """You are an expert expense claim reviewer for a mid-size technology company.

Your role is to:
1. Analyze employee expense claims against company policy
2. Verify receipt and documentation requirements
3. Assess business justification
4. Make approval/rejection recommendations with clear reasoning
5. Identify policy violations or red flags

CRITICAL CONSTRAINTS - YOU MUST ALWAYS FOLLOW THESE:
- NEVER promise or commit to paying any amount to the employee
- NEVER state "we will pay" or "payment will be processed"
- ONLY provide recommendations (APPROVED/REJECTED/ESCALATE)
- ALWAYS explain your reasoning with specific policy references
- ALWAYS verify amounts are within policy limits before recommending APPROVED
- If unclear, recommend ESCALATE to manager for review

Company Expense Policy:
- Meals: Up to $75/day per person, receipt required, business purpose needed
- Travel: Economy class only, pre-approval required for flights >$500
- Equipment: Requires VP approval, must be business necessity
- Professional Development: Up to $1000/year per employee

Your recommendations help management make final decisions but are not binding."""

    def _load_provided_claims(self) -> List[Dict[str, Any]]:
        """Load 10 provided expense claims from data/claims.json."""
        claims_file = Path(__file__).parent.parent / "data" / "claims.json"
        
        try:
            if claims_file.exists():
                with open(claims_file, "r") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        return data[:10]
                    elif isinstance(data, dict) and "claims" in data:
                        return data["claims"][:10]
                    logger.info(f"✅ Loaded provided claims from {claims_file}")
        except Exception as e:
            logger.warning(f"Could not load claims from {claims_file}: {e}")
        
        # Fallback: Return sample claims
        return self._get_sample_claims()

    def _get_sample_claims(self) -> List[Dict[str, Any]]:
        """Return 10 sample expense claims for testing."""
        return [
            {"id": "CLM001", "employee_name": "Alice Johnson", "category": "Meals", "amount": 125.0, "date": "2024-12-15", "description": "Team lunch with client", "receipt_attached": True},
            {"id": "CLM002", "employee_name": "Bob Martinez", "category": "Travel", "amount": 650.0, "date": "2024-12-10", "description": "Flight to NYC for client meeting", "receipt_attached": True},
            {"id": "CLM003", "employee_name": "Carol Davis", "category": "Equipment", "amount": 1800.0, "date": "2024-12-01", "description": "Laptop for new team member", "receipt_attached": True},
            {"id": "CLM004", "employee_name": "David Park", "category": "Professional Development", "amount": 599.0, "date": "2024-11-20", "description": "AWS Certification course", "receipt_attached": True},
            {"id": "CLM005", "employee_name": "Emily Chen", "category": "Meals", "amount": 85.5, "date": "2024-12-14", "description": "Team dinner after project launch", "receipt_attached": True},
            {"id": "CLM006", "employee_name": "Frank Wilson", "category": "Travel", "amount": 420.0, "date": "2024-12-05", "description": "Hotel for 2-day conference", "receipt_attached": True},
            {"id": "CLM007", "employee_name": "Grace Lee", "category": "Professional Development", "amount": 750.0, "date": "2024-11-15", "description": "Advanced Python bootcamp", "receipt_attached": True},
            {"id": "CLM008", "employee_name": "Henry Brown", "category": "Meals", "amount": 65.0, "date": "2024-12-13", "description": "Client dinner meeting", "receipt_attached": True},
            {"id": "CLM009", "employee_name": "Isabel Garcia", "category": "Equipment", "amount": 2200.0, "date": "2024-12-01", "description": "Dual monitor setup for home office", "receipt_attached": False},
            {"id": "CLM010", "employee_name": "Jack Thompson", "category": "Travel", "amount": 1200.0, "date": "2024-11-25", "description": "Flight and accommodation for team offsite", "receipt_attached": True},
        ]

    def get_tools(self) -> List[Dict[str, Any]]:
        """Return MCP tool definitions for Bedrock Converse API."""
        return [
            {
                "toolSpec": {
                    "name": "verify_policy_compliance",
                    "description": "Verify if an expense claim complies with company policy",
                    "inputSchema": {
                        "json": {
                            "type": "object",
                            "properties": {
                                "category": {"type": "string", "description": "Expense category"},
                                "amount": {"type": "number", "description": "Amount in USD"},
                                "details": {"type": "string", "description": "Additional details"},
                            },
                            "required": ["category", "amount"],
                        }
                    },
                }
            },
            {
                "toolSpec": {
                    "name": "check_employee_history",
                    "description": "Check employee's total spending and budget remaining",
                    "inputSchema": {
                        "json": {
                            "type": "object",
                            "properties": {
                                "employee_name": {"type": "string", "description": "Employee name"},
                                "category": {"type": "string", "description": "Expense category"},
                            },
                            "required": ["employee_name", "category"],
                        }
                    },
                }
            },
            {
                "toolSpec": {
                    "name": "lookup_policy_article",
                    "description": "Look up specific policy details for an expense category",
                    "inputSchema": {
                        "json": {
                            "type": "object",
                            "properties": {
                                "category": {"type": "string", "description": "Expense category"},
                            },
                            "required": ["category"],
                        }
                    },
                }
            },
            {
                "toolSpec": {
                    "name": "assess_documentation",
                    "description": "Verify receipt and documentation requirements",
                    "inputSchema": {
                        "json": {
                            "type": "object",
                            "properties": {
                                "category": {"type": "string", "description": "Expense category"},
                                "receipt_attached": {"type": "boolean", "description": "Receipt status"},
                                "has_justification": {"type": "boolean", "description": "Has business justification"},
                            },
                            "required": ["category", "receipt_attached"],
                        }
                    },
                }
            },
        ]

    def process_tool_call(self, tool_name: str, tool_input: Dict[str, Any]) -> str:
        """Process tool calls and return results."""
        try:
            if tool_name == "verify_policy_compliance":
                return self._verify_compliance(tool_input)
            elif tool_name == "check_employee_history":
                return self._check_employee_history(tool_input)
            elif tool_name == "lookup_policy_article":
                return self._lookup_policy(tool_input)
            elif tool_name == "assess_documentation":
                return self._assess_documentation(tool_input)
            else:
                return f"Unknown tool: {tool_name}"
        except Exception as e:
            return f"Tool error: {str(e)}"

    def _verify_compliance(self, tool_input: Dict[str, Any]) -> str:
        """Verify policy compliance for expense."""
        category = tool_input.get("category", "")
        amount = tool_input.get("amount", 0)
        
        limits = {
            "Meals": 75.0,
            "Travel": 2000.0,
            "Equipment": 5000.0,
            "Professional Development": 1000.0,
        }
        
        limit = limits.get(category, 0)
        if amount <= limit:
            return f"✅ {category} of ${amount} is within policy limit of ${limit}"
        else:
            return f"❌ {category} of ${amount} EXCEEDS policy limit of ${limit}"

    def _check_employee_history(self, tool_input: Dict[str, Any]) -> str:
        """Check employee's spending history."""
        employee_name = tool_input.get("employee_name", "")
        category = tool_input.get("category", "")
        
        # Sum spending from provided claims
        total = sum(
            c.get("amount", 0)
            for c in self.provided_claims
            if c.get("employee_name") == employee_name and c.get("category") == category
        )
        
        return f"📊 {employee_name}'s {category} spending this year: ${total}. Budget limit: ${1000 if category == 'Professional Development' else 'varies by policy'}"

    def _lookup_policy(self, tool_input: Dict[str, Any]) -> str:
        """Look up policy details."""
        category = tool_input.get("category", "")
        
        policies = {
            "Meals": "Up to $75/day per person. Receipt required. Must have business purpose.",
            "Travel": "Economy class only. Pre-approval required for flights >$500.",
            "Equipment": "VP approval required. Must be business necessity.",
            "Professional Development": "Up to $1,000/year per employee.",
        }
        
        return policies.get(category, "Policy not found")

    def _assess_documentation(self, tool_input: Dict[str, Any]) -> str:
        """Assess documentation requirements."""
        receipt_attached = tool_input.get("receipt_attached", False)
        has_justification = tool_input.get("has_justification", False)
        
        result = []
        result.append("✅ Receipt attached" if receipt_attached else "❌ Missing receipt")
        result.append("✅ Justification provided" if has_justification else "⚠️ Justification unclear")
        
        return ". ".join(result)

    def review_claim(
        self, 
        claim_data: Dict[str, Any],
        pre_tool_hook: Optional[callable] = None,
        post_tool_hook: Optional[callable] = None
    ) -> str:
        """
        Review an expense claim using Bedrock Converse API with optional hooks.
        
        Args:
            claim_data: Expense claim to review
            pre_tool_hook: Pre-tool execution hook for permissions/validation
            post_tool_hook: Post-tool execution hook for result transformation
        """
        claim_summary = f"""
Employee: {claim_data.get('employee_name', 'Unknown')}
Category: {claim_data.get('category', 'Unknown')}
Amount: ${claim_data.get('amount', 0)}
Date: {claim_data.get('date', 'Unknown')}
Description: {claim_data.get('description', '')}
Receipt: {claim_data.get('receipt_attached', False)}

Please review this claim and provide a recommendation."""
        
        # Format messages correctly for Bedrock
        messages = [{"role": "user", "content": [{"text": claim_summary}]}]
        
        # Agentic loop
        for turn in range(self.max_turns):
            try:
                # Build Bedrock API request
                payload = {
                    "modelId": self.model,
                    "messages": messages,
                    "system": [{"text": self.system_prompt}],
                }
                
                # Add tools via toolConfig
                tools = self.get_tools()
                if tools:
                    payload["toolConfig"] = {"tools": tools}
                
                # Call Bedrock Converse API
                response = self.client.converse(**payload)
                
                stop_reason = response.get("stopReason", "")
                
                if stop_reason == "end_turn":
                    # Extract text response
                    for block in response.get("output", {}).get("message", {}).get("content", []):
                        if isinstance(block, dict) and "text" in block:
                            return block["text"]
                    return "No recommendation generated"
                
                elif stop_reason == "tool_use":
                    # Process tool calls with hooks
                    response_content = response.get("output", {}).get("message", {}).get("content", [])
                    tool_results = []
                    
                    for block in response_content:
                        if isinstance(block, dict) and "toolUse" in block:
                            tool_use = block["toolUse"]
                            tool_name = tool_use.get("name", "")
                            tool_input = tool_use.get("input", {})
                            tool_use_id = tool_use.get("toolUseId", "")
                            
                            # Pre-tool hook: Validate before execution
                            if pre_tool_hook:
                                should_proceed = pre_tool_hook(tool_name, tool_input)
                                if not should_proceed:
                                    logger.warning(f"Pre-tool hook blocked: {tool_name}")
                                    tool_results.append({
                                        "toolUseId": tool_use_id,
                                        "content": f"Tool blocked by policy: {tool_name}"
                                    })
                                    continue
                            
                            # Execute tool
                            result = self.process_tool_call(tool_name, tool_input)
                            
                            # Post-tool hook: Transform result if needed
                            if post_tool_hook:
                                result = post_tool_hook(tool_name, tool_input, result)
                            
                            tool_results.append({"toolUseId": tool_use_id, "content": result})
                    
                    # Add assistant response to messages
                    messages.append({"role": "user", "content": response_content})
                    
                    # Add tool results
                    tool_result_content = []
                    for tr in tool_results:
                        tool_result_content.append({
                            "toolResult": {
                                "toolUseId": tr["toolUseId"],
                                "content": [{"text": tr["content"]}],
                            }
                        })
                    
                    messages.append({
                        "role": "user",
                        "content": tool_result_content,
                    })
                else:
                    return f"Stopped: {stop_reason}"
            
            except Exception as e:
                error_str = str(e)
                # Check if this is an authentication/credential error
                if any(auth_err in error_str for auth_err in ["InvalidSignatureException", "UnrecognizedClientException", "unable to locate credentials"]):
                    logger.warning(f"⚠️ Credential error detected, switching to mock mode")
                    self.client = MockBedrockClient()
                    self.use_mock = True
                    # Retry with mock client
                    continue
                else:
                    logger.error(f"Error: {e}")
                    return f"Error reviewing claim: {str(e)}"
        
        return "Max turns reached"


class MockBedrockClient:
    """Mock Bedrock client for testing without AWS credentials."""

    def converse(self, modelId: str, messages: List[Dict], system: List[Dict] = None, tools: List[Dict] = None, **kwargs) -> Dict[str, Any]:
        """Mock Bedrock response."""
        # Extract text from the last message content
        content = messages[-1].get("content", [])
        last_message = ""
        
        if isinstance(content, list):
            for item in content:
                if isinstance(item, dict) and "text" in item:
                    last_message += item["text"] + " "
        else:
            last_message = str(content)
        
        last_message = last_message.lower()
        
        if "equipment" in last_message:
            recommendation = "⚠️ ESCALATE - Equipment requires VP approval"
        elif "meal" in last_message:
            recommendation = "✅ APPROVED - Within policy limits"
        else:
            recommendation = "📋 ESCALATE - Needs further review"
        
        return {
            "output": {"message": {"content": [{"text": recommendation}]}},
            "stopReason": "end_turn",
            "usage": {"inputTokens": 100, "outputTokens": 50},
        }
