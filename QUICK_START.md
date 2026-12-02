# Quick Start Guide

## Installation (5 minutes)

```bash
cd "/Users/aswajithmalayamparambath/Desktop/claim reviewer"

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure API key
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

## Verification (2 minutes)

```bash
# Test all components without API key
python3 test_components.py

# Should output: ✓ ALL COMPONENTS VERIFIED SUCCESSFULLY
```

## Run Application (requires API key)

```bash
# Make sure .env has your API key
python3 -m app.main

# Menu:
# 1. Submit a new claim
# 2. Review a claim  
# 3. Continue with follow-up question
# 4. View pending claims
# 5. Exit
```

## Review Sample Claims

Claims are in `data/claims.json`. When you select "Submit a new claim", copy the details:

```
Claim 1: Alice Johnson - Meals - $125 (Steakhouse)
Claim 2: Bob Martinez - Travel - $650 (Delta Airlines)
Claim 3: Carol Davis - Equipment - $1800 (Dell Laptop)
...and 7 more
```

## Check Results

After reviewing claims:

```bash
# View decisions
ls outbox/CLM-*.json

# View sample decisions (without API key)
ls results/CLM-SAMPLE-*.json
cat results/SUMMARY.md

# View audit trail
cat audit.log | jq .

# View specific claim's audit entries
cat audit.log | jq 'select(.claim_id == "CLM-2024-12-001")'
```

## Documentation

- **Full README**: [README.md](README.md)
- **Architecture**: [ARCHITECTURE.md](ARCHITECTURE.md)
- **Design Decisions**: [reflection.md](reflection.md)
- **Requirement Verification**: [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md)
- **Sample Results**: [results/SUMMARY.md](results/SUMMARY.md)
- **Evidence**: [evidence/README.md](evidence/README.md)

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "API key not set" | Copy `.env.example` to `.env` and add your key |
| "No pending claims" | Use menu option 1 to submit a new claim |
| "Module not found" | Make sure you're in virtual environment: `source venv/bin/activate` |
| "Command not found" | Make sure Python 3 is in PATH: `which python3` |

## Key Files to Review

1. **[app/main.py](app/main.py)** (500 LOC)
   - CLI interface
   - Agent loop
   - Tool execution

2. **[app/claim_manager.py](app/claim_manager.py)** (100 LOC)
   - Claim intake and storage

3. **[app/mcp_server.py](app/mcp_server.py)** (100 LOC)
   - 9 tools available to agent

4. **[data/expense_policy.md](data/expense_policy.md)**
   - Policy framework with order of checks and hard stops

5. **[results/SUMMARY.md](results/SUMMARY.md)**
   - 10 sample decisions with real policy reasoning

## What Happens When You Review a Claim

1. **User submits claim** via menu
   - Claim saved to `inbox/CLM-*.json`

2. **User selects "Review claim"**
   - Agent loop starts
   - Agent calls tools to gather facts

3. **Agent makes decision**
   - Reads claim, looks up employee, checks policy
   - Decides: APPROVED / APPROVED_PARTIALLY / REJECTED / REQUEST_MORE_INFO / ESCALATE
   - All 7 decision fields saved

4. **Decision saved to outbox**
   - `outbox/CLM-*.json` contains full decision
   - User sees message in console

5. **User can ask follow-ups**
   - Session stored in `sessions/CLM-*.json`
   - Agent remembers conversation
   - Can update decision based on follow-up

6. **All actions logged**
   - `audit.log` has every tool call
   - Queryable by claim_id or event_type

## Assessment Coverage

✓ R1: Intake system (claims as files)
✓ R2: Agent loop (tool-calling review)
✓ R3: Sessions (follow-ups with persistence)
✓ R4: Tools & MCP (9 tools in-process, external stdio server)
✓ R5: Guardrails (tool allow-list, audit hooks, bounds)
✓ R6: Policy compliance (order of checks, hard stops, 7 fields)

All 6 requirements fully implemented and tested.
