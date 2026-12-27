"""
MCP Receipts & Documentation Server
Independently configured server for receipt validation and documentation assessment
Port: 8102
"""

import json
import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, List
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = FastAPI(title="MCP Receipts & Documentation Server", version="1.0.0")

# Exchange rates to USD
EXCHANGE_RATES = {
    "USD": 1.0,
    "EUR": 1.10,
    "GBP": 1.27,
    "JPY": 0.0067,
    "CAD": 0.74,
    "AUD": 0.65,
    "CHF": 1.15,
    "INR": 0.012,
    "MXN": 0.058
}

# Document quality assessment rules
DOCUMENTATION_REQUIREMENTS = {
    "meals": {
        "required_fields": ["vendor", "date", "amount", "business_purpose"],
        "receipt_quality_min": "clear",
        "max_days_old": 30
    },
    "travel": {
        "required_fields": ["departure", "destination", "date", "amount", "airline_or_hotel"],
        "receipt_quality_min": "clear",
        "max_days_old": 60
    },
    "equipment": {
        "required_fields": ["vendor", "description", "business_purpose", "amount"],
        "receipt_quality_min": "clear",
        "max_days_old": 90
    },
    "professional_development": {
        "required_fields": ["course_name", "provider", "date", "business_relevance", "amount"],
        "receipt_quality_min": "complete",
        "max_days_old": 180
    }
}


class ReceiptAssessmentRequest(BaseModel):
    claim_category: str
    has_receipt: bool
    receipt_quality: str = "clear"  # none, faded, clear, complete
    documentation_fields: Dict[str, Any]


class FXConversionRequest(BaseModel):
    amount: float
    from_currency: str
    to_currency: str = "USD"


@app.get("/health")
def health():
    """Health check endpoint"""
    return {"status": "healthy", "service": "MCP Receipts & Documentation Server"}


@app.post("/fx/convert")
def convert_currency(request: FXConversionRequest) -> Dict[str, Any]:
    """Convert currency to USD"""
    logger.info(f"FX conversion: {request.amount} {request.from_currency} -> {request.to_currency}")
    
    from_curr = request.from_currency.upper()
    to_curr = request.to_currency.upper()
    
    if from_curr not in EXCHANGE_RATES:
        raise HTTPException(status_code=400, detail=f"Unknown currency: {from_curr}")
    
    if to_curr not in EXCHANGE_RATES:
        raise HTTPException(status_code=400, detail=f"Unknown currency: {to_curr}")
    
    # Convert from source to USD, then to target
    usd_amount = request.amount / EXCHANGE_RATES[from_curr]
    target_amount = usd_amount * EXCHANGE_RATES[to_curr]
    
    logger.info(f"✅ Conversion: {request.amount} {from_curr} = {target_amount:.2f} {to_curr}")
    
    return {
        "original_amount": request.amount,
        "original_currency": from_curr,
        "converted_amount": round(target_amount, 2),
        "target_currency": to_curr,
        "usd_equivalent": round(usd_amount, 2),
        "timestamp": datetime.now().isoformat()
    }


@app.post("/receipt/assess")
def assess_receipt(request: ReceiptAssessmentRequest) -> Dict[str, Any]:
    """Assess receipt quality and documentation completeness"""
    logger.info(f"Assessing receipt for {request.claim_category}")
    
    category = request.claim_category.lower()
    if category not in DOCUMENTATION_REQUIREMENTS:
        raise HTTPException(status_code=400, detail=f"Unknown category: {category}")
    
    requirements = DOCUMENTATION_REQUIREMENTS[category]
    
    # Check receipt presence
    has_receipt_check = "PASS" if request.has_receipt else "FAIL"
    if not request.has_receipt:
        logger.warning(f"⚠️ Receipt missing for {category}")
    
    # Check receipt quality
    quality_levels = ["none", "faded", "clear", "complete"]
    min_quality = quality_levels.index(requirements["receipt_quality_min"])
    actual_quality = quality_levels.index(request.receipt_quality) if request.receipt_quality in quality_levels else 0
    
    quality_check = "PASS" if actual_quality >= min_quality else "FAIL"
    if quality_check == "FAIL":
        logger.warning(f"⚠️ Receipt quality insufficient: {request.receipt_quality} < {requirements['receipt_quality_min']}")
    
    # Check documentation completeness
    missing_fields = []
    for field in requirements["required_fields"]:
        if field not in request.documentation_fields or request.documentation_fields[field] is None:
            missing_fields.append(field)
    
    documentation_check = "PASS" if len(missing_fields) == 0 else "FAIL"
    if documentation_check == "FAIL":
        logger.warning(f"⚠️ Missing documentation fields: {missing_fields}")
    
    # Overall assessment
    overall = "PASS" if (has_receipt_check == "PASS" and quality_check == "PASS" and documentation_check == "PASS") else "FAIL"
    
    logger.info(f"Assessment complete: overall={overall}")
    
    return {
        "category": category,
        "has_receipt": request.has_receipt,
        "has_receipt_check": has_receipt_check,
        "receipt_quality": request.receipt_quality,
        "receipt_quality_check": quality_check,
        "required_quality": requirements["receipt_quality_min"],
        "documentation_fields": request.documentation_fields,
        "missing_fields": missing_fields,
        "documentation_check": documentation_check,
        "overall_assessment": overall,
        "timestamp": datetime.now().isoformat()
    }


@app.get("/documentation/requirements/{category}")
def get_documentation_requirements(category: str) -> Dict[str, Any]:
    """Get documentation requirements for category"""
    logger.info(f"Documentation requirements for {category}")
    
    category = category.lower()
    if category not in DOCUMENTATION_REQUIREMENTS:
        raise HTTPException(status_code=404, detail=f"Unknown category: {category}")
    
    requirements = DOCUMENTATION_REQUIREMENTS[category]
    
    return {
        "category": category,
        "requirements": requirements,
        "timestamp": datetime.now().isoformat()
    }


@app.get("/fx/rates")
def get_exchange_rates() -> Dict[str, Any]:
    """Get all supported exchange rates"""
    logger.info("Exchange rates requested")
    
    return {
        "base_currency": "USD",
        "rates": EXCHANGE_RATES,
        "timestamp": datetime.now().isoformat()
    }


if __name__ == "__main__":
    import uvicorn
    logger.info("🚀 Starting MCP Receipts & Documentation Server on port 8102")
    uvicorn.run(app, host="127.0.0.1", port=8102)
