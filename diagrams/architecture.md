# AERM — vues logiques

```mermaid
flowchart TB
  S[Strategy and Value] --> B[Business and Operating Model]
  B --> O[Agentic Orchestration]
  O --> V[Value Execution: BUILD / RUN / BUSINESS]
  K[Knowledge and Context] --> O
  V --> C[Enterprise Capabilities]
  C --> D[Digital Foundations]
  P[Agentic Control Plane] --> O
  P --> C
  V --> A[Assurance and Observability]
  A --> L[Continuous Learning]
  L --> K
```

```mermaid
flowchart LR
  I[Intent] --> C[Context] --> P[Plan] --> A{Authorize?}
  A -->|Allow| E[Execute] --> V[Verify] --> L[Learn and review]
  A -->|Deny or escalate| H[Human owner]
  V -->|Failure| H
  L --> C
```
