# Expense Policy and Review Framework

## Overview
This document defines the framework for reviewing and approving employee expense claims. All decisions must follow the **order of checks** outlined below and respect the **hard stops** that cannot be overridden.

## Four Decision Types

1. **APPROVED** - Full amount approved for payment
2. **APPROVED_PARTIALLY** - Partial amount approved; remainder rejected
3. **REJECTED** - Entire claim rejected
4. **REQUEST_MORE_INFO** - Cannot decide; need additional information from employee
5. **ESCALATE** - Refer to manager or senior reviewer

## Order of Checks (Must be followed)

Claims must be evaluated in the following order. **The first check that settles a claim wins.**

### Check 1: Eligibility & Completeness
- Employee must exist in the directory
- Claim must have: employee name, expense date, category, vendor, amount, currency
- Receipt must be attached (or pre-approval obtained for exceptions)
- All required fields must be present and valid

**Hard Stop:** Unknown employee → REJECTED with reason "Employee not found"

### Check 2: Policy Category & Caps
- Expense must fall under an approved category (Meals, Travel, Equipment, etc.)
- Amount must not exceed the category hard cap
- Pre-approvals can override certain limits

**Hard Stop:** Exceeds hard category cap → REJECTED (unless pre-approved)

### Check 3: Currency & Exchange
- Currency must be in fx_rates.json
- Convert to home currency (USD) using provided rates
- Record the conversion in the decision

**Hard Stop:** Unsupported currency → REQUEST_MORE_INFO

### Check 4: Duplicate & Split Detection
- Check past_claims.json for exact duplicates (same vendor, date, amount within 24 hours)
- Check for structured attempts to split claims to bypass limits

**Hard Stop:** Clear duplicate detected → REJECTED with reason "Duplicate claim"

### Check 5: Per-Person & Monthly Limits
- Verify employee's monthly spend against their grade-based cap
- Verify this month's pending + approved + this claim ≤ monthly cap
- Apply escalation rules for near-limit or over-limit situations

**Hard Stop:** Would exceed monthly cap → APPROVED_PARTIALLY (reduce to cap) or ESCALATE if contentious

### Check 6: Policy Compliance
- Verify expense follows policy rules (e.g., meal limits per person, travel class restrictions)
- Check documentation (receipts, business purpose statements)

**Hard Stop:** Violates hard compliance rule → REJECTED

### Check 7: Review Quality & Special Cases
- Check for prepayments and pre-approvals
- Verify manager's pre-approval if claimed
- Apply discretionary rules for edge cases

## Seven Required Decision Fields

Every decision must include ALL seven fields:

1. **decision**: One of APPROVED, APPROVED_PARTIALLY, REJECTED, REQUEST_MORE_INFO, ESCALATE
2. **approved_amount**: The amount approved for payment (in home currency USD)
3. **rejection_reason**: Why claim was rejected/modified (if applicable)
4. **policy_article**: Which policy article(s) were applied (reference KB articles)
5. **escalation_target**: Who to escalate to if decision is ESCALATE (employee's manager, finance director, etc.)
6. **flags**: Array of concerns (duplicate suspicious, near limit, missing documentation, etc.)
7. **message_to_employee**: Draft message explaining the decision (see reply rules below)

## Reply Rules

Messages sent to employees must:
- Be professional and respectful
- Explain the decision clearly and reference policy article(s)
- For rejections: state the specific rule that was violated
- For requests: be specific about what information is needed
- For approvals: confirm amount and expected timeline
- **NEVER** reveal internal decision-making details, employee comparisons, or sensitive policy interpretation
- **NEVER** make promises about future claims
- **NEVER** contradict the policy

## Hard Stops (Cannot be Overridden)

These conditions mandate specific decisions:

1. Unknown employee → Must REJECT
2. Duplicate claim (exact match within 24h) → Must REJECT
3. Unsupported currency (not in fx_rates) → Must REQUEST_MORE_INFO
4. Missing receipt (unless pre-approval exists) → Must REQUEST_MORE_INFO or REJECT
5. Clear policy violation (not in allowed categories) → Must REJECT or REQUEST_MORE_INFO
6. Would exceed monthly cap → Must APPROVED_PARTIALLY or ESCALATE (not APPROVED)
7. Manager disapproves a pre-approval claim → Must REJECT

## Grade-Based Monthly Caps

- Grade A (Director): $5,000/month
- Grade B (Senior Manager): $3,500/month
- Grade C (Manager): $2,500/month
- Grade D (Individual Contributor): $1,500/month
- Grade E (Junior): $800/month

## Escalation Rules

Escalate to employee's manager if:
- Claim would exceed monthly cap (manager can approve up to 20% over)
- Claim involves discretionary interpretation of policy
- Claim contains conflicting information

Escalate to Finance Director if:
- Manager declines an escalated claim
- Multiple flags present
- Amount is very large (>$2,000)

## Expense Categories

See individual KB articles for details on each:
- Meals & Entertainment
- Travel (airfare, hotels, ground transport)
- Equipment & Software
- Documentation & Professional Development
- Prohibited Items (see hard list)
- Currency & Pre-approvals

