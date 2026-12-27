# Omniroute Demo: Model Routing Capabilities

**Date:** 2026-10-18
**Purpose:** Demonstrate intelligent model routing based on query complexity and requirements

## Available Models

| Model | Context Window | Fallback | Use Case |
|-------|---------------|----------|----------|
| **3.5-flash** | 1000k tokens | - | Simple queries, factual lookups, quick responses |
| **qwen3.7-max** | 1000k tokens | 3.5-flash | Medium complexity, nuanced explanations |
| **qwen3.8-max** | 1000k tokens | qwen3.7-max | Complex technical analysis, system design |
| **glm-4.5-flash** | 131k tokens | - | Fallback for low-resource scenarios |

## Routing Strategy

```
┌─────────────────────────────────────────────────────────────┐
│                     Query Complexity                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Simple (facts, math, basic queries)  →  3.5-flash        │
│                                                             │
│  Medium (explanations, comparisons)  →  qwen3.7-max        │
│                                                             │
│  Complex (system design, deep analysis)  →  qwen3.8-max    │
│                                                             │
│  Low context window needed  →  glm-4.5-flash              │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## Test Query Matrix

### Category 1: Simple Queries (→ 3.5-flash)

**Query 1.1:** What is the capital of France?

**Analysis:**
- Type: Factual lookup
- Complexity: Low
- Knowledge retrieval only
- Response time: < 1 second

**Expected Output:**
> The capital of France is Paris.

---

**Query 1.2:** What is 2 + 2?

**Analysis:**
- Type: Arithmetic
- Complexity: Minimal
- Straightforward computation
- No reasoning required

**Expected Output:**
> 2 + 2 = 4

---

### Category 2: Medium Complexity Queries (→ qwen3.7-max)

**Query 2.1:** Explain quantum entanglement in simple terms

**Analysis:**
- Type: Concept explanation
- Complexity: Medium
- Requires: Simplified analogies, step-by-step reasoning
- Output length: ~150-300 words
- Tone: Educational, accessible

**Expected Output:**
> Quantum entanglement is a phenomenon where two particles become connected in such a way that the state of one instantly affects the other, no matter how far apart they are. Imagine two magic coins: when you flip one and it shows heads, the other coin instantly shows tails, even if it's on the other side of the universe. This happens because their properties are linked at a fundamental level. Einstein called it "spooky action at a distance" because it seemed to violate the speed of light limit. In practice, scientists use entangled particles for quantum computing, secure communication, and measuring things like magnetic fields with incredible precision.

---

**Query 2.2:** Compare Python vs JavaScript for web development

**Analysis:**
- Type: Comparative analysis
- Complexity: Medium
- Requires: Multiple dimensions (ecosystem, learning curve, performance)
- Output length: ~200-400 words

**Expected Output:**
> **Python for Web Development:**
> - **Strengths:** Clean syntax, excellent backend frameworks (Django, FastAPI), strong data science integration
> - **Best for:** API development, data-heavy applications, rapid prototyping
> - **Learning curve:** Moderate (focus on OOP and async patterns)

> **JavaScript for Web Development:**
> - **Strengths:** Runs everywhere (browser + Node.js), extensive frontend ecosystem, real-time features
> - **Best for:** Full-stack development, interactive UIs, server-side with Node.js
> - **Learning curve:** Easier entry but steeper mastery path

> **Recommendation:** Choose Python for backend/API work, JavaScript for frontend or full-stack. Most developers learn both.

---

### Category 3: Complex Queries (→ qwen3.8-max)

**Query 3.1:** Architectural comparison: Transformers vs RNNs for NLP

**Analysis:**
- Type: Technical comparison
- Complexity: High
- Requires: Multiple technical dimensions
  - Computational complexity analysis
  - Parallelization capabilities
  - Long-range dependency handling
  - Training efficiency
  - Inference characteristics
- Output length: ~500-800 words
- Domain expertise: Required

**Expected Output:**
> **Computational Complexity:**
> - **RNNs:** O(n) per token, sequential processing limits parallelization
> - **Transformers:** O(n²) per layer (attention mechanism), highly parallelizable
>
> **Parallelization:**
> - **RNNs:** Cannot parallelize across time steps; must process sequentially
> - **Transformers:** Full parallel training possible across entire sequence
>
> **Long-Range Dependencies:**
> - **RNNs:** Vanishing gradient problem; struggles beyond ~100 tokens
> - **Transformers:** Self-attention mechanism captures global context; effective for very long sequences
>
> **Training Efficiency:**
> - **RNNs:** Faster per step but slower overall due to sequential nature
> - **Transformers:** Slower per step but significantly faster overall training
>
> **Inference Characteristics:**
> - **RNNs:** Constant memory per token; suitable for streaming
> - **Transformers:** Quadratic memory with sequence length; requires batching for efficiency
>
> **Conclusion:** Transformers dominate NLP due to parallelization and global context, though RNNs remain useful for streaming applications and resource-constrained environments.

---

**Query 3.2:** System design for real-time collaborative text editor

**Analysis:**
- Type: System design
- Complexity: Very High
- Requires:
  - Microservices architecture
  - Database schema design
  - Message queue selection
  - WebSocket implementation patterns
  - Failure handling strategies
  - Consistency models
  - Data race condition handling
  - Operator error recovery
- Output length: ~800-1200 words
- Domain expertise: Distributed systems, concurrency

**Expected Output:**

## High-Level Architecture

```
┌──────────────┐      WebSocket      ┌──────────────┐
│   Client A   │ ◄─────────────────► │   Client B   │
└──────────────┘                     └──────────────┘
         │                                  │
         └──────────────┬───────────────────┘
                        │
               ┌────────▼────────┐
               │  WebSocket Gateway│
               │  (Load Balancer) │
               └────────┬────────┘
                        │
           ┌────────────┼────────────┐
           │            │            │
    ┌──────▼─────┐ ┌───▼─────┐ ┌────▼──────┐
    │ Editor API │ │ Presence│ │ Sync Service│
    │  Service   │ │ Service │ │   Service  │
    └──────┬─────┘ └───┬─────┘ └────┬──────┘
           │           │            │
    ┌──────▼─────┐ ┌───▼─────┐ ┌────▼──────┐
    │ Message Q  │ │   DB    │ │  Pub/Sub  │
    │ (Redis)    │ │(Postgres)│ │ (Kafka)   │
    └────────────┘ └─────────┘ └───────────┘
```

## Core Services

### 1. Editor Service
- **Responsibility:** Text operation handling, conflict resolution
- **API:** REST/GraphQL for document operations
- **State:** Document version vectors (CRDTs)
- **Failure handling:** Retry with exponential backoff, fallback to last known state

### 2. Presence Service
- **Responsibility:** User cursors, selections, online status
- **Technology:** Redis pub/sub for real-time updates
- **Failure handling:** Graceful degradation to polling (30s interval)

### 3. Sync Service
- **Responsibility:** Broadcast operations to all connected clients
- **Technology:** WebSocket gateway with message queuing
- **Failure handling:** Circuit breaker pattern, dead letter queue

## Database Schema

```sql
CREATE TABLE documents (
    id UUID PRIMARY KEY,
    owner_id UUID NOT NULL,
    title VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    last_synced_version INT,
    version_vector JSONB,
    UNIQUE(owner_id, title)
);

CREATE TABLE document_versions (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id),
    version INT NOT NULL,
    content JSONB NOT NULL,
    version_vector JSONB NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    PRIMARY KEY(document_id, version)
);

CREATE TABLE operations (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id),
    user_id UUID NOT NULL,
    operation_type VARCHAR(50) NOT NULL,
    content JSONB NOT NULL,
    timestamp TIMESTAMP DEFAULT NOW(),
    retry_count INT DEFAULT 0,
    status VARCHAR(20) DEFAULT 'pending'
);
```

## Message Queue Design

**Technology:** Redis Streams (or Kafka for production)

**Operation Flow:**
1. Client A sends operation → Editor Service
2. Editor Service validates → Publishes to Redis Stream
3. Sync Service consumes → Broadcasts to all subscribers
4. Clients receive → Apply locally with conflict resolution
5. On failure: Retry with exponential backoff (1s, 2s, 4s, 8s, max 30s)

**Dead Letter Queue:** Operations failing 5+ times are moved to DLQ for manual review.

## WebSocket Implementation

**Connection Handshake:**
```typescript
// Client sends: { type: 'join', documentId: UUID, token: String }
// Server responds: { type: 'joined', version: Int, content: JSON }
```

**Operation Broadcasting:**
```typescript
// Server sends: { type: 'op', operation: Object, senderId: UUID }
// Client applies: CRDT merge with local state
```

**Failure Recovery:**
- Connection drops: Reconnect with last known version
- Sync failure: Fall back to document history snapshot
- Network partition: Eventually consistent via CRDT reconciliation

## Consistency Model

**Primary:** Eventual consistency with real-time conflict resolution

**Guarantees:**
- All clients converge on same document state
- No data loss (operations are idempotent)
- Optimistic concurrency (conflicts resolved via CRDTs)
- Fallback to last known stable state on critical errors

## Data Race Condition Handling

1. **Prevention:** Use CRDTs (Conflict-free Replicated Data Types)
2. **Detection:** Version vectors for each client
3. **Resolution:** Last-write-wins with vector timestamp comparison
4. **Auditing:** Log all conflicts for debugging

## Operator Error Recovery

- **Accidental delete:** Version history with soft delete flag
- **Data corruption:** Automatic rollback to last known good version
- **Service failure:** Failover to backup instance, queue operations for replay
- **Database failure:** Read replicas + write queue with backpressure

## Scaling Considerations

- **Horizontal scaling:** Stateless services, load balancer
- **Database:** Sharding by document_id, connection pooling
- **Message queue:** Redis cluster or Kafka partitioned by document_id
- **WebSocket gateway:** Multiple instances with sticky sessions

## Monitoring & Observability

- **Metrics:** Operation latency, conflict rate, queue depth
- **Alerts:** High conflict rate (>5%), queue backlog (>1000 ops)
- **Tracing:** Distributed tracing across services

---

## Fallback Strategy

```
┌─────────────────────────────────────────────────────────┐
│                    Query Routing                         │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  Complex/Technical  →  qwen3.8-max                      │
│           ↓ (model unavailable)                         │
│         qwen3.7-max                                      │
│           ↓ (model unavailable)                         │
│       3.5-flash (simplified response)                   │
│                                                         │
│  Medium Complexity  →  qwen3.7-max                      │
│           ↓ (model unavailable)                         │
│       3.5-flash                                        │
│                                                         │
│  Simple Queries  →  3.5-flash                          │
│           ↓ (model unavailable)                         │
│     glm-4.5-flash (fallback)                           │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

## Summary

This demonstration shows how omniroute intelligently routes queries based on:
1. **Complexity level** (simple → complex)
2. **Domain requirements** (factual → technical → system design)
3. **Model availability** (fallback chain)
4. **Context window needs** (1000k vs 131k tokens)

The routing strategy ensures optimal performance, cost efficiency, and quality by matching query requirements to appropriate model capabilities.
