
# Milestone 3 – Person 1: Multi-Agent Architecture

## 1. Overview

This module implements the multi-agent architecture for the SupportPilot project. It analyzes IT support tickets and coordinates multiple agents to generate appropriate resolutions.

## 2. Responsibilities

- Develop the multi-agent architecture.
- Implement the Diagnosis Agent.
- Identify error codes and affected users.
- Determine the scope of reported issues.
- Pass ticket information between agents.
- Coordinate agent execution through shared context.

## 3. Implemented Components

### Diagnosis Agent
File: `app/agents/agents.py`

- Analyzes incoming support tickets.
- Identifies error codes.
- Determines issue category.
- Identifies whether an issue affects one user, a team, or the whole company.
- Prepares a retrieval query.
- Stores diagnosis results in shared context.

### Shared Agent Context
File: `app/agents/base.py`

Allows agents to exchange:
- Ticket details
- Classification results
- Diagnosis results
- Retrieved documents
- Generated resolutions
- Escalation decisions

### Multi-Agent Coordination
File: `app/pipeline.py`

The pipeline coordinates four agents:

1. Diagnosis Agent
2. Knowledge Retrieval Agent
3. Resolution Agent
4. Escalation Agent

## 4. Testing

Diagnosis Agent tests: `tests/test_diagnosis_agent.py`

Pipeline tests: `tests/test_pipeline.py`

Run all backend tests:

```powershell
python -m pytest -v
```

Latest test result:
- Total tests: 68
- Passed: 68
- Failed: 0

## 5. Technologies Used

- Python
- FastAPI
- Pytest
- Multi-Agent Architecture

## 6. Deliverable

A working Diagnosis Agent and multi-agent communication system integrated into the SupportPilot backend.
