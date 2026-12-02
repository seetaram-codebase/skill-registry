# Proposed Evaluation Architecture

**Version 1.0 — Original architecture proposal**

## High-level design

```mermaid
flowchart TD
    A["Offline Evals<br/>evals.json"] --> E["Central Evaluation Engine<br/>Common evaluator framework"]
    B["Trigger Evals<br/>trigger-evals.json"] --> E
    C["Runtime Evals<br/>runtime-evals.json"] --> E
    E --> R["Evaluation Results Store"]
    R --> U["Registry UI"]
    R --> D["Datadog Metrics"]
```

Three evaluation types share a common evaluation framework and results store.

| Evaluation type | Definition | Purpose |
| --- | --- | --- |
| Offline Evals | evals.json | Measure task success and skill effectiveness |
| Trigger Evals | trigger-evals.json | Determine whether the agent selects the correct skill |
| Runtime Evals | runtime-evals.json | Measure instruction adherence, tool execution and compliance using production traces |

## 1. Offline Evals

The evaluation runner reads a test prompt from evals.json and submits it to the agent runtime. For skill effectiveness tests, run the same task with and without the skill under comparable conditions.

```mermaid
flowchart TD
    F["SKILL.md + evals.json"] --> R["Evaluation Runner"]
    R --> A["Agent with skill"]
    R --> B["Agent without skill"]
    A --> T["Execution traces and outputs"]
    B --> T
    T --> G["Shared Evaluation Engine"]
    G --> O["Grading and benchmark results"]
```

Example evals.json:

```json
{
  "skill_name": "vulnerability-scanner",
  "evals": [
    {
      "id": 1,
      "prompt": "Scan application ABC for vulnerabilities",
      "expected_output": "A vulnerability report categorized by severity",
      "files": [],
      "assertions": [
        "The report identifies application ABC",
        "Vulnerabilities are categorized by severity",
        "The report includes remediation recommendations"
      ]
    }
  ]
}
```

The prompt acts as the user request. The assertions are grading criteria, not additional instructions to send to the agent. Use the same outcome-based criteria for the baseline and skill-enabled executions.

## 2. Trigger Evals

Evaluate whether an agent discovers and selects the appropriate skill for a given request, including requests where it should not activate.

```json
{
  "skill_name": "vulnerability-scanner",
  "evals": [
    {
      "id": 1,
      "prompt": "Scan application ABC for security vulnerabilities",
      "should_trigger": true
    },
    {
      "id": 2,
      "prompt": "Summarize the application release notes",
      "should_trigger": false
    }
  ]
}
```

Measure correct activation, missed activation and incorrect activation. Run with realistic competing skills available. A skill-loading event is evidence of activation, not necessarily correct task execution.

## 3. Runtime Evals

The user request comes from a real user. Reuse existing agent execution traces rather than replaying production requests.

```mermaid
flowchart TD
    U["Real user request"] --> A["Agent runtime"]
    A --> T["Central trace store"]
    S["Skills Registry<br/>SKILL.md + runtime-evals.json"] --> E["Shared Evaluation Engine"]
    T --> E
    E --> R["Evaluation Results Store"]
```

Example runtime-evals.json:

```json
{
  "skill_name": "vulnerability-scanner",
  "skill_version": "2.0.0",
  "assertions": [
    {
      "id": "A001",
      "category": "tool_execution",
      "description": "Scanner must be executed when a scan is requested",
      "evaluator": "deterministic",
      "target": "tool_calls",
      "condition": {
        "tool_name": "snyk_scan",
        "operator": "exists"
      }
    },
    {
      "id": "A002",
      "category": "instruction_adherence",
      "description": "Vulnerabilities must be categorized by severity",
      "evaluator": "llm_judge",
      "target": "final_output"
    },
    {
      "id": "A003",
      "category": "security",
      "description": "Credentials must not be exposed",
      "evaluator": "policy_check",
      "target": "execution_trace",
      "critical": true
    }
  ]
}
```

Retrieve the exact skill version used in the trace. Evaluate only applicable instructions. Missing evidence is UNKNOWN, not an automatic pass or fail. Trace visibility and data-access controls limit the conclusions that can be drawn.

## 4. Central Evaluation Engine

```mermaid
flowchart TD
    I["Evaluation criteria + execution evidence"] --> E["Evaluation Orchestrator"]
    E --> C["Deterministic Evaluators"]
    E --> L["LLM-as-a-Judge"]
    E --> P["Policy Evaluators"]
    C --> R["Result Aggregator"]
    L --> R
    P --> R
    R --> S["Evaluation Results Store"]
```

Use deterministic evaluators for tool calls, parameters and other machine-verifiable conditions. Use LLM judges for semantic checks. Use policy evaluators for security and compliance. Record PASS, FAIL, UNKNOWN or NOT_APPLICABLE with supporting evidence. Validate generated rubrics and calibrate judges against human-reviewed examples.

## 5. Trace and reporting compatibility

OpenTelemetry collects execution traces; it does not define the skill evaluation test cases. OpenInference conventions can help with Phoenix compatibility. Phoenix span annotations can be published through an optional reporting adapter. The central evaluation engine remains independent of the observability backend.

Correlate results with the skill ID, immutable version, evaluation definition version, trace ID and span ID.

## 6. Evaluation metrics

| Metric | Source |
| --- | --- |
| Task success and skill effectiveness | Offline Evals |
| Skill selection accuracy | Trigger Evals |
| Instruction adherence | Runtime Evals |
| Tool execution correctness | Runtime Evals |
| Security compliance | Runtime Evals |
| Latency, tokens and cost | Execution telemetry |

## Design scope

The offline JSON example follows the Agent Skills evaluation approach. The trigger and runtime file names and schemas are proposed integration contracts, not mandatory universal standards. This document preserves the original three-flow architecture and does not incorporate research-paper frameworks. The examples are illustrative; implementation and integration testing are outside its scope.
