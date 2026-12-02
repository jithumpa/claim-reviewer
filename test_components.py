#!/usr/bin/env python3
"""Quick verification of application components without API key."""

import sys
sys.path.insert(0, '.')

from app.claim_manager import ClaimManager
from app.session_manager import SessionManager
from app.decision_writer import DecisionWriter
from app.audit_logger import AuditLogger
from app.tools.data_tools import DataTools

def test_claim_manager():
    """Test claim intake and storage."""
    print("Testing ClaimManager...")
    cm = ClaimManager()
    
    claim_id = cm.create_claim(
        employee_name="Test Employee",
        expense_date="2024-12-01",
        category="Meals",
        vendor="Test Restaurant",
        amount=50.00,
        currency="USD",
        receipt_attached=True,
        description="Test claim"
    )
    
    claim = cm.get_claim(claim_id)
    assert claim is not None
    assert claim['employee_name'] == "Test Employee"
    assert claim['status'] == "pending"
    
    # List claims
    claims = cm.list_pending_claims()
    assert len(claims) > 0
    assert claim_id in claims
    
    print(f"  ✓ Created claim: {claim_id}")
    print(f"  ✓ Retrieved claim from inbox")
    print(f"  ✓ Listed {len(claims)} pending claims")
    return claim_id

def test_session_manager(claim_id):
    """Test session persistence."""
    print("Testing SessionManager...")
    sm = SessionManager()
    
    # Create session
    claim_data = {"claim_id": claim_id}
    sm.create_session(claim_id, claim_data)
    
    # Retrieve session
    session = sm.get_session(claim_id)
    assert session is not None
    assert session['claim_id'] == claim_id
    
    # Add messages
    sm.add_message(claim_id, "user", "Test question")
    sm.add_message(claim_id, "assistant", "Test response")
    
    # Get history
    history = sm.get_conversation_history(claim_id)
    assert len(history) == 2
    
    print(f"  ✓ Created session for claim {claim_id}")
    print(f"  ✓ Added 2 messages to conversation history")

def test_decision_writer(claim_id):
    """Test decision formatting and storage."""
    print("Testing DecisionWriter...")
    dw = DecisionWriter()
    
    # Create a valid decision
    decision = {
        "decision": "APPROVED",
        "approved_amount": 50.00,
        "rejection_reason": None,
        "policy_article": "meals.md",
        "escalation_target": None,
        "flags": [],
        "message_to_employee": "Your claim has been approved."
    }
    
    # Save decision
    path = dw.save_decision(claim_id, decision)
    assert "outbox" in path
    
    # Retrieve decision
    retrieved = dw.get_decision(claim_id)
    assert retrieved is not None
    assert retrieved['decision'] == "APPROVED"
    
    # Format for display
    formatted = dw.format_decision_for_display(decision)
    assert "CLAIM DECISION" in formatted
    
    print(f"  ✓ Created decision with 7 fields")
    print(f"  ✓ Saved decision to outbox")
    print(f"  ✓ Formatted decision for display")

def test_audit_logger(claim_id):
    """Test audit logging."""
    print("Testing AuditLogger...")
    al = AuditLogger()
    
    # Log tool call
    al.log_tool_call(
        claim_id,
        "lookup_employee",
        {"employee_name": "Test"},
        "Found: Test Employee"
    )
    
    # Log decision
    decision = {
        "decision": "APPROVED",
        "approved_amount": 50.00,
        "rejection_reason": None,
        "policy_article": "test",
        "escalation_target": None,
        "flags": [],
        "message_to_employee": "OK"
    }
    al.log_decision(claim_id, decision)
    
    # Read logs
    logs = al.read_logs(claim_id)
    assert len(logs) >= 2
    
    print(f"  ✓ Logged tool call")
    print(f"  ✓ Logged decision")
    print(f"  ✓ Retrieved {len(logs)} audit entries for claim")

def test_data_tools():
    """Test data access tools."""
    print("Testing DataTools...")
    dt = DataTools()
    
    # Test employee lookup
    result = dt.get_all_employees()
    assert "EMP001" in result or "Alice" in result
    
    # Test policy lookup
    policy = dt.read_expense_policy()
    assert "expense_policy" in policy.lower() or "decision" in policy.lower()
    
    # Test FX rate
    result = dt.check_fx_rate("EUR")
    assert "rate" in result.lower() or "1.08" in result
    
    # Test category lookup
    result = dt.lookup_policy_article("Meals")
    assert "meal" in result.lower() or "business lunch" in result.lower()
    
    print(f"  ✓ Retrieved employee list")
    print(f"  ✓ Retrieved expense policy")
    print(f"  ✓ Retrieved FX rates")
    print(f"  ✓ Retrieved policy articles by category")

def main():
    """Run all tests."""
    print("\n" + "="*70)
    print("EXPENSE CLAIM REVIEWER - COMPONENT VERIFICATION")
    print("="*70 + "\n")
    
    try:
        # Test each component
        claim_id = test_claim_manager()
        print()
        
        test_session_manager(claim_id)
        print()
        
        test_decision_writer(claim_id)
        print()
        
        test_audit_logger(claim_id)
        print()
        
        test_data_tools()
        print()
        
        print("="*70)
        print("✓ ALL COMPONENTS VERIFIED SUCCESSFULLY")
        print("="*70)
        print("\nApplication is ready to run. Next steps:")
        print("1. Set ANTHROPIC_API_KEY in .env file")
        print("2. Run: python3 -m app.main")
        print("\n")
        
        return 0
    
    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {str(e)}")
        return 1
    except Exception as e:
        print(f"\n✗ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
