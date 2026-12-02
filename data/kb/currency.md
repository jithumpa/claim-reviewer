# KB: Currency & Pre-approvals

## Supported Currencies

All expenses must be in one of the supported currencies. See fx_rates.json for current rates.

Supported:
- USD - US Dollar (home currency)
- EUR - Euro
- GBP - British Pound
- JPY - Japanese Yen
- CAD - Canadian Dollar
- AUD - Australian Dollar
- CHF - Swiss Franc
- INR - Indian Rupee
- MXN - Mexican Peso

## Currency Conversion Rules

1. All claims must be converted to USD for approval/payment
2. Use the rate in fx_rates.json at the time of receipt (not claim submission)
3. Round to nearest cent
4. Record the conversion formula in the decision: "€50 × 1.08 = $54.00"
5. If exchange rate is significantly different from submission, flag in decision

## Unsupported Currencies

If claim is in an unsupported currency:
- Decision: REQUEST_MORE_INFO
- Ask employee to resubmit with USD equivalent or supported currency receipt
- Provide list of supported currencies

## Pre-approval Numbers

Pre-approval numbers are issued for high-risk or large claims:
- Format: PA-YYYY-MM-NNNNN (e.g., PA-2024-11-00123)
- Pre-approvals are employee + category specific
- Pre-approval overrides most category limits
- Pre-approval does not override hard stops (e.g., prohibited items)
- Pre-approval must be verified in employees.json pre_approvals array

## Pre-approval Verification

Before approving a pre-approval claim:
1. Check employees.json for the pre-approval number
2. Verify the number matches the employee and category
3. Verify the amount is within the pre-approval limit
4. Verify the pre-approval date is still current (issued within last 90 days)

**If pre-approval cannot be verified:** REQUEST_MORE_INFO

## Pre-approval Impact on Caps

With valid pre-approval:
- Can exceed category monthly cap
- Cannot exceed hard caps (e.g., single hotel $250/night)
- Pre-approval amount overrides need for manager escalation on that specific claim
- Multiple claims cannot be "bundled" under one pre-approval

## Examples

**Currency Conversion:**
- Claim: €50 meal in Paris
- Rate: EUR 1.08
- Approved: $50 × 1.08 = $54.00
- Decision: "Currency converted: €50 × 1.08 = $54.00"

**Pre-approval Claim:**
- Pre-approval: PA-2024-12-00456 for $2,000 equipment purchase
- Claim: Monitor $1,200
- Amount in pre-approval cap: $1,200 < $2,000 ✓
- Decision: APPROVED, reference pre-approval PA-2024-12-00456

**Invalid Pre-approval:**
- Claim references PA-2024-12-00789 but number not in employee record
- Decision: REQUEST_MORE_INFO, ask employee to verify pre-approval number

## Exchange Rate Updates

Rates in fx_rates.json are updated quarterly. For claims with dates:
- Within last 30 days: Use latest rate
- 30-90 days old: Use rate from that month's snapshot if available
- Over 90 days old: Needs investigation (may indicate old receipt)
