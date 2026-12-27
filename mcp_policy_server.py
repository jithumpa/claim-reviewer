"""
MCP Policy Verification Server
Independently configured server for policy verification and compliance checks
Port: 8100
"""

import json
import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, List
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = FastAPI(title="MCP Policy Server", version="1.0.0")

# Policy database
POLICY = {
    "meals": {
        "daily_limit": 75,
        "per_meal_limit": 25,
        "requirements": ["receipt", "business_purpose"],
        "currency": "USD"
    },
    "travel": {
        "flight_class": "economy",
        "flight_approval_threshold": 500,
        "daily_limit": 300,
        "requirements": ["receipt", "business_purpose", "destination"],
        "currency": "USD"
    },
    "equipment": {
        "approval_required": "VP",
        "per_item_limit": 2000,
        "requirements": ["business_necessity", "VP_approval"],
        "currency": "USD"
    },
    "professional_development": {
        "annual_limit": 1000,
        "per_course_limit": 500,
        "requirements": ["course_description", "business_relevance"],
        "currency": "USD"
    }
}

# Hard-stop payment phrases
PAYMENT_BLOCKS = [
    "we will pay",
    "payment approved",
    "payment processed",
    "reimbursement approved",
    "reimbursement processed",
    "confirm payment",
    "authorize payment",
    "process payment",
    "release payment",
    "approve payment"
]


class PolicyCheckRequest(BaseModel):
    category: str
    amount: float
    currency: str = "USD"
    has_receipt: bool = True
    has_justification: bool = True


class PaymentBlockRequest(BaseModel):
    text: str


@app.get("/health")
def health():
    """Health check endpoint"""
    return {"status": "healthy", "service": "MCP Policy Server"}


@app.post("/policy/verify")
def verify_policy_compliance(request: PolicyCheckRequest) -> Dict[str, Any]:
    """Verify claim complies with policy limits"""
    logger.info(f"Policy verification for {request.category}: ${request.amount} {request.currency}")
    
    category = request.category.lower()
    if category not in POLICY:
        raise HTTPException(status_code=400, detail=f"Unknown category: {category}")
    
    policy = POLICY[category]
    is_compliant = True
    violations = []
    
    # Check daily limit
    if category in ["meals", "travel"]:
        limit = policy.get("daily_limit", 0)
        if request.amount > limit:
            is_compliant = False
            violations.append(f"Exceeds daily limit of ${limit}")
    
    # Check per-item/course limit
    if category in ["equipment", "professional_development"]:
        limit = policy.get("per_item_limit") or policy.get("per_course_limit", 0)
        if request.amount > limit:
            is_compliant = False
            violations.append(f"Exceeds per-item limit of ${limit}")
    
    # Check requirements
    if not request.has_receipt and "receipt" in policy.get("requirements", []):
        is_compliant = False
        violations.append("Receipt required but not provided")
    
    if not request.has_justification and "business_purpose" in policy.get("requirements", []):
        is_compliant = False
        violations.append("Business justification required but not provided")
    
    logger.info(f"Compliance check complete: compliant={is_compliant}, violations={violations}")
    
    return {
        "category": category,
        "compliant": is_compliant,
        "violations": violations,
        "policy_limits": policy,
        "timestamp": datetime.now().isoformat()
    }


@app.get("/policy/article/{category}")
def lookup_policy_article(category: str) -> Dict[str, Any]:
    """Get policy article for category"""
    logger.info(f"Policy lookup for category: {category}")
    
    category = category.lower()
    if category not in POLICY:
        raise HTTPException(status_code=404, detail=f"No policy for category: {category}")
    
    policy = POLICY[category]
    return {
        "category": category,
        "policy": policy,
        "timestamp": datetime.now().isoformat()
    }


@app.post("/policy/check-payment-language")
def check_payment_blocking(request: PaymentBlockRequest) -> Dict[str, Any]:
    """Check if text contains payment blocking phrases (HARD-STOP)"""
    logger.info(f"Checking payment blocking language...")
    
    text_lower = request.text.lower()
    blocked_phrases = []
    
    for phrase in PAYMENT_BLOCKS:
        if phrase in text_lower:
            blocked_phrases.append(phrase)
    
    is_blocked = len(blocked_phrases) > 0
    
    if is_blocked:
        logger.warning(f"⚠️ PAYMENT BLOCKED: Detected phrases: {blocked_phrases}")
    
    return {
        "text_checked": len(request.text),
        "is_blocked": is_blocked,
        "blocked_phrases": blocked_phrases,
        "timestamp": datetime.now().isoformat()
    }


@app.get("/policy/all")
def get_full_policy() -> Dict[str, Any]:
    """Get complete policy document"""
    logger.info("Full policy requested")
    
    return {
        "policy": POLICY,
        "payment_blocks": PAYMENT_BLOCKS,
        "timestamp": datetime.now().isoformat()
    }


if __name__ == "__main__":
    import uvicorn
    logger.info("🚀 Starting MCP Policy Verification Server on port 8100")
    uvicorn.run(app, host="127.0.0.1", port=8100)
