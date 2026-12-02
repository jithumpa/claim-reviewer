"""In-process MCP server for claim review tools.

This module demonstrates how claim review tools would be exposed through
the Model Context Protocol (MCP). The actual agent integration uses tool
definitions sent directly to the Claude API for simplicity and performance.

Tool Definitions Available:
1. read_claim(claim_id) - Read full details of a claim
2. lookup_employee(employee_name) - Find employee record
3. lookup_past_claims(employee_id) - Get employee's historical claims
4. lookup_policy_article(category) - Get policy rules for category
5. check_fx_rate(currency) - Get exchange rate to USD
6. verify_preapproval(pa_number, employee_id) - Verify pre-approval
7. get_all_employees() - List all employees
8. read_expense_policy() - Get full policy document
9. save_decision(claim_id, decision_json, claim_data_json) - Save decision

This file documents the MCP interface. For actual integration, see main.py
which uses tool schemas sent to the Claude API.
"""

import json
from pathlib import Path
from typing import Any, Dict

from app.tools.data_tools import DataTools
from app.decision_writer import DecisionWriter


def get_tool_definitions() -> list[Dict[str, Any]]:
    """Get MCP-compatible tool definitions for Claude.

    Returns:
        List of tool definition dictionaries with name, description, and schema
    """
    return [
        {
            "name": "read_claim",
            "description": "Read the full details of a specific claim from inbox",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "claim_id": {
                        "type": "string",
                        "description": "The claim identifier (e.g., CLM-2024-12-ABC123)",
                    }
                },
                "required": ["claim_id"],
            },
        },
        {
            "name": "lookup_employee",
            "description": "Look up an employee's information including grade, manager, spending cap, and pre-approvals",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "employee_name": {
                        "type": "string",
                        "description": "Full name of the employee",
                    }
                },
                "required": ["employee_name"],
            },
        },
        {
            "name": "lookup_past_claims",
            "description": "Look up past claims for an employee to check for duplicates and patterns",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "employee_id": {
                        "type": "string",
                        "description": "The employee ID (e.g., EMP001)",
                    }
                },
                "required": ["employee_id"],
            },
        },
        {
            "name": "lookup_policy_article",
            "description": "Get the policy article and rules for a specific expense category",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Expense category (Meals, Travel, Equipment, Professional Development, etc.)",
                    }
                },
                "required": ["category"],
            },
        },
        {
            "name": "check_fx_rate",
            "description": "Get the exchange rate for converting a currency to USD",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "currency": {
                        "type": "string",
                        "description": "Currency code (EUR, GBP, JPY, CAD, AUD, CHF, INR, MXN)",
                    }
                },
                "required": ["currency"],
            },
        },
        {
            "name": "verify_preapproval",
            "description": "Verify that a pre-approval number is valid for an employee",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "pa_number": {
                        "type": "string",
                        "description": "Pre-approval number (e.g., PA-2024-12-00001)",
                    },
                    "employee_id": {
                        "type": "string",
                        "description": "Employee ID (e.g., EMP001)",
                    },
                },
                "required": ["pa_number", "employee_id"],
            },
        },
        {
            "name": "get_all_employees",
            "description": "Get a list of all employees in the directory",
            "inputSchema": {
                "type": "object",
                "properties": {},
            },
        },
        {
            "name": "read_expense_policy",
            "description": "Read the full expense policy including order of checks and hard stops",
            "inputSchema": {
                "type": "object",
                "properties": {},
            },
        },
        {
            "name": "save_decision",
            "description": "Save the final decision for a claim with all 7 required fields",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "claim_id": {
                        "type": "string",
                        "description": "The claim identifier",
                    },
                    "decision_json": {
                        "type": "string",
                        "description": "JSON string of decision object with 7 fields (decision, approved_amount, rejection_reason, policy_article, escalation_target, flags, message_to_employee)",
                    },
                    "claim_data_json": {
                        "type": "string",
                        "description": "Optional JSON string of original claim data",
                    },
                },
                "required": ["claim_id", "decision_json"],
            },
        },
    ]

