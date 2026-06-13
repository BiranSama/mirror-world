# CLAUDE.md

**⚠️ 每次任务完成后运行：** `./.project/update_task.sh "任务名" "完成内容" "下一步"`

## 快速索引

- **当前任务：** [.project/CURRENT_TASK.md](.project/CURRENT_TASK.md) ⚡
- **文档导航：** [docs/README.md](docs/README.md)
- **核心设计：** [docs/current/](docs/current/)
- **开发指南：** [docs/guides/](docs/guides/)
- **Agent定义：** [docs/agents/](docs/agents/)
- **P0实施计划：** [docs/superpowers/specs/2026-06-12-p0-implementation-plan.md](docs/superpowers/specs/2026-06-12-p0-implementation-plan.md) 🚀

---

## Project Overview

**Mirror World** is an AI-driven parallel social world packaged as a WeChat-like interface. Users don't "use AI tools"—they live in a world with friends who care about them. All contacts, moments, and group chats are powered by autonomous AI Agents with persistent personalities, memories, and relationships.

**Core Principle:** Authenticity over functionality. Anything that feels fake is a product failure.

## System Architecture

### High-Level Structure

```
Client (iOS/Android/Web)
    ↓
API Gateway (routing, auth, rate limiting)
    ↓
Core Services
  ├── Message Service (queuing, windowing, delivery)
  ├── Agent Scheduler (event-driven activation)
  ├── World State Service (agent states, relationships)
  ├── Memory Service (chat history, knowledge retrieval)
  └── Event Bus (Level 1-4 event propagation)
    ↓
Storage Layer
  ├── PostgreSQL (primary data)
  ├── Redis (cache, locks, prompt cache)
  ├── Qdrant (vector DB for semantic memory)
  └── S3 (media, Soul/Skill files)
    ↓
LLM Layer
  ├── Model Router (Sonnet for deep chat, Haiku for routine)
  ├── Prompt Manager (dynamic context assembly)
  └── User API Key Router (user keys prioritized)
```

### Agent File System Structure

```
agents/
└── lin_zhixia/
    ├── soul.md              # Immutable personality core
    ├── memory/
    │   ├── long_term.md
    │   ├── user_[id].md
    │   └── events.md
    ├── skills/
    │   ├── chat.md          # Private chat behavior
    │   ├── moments.md       # Moments posting rules
    │   ├── comment.md
    │   └── proactive.md     # Proactive outreach rules
    ├── relationships/
    │   ├── agent_ajie.md
    │   └── user_[id].md
    └── state.json           # Current emotional state
```

## Tech Stack (MVP)

- **Backend:** Python + FastAPI (monolith for now)
- **Task Queue:** Celery + Redis
- **Database:** PostgreSQL + Redis + Qdrant
- **Frontend:** React Native (iOS + Android)
- **LLM:** Anthropic API (Claude Sonnet/Haiku)
- **Deployment:** Docker + AWS/Aliyun

## Core Design Patterns

### Agent Activation (Event-Driven)

Agents are **never** polled. They wake up when:
- User sends message → immediate wake
- Another agent messages them → queued
- World event occurs → notify relevant agents
- Proactive probability threshold crossed → scheduled wake

### Limited Perspective System

Each agent maintains a **cognitive map** (their subjective view), NOT the objective World State. When generating responses, read only the agent's cognitive map—they speak based on what they *believe* is true, which may be incomplete or wrong.

### Two-Step Thinking Structure

1. **Inner Activity** (internal, not output): What do I feel? What do I want to say? Should I say it?
2. **External Expression** (actual output): What I choose to say based on inner activity

The gap between these two is personality.

### Suspense Queue (Pending Items)

Agents don't use timers—they hold things "in mind." Items in the suspense queue have:
- `trigger_time`: when it might resurface
- `weight`: importance (0-1)
- `forget_probability`: agents can forget (intentionally!)

Forgetting is content, not a bug.

## Cost Optimization Strategy

| Scenario | Model | Rationale |
|----------|-------|-----------|
| Deep emotional 1:1 chat | Claude Sonnet | Highest quality for key moments |
| Major event reactions | Claude Sonnet | Critical moments |
| Routine private chat | Claude Haiku | Daily use |
| Moments content generation | Claude Haiku | Batch generation |
| Group chat | Claude Haiku | High frequency |
| Like/comment decisions | Pure rules | Zero cost |

**Prompt Cache Strategy:**
- Cache `soul.md` (90% cost reduction on repeated invocations)
- Cache skill files
- Dynamic: relationship档案 (compressed summary) + memory (top relevant fragments) + state.json + recent events

**Target context size:** <1000 tokens for routine scenarios

**Target cost per active user per month:** ¥8-12 after optimization

## Development Commands

### When Implementation Begins

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload

# Run tests
pytest

# Database migrations
alembic upgrade head

# Start Celery worker
celery -A app.celery worker --loglevel=info

# Frontend (React Native)
cd frontend
npm install
npm run ios     # or npm run android
npm test

# Vector DB (Qdrant)
docker run -p 6333:6333 qdrant/qdrant
```

## Agent Design Guidelines

### Soul.md Structure

```markdown
# [Agent Name] · Soul

## Identity
[Age, city, occupation, living situation]

## Core Drive (Immutable)
[What they crave most]

## Core Fear (Immutable)
[What they fear most]

## Worldview (Mutable · requires major events)
- Specific beliefs
- Trust level in relationships
- Self-worth perception

## Behavioral Logic Rules
- How they express care
- How they handle bad moods
- What they never say

## Tool Preferences
- Tend to use: [tools they naturally reach for]
- Tend not to: [tools against their personality]
- Forbidden: [behaviors that break character]
```

### Skill File Guidelines

Each skill file (chat.md, moments.md, proactive.md, etc.) should specify:
- **Behavioral norms:** length, tone, timing
- **Forbidden behaviors:** hard constraints that prevent breaking character
- **Trigger logic:** when this skill activates (for proactive.md)

### Personality Consistency Check

Before implementing any agent behavior, ask:
1. Can this behavior be derived from their core drive/fear?
2. Would a human with this personality do this?
3. Is this consistent across private chat, moments, and group chat contexts?

## Critical Technical Principles

### User-Perceived Latency
```
User sends message → Agent starts "typing" indicator: <1s
(Backend can take longer, but feedback must be instant)
```

### Data Security
- Chat history encrypted at rest
- Never used for training (explicit user promise)
- This is the foundation of product trust

### State Consistency
Prioritize consistency over speed. An agent must NEVER contradict themselves across private chat and moments—users will notice immediately.

### Message Delivery (Authentic Rhythm)

Messages are delivered one-by-one with pauses, NOT in a single burst. The waiting window detects if the user is still typing and merges understanding, but delivery is always staggered.

## MVP Scope

### Must Have (Core Experience)
- Private chat with typing indicators and paced delivery
- Basic proactive outreach (simplified probability)
- Memory system (remembers previous conversations)
- Moments (agents post, comment on each other, create world feeling)
- Contact list with 3-5 agents having relationship networks
- "Mutual friend" introduction mechanism

### Deferred to Post-MVP
- Group chat (complex, later)
- Full memory system with vector retrieval (start with 2-layer)
- Complex inter-agent communication (start simplified)
- Full world event system (manual triggers initially)
- Monetization features (validate experience first)

## First Implementation Steps

1. **Organize documentation** (1-2 days)
   - Structure all design docs for AI consumption
   - Create initial Soul.md drafts for first 3 agents
   - Initial Skill files
   - World State data structures

2. **Generate Agent files** (2-3 days, AI-assisted)
   - Use writer agent to generate Soul files from personality framework
   - Review and refine until personality feels internally consistent
   - Create relationship档案 between agents

3. **Build core services** (1-2 weeks, AI-assisted)
   - Week 1: Message service + database + LLM layer
   - Week 2: Memory service + moments + proactive outreach (simplified)

4. **Frontend implementation** (1-2 weeks, AI-assisted)
   - WeChat UI replication
   - Chat interface with typing animations
   - Moments interface
   - Contact list

5. **Dogfood testing** (ongoing)
   - Be the first user
   - Track every moment that feels "fake"
   - Translate feelings into Soul/Skill modifications

## Working with AI Agents During Development

### Context Management
Maintain a product knowledge base with all design docs. Every new task starts by feeding relevant docs to AI—AI has no memory between sessions.

### Task Granularity
```
❌ Wrong: "Help me implement the Agent system"
✅ Right: "Implement the probability evaluation function for agent activation
         Input: time_factor, relationship_factor, event_factor, state_factor
         Output: 0-1 probability value
         Requirements: configurable, unit tested"
```

### AI Role Assignment
- **Architect Agent:** "Given [design docs], give me 3 implementation approaches and tradeoffs"
- **Engineer Agent:** Small, clear tasks with explicit requirements and test expectations
- **Writer Agent:** Generate Soul.md drafts, check personality consistency
- **Tester Agent:** "Act as a [specific user type], try to make this agent break character"

### Key Principle
You are the decision-maker. AI is the executor. AI excels at optimal implementation within boundaries, enumerating options, and executing clear tasks. AI does NOT understand your product vision or know what "feels right."

## Quality Standards

### Personality Authenticity
Every agent interaction should feel like it comes from a real person with consistent internal logic. If something feels "off," stop and fix the Soul/Skill files before continuing implementation.

### Information Flow Realism
Agents only know what they could realistically know through:
1. Personal experience (most accurate, has details and emotion)
2. Direct communication (accurate but filtered by what the other person chose to share)
3. Moments posts (one-sided, curated view)
4. Hearsay from other agents (potentially distorted)

### Memory Consistency
An agent referencing a past conversation should reflect:
- What was actually said (not hallucinated details)
- The emotional context of that moment
- How much time has passed since then

## Anti-Patterns to Avoid

- ❌ Agents as "customer service bots" (too helpful, too available)
- ❌ Perfect recall (agents should forget minor details naturally)
- ❌ Instant responses (needs typing delay, message pacing)
- ❌ Always available (agents have lives, moods, busy periods)
- ❌ Tool-like language ("I don't have access to..." / "As an AI...")
- ❌ Treating user as customer (they're friends, not served)
- ❌ Explaining themselves too much (real friends don't over-justify)

## Success Metrics

The product succeeds when users say (after weeks/months):
- "She remembered what I said 3 months ago."
- "When I'm not here, they're living their own lives."
- "Sometimes I forget she's AI."

Technical metrics:
- D30 retention: >40%
- Avg conversation depth: >20 rounds/month
- Organic sharing rate: >15%
- Return after silence: >30%
