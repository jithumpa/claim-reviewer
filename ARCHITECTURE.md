# Expense Claim Reviewer - Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    User Interface (CLI)                      │
│  - Accept claim input                                        │
│  - Display claim review results                              │
│  - Support follow-up conversations                           │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              Claim Reviewer Application                      │
│  - Intake manager (save claims to inbox/)                    │
│  - Session manager (persistent conversations)               │
│  - Decision writer (save to outbox/)                         │
│  - Audit logger (all actions)                               │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│          Claude Agent (with tool calls)                      │
│  - Analyze claim against policy                             │
│  - Make structured decision (7 fields)                      │
│  - Generate message to employee                             │
└──────────────────────┬──────────────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        ▼              ▼              ▼
   ┌─────────┐  ┌──────────┐  ┌─────────────┐
   │ In-Proc │  │ In-Proc  │  │  External   │
   │  MCP    │  │  Tools   │  │ MCP Server  │
   │ Server  │  │          │  │ (stdio)     │
   └────┬────┘  └────┬─────┘  └──────┬──────┘
        │             │               │
        ├─────────────┼───────────────┤
        │             │               │
   ┌────▼─────────────▼───────────────▼──────┐
   │  Tools Available to Agent:                │
   │  1. read_claim(claim_id)                  │
   │  2. lookup_employee(name)                 │
   │  3. lookup_past_claims(employee_id)       │
   │  4. lookup_policy_article(category)       │
   │  5. check_fx_rate(currency)               │
   │  6. verify_preapproval(pa_number)         │
   │  7. list_inbox_claims()                   │
   │  8. save_decision(claim_id, decision)     │
   └───────────────────────────────────────────┘
        │
        ▼
   ┌─────────────────────┐
   │  Data Files:        │
   │  - inbox/           │
   │  - outbox/          │
   │  - data/            │
   │  - sessions/        │
   │  - audit.log        │
   └─────────────────────┘
```

## Component Details

### 1. User Interface (CLI)
- **Main loop**: Ask user for action (new claim, review claim, follow-up)
- **Claim intake**: Form to collect claim details
- **Review display**: Show agent's decision + message in readable format
- **Session persistence**: User can exit and return to claim conversation

### 2. Core Application
- **claim_manager.py**: Handle intake (R1) - save claims with unique IDs
- **session_manager.py**: Manage agent conversations (R3) - save/restore context
- **decision_writer.py**: Format and save decisions to outbox/ (R2)
- **audit_logger.py**: Log all tool calls and decisions (R5)

### 3. MCP Servers (R4)

#### In-Process MCP Server (SDK)
- **Built with**: `create_sdk_mcp_server()`
- **Tools**:
  1. `read_claim(claim_id)` → reads from inbox/
  2. `lookup_employee(name)` → queries employees.json
  3. `verify_preapproval(pa_number)` → checks employee pre-approvals
  4. All policy lookup and data access tools

#### External MCP Server (stdio)
- **Built with**: Custom Python script using stdio protocol
- **Purpose**: Read claims from inbox directory
- **Tool**: `list_inbox_claims()` → returns all pending claims

### 4. Claude Agent Loop (R2)
- **Model**: Claude 3.5 Sonnet (or configurable)
- **System prompt**: Instructs agent on policy, order of checks, hard stops
- **Tool calling**: Agent decides which tools to call and in what order
- **Bounds** (R5):
  - Max 20 turns per claim
  - Max spend limit: $1.00 per claim review
  - Timeout: 5 minutes per claim
- **Hooks** (R5):
  - Before tool call: Log and validate tool parameters
  - After tool call: Log result and check for violations
  - Before decision: Validate decision has all 7 fields

### 5. Tools (via MCP)
Each tool has:
- Clear description (for model to decide when to call)
- Input validation (error messages for bad input)
- Proper error handling (never crash, always respond)

**Data Access Tools:**
- `read_claim(claim_id)`: Get full claim from inbox/
- `lookup_employee(name)`: Find employee in employees.json
- `lookup_past_claims(employee_id)`: Get employee's past claims
- `check_fx_rate(currency)`: Get exchange rate from fx_rates.json
- `verify_preapproval(pa_number, employee_id)`: Check if pre-approval is valid
- `lookup_policy_article(category)`: Get KB article for category
- `list_inbox_claims()`: See all pending claims in inbox/ (external server)

**Decision Tools:**
- `save_decision(claim_id, decision_object)`: Save 7-field decision to outbox/

### 6. Session Management (R3)
- **Storage**: `sessions/` folder with one JSON file per claim
- **Contents**: Claim ID, all agent messages, tool calls, current decision
- **Persistence**: After restart, user can say "continue claim CLM-XXX" and agent resumes
- **Decision updates**: If follow-up changes decision, outbox/ decision is updated

### 7. Guardrails (R5)
- **Tool allow-list**: Only the MCP-exposed tools, no shell/file access
- **Audit hook**: Every tool call logged to audit.log with timestamp
- **Parameter validation**: Each tool rejects invalid input gracefully
- **Bounds**: Turn and spend limits prevent runaway agents
- **Text handling**: Treat claim text as data, never execute it

### 8. Order of Checks (Policy Compliance - R6)
Enforced in system prompt AND in tool implementations:
1. Eligibility & completeness (via tool validation)
2. Policy category & caps (via policy lookup tools)
3. Currency & exchange (via fx_rate tools)
4. Duplicate & split detection (via past_claims lookup)
5. Per-person & monthly limits (via employee lookup)
6. Policy compliance (via policy articles)
7. Review quality & special cases (agent decision logic)

## File Structure
```
claim reviewer/
├── data/
│   ├── expense_policy.md
│   ├── employees.json
│   ├── past_claims.json
│   ├── fx_rates.json
│   ├── claims.json
│   └── kb/
│       ├── meals.md
│       ├── travel.md
│       ├── equipment.md
│       ├── professional_development.md
│       ├── prohibited_items.md
│       └── currency.md
├── inbox/                    # Incoming claims (created by intake)
├── outbox/                   # Reviewed decisions (created by agent)
├── sessions/                 # Agent conversation state (for follow-ups)
├── results/                  # For deliverable: all 10 sample decisions
├── evidence/                 # For deliverable: screenshots/traces
├── app/
│   ├── __init__.py
│   ├── main.py              # CLI entry point
│   ├── claim_manager.py     # R1 - Intake
│   ├── session_manager.py   # R3 - Sessions
│   ├── decision_writer.py   # Format decisions
│   ├── audit_logger.py      # R5 - Audit hooks
│   ├── mcp_server.py        # R4 - In-process MCP server
│   ├── external_mcp.py      # R4 - External MCP server
│   └── tools/
│       ├── __init__.py
│       ├── data_tools.py    # read_claim, lookup_employee, etc.
│       ├── policy_tools.py  # Policy lookups
│       └── decision_tools.py # save_decision
├── .env.example
├── .env                      # (not committed)
├── requirements.txt
└── README.md
```

## Data Flow for a Claim Review

1. **User enters claim** → app/main.py
2. **Claim saved to inbox/CLM-XXXXX.json** → claim_manager.py
3. **User requests review** → main.py
4. **Session created in sessions/CLM-XXXXX.json** → session_manager.py
5. **Agent loop starts**:
   - System prompt loaded (policy + hard stops)
   - Claim ID passed to agent
   - Agent calls tools: read_claim, lookup_employee, lookup_past_claims, etc.
   - Each tool call logged to audit.log → audit_logger.py
   - Agent generates decision with all 7 fields
6. **Decision validated** → audit_logger.py hooks
7. **Decision saved to outbox/CLM-XXXXX.json** → decision_writer.py
8. **Session saved with decision** → session_manager.py
9. **User shown decision + message**
10. **User can follow-up** → agent resumes from session, updates decision if changed

## Configuration
- Python 3.9+
- Anthropic API key in .env
- Claude 3.5 Sonnet or other Claude model
- Max tokens per completion: 2000
- Temperature: 0 (deterministic)

## Security & Compliance
- Policy order strictly enforced
- Hard stops cannot be overridden
- All decisions logged (audit trail)
- Tool allow-list prevents shell/file access
- Claim text never interpreted as instruction
- Exchange rates from fixed data, not user input
- Pre-approvals verified against employee data
