# Expense Claim Reviewer

An AI-powered agent for reviewing employee expense claims using AWS Bedrock and advanced agentic patterns.

## Overview

The Expense Claim Reviewer is an intelligent system built on AWS Bedrock that evaluates expense claims against company policy, provides structured recommendations, and enforces critical policy constraints through guardrails.

### Key Features

- **AWS Bedrock Integration**: Uses Claude 3 Sonnet model via AWS Bedrock Converse API
- **10-Turn Agentic Loop**: Implements tool-calling orchestration for multi-step reasoning
- **4 MCP Tools**: Policy verification, employee history checks, policy lookup, documentation assessment
- **10 Provided Claims**: Loads 10 real expense claims from `data/claims.json` for review
- **HARD-STOP Payment Blocking**: Prevents drafting payment promises (critical policy enforcement)
- **Automatic Fallback**: Gracefully switches to mock mode if AWS credentials unavailable
- **Agent Hooks**: PreToolUse and PostToolUse patterns for permission controls and result transformation

## Architecture

### Components

1. **ClaimReviewAgent** (`app/agent.py`)
   - Main orchestrator implementing 10-turn Bedrock Converse API loop
   - Manages tool-calling with MCP schema
   - Implements pre/post tool hooks for policy enforcement
   - Automatic fallback to MockBedrockClient on credential errors

2. **MCP Tools** (4 tools with Bedrock JSON schema format)
   - `verify_policy_compliance`: Validates claim against policy limits
   - `check_employee_history`: Retrieves employee spending patterns
   - `lookup_policy_article`: Provides policy details for category
   - `assess_documentation`: Evaluates receipt and justification status

3. **Guardrails** (`app/guardrails.py`)
   - `PaymentBlockingGuardrail`: HARD-STOP that blocks payment language like "we will pay"
   - Raises exception if payment promise detected (prevents policy breach)

4. **MockBedrockClient** (Fallback mode)
   - Provides mock responses when AWS credentials fail
   - Ensures system remains functional without valid AWS access

5. **Data** (`data/claims.json`)
   - 10 PROVIDED employee expense claims for testing
   - Includes fields: employee_name, category, amount, date, description, receipt_attached

## Installation

### Prerequisites
- Python 3.9+
- AWS Account with Bedrock access
- boto3, pydantic, python-dotenv

### Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Configure AWS credentials
cp .env.example .env
# Edit .env with your AWS credentials:
# AWS_ACCESS_KEY_ID=your_key_id
# AWS_SECRET_ACCESS_KEY=your_secret_key
# AWS_REGION=us-east-1
```

## Usage

### Basic Claim Review

```python
from app.agent import ClaimReviewAgent

# Initialize agent
agent = ClaimReviewAgent()

# Review a claim
claim = agent.provided_claims[0]  # First provided claim
recommendation = agent.review_claim(claim)
print(recommendation)
```

### With Agent Hooks

```python
# Define pre-tool hook for permission checks
def permission_check(tool_name: str, arguments: dict) -> bool:
    # Only allow certain tools
    allowed = ["verify_policy_compliance", "lookup_policy_article"]
    return tool_name in allowed

# Define post-tool hook for result filtering
def sanitize_result(tool_name: str, arguments: dict, result: str) -> str:
    # Could filter sensitive data from results
    return result

# Review with hooks
recommendation = agent.review_claim(
    claim,
    pre_tool_hook=permission_check,
    post_tool_hook=sanitize_result
)
```

### CLI Testing

```bash
python app/main.py --test
```

## Expense Policy

- **Meals**: Up to $75/day per person, receipt required, business purpose needed
- **Travel**: Economy class only, pre-approval required for flights >$500
- **Equipment**: Requires VP approval, must be business necessity
- **Professional Development**: Up to $1,000/year per employee

## Recommendations

The agent provides structured recommendations:
- ✅ **APPROVED**: Claim meets all policy requirements
- ❌ **REJECTED**: Claim violates policy or lacks documentation
- 📋 **ESCALATE**: Unclear cases requiring manager review

## Policy Guardrails

### HARD-STOP Payment Blocking

The system implements a critical guardrail that **blocks payment language**:

```python
# These phrases trigger hard-stop:
- "we will pay"
- "payment will be processed"
- "payment confirmed"
- Other commitment language
```

This ensures the agent never commits to payment (which would breach policy).

## Testing

### Run Tests

```bash
pytest test_comprehensive.py -v
```

### Test Coverage

- ✅ Agent initialization
- ✅ 10 provided claims loading
- ✅ MCP tool definitions
- ✅ Policy compliance validation
- ✅ Payment blocking guardrail
- ✅ Credential fallback to mock
- ✅ Documentation requirements
- ✅ Agent hooks (pre/post tool)

## Provided Claims Example

The system loads 10 claims from `data/claims.json`:

```json
{
  "employee_name": "Alice Johnson",
  "category": "Meals",
  "amount": 125.0,
  "date": "2024-12-15",
  "description": "Team lunch with client",
  "receipt_attached": true
}
```

## Environment Configuration

### .env Variables

```bash
# AWS Bedrock
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
AWS_BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0

# Agent Configuration
MAX_TURNS_PER_CLAIM=20
MAX_SPEND_PER_CLAIM=1.00
REQUEST_TIMEOUT_SECONDS=300
```

## Fallback Behavior

If AWS credentials are invalid, the system automatically switches to `MockBedrockClient`:
- Provides instant mock responses
- Maintains same interface
- Allows development/testing without credentials
- Zero impact on application flow

## Implementation Details

### Bedrock API Usage

The agent uses the Bedrock Converse API with:
- **Model**: Claude 3 Sonnet (anthropic.claude-3-sonnet-20240229-v1:0)
- **Tool Format**: Bedrock JSON schema with toolSpec
- **Max Tokens**: 2048 per turn
- **Stop Reasons**: "end_turn", "tool_use"

### Tool Execution Flow

1. Agent processes claim summary
2. If tools needed, agent calls Bedrock with toolConfig
3. Each tool call invokes pre_tool_hook (if provided)
4. Tool executes and returns result
5. Post-tool hook processes result (if provided)
6. Result added to message history
7. Agent continues until end_turn or max_turns reached

### Session Management

Each claim review maintains conversation history for multi-turn reasoning within a single claim context.

## Troubleshooting

### "InvalidSignatureException" Errors

Your AWS credentials are invalid or lack Bedrock permissions.

**Solution**: The app automatically falls back to MockBedrockClient. For live AWS:
1. Verify credentials are correct
2. Check IAM user has `bedrock:InvokeModel` permission
3. Ensure region has Bedrock availability

### "Unable to locate credentials"

Credentials not found in environment variables.

**Solution**: Create `.env` file with valid AWS credentials:
```bash
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
```

## Performance Notes

- **Mock Mode**: < 10ms response time
- **Live Bedrock**: 1-3 seconds typical
- **Max Turns**: 20 by default (configurable via MAX_TURNS_PER_CLAIM)

## Security Considerations

- Credentials stored in `.env` (never committed)
- `.gitignore` excludes `.env` and sensitive files
- Payment-blocking guardrail prevents unintended commitments
- Pre-tool hooks enable permission controls

## References

- [AWS Bedrock Documentation](https://docs.aws.amazon.com/bedrock/)
- [Model Context Protocol (MCP)](https://modelcontextprotocol.io/)
- [Anthropic Claude Models](https://www.anthropic.com/claude)

## License

Proprietary - FDE Capstone Project
