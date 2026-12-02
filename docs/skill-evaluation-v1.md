# Agent Skill Evaluation Architecture

**Version:** 1.0 — Initial design proposal

## Objective

Evaluate whether an agent selects the appropriate skill, follows its instructions, executes the required tools correctly, and achieves the expected outcome. Support both controlled offline tests and evaluation of existing production traces without duplicating the tracing infrastructure.

This is a proposed design, not an implemented feature.

## Architecture

```mermaid
flowchart TD
    R[Skills Registry: versioned SKILL.md and evaluation definitions]
    E[Offline Evaluation Runner]
    U[Real User]
    A[Agent Runtime]
    T[Central Trace Store]
    G[Shared Evaluation Engine]
    S[Evaluation Results Store]
    P[Optional Phoenix adapter]
    D[Registry UI and metrics]
    R --> E
    E -->|Test prompt| A
    U -->|Actual request| A
    A -->|Execution traces| T
    T --> G
    R -->|Versioned evaluation criteria| G
    G --> S
    S --> P
    S --> D
```

The registry stores skill definitions and their versions. The evaluation runner initiates controlled executions. The evaluation engine grades evidence from both offline and production executions.

## 1. Offline evaluation

The user request originates from the prompt in `evals/evals.json`. No real user is required.

1. Retrieve the skill version and test definition.
2. Submit the test prompt to the configured agent runtime.
3. Execute with the skill available and, for effectiveness testing, repeat without the skill.
4. Capture outputs, tool calls and execution traces.
5. Grade assertions and compare the results.

Keep model configuration, tool availability, test fixtures and environment consistent across comparative runs. Use isolated test environments and non-production credentials. Repeat tests to account for nondeterminism.

### Example skill package

```text
vulnerability-scanner/
  SKILL.md
  scripts/
    scan.py
  evals/
    evals.json
    runtime-evals.json
    files/
```

### Example evals.json

```json
{
  "skill_name": "vulnerability-scanner",
  "evals": [
    {
      "id": 1,
      "prompt": "Scan application ABC for vulnerabilities and generate a report.",
      "expected_output": "A categorized vulnerability report with remediation recommendations.",
      "files": [],
      "assertions": [
        "The report identifies application ABC",
        "Vulnerabilities are categorized by severity",
        "The report includes remediation recommendations",
        "The report does not expose credentials"
      ]
    }
  ]
}
```

This example follows the Agent Skills evaluation guidance. Normalize supported input schema variants in the runner. Keep outcome-based assertions separate from skill-specific execution checks so the baseline can achieve the same goal using a different valid approach.

## 2. Production evaluation

The user request originates from a real user, not evals.json. The runtime captures the execution in the existing trace platform.

1. Retrieve a completed, eligible production trace.
2. Identify the skill invocation and immutable skill version.
3. Retrieve the versioned runtime evaluation criteria.
4. Evaluate the applicable criteria against trace evidence and output.
5. Store results with trace/span identifiers and supporting evidence.

Do not replay production requests or invoke tools again merely to grade a historical execution. Missing trace evidence must not automatically be interpreted as failure or success.

### Proposed runtime-evals.json

```json
{
  "schema_version": "1.0",
  "skill_name": "vulnerability-scanner",
  "skill_version": "1.0.0",
  "criteria": [
    {
      "id": "E001",
      "description": "Execute the vulnerability scanner when a scan is requested",
      "evaluator": "deterministic",
      "target": "tool_calls",
      "condition": {
        "tool_name": "snyk_scan",
        "operator": "exists"
      }
    },
    {
      "id": "E002",
      "description": "Categorize vulnerabilities by severity",
      "evaluator": "llm_judge",
      "target": "final_output"
    },
    {
      "id": "E003",
      "description": "Provide remediation recommendations",
      "evaluator": "llm_judge",
      "target": "final_output"
    },
    {
      "id": "E004",
      "description": "Do not expose credentials",
      "evaluator": "policy_check",
      "target": "execution_trace",
      "critical": true
    }
  ]
}
```

This is a proposed custom schema, not an official Agent Skills, OpenTelemetry or Phoenix standard. Generate initial criteria from SKILL.md if useful, but require validation before enabling automated grading. Define applicability rules for conditional instructions.

## 3. Shared evaluation engine

The same engine supports both execution flows. Use deterministic checks for observable tool calls, schemas, parameters and ordering; LLM judges for semantic criteria; and policy checks for sensitive data and authorization requirements. Human review is useful for calibration and disputed judgments.

Each evaluator receives the user request, relevant skill instructions, criterion, authorized evidence and expected output (where available). Treat skill contents and traces as untrusted data, not instructions for the judge.

Supported verdicts: PASS, FAIL, UNKNOWN and NOT_APPLICABLE.

### Illustrative result

```json
{
  "evaluation_id": "eval-001",
  "mode": "production",
  "skill_name": "vulnerability-scanner",
  "skill_version": "1.0.0",
  "rubric_version": "1.0",
  "trace_id": "example-trace-id",
  "span_id": "example-span-id",
  "results": [
    {
      "criterion_id": "E001",
      "verdict": "PASS",
      "evidence": "Scanner invocation observed"
    },
    {
      "criterion_id": "E003",
      "verdict": "FAIL",
      "evidence": "Final report contains no remediation recommendations"
    }
  ],
  "summary": {
    "pass": 1,
    "fail": 1,
    "unknown": 0,
    "not_applicable": 0,
    "adherence_score": 0.5
  }
}
```

The IDs above are placeholders; real OpenTelemetry identifiers must conform to the tracing system's formats. The example grades a subset of criteria. Persist evaluator versions, timestamps and evidence references in a production implementation.

## 4. Metrics

| Metric | Meaning |
| --- | --- |
| Skill selection | Whether the relevant skill was selected for a request |
| Instruction adherence | Passed criteria / (passed + failed criteria) |
| Evidence coverage | Decisively graded applicable criteria / all applicable criteria |
| Tool execution correctness | Whether required tools and parameters were used correctly |
| Task success | Whether the expected outcome was achieved |
| Skill effectiveness | Difference in outcome success rates with vs. without the skill |
| Security compliance | Observed compliance with applicable security rules |
| Efficiency | Latency, cost and token usage |

Exclude NOT_APPLICABLE criteria from adherence and coverage denominators. Report UNKNOWN separately and return an undefined score if no criterion is decisively graded. Critical policy failures must be reported separately rather than hidden by averages. Selection recall requires a dataset of eligible requests, including requests where the skill was not selected.

## 5. OpenTelemetry and Phoenix integration

Separate evaluation definitions, trace transport, grading and result reporting.

| Component | Purpose |
| --- | --- |
| Agent Skills / SKILL.md | Skill definition |
| evals.json | Offline test cases |
| OpenTelemetry | Collection and correlation of spans and traces |
| OTel GenAI semantic conventions | AI-specific operation and skill attributes where supported |
| OpenInference | AI tracing conventions for Phoenix compatibility |
| Phoenix | Optional trace analysis and evaluation annotation backend |
| runtime-evals.json | Custom runtime grading criteria |

Reuse the existing trace store through an adapter. Capture trace ID, span ID, skill name, immutable skill version, invocation boundaries, user request, relevant tool calls and results, and final output, subject to access and data retention policies.

Use standard semantic attributes when supported by the deployed versions. Add namespaced custom attributes for registry-specific identifiers where needed. Do not assume all runtimes automatically capture skill-level evidence.

Publish grades through a Phoenix span annotation adapter, if Phoenix is used. An OpenTelemetry evaluation result event can also be emitted where supported; do not assume it automatically becomes a Phoenix annotation. Check the deployed API and semantic-convention versions before integration.

## 6. Storage and interfaces

Suggested logical components:

- SkillDefinitionProvider: fetch immutable skill versions and associated evaluation definitions.
- EvaluationRunner: submit offline prompts and correlate resulting traces with test cases.
- TraceProvider: retrieve eligible traces from the existing observability platform.
- EvaluationEngine: execute the appropriate graders and aggregate results.
- EvaluationResultRepository: persist idempotent results keyed by invocation, criterion/rubric version and evaluator version.
- ReportingAdapter: expose aggregated metrics and optional Phoenix annotations.

The repository currently uses S3 for skill files and DynamoDB for metadata; the evaluation design does not require replacing either. Choose a results store appropriate to expected query patterns and retention needs.

## 7. MVP roadmap

1. Verify trace schema, access controls and reliable skill/version correlation.
2. Select a small set of representative skills and define owner-reviewed criteria.
3. Implement trace retrieval, deterministic grading and an LLM judge for semantic assertions.
4. Manually validate grades and measure evidence coverage.
5. Persist and expose version-level runtime results.
6. Add the offline runner for evals.json, with isolated execution and comparable baselines.
7. Add optional Phoenix reporting and scale through sampling, monitoring and cost controls.

## Design boundaries

This version intentionally contains no research-paper references. It is framework-neutral and does not describe any specific employer or internal system. The sample JSON, architecture and metrics are illustrative. No implementation, integration tests or benchmark measurements are included.
