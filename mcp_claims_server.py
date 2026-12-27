"""
MCP Claims Management Server
Independently configured server for claim management and employee verification
Port: 8101
"""

import json
import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = FastAPI(title="MCP Claims Management Server", version="1.0.0")

# Employee database
EMPLOYEES = {
    "EMP001": {
        "name": "Alice Johnson",
        "department": "Engineering",
        "manager": "Bob Smith",
        "annual_budget": 5000,
        "spent_ytd": 1200
    },
    "EMP002": {
        "name": "Charlie Brown",
        "department": "Sales",
        "manager": "Diana Prince",
        "annual_budget": 7000,
        "spent_ytd": 2300
    },
    "EMP003": {
        "name": "Eve Martinez",
        "department": "Finance",
        "manager": "Frank Wilson",
        "annual_budget": 4000,
        "spent_ytd": 800
    },
    "EMP004": {
        "name": "Grace Lee",
        "department": "Marketing",
        "manager": "Henry Chen",
        "annual_budget": 6000,
        "spent_ytd": 1500
    },
    "EMP005": {
        "name": "Ivan Petrov",
        "department": "Engineering",
        "manager": "Bob Smith",
        "annual_budget": 5000,
        "spent_ytd": 950
    }
}

# Pre-approvals database
PRE_APPROVALS = {
    "PA-2024-12-001": {"employee_id": "EMP001", "category": "travel", "amount": 1500, "approved": True},
    "PA-2024-12-002": {"employee_id": "EMP002", "category": "equipment", "amount": 2000, "approved": True},
    "PA-2024-12-003": {"employee_id": "EMP003", "category": "professional_development", "amount": 500, "approved": True},
}


class EmployeeLookupRequest(BaseModel):
    employee_name: str


class PastClaimsRequest(BaseModel):
    employee_id: str


class PreApprovalRequest(BaseModel):
    pa_number: str
    employee_id: str


@app.get("/health")
def health():
    """Health check endpoint"""
    return {"status": "healthy", "service": "MCP Claims Management Server"}


@app.post("/employee/lookup")
def lookup_employee(request: EmployeeLookupRequest) -> Dict[str, Any]:
    """Lookup employee by name"""
    logger.info(f"Employee lookup: {request.employee_name}")
    
    # Search for employee by name (case-insensitive)
    for emp_id, emp_data in EMPLOYEES.items():
        if request.employee_name.lower() == emp_data["name"].lower():
            remaining_budget = emp_data["annual_budget"] - emp_data["spent_ytd"]
            logger.info(f"✅ Employee found: {emp_data['name']}")
            
            return {
                "employee_id": emp_id,
                "name": emp_data["name"],
                "department": emp_data["department"],
                "manager": emp_data["manager"],
                "annual_budget": emp_data["annual_budget"],
                "spent_ytd": emp_data["spent_ytd"],
                "remaining_budget": remaining_budget,
                "found": True,
                "timestamp": datetime.now().isoformat()
            }
    
    logger.warning(f"❌ Employee not found: {request.employee_name}")
    raise HTTPException(status_code=404, detail=f"Employee not found: {request.employee_name}")


@app.post("/employee/past-claims")
def lookup_past_claims(request: PastClaimsRequest) -> Dict[str, Any]:
    """Get past claims for employee"""
    logger.info(f"Past claims lookup for employee: {request.employee_id}")
    
    if request.employee_id not in EMPLOYEES:
        raise HTTPException(status_code=404, detail=f"Employee not found: {request.employee_id}")
    
    emp_data = EMPLOYEES[request.employee_id]
    
    # Simulate past claims
    past_claims = [
        {
            "claim_id": "CLM-2024-11-001",
            "category": "meals",
            "amount": 450,
            "status": "approved",
            "date": "2024-11-15"
        },
        {
            "claim_id": "CLM-2024-10-005",
            "category": "travel",
            "amount": 750,
            "status": "approved",
            "date": "2024-10-20"
        }
    ]
    
    logger.info(f"✅ Found {len(past_claims)} past claims for {emp_data['name']}")
    
    return {
        "employee_id": request.employee_id,
        "employee_name": emp_data["name"],
        "past_claims": past_claims,
        "total_claimed": sum(c["amount"] for c in past_claims),
        "timestamp": datetime.now().isoformat()
    }


@app.post("/preapproval/verify")
def verify_preapproval(request: PreApprovalRequest) -> Dict[str, Any]:
    """Verify a pre-approval"""
    logger.info(f"Pre-approval verification: {request.pa_number} for {request.employee_id}")
    
    if request.pa_number not in PRE_APPROVALS:
        logger.warning(f"❌ Pre-approval not found: {request.pa_number}")
        return {
            "pa_number": request.pa_number,
            "valid": False,
            "reason": "Pre-approval not found",
            "timestamp": datetime.now().isoformat()
        }
    
    pa_data = PRE_APPROVALS[request.pa_number]
    
    # Verify employee matches
    if pa_data["employee_id"] != request.employee_id:
        logger.warning(f"❌ Pre-approval doesn't match employee")
        return {
            "pa_number": request.pa_number,
            "valid": False,
            "reason": "Pre-approval is for different employee",
            "timestamp": datetime.now().isoformat()
        }
    
    logger.info(f"✅ Pre-approval verified: {request.pa_number}")
    
    return {
        "pa_number": request.pa_number,
        "valid": pa_data["approved"],
        "employee_id": pa_data["employee_id"],
        "category": pa_data["category"],
        "approved_amount": pa_data["amount"],
        "timestamp": datetime.now().isoformat()
    }


@app.get("/employees/all")
def get_all_employees() -> Dict[str, Any]:
    """Get list of all employees"""
    logger.info("Requesting all employees")
    
    employees_list = [
        {
            "id": emp_id,
            "name": emp_data["name"],
            "department": emp_data["department"]
        }
        for emp_id, emp_data in EMPLOYEES.items()
    ]
    
    return {
        "employees": employees_list,
        "total": len(employees_list),
        "timestamp": datetime.now().isoformat()
    }


@app.post("/claim/create")
def create_claim(claim_data: Dict[str, Any]) -> Dict[str, Any]:
    """Record a new claim (for tracking purposes)"""
    logger.info(f"Creating claim for employee: {claim_data.get('employee_name')}")
    
    claim_id = f"CLM-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    return {
        "claim_id": claim_id,
        "created": True,
        "timestamp": datetime.now().isoformat()
    }


if __name__ == "__main__":
    import uvicorn
    logger.info("🚀 Starting MCP Claims Management Server on port 8101")
    uvicorn.run(app, host="127.0.0.1", port=8101)
