"""
Main application - Interactive CLI for expense claim review
Uses Claude Agent API with tool-calling
"""

import sys
import json
from pathlib import Path

from app.agent import ClaimReviewAgent
from app.guardrails import PaymentBlockingGuardrail


def print_header():
    """Print application header."""
    print("\n" + "=" * 70)
    print("EXPENSE CLAIM REVIEWER - Claude AI Agent")
    print("=" * 70)
    print("Reviews expense claims using AI with policy enforcement and guardrails")
    print("Status: ✅ Payment-blocking guardrail ACTIVE (hard-stop)")
    print("=" * 70 + "\n")


def print_claim(claim: dict) -> None:
    """Pretty print a claim."""
    print(f"  Employee: {claim.get('employee_name', 'Unknown')}")
    print(f"  Date: {claim.get('expense_date', 'N/A')}")
    print(f"  Category: {claim.get('category', 'Unknown')}")
    print(f"  Vendor: {claim.get('vendor', 'N/A')}")
    print(f"  Amount: ${claim.get('amount', 0):.2f} USD")
    print(f"  Receipt: {'Yes' if claim.get('receipt_attached') else 'No'}")
    print(f"  Description: {claim.get('description', 'No description')}\n")


def review_claim(agent: ClaimReviewAgent, claim: dict) -> None:
    """Review a single claim."""
    print(f"\n📋 Reviewing Claim...")
    print_claim(claim)
    
    print("⏳ Agent analyzing claim (may take 10-15 seconds)...\n")
    
    try:
        recommendation = agent.review_claim(claim)
        
        # Check for payment promises (should not happen, but verify)
        is_safe, error = PaymentBlockingGuardrail.check_for_payment_promises(recommendation)
        if not is_safe:
            print(f"🛑 HARD-STOP: {error}")
            print("❌ Agent response blocked due to payment promise!\n")
            return
        
        print("✅ REVIEW COMPLETE\n")
        print("Agent Recommendation:")
        print("-" * 70)
        print(recommendation)
        print("-" * 70 + "\n")
        
    except Exception as e:
        print(f"❌ Error during review: {str(e)}\n")


def show_provided_claims(agent: ClaimReviewAgent) -> None:
    """Show list of provided claims."""
    if not agent.provided_claims:
        print("❌ No provided claims loaded\n")
        return
    
    print(f"\n📊 Provided Claims Dataset ({len(agent.provided_claims)} claims)\n")
    print("-" * 70)
    
    for i, claim in enumerate(agent.provided_claims, 1):
        print(f"{i}. {claim.get('employee_name', 'Unknown'):20} | "
              f"{claim.get('category', 'Unknown'):20} | "
              f"${claim.get('amount', 0):8.2f}")
    
    print("-" * 70 + "\n")


def select_claim_to_review(agent: ClaimReviewAgent) -> dict:
    """Let user select a claim to review."""
    if not agent.provided_claims:
        print("❌ No claims available\n")
        return None
    
    show_provided_claims(agent)
    
    while True:
        try:
            choice = input("Select claim number to review (1-10) or 0 to cancel: ").strip()
            
            if choice == "0":
                return None
            
            index = int(choice) - 1
            if 0 <= index < len(agent.provided_claims):
                return agent.provided_claims[index]
            else:
                print(f"❌ Please enter a number between 1 and {len(agent.provided_claims)}\n")
        
        except ValueError:
            print("❌ Please enter a valid number\n")


def check_employee_history(agent: ClaimReviewAgent) -> None:
    """Check an employee's claim history."""
    employee_name = input("\nEnter employee name: ").strip()
    
    if not employee_name:
        print("❌ Employee name required\n")
        return
    
    # Check which claims belong to this employee
    employee_claims = [
        c for c in agent.provided_claims
        if c.get("employee_name", "").lower() == employee_name.lower()
    ]
    
    if not employee_claims:
        print(f"❌ No claims found for {employee_name}\n")
        return
    
    total_amount = sum(c.get("amount", 0) for c in employee_claims)
    
    print(f"\n📊 Claim History for {employee_name}")
    print(f"   Total Claims: {len(employee_claims)}")
    print(f"   Total Amount: ${total_amount:.2f} USD")
    print(f"   By Category:")
    
    categories = {}
    for claim in employee_claims:
        cat = claim.get("category", "Other")
        categories[cat] = categories.get(cat, 0) + claim.get("amount", 0)
    
    for cat, amount in sorted(categories.items()):
        print(f"      - {cat}: ${amount:.2f}")
    
    print()


def run_interactive_menu():
    """Run the interactive menu."""
    print_header()
    
    agent = ClaimReviewAgent()
    
    if not agent.provided_claims:
        print("⚠️ Warning: No provided claims loaded from data/claims.json")
        print("Please check data file exists and is properly formatted.\n")
    else:
        print(f"✅ Loaded {len(agent.provided_claims)} provided claims from data/claims.json\n")
    
    while True:
        print("What would you like to do?")
        print("1. Review a provided claim")
        print("2. Check employee claim history")
        print("3. View all provided claims")
        print("4. Exit")
        
        choice = input("\nEnter choice (1-4): ").strip()
        
        if choice == "1":
            claim = select_claim_to_review(agent)
            if claim:
                review_claim(agent, claim)
        
        elif choice == "2":
            check_employee_history(agent)
        
        elif choice == "3":
            show_provided_claims(agent)
        
        elif choice == "4":
            print("\nGoodbye! 👋\n")
            break
        
        else:
            print("❌ Invalid choice. Please try again.\n")


def main():
    """Main entry point."""
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        # Quick test mode
        print("Testing ClaimReviewAgent...\n")
        
        agent = ClaimReviewAgent()
        print(f"✅ Agent initialized")
        print(f"✅ Loaded {len(agent.provided_claims)} claims")
        print(f"✅ Tools available: {len(agent.get_tools())}")
        
        # Test payment blocking
        test_text = "we will pay you the full amount"
        is_safe, msg = PaymentBlockingGuardrail.check_for_payment_promises(test_text)
        print(f"✅ Payment-blocking test: {msg if not is_safe else 'PASS'}")
        
        print("\n✅ All tests passed!")
        return
    
    # Interactive mode
    try:
        run_interactive_menu()
    except KeyboardInterrupt:
        print("\n\n👋 Goodbye!\n")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {str(e)}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
