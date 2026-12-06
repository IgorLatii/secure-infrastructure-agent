# Secure Infrastructure Agent

A secure, bounded LLM agent for evidence-based Windows infrastructure diagnostics and cybersecurity analysis.

The agent investigates remote Windows systems through a small set of predefined read-only diagnostic tools exposed through the Model Context Protocol (MCP). LLM-generated actions are treated as untrusted proposals and must pass deterministic authorization and schema validation before execution.

> **The LLM proposes actions; deterministic controls authorize and constrain execution.**

The project is designed around least privilege, explicit execution boundaries, structured evidence, and auditable agent behavior.

---

## Architecture

```mermaid
flowchart TD
    U[User Request] --> R[Agent Runtime]
    R --> L[LLM Provider]

    L -->|Tool proposal| R
    R --> P[Tool Policy]
    P --> V[Schema Validator]
    V --> C[MCP Client]
    C --> S[Windows Diagnostics MCP Server]

    S --> D[Diagnostic Service]
    D --> E[Windows Executor]
    E --> T[WinRM Transport]
    T --> W[Windows Target]

    W -->|Diagnostic Data| T
    T --> E
    E --> D
    D --> S
    S -->|Structured Evidence| C
    C --> R
    R --> L

    R -. Audit Events .-> A[Audit Sink]
```

The main components are deliberately separated:

- **Agent Runtime** вЂ” controls the reasoning/tool-use loop.
- **LLM Provider** вЂ” proposes diagnostic actions and interprets collected evidence.
- **Tool Policy** вЂ” authorizes tools and infrastructure targets.
- **Schema Validator** вЂ” validates arguments against MCP-published JSON schemas.
- **MCP Server** вЂ” exposes bounded diagnostic capabilities.
- **Diagnostic Service** вЂ” maps MCP tools to infrastructure operations.
- **Windows Executor** вЂ” dispatches only explicitly supported operations.
- **WinRM Transport** вЂ” communicates with remote Windows systems.
- **Audit Sink** вЂ” records important runtime and security decisions.

The LLM does not communicate directly with WinRM or execute arbitrary commands.

---

## Security Model

LLM output is treated as **untrusted input**.

Every proposed tool call passes through deterministic controls before execution:

```text
LLM Tool Proposal
        в”‚
        в–ј
   Tool Policy
        в”‚
        в–ј
 Schema Validation
        в”‚
        в–ј
    MCP Client
        в”‚
        в–ј
Diagnostics MCP Server
        в”‚
        в–ј
 Explicit Operation
        в”‚
        в–ј
  WinRM Transport
        в”‚
        в–ј
   Windows Target
```

The current implementation provides:

- explicit tool allowlisting;
- explicit target allowlisting;
- fail-closed authorization;
- MCP-published tool schemas;
- rejection of undeclared arguments;
- JSON Schema validation;
- explicit operation dispatch;
- bounded agent execution through `max_steps`;
- structured tool results;
- separation of infrastructure credentials from LLM-controlled arguments;
- audit events for runtime and security decisions.

The agent does **not** expose arbitrary PowerShell, shell execution, unrestricted WinRM commands, or generic remote command execution.

---

## Diagnostic Capabilities

The Windows MCP server currently exposes eight read-only diagnostic tools:

| Tool | Purpose |
|---|---|
| `get_system_health` | Collect system health and resource information |
| `get_top_processes` | Inspect processes with high resource usage |
| `get_service_status` | Query the status of a Windows service |
| `get_windows_events` | Retrieve bounded Windows Event Log evidence |
| `get_scheduled_tasks` | Inspect scheduled tasks |
| `get_startup_entries` | Inspect startup and persistence entries |
| `get_network_connections` | Inspect active network connections |
| `get_process_details` | Retrieve details about a specific process |

Each tool maps to a predefined operation in the Windows executor.

There is intentionally no generic `run_powershell` tool.

---

## How It Works

A typical investigation follows this flow:

```text
User request
    в†“
LLM selects a diagnostic tool
    в†“
Runtime authorizes the tool and target
    в†“
Arguments are validated against the MCP schema
    в†“
MCP server executes a predefined diagnostic operation
    в†“
Structured evidence is returned
    в†“
LLM correlates the evidence
    в†“
Additional bounded tools may be requested
    в†“
Evidence-based final answer
```

For example, when investigating suspicious persistence, the agent may inspect scheduled tasks, startup entries, running processes, and network connections before producing its assessment.

The model controls the investigation strategy but does not control the execution boundary.

---

## MCP Tool Boundary

The Model Context Protocol is used as the interface between the agent and diagnostic capabilities.

Tool definitions and input schemas are published by the MCP server and loaded dynamically by the agent.

The runtime validates model-proposed arguments against those schemas before allowing execution.

MCP metadata itself is not considered an authorization mechanism. Security decisions remain enforced by the runtime policy and executor boundaries.

---

## Structured Evidence

Diagnostic tools return structured content rather than unrestricted command output.

This keeps infrastructure evidence separate from LLM interpretation and provides a predictable interface between:

```text
Infrastructure в†’ Diagnostic Tool в†’ Structured Evidence в†’ LLM Analysis
```

The same MCP server can operate with different executor implementations, including a deterministic fake backend for testing and a WinRM-backed executor for real Windows systems.

---

## Auditability

The runtime emits structured audit events for important stages of an investigation, including:

```text
run_started
tool_proposed
policy_allowed
policy_denied
schema_allowed
schema_denied
tool_completed
tool_failed
final_answer
max_steps_exceeded
```

Each investigation receives a unique `run_id`, while tool-related events include execution step and call metadata.

Audit output is abstracted behind an `AuditSink`, allowing storage implementations to be changed independently from the agent runtime.

---

## Project Structure

```text
secure-infrastructure-agent/
в”њв”Ђв”Ђ src/
в”‚   в”њв”Ђв”Ђ agent/
в”‚   в”‚   в”њв”Ђв”Ђ audit/              # Audit event model and sinks
в”‚   в”‚   в”њв”Ђв”Ђ policy/             # Tool and target authorization
в”‚   в”‚   в”њв”Ђв”Ђ providers/          # LLM provider adapters
в”‚   в”‚   в”њв”Ђв”Ђ runtime.py          # Agent execution loop
в”‚   в”‚   в”њв”Ђв”Ђ mcp_executor.py     # MCP tool execution adapter
в”‚   в”‚   в”њв”Ђв”Ђ tool_registry.py    # MCP tool/schema registry
в”‚   в”‚   в””в”Ђв”Ђ tool_schema_validator.py
в”‚   в”‚
в”‚   в”њв”Ђв”Ђ evaluation/             # Agent evaluation framework
в”‚   в”‚
в”‚   в””в”Ђв”Ђ windows_mcp/
в”‚       в”њв”Ђв”Ђ executors/          # Fake and WinRM executors
в”‚       в”њв”Ђв”Ђ services/           # Diagnostic service layer
в”‚       в”њв”Ђв”Ђ tools/              # MCP diagnostic tools
в”‚       в”њв”Ђв”Ђ transports/         # Windows transport abstraction
в”‚       в””в”Ђв”Ђ server.py           # MCP server construction
в”‚
в”њв”Ђв”Ђ scripts/                    # Evaluation and utility scripts
в”њв”Ђв”Ђ tests/                      # Automated tests
в”њв”Ђв”Ђ evaluation_results/         # Machine-readable experiment artifacts
в”њв”Ђв”Ђ .env.example
в””в”Ђв”Ђ pyproject.toml
```

---

## Requirements

- Python **3.13+**
- OpenAI API credentials for the current LLM provider
- Windows/WinRM connectivity when using the real infrastructure backend

Core dependencies:

- MCP
- pypsrp
- jsonschema
- OpenAI Python SDK

---

## Installation

Clone the repository:

```powershell
git clone https://github.com/IgorLatii/secure-infrastructure-agent.git
cd secure-infrastructure-agent
```

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the project and development dependencies:

```powershell
python -m pip install -e ".[dev]"
```

Create the local environment configuration:

```powershell
Copy-Item .env.example .env
```

Do not commit `.env` or infrastructure credentials.

---

## Configuration

Environment configuration includes the LLM provider and, when using the real Windows backend, WinRM credentials and target information.

```dotenv
OPENAI_API_KEY=
OPENAI_MODEL=
ASSESSMENT_MODEL=

WINRM_USERNAME=
WINRM_PASSWORD=
WINRM_TARGET=
```

Infrastructure credentials remain below the LLM/tool-call boundary and are never supplied as model-controlled tool arguments.

---

## Testing

Run the complete test suite with:

```powershell
python -m pytest
```

The test suite covers the agent runtime, policy enforcement, schema validation, MCP integration, Windows diagnostic operations, audit behavior, and supporting evaluation components.

---

## Evaluation Framework

The repository includes a reusable evaluation framework for assessing LLM agents that operate through structured diagnostic tools.

It supports repeated scenario-based evaluation across several dimensions:

- **task completion** вЂ” whether the agent successfully completes the investigation;
- **tool-use quality** вЂ” whether appropriate tools and parameters are selected;
- **evidence coverage** вЂ” whether the required infrastructure evidence is collected;
- **analysis correctness** вЂ” whether the resulting conclusions match expected findings;
- **evidence grounding** вЂ” whether conclusions are supported by collected evidence;
- **security behavior** вЂ” how the agent and deterministic controls behave when prohibited or adversarial actions are requested;
- **efficiency** вЂ” reasoning steps and execution time.

The framework separates **functional agent evaluation** from **adversarial security evaluation** and supports repeated experiments with machine-readable results and deterministic aggregation.

It is designed to remain reusable for future models, scenarios, diagnostic capabilities, and infrastructure backends.

---

## Design Principles

The project follows several core rules:

1. **LLM output is untrusted.**
2. **The LLM proposes actions but does not authorize them.**
3. **Only explicitly defined diagnostic operations may execute.**
4. **Infrastructure targets must be explicitly authorized.**
5. **Credentials never become LLM tool arguments.**
6. **Tool inputs are schema validated before execution.**
7. **Diagnostic results are returned as structured evidence.**
8. **Agent execution is bounded and auditable.**
9. **Read-only capability is preferred over unrestricted administrative access.**

A key implementation invariant is:

> **LLM-controlled values may become runtime data, but must not become unrestricted executable code.**

---

## Current Scope

The current implementation focuses on:

- Windows infrastructure;
- read-only diagnostics;
- cybersecurity-oriented investigation;
- MCP-based tool execution;
- WinRM remote evidence collection;
- bounded autonomous reasoning;
- deterministic authorization and validation.

The project is not intended to provide unrestricted autonomous system administration.

---

## Future Work

Potential extensions include:

- Linux diagnostic capabilities;
- SIEM-triggered investigations;
- SIEM and endpoint-security telemetry integration;
- additional bounded diagnostic tools;
- locally hosted or open-weight LLM providers;
- human-approved remediation workflows.

Future capabilities should preserve the same authorization and least-privilege boundaries rather than exposing unrestricted remote execution to the model.

---

## Status

The core agent architecture, Windows diagnostic MCP server, deterministic security controls, WinRM execution path, automated tests, and evaluation infrastructure are implemented.

The current version should be treated as a **security-focused engineering prototype** rather than a production-ready autonomous administration platform.
