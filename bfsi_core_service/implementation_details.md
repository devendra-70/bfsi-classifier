# Architecture

## Design Decisions

### Database: PostgreSQL (not MongoDB)

For BFSI the answer is unambiguous. PostgreSQL is required for:

- **ACID transactions** — a complaint must not be half-written
- **Audit trail** — regulators can request it at any time
- **Relational joins** — between complaints, users, departments, and SLA records
- **Column-level encryption** — for PII compliance via `pgcrypto`

MongoDB's flexible schema is a liability here — you want the DB to enforce structure, not just accept whatever arrives.

---

### Idempotency Key Design

The key is generated as: `SHA-256(user_id + complaint_category + stripped_content[:200])`

This means:
- Two complaints that are genuinely the same (same user, same topic, same text) are **deduplicated**
- Two different complaints from the same user on different topics **go through**

Store the key with a **24-hour TTL** — after that, a resubmission is treated as a new complaint (the user may have genuinely revised it). On a duplicate hit, return the existing complaint ID and status with the message:

> *"We already have this complaint on record — here's its status."*

---

### Rate Limiting

Two layers:

| Layer | Identifier | Limit | Purpose |
|-------|------------|-------|---------|
| Per-IP | `ip:<client_ip>` | 10 req/min | Prevent anonymous abuse |
| Per-user | `user:<user_id>` | 5 new complaints / 24 hrs | Prevent flooding |

Use a **sliding window counter** in Redis, or a simple PostgreSQL table if Redis feels heavy for local/on-prem. On breach, return `HTTP 429` with a `Retry-After` header and a human-friendly message — not a raw error.

---

### Do You Need RAG?

**No — not for classification.** The classifier only needs to assign a category (Banking / Fraud / Insurance / etc.) from the complaint text alone. RAG adds value only if you later want to auto-draft a response to the complainant (pulling from past resolution notes or policy documents).

> Build classification first; add RAG for response drafting in a later phase.

---

### AI Classifier Hardening

Four steps in sequence:

1. **Anonymise before the LLM sees the text** — regex-replace Aadhaar numbers, account numbers, names, and phone numbers with tokens like `[ACCOUNT_MASKED]`
2. **Detect prompt injection** — check for patterns like "ignore previous instructions", role-play commands, or system-prompt keywords; reject with a clear user error
3. **Enforce strict JSON schema** — wrap the LLM call in a schema prompt and validate output; if the model returns anything outside the schema, treat it as unclassified and queue for human review
4. **Set a confidence threshold** — if confidence is below `0.75`, mark the complaint as *"needs human review"* rather than auto-routing it

---

### Anonymisation Detail

Before sending to the LLM, run the text through this pipeline in order:

1. Aadhaar/PAN regex masking
2. Account number masking
3. Name extraction and replacement (spaCy NER or regex)
4. Phone/email masking

The **anonymised version** goes to the LLM. The **original PII** stays in the encrypted DB column and is never logged or returned in API responses.

---

### Live Dashboard

Use **Server-Sent Events (SSE)** rather than WebSockets for a Gradio + local setup — simpler to implement and perfectly adequate for live counts.

Dashboard surfaces:
- Total complaints received today
- Classified (routed) count
- Unrouted (queued / low-confidence) count
- Breakdown by domain: Banking / Insurance / Payments / Capital Markets

Gate behind a **super-admin JWT role check on every SSE connection** — not just on page load.

---

### Error Messages

| Scenario | User-Facing Message |
|----------|-------------------|
| Success | *"Your complaint has been received and is being reviewed."* |
| Duplicate | *"This complaint looks similar to one you submitted earlier — here's its current status."* |
| Rate limit | *"Please wait before submitting another complaint."* |
| System error | *"We couldn't process your request — please try again or call our helpline."* |

> Never expose stack traces or model output to end users. Admins receive full error detail in the dashboard log.

---

## Core Engineering & Implementation Specification

### 1. User API & API Gateway Layer

The API gateway is built on **FastAPI** and acts as the strict entry point for all incoming traffic. It prioritizes failing fast — rejecting malformed, unauthenticated, or abusive requests before they reach the database or AI engine.

**Schema Enforcement:** Every request is validated against the `ComplaintSubmitRequest` Pydantic model. If an account type is missing or a channel string is invalid, FastAPI automatically returns `422 Unprocessable Entity` without executing any application logic.

**Authentication:** The gateway uses dependency injection (`Depends(get_current_user)`) to decode the stateless JWT. If the token is expired or tampered with, the request is instantly rejected with `401 Unauthorized`.

---

### 2. Idempotency (Deduplication)

To handle network retries, double-clicks, and spam, the system employs a strict idempotency mechanism rather than blindly inserting every request.

**Hash Generation:**
```
SHA-256(customer_id + account_type + complaint_text[:200])
```

**Database Verification:** The system queries PostgreSQL for an existing `idempotency_key` matching the hash.

**Graceful Handling:** On a match, the system returns `200 OK` with `"is_duplicate": true` and the existing complaint ID and status — providing a seamless user experience.

---

### 3. Two-Layer Rate Limiting (Redis Sliding Window)

The system uses an atomic sliding-window rate limiter powered by **Redis Sorted Sets (ZSET)**.

**Layer 1 — Anonymous IP Firewall**
- Identifier: `ip:<client_ip>`
- Purpose: Thwarts DDoS attacks and automated script spamming at the network level

**Layer 2 — Authenticated User Quotas**
- Identifier: `user:<user_id>`
- Limit: 5 submissions per 24 hours
- Purpose: Prevents individual bad actors or compromised accounts from flooding human review queues

**Redis Pipeline (atomic execution):**

| Command | Purpose |
|---------|---------|
| `ZREMRANGEBYSCORE` | Clears timestamps outside the current sliding window |
| `ZCARD` | Counts valid requests remaining in the window |
| `ZADD` | Adds the new request's timestamp |
| `EXPIRE` | Refreshes key TTL to prevent memory leaks |

If `ZCARD` exceeds the limit, FastAPI returns `429 Too Many Requests` with a `Retry-After` header.

---

### 4. Input Sanitization & AI Hardening

Raw user input is treated as highly toxic. Before text is transmitted to vLLM or Claude APIs, it runs through a strict multi-stage in-memory pipeline.

#### Stage 1 — Sanitization (HTML & Syntax)

- Regex strips all HTML tags, script blocks, and malformed markup: `re.sub(r'<[^>]+>', '', text)`
- Whitespace is normalized to prevent buffer overflow attempts or token-wasting formatting

#### Stage 2 — PII Anonymization (Masking)

Regex pattern matching scans for structural artifacts:

| Data Type | Token Replacement |
|-----------|------------------|
| 12-digit Aadhaar numbers | `[AADHAAR_MASKED]` |
| 9–18 digit account numbers | `[ACCOUNT_MASKED]` |

The LLM only sees the masked tokens. The original unmasked text is stored in PostgreSQL using **pgcrypto column-level encryption** (`BYTEA`).

#### Stage 3 — Prompt Injection Guardrails

The sanitized text is evaluated against a heuristic blacklist (`INJECTION_HEURISTICS`). If patterns like `"ignore prior instructions"` or `"bypass rules"` are detected:
- The pipeline aborts immediately
- The LLM is **never called**
- The ticket is flagged as `UNCLASSIFIED / SECURITY_REJECTION` for human review

---

### 5. Output Validation (LLM Contract Enforcement)

LLMs are non-deterministic. The AI's output is strongly typed to ensure system stability.

**Prompt Engineering:** The LLM is instructed to return only valid JSON matching a defined schema.

**JSON Schema Enforcement:** The LLM's response is parsed directly into a Pydantic model (`LLMRoutingClassification`).

**Confidence Thresholding:** If the LLM returns valid JSON but its `confidence_score` is below `0.75`, the system:
- Refuses to auto-route the ticket
- Sets `needs_review = True`
- Pushes the complaint to an unrouted queue to prevent incorrect departmental assignment