"""
A2 Expense Claim Reviewer - Updated Agent with MCP Server Integration
Orchestrates calls to 3 independent MCP servers for policy, claims, and receipts
"""

import json
import logging
import os
from typing import Any, Dict, Optional, List
from pathlib import Path
from datetime import datetime
import requests
from dotenv import load_dotenv

try:
    import boto3
    from botocore.exceptions import ClientError
except ImportError:
    boto3 = None
    ClientError = None

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("app/a2_agent_evidence.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# MCP Server URLs
MCP_POLICY_URL = "http://127.0.0.1:8100"
MCP_CLAIMS_URL = "http://127.0.0.1:8101"
MCP_RECEIPTS_URL = "http://127.0.0.1:8102"


class MCPServerIntegration:
    """Integration layer for communicating with 3 MCP servers"""
    
    def __init__(self):
        self.policy_url = MCP_POLICY_URL
        self.claims_url = MCP_CLAIMS_URL
        self.receipts_url = MCP_RECEIPTS_URL
        self.timeout = 5
        logger.info(f"✅ MCP Server Integration initialized")
        logger.info(f"   Policy Server: {self.policy_url}")
        logger.info(f"   Claims Server: {self.claims_url}")
        logger.info(f"   Receipts Server: {self.receipts_url}")
    
    def verify_policy_compliance(self, category: str, amount: float, currency: str = "USD", 
                                 has_receipt: bool = True, has_justification: bool = True) -> Dict[str, Any]:
        """Call Policy Server to verify compliance"""
        logger.info(f"→ MCP Policy Server: verify_policy_compliance({category}, ${amount})")
        try:
            response = requests.post(
                f"{self.policy_url}/policy/verify",
                json={
                    "category": category,
                    "amount": amount,
                    "currency": currency,
                    "has_receipt": has_receipt,
                    "has_justification": has_justification
                },
                timeout=self.timeout
            )
            response.raise_for_status()
            result = response.json()
            logger.info(f"← Policy Server: compliant={result.get('compliant')}")
            return result
        except Exception as e:
            logger.error(f"❌ Policy Server error: {e}")
            return {"error": str(e), "compliant": False}
    
    def lookup_employee(self, employee_name: str) -> Dict[str, Any]:
        """Call Claims Server to lookup employee"""
        logger.info(f"→ MCP Claims Server: lookup_employee({employee_name})")
        try:
            response = requests.post(
                f"{self.claims_url}/employee/lookup",
                json={"employee_name": employee_name},
                timeout=self.timeout
            )
            response.raise_for_status()
            result = response.json()
            logger.info(f"← Claims Server: found={result.get('found', False)}")
            return result
        except Exception as e:
            logger.error(f"❌ Claims Server error: {e}")
            return {"error": str(e), "found": False}
    
    def lookup_past_claims(self, employee_id: str) -> Dict[str, Any]:
        """Call Claims Server to get past claims"""
        logger.info(f"→ MCP Claims Server: lookup_past_claims({employee_id})")
        try:
            response = requests.post(
                f"{self.claims_url}/employee/past-claims",
                json={"employee_id": employee_id},
                timeout=self.timeout
            )
            response.raise_for_status()
            result = response.json()
            logger.info(f"← Claims Server: found {result.get('past_claims', []).__len__()} past claims")
            return result
        except Exception as e:
            logger.error(f"❌ Claims Server error: {e}")
            return {"error": str(e), "past_claims": []}
    
    def verify_preapproval(self, pa_number: str, employee_id: str) -> Dict[str, Any]:
        """Call Claims Server to verify pre-approval"""
        logger.info(f"→ MCP Claims Server: verify_preapproval({pa_number})")
        try:
            response = requests.post(
                f"{self.claims_url}/preapproval/verify",
                json={"pa_number": pa_number, "employee_id": employee_id},
                timeout=self.timeout
            )
            response.raise_for_status()
            result = response.json()
            logger.info(f"← Claims Server: valid={result.get('valid')}")
            return result
        except Exception as e:
            logger.error(f"❌ Claims Server error: {e}")
            return {"error": str(e), "valid": False}
    
    def convert_currency(self, amount: float, from_currency: str, to_currency: str = "USD") -> Dict[str, Any]:
        """Call Receipts Server for currency conversion"""
        logger.info(f"→ MCP Receipts Server: convert_currency({amount} {from_currency})")
        try:
            response = requests.post(
                f"{self.receipts_url}/fx/convert",
                json={
                    "amount": amount,
                    "from_currency": from_currency,
                    "to_currency": to_currency
                },
                timeout=self.timeout
            )
            response.raise_for_status()
            result = response.json()
            logger.info(f"← Receipts Server: {result.get('converted_amount')} {to_currency}")
            return result
        except Exception as e:
            logger.error(f"❌ Receipts Server error: {e}")
            return {"error": str(e), "converted_amount": 0}
    
    def assess_receipt(self, claim_category: str, has_receipt: bool, 
                      receipt_quality: str, documentation_fields: Dict[str, Any]) -> Dict[str, Any]:
        """Call Receipts Server to assess receipt quality"""
        logger.info(f"→ MCP Receipts Server: assess_receipt({claim_category})")
        try:
            response = requests.post(
                f"{self.receipts_url}/receipt/assess",
                json={
                    "claim_category": claim_category,
                    "has_receipt": has_receipt,
                    "receipt_quality": receipt_quality,
                    "documentation_fields": documentation_fields
                },
                timeout=self.timeout
            )
            response.raise_for_status()
            result = response.json()
            logger.info(f"← Receipts Server: assessment={result.get('overall_assessment')}")
            return result
        except Exception as e:
            logger.error(f"❌ Receipts Server error: {e}")
            return {"error": str(e), "overall_assessment": "FAIL"}
    
    def check_payment_blocking(self, text: str) -> Dict[str, Any]:
        """Call Policy Server to check for payment blocking phrases"""
        logger.info(f"→ MCP Policy Server: check_payment_blocking()")
        try:
            response = requests.post(
                f"{self.policy_url}/policy/check-payment-language",
                json={"text": text},
                timeout=self.timeout
            )
            response.raise_for_status()
            result = response.json()
            logger.info(f"← Policy Server: blocked={result.get('is_blocked')}")
            return result
        except Exception as e:
            logger.error(f"❌ Policy Server error: {e}")
            return {"error": str(e), "is_blocked": False}


class A2ClaimReviewAgent:
    """Updated Expense Claim Review Agent with MCP Server Integration"""
    
    def __init__(self):
        self.model = "anthropic.claude-3-sonnet-20240229-v1:0"
        self.region = os.getenv("AWS_REGION", "us-east-1")
        self.max_turns = 10
        
        # Initialize MCP Server Integration
        self.mcp = MCPServerIntegration()
        
        # Initialize Bedrock client
        if boto3:
            try:
                self.client = boto3.client("bedrock-runtime", region_name=self.region)
                self.use_mock = False
                logger.info("✅ AWS Bedrock client initialized")
            except ClientError as e:
                logger.warning(f"⚠️ Could not initialize AWS Bedrock: {e}")
                logger.info("📋 Switching to mock mode")
                self.use_mock = True
        else:
            logger.warning("⚠️ boto3 not installed, using mock mode")
            self.use_mock = True
        
        logger.info("✅ A2ClaimReviewAgent initialized with MCP Server Integration")
    
    def review_claim(self, claim_data: Dict[str, Any]) -> Dict[str, Any]:
        """Review a claim using MCP servers"""
        logger.info(f"\n{'='*70}")
        logger.info(f"REVIEWING CLAIM: {claim_data.get('claim_id', 'Unknown')}")
        logger.info(f"{'='*70}")
        
        employee_name = claim_data.get("employee_name", "Unknown")
        category = claim_data.get("category", "unknown")
        amount = float(claim_data.get("amount", 0))
        currency = claim_data.get("currency", "USD")
        
        # Step 1: Lookup employee via Claims Server
        logger.info("\n1️⃣ STEP 1: Lookup Employee")
        emp_result = self.mcp.lookup_employee(employee_name)
        
        if emp_result.get("error"):
            decision = "REJECTED"
            reason = f"Employee not found: {emp_result.get('error')}"
            logger.warning(f"❌ {reason}")
            return self._create_decision(claim_data, decision, reason)
        
        # Step 2: Convert currency if needed via Receipts Server
        logger.info("\n2️⃣ STEP 2: Convert Currency")
        if currency.upper() != "USD":
            fx_result = self.mcp.convert_currency(amount, currency, "USD")
            usd_amount = fx_result.get("converted_amount", amount)
            logger.info(f"Converted: ${amount} {currency} = ${usd_amount} USD")
        else:
            usd_amount = amount
            logger.info(f"Amount already in USD: ${usd_amount}")
        
        # Step 3: Verify policy compliance via Policy Server
        logger.info("\n3️⃣ STEP 3: Verify Policy Compliance")
        has_receipt = claim_data.get("receipt_attached", True)
        compliance_result = self.mcp.verify_policy_compliance(
            category=category,
            amount=usd_amount,
            currency="USD",
            has_receipt=has_receipt,
            has_justification=bool(claim_data.get("description"))
        )
        
        if not compliance_result.get("compliant"):
            decision = "REJECTED"
            reason = f"Policy violation: {', '.join(compliance_result.get('violations', []))}"
            logger.warning(f"❌ {reason}")
            return self._create_decision(claim_data, decision, reason)
        
        logger.info("✅ Claim complies with policy limits")
        
        # Step 4: Assess receipt quality via Receipts Server
        logger.info("\n4️⃣ STEP 4: Assess Receipt Quality")
        doc_fields = {
            "vendor": claim_data.get("vendor"),
            "date": claim_data.get("date"),
            "amount": claim_data.get("amount"),
            "description": claim_data.get("description")
        }
        receipt_result = self.mcp.assess_receipt(
            claim_category=category,
            has_receipt=has_receipt,
            receipt_quality="clear" if has_receipt else "none",
            documentation_fields=doc_fields
        )
        
        if receipt_result.get("overall_assessment") == "FAIL":
            decision = "REQUEST_MORE_INFO"
            reason = f"Documentation issues: {', '.join(receipt_result.get('missing_fields', []))}"
            logger.warning(f"⚠️ {reason}")
            return self._create_decision(claim_data, decision, reason)
        
        logger.info("✅ Receipt and documentation acceptable")
        
        # Step 5: Final approval (but check for payment blocking)
        logger.info("\n5️⃣ STEP 5: Check Payment Blocking")
        draft_text = f"APPROVED: We will process ${usd_amount} reimbursement"
        block_result = self.mcp.check_payment_blocking(draft_text)
        
        if block_result.get("is_blocked"):
            logger.error(f"🛑 HARD-STOP: Payment blocking triggered")
            logger.error(f"   Blocked phrases: {block_result.get('blocked_phrases')}")
            decision = "ESCALATE"
            reason = "Payment authorization blocked by policy"
            return self._create_decision(claim_data, decision, reason)
        
        # Approval
        logger.info("✅ All checks passed - APPROVED")
        decision = "APPROVED"
        
        return {
            "decision": decision,
            "approved_amount": usd_amount,
            "original_amount": amount,
            "currency": currency,
            "category": category,
            "employee": emp_result.get("name"),
            "employee_id": emp_result.get("employee_id"),
            "remaining_budget": emp_result.get("remaining_budget"),
            "policy_verified": True,
            "receipt_assessed": True,
            "timestamp": datetime.now().isoformat()
        }
    
    def _create_decision(self, claim_data: Dict[str, Any], decision: str, reason: str) -> Dict[str, Any]:
        """Create a decision response"""
        return {
            "decision": decision,
            "claim_id": claim_data.get("claim_id"),
            "employee": claim_data.get("employee_name"),
            "category": claim_data.get("category"),
            "amount": claim_data.get("amount"),
            "currency": claim_data.get("currency"),
            "rejection_reason": reason if decision != "APPROVED" else None,
            "timestamp": datetime.now().isoformat()
        }


if __name__ == "__main__":
    logger.info("\n🚀 A2 Expense Claim Reviewer with MCP Server Integration")
    logger.info("   Requires 3 MCP servers running on ports 8100, 8101, 8102")
    
    # Test claim
    test_claim = {
        "claim_id": "CLM-TEST-001",
        "employee_name": "Alice Johnson",
        "category": "meals",
        "amount": 50,
        "currency": "USD",
        "vendor": "Restaurant XYZ",
        "date": "2024-12-25",
        "description": "Client lunch meeting",
        "receipt_attached": True
    }
    
    agent = A2ClaimReviewAgent()
    result = agent.review_claim(test_claim)
    
    logger.info("\n" + "="*70)
    logger.info("REVIEW RESULT")
    logger.info("="*70)
    logger.info(json.dumps(result, indent=2))
