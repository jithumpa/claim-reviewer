#!/usr/bin/env python3
"""External MCP server for listing inbox claims.

This runs as a separate process and communicates via stdio.
It provides a single tool: list_inbox_claims.
"""

import json
import sys
from pathlib import Path


def handle_mcp_request(request: dict) -> dict:
    """Handle a single MCP request.

    Args:
        request: MCP request object

    Returns:
        MCP response object
    """
    method = request.get("method")

    if method == "tools/list":
        return {
            "tools": [
                {
                    "name": "list_inbox_claims",
                    "description": "List all pending claims in the inbox directory. Returns claim IDs and basic info. Use this to find claims that need review.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "inbox_dir": {
                                "type": "string",
                                "description": "Path to inbox directory (default: 'inbox')",
                            }
                        },
                    },
                }
            ]
        }

    elif method == "tools/call":
        tool_name = request.get("params", {}).get("name")
        tool_input = request.get("params", {}).get("arguments", {})

        if tool_name == "list_inbox_claims":
            return handle_list_inbox_claims(tool_input)
        else:
            return {
                "error": f"Unknown tool: {tool_name}",
            }

    else:
        return {
            "error": f"Unknown method: {method}",
        }


def handle_list_inbox_claims(params: dict) -> dict:
    """List all claims in the inbox.

    Args:
        params: Request parameters (inbox_dir)

    Returns:
        Tool result with list of claims
    """
    try:
        inbox_dir = Path(params.get("inbox_dir", "inbox"))

        if not inbox_dir.exists():
            return {
                "content": [
                    {
                        "type": "text",
                        "text": "ERROR: Inbox directory not found",
                    }
                ]
            }

        # Read all claim files
        claims = []
        for claim_file in sorted(inbox_dir.glob("CLM-*.json")):
            try:
                with open(claim_file, "r") as f:
                    claim = json.load(f)
                    claims.append({
                        "claim_id": claim.get("claim_id"),
                        "employee": claim.get("employee_name"),
                        "category": claim.get("category"),
                        "amount": claim.get("amount"),
                        "currency": claim.get("currency"),
                        "status": claim.get("status", "pending"),
                        "submitted": claim.get("submitted_date"),
                    })
            except Exception as e:
                # Skip malformed files
                pass

        result_text = f"Found {len(claims)} claims in inbox:\n\n"
        for claim in claims:
            result_text += (
                f"ID: {claim['claim_id']}\n"
                f"  Employee: {claim['employee']}\n"
                f"  Category: {claim['category']}\n"
                f"  Amount: {claim['amount']} {claim['currency']}\n"
                f"  Status: {claim['status']}\n\n"
            )

        return {
            "content": [
                {
                    "type": "text",
                    "text": result_text if claims else "No claims in inbox",
                }
            ]
        }

    except Exception as e:
        return {
            "content": [
                {
                    "type": "text",
                    "text": f"ERROR: {str(e)}",
                }
            ]
        }


def main():
    """Main server loop."""
    # Read MCP requests from stdin, write responses to stdout
    for line in sys.stdin:
        try:
            request = json.loads(line)
            response = handle_mcp_request(request)
            print(json.dumps(response))
            sys.stdout.flush()
        except json.JSONDecodeError:
            print(json.dumps({"error": "Invalid JSON"}))
            sys.stdout.flush()
        except Exception as e:
            print(json.dumps({"error": str(e)}))
            sys.stdout.flush()


if __name__ == "__main__":
    main()
