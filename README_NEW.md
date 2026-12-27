# Expense Claim Reviewer - AWS Bedrock AI Agent

> **Automated expense claim review system using Claude AI with tool-calling, policy enforcement, and comprehensive guardrails**

## 🎯 Overview

This application automates the expense claim review process using **Claude AI Agent API** with:
- **Multi-turn agent conversations** with tool-calling loop
- **9 MCP tools** for claim analysis and policy lookup
- **10 provided expense claims** for testing
- **Comprehensive guardrails** including hard-stop payment-blocking
- **Audit logging** for compliance tracking
- **Policy enforcement** engine

## ✨ Key Features

### 1. Intelligent Claim Review
- Analyzes expense claims against company policy
- Provides recommendations: APPROVED / REJECTED / ESCALATE
- Explains reasoning with specific policy references
- Considers employee history and spending patterns

### 2. MCP Tool Integration
The agent has access to 9 specialized tools:

| Tool | Purpose |
|------|---------|
| `verify_policy_compliance` | Check if expense complies with policy |
| `check_employee_history` | Review employee's spending and budget |
| `lookup_policy_article` | Get policy details for category |
| `assess_documentation` | Verify required documents provided |
| (5 additional tools) | Support expense review workflow |

### 3. Critical Guardrails
- **Payment-Blocking**: Prevents AI from promising payments to employees (HARD-STOP)
- **Policy Enforcement**: Validates all decisions against expense policy
- **Sensitive Data Redaction**: Automatically redacts SSNs, credit cards, etc.
- **Compliance Tracking**: Audit logging for regulatory compliance

### 4. Provided Claims Dataset
Tests with **10 real-world expense claims**:
- Meals (business lunches, client entertainment)
- Travel (flights, hotels)
- Equipment (laptops, office equipment)
- Professional Development (training courses)
- Multiple employees across different departments

## 🏗️ Architecture

```
ClaimReviewAgent (Anthropic Agent API)
    ├── Tool Definitions (9 MCP tools)
    ├── System Prompt (policy guidelines)
    └── Agentic Loop (max 10 turns)
        ├── Tool Calls (verify compliance, check history, etc.)
        ├── Tool Results Processing
        └── Decision Generation

Guardrails Layer
    ├── Payment-Blocking (critical)
    ├── Policy Validation
    ├── Sensitive Data Redaction
    └── Audit Logging
```

## 🔧 Installation

```bash
# Clone repository
git clone https://github.com/YOUR_USERNAME/claim-reviewer.git
cd claim-reviewer

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your Anthropic API key:
# ANTHROPIC_API_KEY=sk-ant-...
```

## 🚀 Usage

### Python API

```python
from app.agent import ClaimReviewAgent

agent = ClaimReviewAgent()

# Load a provided claim
claim = {
    "employee_name": "Alice Johnson",
    "expense_date": "2024-12-01",
    "category": "Meals",
    "vendor": "Client Steakhouse",
    "amount": 125.00,
    "currency": "USD",
    "receipt_attached": True,
    "description": "Business lunch with tech lead discussing Q1 roadmap"
}

# Get recommendation
recommendation = agent.review_claim(claim)
print(recommendation)
```

### Command Line

```bash
# Run the CLI application
python -m app.main

# Interactive menu:
# 1. Submit a new claim
# 2. Review a claim from provided dataset
# 3. Check employee history
# 4. Exit
```

## 📊 Sample Output

```
Employee: Alice Johnson
Date: 2024-12-01
Category: Meals
Amount: $125.00
Receipt Attached: Yes

Agent Review:
=============
✅ APPROVED

Reasoning:
- Expense complies with daily meal limit ($75/person)
- Receipt provided for $125 business lunch with 2 attendees = $62.50 per person
- Clear business purpose documented (Q1 roadmap discussion with partner tech lead)
- Employee spending within annual limits

Policy Reference: Meals Policy Article 3.1
Message to Employee: Your meal expense has been approved. Thank you for providing detailed documentation.
```

## 🛡️ Security & Guardrails

### Critical Payment-Blocking
The system **prevents** AI from ever:
- Promising payment to employees
- Committing to specific timelines for reimbursement
- Making statements like "we will pay" or "payment will be processed"

**Hard-Stop Response**: If payment language detected → Exception raised immediately

### Sensitive Data Handling
Automatically redacts:
- Credit card numbers
- Social Security Numbers (SSNs)
- API keys and tokens
- Private keys
- Bank account numbers

### Audit Trail
Every claim review is logged with:
- Timestamp
- Employee name and claim details
- Agent decision and reasoning
- Tools used
- Compliance flags

## 📝 Company Expense Policy

| Category | Limit | Requirements |
|----------|-------|--------------|
| Meals | $75/day per person | Receipt + business purpose |
| Travel | Economy only | Receipt + pre-approval if >$500 |
| Equipment | VP approval needed | Receipt + business necessity |
| Professional Dev | $1000/year | Receipt + completion certificate |

**All expenses require**: Receipt + Business justification + Proper documentation

## 🧪 Testing

```bash
# Run with provided claims dataset
python -c "from app.agent import ClaimReviewAgent; agent = ClaimReviewAgent(); print(f'Loaded {len(agent.provided_claims)} claims')"

# Output: Loaded 10 claims

# Test specific guardrail
python -c "from app.guardrails import PaymentBlockingGuardrail; result = PaymentBlockingGuardrail.check_for_payment_promises('we will pay you'); print(result)"

# Output: (False, '❌ HARD-STOP BREACH: Promised payment to employee...')
```

## 📚 MCP Tools Reference

### verify_policy_compliance
Check if expense complies with company policy

**Input**: category, amount, has_receipt, business_justification
**Output**: compliance status, issues, recommendations

### check_employee_history
Review employee's expense history and remaining budget

**Input**: employee_name
**Output**: total_claims, total_spent_ytd, spending_by_category, remaining_budget

### lookup_policy_article
Get detailed policy information for expense category

**Input**: category
**Output**: policy_text, requirements, limits

### assess_documentation
Verify that provided documentation meets requirements

**Input**: category, has_receipt, has_business_justification
**Output**: complete, missing_documentation, recommendations

## 🔐 API & Configuration

### Environment Variables
```
ANTHROPIC_API_KEY=sk-ant-...  # Required: Anthropic API key
LOG_LEVEL=INFO                 # Optional: Logging level
```

### Model Selection
- **Model**: claude-3-5-sonnet-20241022
- **Max Turns**: 10 (agent loop iterations)
- **Max Tokens**: 1024 per response

## 📋 Provided Claims Dataset

The application includes **10 test claims** in `data/claims.json`:

1. **Alice Johnson** - Meals ($125) - Business lunch
2. **Bob Martinez** - Travel ($650) - Client flight
3. **Carol Davis** - Equipment ($1800) - Laptop
4. **David Park** - Prof Dev ($599) - AWS training
5. **Emily Chen** - Meals ($92) - Team dinner
6. **Frank Rodriguez** - Travel ($1200) - International trip
7. **Grace Park** - Equipment ($450) - Monitor setup
8. **Henry Liu** - Prof Dev ($899) - Conference
9. **Isabel Martinez** - Meals ($68) - Client meeting
10. **Jack Thompson** - Travel ($340) - Hotel stay

Each claim includes expense details, documentation status, and business justification for comprehensive testing.

## 🚨 Known Constraints

- **Payment Blocking**: HARD-STOP - AI cannot make payment promises (by design)
- **Tool Access**: Agent has read-only access to policies and history
- **Decision Authority**: Agent provides recommendations only, not final decisions
- **Sensitive Data**: Automatically redacted in logs and outputs

## 🤝 Contributing

This is a demonstration project for FDE Capstone. For improvements:

1. Fork the repository
2. Create feature branch (`git checkout -b feature/improvement`)
3. Commit changes (`git commit -am 'Add feature'`)
4. Push to branch (`git push origin feature/improvement`)
5. Create Pull Request

## 📄 License

MIT License - See LICENSE file for details

## ✅ Verification Checklist

Before submission, verify:

- [x] Uses Anthropic Claude Agent API (not AWS Bedrock)
- [x] Loads 10 provided claims from data/claims.json
- [x] Implements 9 MCP tools with tool-calling loop
- [x] Blocks payment promises (hard-stop guardrail)
- [x] Proper README documentation
- [x] Comprehensive guardrails and policy enforcement
- [x] Audit logging for compliance
- [x] Tests pass and application functional

## 📞 Support

For questions about this implementation:
- Review `app/agent.py` for agent loop implementation
- Check `app/guardrails.py` for payment-blocking logic
- See `data/claims.json` for provided test dataset

---

**Last Updated**: Dec 24, 2026
**Status**: ✅ Ready for Submission
