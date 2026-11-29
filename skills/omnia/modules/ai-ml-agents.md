# AI Systems, RAG, Agents & Machine Learning Pipelines

Load this module whenever building LLM applications, RAG search pipelines, autonomous tool-calling agents, prompt caches, or ML model training/evaluation workflows.

---

## 1. Top Fatal Failure Modes & Anti-Patterns

1. **Indirect Prompt Injection & Unverified Excessive Agency (OWASP LLM01 / LLM06:2025)**:
   - Treating retrieved PDFs, scraped web pages, emails, or DB text as trusted instructions allows attackers to embed hidden directives that invoke destructive tools (`delete_user`, `send_email`, `transfer_funds`) or exfiltrate sensitive context.
2. **Post-Retrieval Vector RBAC Leak (OWASP LLM08:2025)**:
   - Running `SELECT top_k FROM embeddings` globally and filtering `doc.tenant_id == user.tenant_id` *afterward* leaks private chunks when top-k returns unauthorized docs, returns empty results, or leaks aggregate metadata/counts.
3. **LLM-Supplied Authorization Context & Floating Model Aliases**:
   - Exposing `user_id` or `tenant_id` as a tool parameter lets prompt injection impersonate another user; using floating `-latest` aliases causes silent prompt regressions, schema drift, and benchmark invalidity in production.
4. **Unbounded Agent Loops & Over-Engineered Autonomy**:
   - Launching open-ended recursive agents where deterministic prompt chaining, routing, or parallel workflows (Anthropic *Building Effective Agents*) solve the task reliably at 10x lower latency, cost, and failure rate. Infinite retry loops burn API budgets overnight.
5. **Broken Prompt Caching Order**:
   - Placing dynamic timestamps, per-request IDs, or retrieved context *before* static system instructions and tool definitions invalidates prefix KV caches on every single turn, increasing TTFT and token spend 4x-10x.
6. **ML Train / Eval Data Leakage**:
   - Computing `StandardScaler`, imputers, TF-IDF vocabularies, SMOTE oversampling, or target encoding on the entire dataset *before* train/validation split, or splitting user/time-series rows randomly (`KFold` instead of `GroupKFold` / `TimeSeriesSplit`), inflates offline accuracy while failing completely in production.

---

## 2. Production Code Guardrails & Reference Snippets

### A. OWASP Top 10 for LLM Applications (2025) Defense Matrix
- **LLM01 Prompt Injection & LLM07 System Prompt Leakage**: Separate system instructions from untrusted content using explicit role boundaries and delimiters; never rely on system prompt secrecy for security controls.
- **LLM02 Sensitive Info Disclosure & LLM05 Improper Output Handling**: Redact secrets/PII before logging or context injection; escape/CSP-sandbox model output in UI (never `eval`, `dangerouslySetInnerHTML`, or raw SQL).
- **LLM06 Excessive Agency & LLM10 Unbounded Consumption**: Enforce least-privilege tool allowlists, server-injected auth context, per-user token/cost caps, and **Human-in-the-Loop (HITL)** confirmation gates on irreversible/financial/external actions.

### B. Hybrid Retrieval (BM25 + Dense + RRF `k=60`) with Pre-Retrieval RBAC
Enforce tenant and ACL filters **inside** the search query before scoring/top-k truncation, fuse lexical + semantic scores via **Reciprocal Rank Fusion**, then cross-encoder rerank top candidates:
```sql
-- Pre-retrieval RBAC applied BEFORE ranking/LIMIT in both lexical & vector legs
WITH lexical AS (
  SELECT id, ROW_NUMBER() OVER (ORDER BY ts_rank_cd(tsv, plainto_tsquery('english', $1)) DESC) AS r
  FROM documents
  WHERE tenant_id = $2 AND acl_groups && $3::text[] AND tsv @@ plainto_tsquery('english', $1)
  ORDER BY ts_rank_cd(tsv, plainto_tsquery('english', $1)) DESC
  LIMIT 50
),
dense AS (
  SELECT id, ROW_NUMBER() OVER (ORDER BY embedding <=> $4::vector ASC) AS r
  FROM documents
  WHERE tenant_id = $2 AND acl_groups && $3::text[]
  ORDER BY embedding <=> $4::vector ASC
  LIMIT 50
)
SELECT COALESCE(l.id, d.id) AS id,
       (COALESCE(1.0 / (60 + l.r), 0.0) + COALESCE(1.0 / (60 + d.r), 0.0)) AS rrf_score
FROM lexical l
FULL OUTER JOIN dense d ON l.id = d.id
ORDER BY rrf_score DESC
LIMIT 20; -- Pass top 20 to Cross-Encoder Reranker, then take top 5-8 for LLM context
```

### C. Strict Tool Validation, Server-Pinned Context & Bounded Agent Loop
```python
from pydantic import BaseModel, Field, ConfigDict

# 1. Strict schema rejects unknown/injected fields; auth context NEVER comes from the LLM
class RefundArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_id: str = Field(min_length=8, max_length=64)
    reason: str = Field(min_length=3, max_length=200)

# 2. Bounded agent loop with explicit step/token budget + HITL gate for high-stakes tools
MAX_STEPS = 6
HITL_TOOLS = {"issue_refund", "delete_resource", "send_external_email"}

async def run_bounded_agent(session_user_id: str, prompt: str) -> dict:
    for step in range(MAX_STEPS):
        reply = await call_pinned_model(
            model="claude-sonnet-4-20250514",  # Immutable pinned model ID
            system_prefix=STATIC_SYSTEM_PROMPT, # Static prefix stays at index 0 for KV cache hits
            tools=STATIC_TOOL_SCHEMAS,          # Unchanging tool list before dynamic turn history
            user_prompt=prompt,
        )
        if not reply.tool_call:
            return {"status": "done", "text": reply.text}
        if reply.tool_call.name in HITL_TOOLS:
            return {"status": "awaiting_approval", "pending_action": reply.tool_call}
        args = RefundArgs.model_validate(reply.tool_call.arguments)
        # Inject session_user_id on server; never trust model-supplied identity
        tool_result = await execute_refund_lookup(user_id=session_user_id, args=args)
        prompt = append_tool_result(prompt, tool_result)
    raise RuntimeError("Agent exceeded max_steps budget")
```

### D. Zero-Leakage ML Evaluation Pipeline
```python
from sklearn.model_selection import TimeSeriesSplit, GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

# Fit transformers ONLY inside CV fold pipelines — NEVER on full X before splitting!
pipeline = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
cv = TimeSeriesSplit(n_splits=5)  # Or GroupKFold(n_splits=5) when samples share user/entity IDs
```

---

## 3. Pre-Merge Audit Gate Checklist

- [ ] **Workflow First**: Prefer deterministic chains/routers over open-ended agents unless dynamic branching is strictly needed.
- [ ] **OWASP LLM:2025**: Untrusted retrieved/scraped data isolated from system directives; outputs sanitized; strict Pydantic/JSON Schema tool args; HITL approval on destructive/external tools.
- [ ] **Pre-Retrieval RBAC**: Tenant/ACL filtering occurs inside vector and lexical queries before `LIMIT`, followed by RRF (`k=60`) and reranking.
- [ ] **Bounded & Cached**: Hard `max_steps` / token / spend quotas; pinned immutable model IDs; static system + tool prefix precedes dynamic user/context tokens.
- [ ] **Zero ML Leakage**: All scalers, encoders, and feature selectors fit inside CV fold pipelines using temporal or group-aware splits.

---

## 4. Verification & Ecosystem Tools

- **LLM Red-Teaming & Evals**: `promptfoo`, `garak`, DeepEval, Braintrust / Arize Phoenix trace evals against golden regression sets.
- **Schema & Guardrails**: Pydantic v2 (`extra="forbid"`), Zod `.strict()`, OpenAI/Anthropic structured outputs (`strict: true`).
- **ML Hygiene**: `scikit-learn` `Pipeline` + `ColumnTransformer` + `TimeSeriesSplit`/`GroupKFold`, `great_expectations` / `pandera`.
- **Reference Standards**: OWASP Top 10 for LLM Applications 2025, Anthropic *Building Effective Agents*.
