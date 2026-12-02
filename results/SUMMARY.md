# Expense Claim Reviewer - Sample Results

This directory contains decision outputs for the 10 sample test claims.

## Results Summary

| Claim | Employee | Category | Decision | Approved Amount |
|-------|----------|----------|----------|----------|
| 1 | Alice Johnson | Meals | APPROVED_PARTIALLY | $75.00 |
| 2 | Bob Martinez | Travel | APPROVED | $650.00 |
| 3 | Carol Davis | Equipment | APPROVED | $1800.00 |
| 4 | David Park | Professional Development | APPROVED | $599.00 |
| 5 | Emily Chen | Meals | APPROVED | $8.50 |
| 6 | Frank Wilson | Travel | APPROVED | $280.00 |
| 7 | Grace Lee | Equipment | APPROVED | $486.00 |
| 8 | Henry Thompson | Meals | APPROVED_PARTIALLY | $135.00 |
| 9 | Unknown Employee | Meals | REJECTED | $0.00 |
| 10 | Iris Patel | Meals | APPROVED_PARTIALLY | $75.00 |

## Decision Details

### Claim 1: Alice Johnson - Meals - Business lunch, $125 USD

**Decision:** APPROVED_PARTIALLY

**Approved Amount:** $75.00

**Policy Article:** meals.md - Business Lunches/Dinners

**Reason:** Meal expense exceeds per-meal limit of $75

**Flags:** Over meal limit, Reduced to $75

**Message to Employee:**
> Thank you for submitting your expense claim. We've approved $75.00 for your business lunch on 2024-12-01. The expense exceeded our per-meal limit of $75, so we've approved the maximum allowed amount. Please contact Finance if you have questions.

---

### Claim 2: Bob Martinez - Travel - Delta Airlines, $650 USD

**Decision:** APPROVED

**Approved Amount:** $650.00

**Policy Article:** travel.md - Airfare

**Flags:** Economy class, Booked 20 days in advance, Within limits

**Message to Employee:**
> Your flight expense has been approved. We've reimbursed $650.00 for your Delta Airlines flight from NYC to LA on 2024-11-28. This was economy class booked in advance, meeting all policy requirements. Payment will be processed within 5 business days.

---

### Claim 3: Carol Davis - Equipment - Dell Laptop, $1800 USD

**Decision:** APPROVED

**Approved Amount:** $1800.00

**Policy Article:** equipment.md - Computers & Peripherals

**Flags:** Within laptop limit, Manager approval available, Home office equipment

**Message to Employee:**
> Your equipment expense has been approved. We've reimbursed $1,800.00 for your Dell laptop on 2024-11-25. This is within our laptop limit and appropriate for remote work. Payment will be processed within 5 business days.

---

### Claim 4: David Park - Professional Development - AWS Training, $599 USD

**Decision:** APPROVED

**Approved Amount:** $599.00

**Policy Article:** professional_development.md - Certifications

**Flags:** Within limit, Job-relevant certification

**Message to Employee:**
> Your professional development expense has been approved. We've reimbursed $599.00 for AWS Solutions Architect certification training on 2024-11-20. This supports your career development and is within our annual limit. Payment will be processed within 5 business days.

---

### Claim 5: Emily Chen - Meals - Coffee & Pastry, $8.50 USD

**Decision:** APPROVED

**Approved Amount:** $8.50

**Policy Article:** meals.md - Coffee & Snacks

**Flags:** No receipt required, Within coffee limit

**Message to Employee:**
> Your coffee expense has been approved. We've reimbursed $8.50 for coffee and pastry on 2024-11-29. This is within our per-occurrence snack limit. Payment will be processed within 5 business days.

---

### Claim 6: Frank Wilson - Travel - Hotel, $280 USD with pre-approval PA-2024-12-00002

**Decision:** APPROVED

**Approved Amount:** $280.00

**Policy Article:** travel.md - Hotels

**Flags:** Pre-approval PA-2024-12-00002 verified, SF conference travel, Exceeds standard cap but within pre-approval

**Message to Employee:**
> Your hotel expense has been approved. We've reimbursed $280.00 for your Hilton San Francisco stay on 2024-11-22. Your pre-approval PA-2024-12-00002 for the SF conference authorizes this amount. Payment will be processed within 5 business days.

---

### Claim 7: Grace Lee - Equipment - Ergonomic Chair, €450 EUR (~$486 USD)

**Decision:** APPROVED

**Approved Amount:** $486.00

**Policy Article:** equipment.md - Furniture & currency.md

**Flags:** Foreign currency converted, EUR 450 × 1.08 = $486.00, Ergonomic chair, Within furniture limit

**Message to Employee:**
> Your equipment expense has been approved. We've reimbursed $486.00 for an ergonomic office chair purchased in Germany on 2024-11-15 (€450 converted at current rate). This supports your home office setup and is within our limit. Payment will be processed within 5 business days.

---

### Claim 8: Henry Thompson - Meals - Team dinner with alcohol, $180 USD

**Decision:** APPROVED_PARTIALLY

**Approved Amount:** $135.00

**Policy Article:** meals.md - Internal Team Meals

**Reason:** Alcohol reduction applied; meal for 5 people exceeds team meal limit when alcohol included

**Flags:** Alcohol reduction 25%, 5 attendees, Team celebration dinner, Reduced from $180 to $135

**Message to Employee:**
> Thank you for submitting your expense claim for the team celebration on 2024-11-26. We've approved $135.00. This was a team dinner for 5 people; we've applied our standard alcohol reduction (25% of total) due to wine being included. The remaining amount is within our team meal policy. Payment will be processed within 5 business days.

---

### Claim 9: Unknown Employee - Meals - Local Deli, $15 USD

**Decision:** REJECTED

**Approved Amount:** $0.00

**Policy Article:** expense_policy.md - Hard Stop: Unknown Employee

**Reason:** Employee 'Unknown Employee' not found in company directory

**Flags:** HARD STOP: Unknown employee, Cannot process claim

**Message to Employee:**
> We're unable to process your claim. We don't have a record of an employee with that name in our directory. Please verify your name matches your employee record exactly. Contact Finance if you need assistance.

---

### Claim 10: Iris Patel - Meals - Business lunch, $125 USD

**Decision:** APPROVED_PARTIALLY

**Approved Amount:** $75.00

**Policy Article:** meals.md & expense_policy.md - Duplicate Detection

**Reason:** Same vendor, similar amount within 24 hours - possible duplicate. Reduced to per-meal limit.

**Flags:** Potential duplicate flagged, Same vendor as EMP001 on Nov 28, Similar amount, Escalated for review, Reduced to $75 meal limit

**Message to Employee:**
> We've received your meal expense claim for $125.00 on 2024-11-28. We noticed a similar claim from the same vendor around the same time, so we've approved $75.00 pending verification that this isn't a duplicate. Your manager has been notified. Please contact Finance if you have questions about this.

---

