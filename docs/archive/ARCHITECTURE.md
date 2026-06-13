# CLAUDE.md

> **Purpose:** Entry point and navigation hub for all Mirror World development documentation.  
> **Audience:** Claude Code, human developers, and AI agents working on this codebase.  
> **Last Updated:** 2026-06-10

---

## 🎯 Product Vision

**Mirror World** is an AI-driven parallel social world packaged as a WeChat-like interface. Users don't "use AI tools"—they live in a world with friends who care about them.

**Core Principle:** Authenticity over functionality. Anything that feels fake is a product failure.

**Success Criteria:** Users say "Sometimes I forget she's AI" after 3+ months.

---

## 📚 Documentation Map

### 🏗️ Architecture (System Design)
Start here for understanding how the system works.

- **[System Overview](architecture/00_system_overview.md)** - High-level architecture, service boundaries, tech stack
- **[Agent Activation](architecture/01_agent_activation.md)** - Event-driven activation, probability calculation
- **[Data Flow](architecture/02_data_flow.md)** - How data moves through services
- **[State Management](architecture/03_state_management.md)** - Consistency guarantees, concurrency control
- **[Deployment](architecture/04_deployment.md)** - Infrastructure, scaling, deployment pipeline

### 📋 Specifications (What to Build)
Detailed contracts and schemas for implementation.

- **[Data Models](specifications/00_data_models.md)** - PostgreSQL/Redis/Qdrant schemas
- **[API Specification](specifications/01_api_specification.md)** - REST + WebSocket contracts
- **[Agent File Structure](specifications/02_agent_file_structure.md)** - soul.md, skills/, memory/ layout
- **[Event Bus](specifications/03_event_bus.md)** - Event types, levels, propagation rules
- **[Memory System](specifications/04_memory_system.md)** - Two-tier architecture, retrieval, forgetting

### 📖 Guidelines (How to Build)
Patterns, best practices, and design principles.

- **[Agent Design](guidelines/00_agent_design.md)** - Soul.md structure, personality framework
- **[Personality Consistency](guidelines/01_personality_consistency.md)** - Authenticity principles, anti-patterns
- **[Cost Optimization](guidelines/02_cost_optimization.md)** - Model routing, prompt caching, context compression
- **[Prompt Engineering](guidelines/03_prompt_engineering.md)** - Prompt structure, tool usage, output format
- **[Testing Strategy](guidelines/04_testing_strategy.md)** - Unit, integration, chaos, personality testing

### ✅ Quality Standards (How to Verify)
Acceptance criteria and quality gates.

- **[Authenticity Checks](quality/00_authenticity_checks.md)** - "Feels fake" detection criteria
- **[Edge Cases](quality/01_edge_cases.md)** - Known failure modes, mitigation strategies
- **[Performance Targets](quality/02_performance_targets.md)** - Latency, cost, throughput SLAs
- **[Security & Privacy](quality/03_security_privacy.md)** - Encryption, data handling, user promises

### 🔧 Operations (How to Run)
Practical commands and operational procedures.

- **[Development Workflow](operations/00_development_workflow.md)** - Setup, commands, CI/CD
- **[Debugging Guide](operations/01_debugging_guide.md)** - Common issues, diagnostics, logs
- **[Monitoring](operations/02_monitoring.md)** - Metrics, alerts, dashboards
- **[Incident Response](operations/03_incident_response.md)** - Rollback, degradation, postmortems

### 🤖 Agents (Character Files)
Living character definitions for all agents.

- **[Agent Creation Guide](agents/README.md)** - How to create new agents
- **[Lin Zhixia](agents/lin_zhixia/)** - Bookstore owner, literature lover
- **[Ajie](agents/ajie/)** - [TBD - link when created]
- **[Xiaowen](agents/xiaowen/)** - [TBD - link when created]

---

## 🚀 Quick Start

### For First-Time Contributors

1. **Understand the vision:** Read [00_北极星宪章.md](../00_北极星宪章.md)
2. **Learn the architecture:** Read [System Overview](architecture/00_system_overview.md)
3. **Set up locally:** Follow [Development Workflow](operations/00_development_workflow.md)
4. **Pick a task:** Check the project task board

### For Adding New Features

1. **Check specifications:** Ensure your feature aligns with existing contracts
2. **Review guidelines:** Follow patterns in [guidelines/](guidelines/)
3. **Write tests first:** See [Testing Strategy](guidelines/04_testing_strategy.md)
4. **Verify authenticity:** Run checks from [quality/00_authenticity_checks.md](quality/00_authenticity_checks.md)

### For Creating New Agents

1. **Read design guide:** [Agent Design](guidelines/00_agent_design.md)
2. **Use template:** [Agent Creation Guide](agents/README.md)
3. **Generate with AI:** Use writer agent to draft soul.md
4. **Test personality:** Verify consistency across contexts

---

## 🧭 Navigation Patterns

### By Role

**Product Manager:**
- Vision: [00_北极星宪章.md](../00_北极星宪章.md)
- Quality: [quality/00_authenticity_checks.md](quality/00_authenticity_checks.md)
- Metrics: [quality/02_performance_targets.md](quality/02_performance_targets.md)

**Backend Engineer:**
- Architecture: [architecture/](architecture/)
- Specifications: [specifications/](specifications/)
- Operations: [operations/](operations/)

**Frontend Engineer:**
- API contracts: [specifications/01_api_specification.md](specifications/01_api_specification.md)
- Development: [operations/00_development_workflow.md](operations/00_development_workflow.md)

**AI/Prompt Engineer:**
- Agent design: [guidelines/00_agent_design.md](guidelines/00_agent_design.md)
- Prompt engineering: [guidelines/03_prompt_engineering.md](guidelines/03_prompt_engineering.md)
- Cost optimization: [guidelines/02_cost_optimization.md](guidelines/02_cost_optimization.md)

**QA/Tester:**
- Testing strategy: [guidelines/04_testing_strategy.md](guidelines/04_testing_strategy.md)
- Edge cases: [quality/01_edge_cases.md](quality/01_edge_cases.md)
- Authenticity checks: [quality/00_authenticity_checks.md](quality/00_authenticity_checks.md)

### By Task Type

**Implementing Agent Activation:**
- [architecture/01_agent_activation.md](architecture/01_agent_activation.md)
- [specifications/03_event_bus.md](specifications/03_event_bus.md)
- [guidelines/02_cost_optimization.md](guidelines/02_cost_optimization.md)

**Building Memory System:**
- [specifications/04_memory_system.md](specifications/04_memory_system.md)
- [specifications/00_data_models.md](specifications/00_data_models.md) (Qdrant schemas)
- [guidelines/03_prompt_engineering.md](guidelines/03_prompt_engineering.md)

**Designing New Agent:**
- [guidelines/00_agent_design.md](guidelines/00_agent_design.md)
- [guidelines/01_personality_consistency.md](guidelines/01_personality_consistency.md)
- [agents/README.md](agents/README.md)

**Debugging Performance:**
- [operations/01_debugging_guide.md](operations/01_debugging_guide.md)
- [quality/02_performance_targets.md](quality/02_performance_targets.md)
- [guidelines/02_cost_optimization.md](guidelines/02_cost_optimization.md)

---

## 🎯 Critical Principles (Never Compromise)

### 1. Authenticity First
Every interaction must feel like it comes from a real person. If it feels fake, stop and fix the soul/skill files.

**Verification:** [quality/00_authenticity_checks.md](quality/00_authenticity_checks.md)

### 2. Limited Perspective
Agents speak from their cognitive map (what they believe), not objective truth. They can be wrong, uninformed, or misinformed.

**Implementation:** [architecture/01_agent_activation.md](architecture/01_agent_activation.md#limited-perspective)

### 3. State Consistency
An agent must NEVER contradict themselves across contexts. Users notice immediately.

**Enforcement:** [architecture/03_state_management.md](architecture/03_state_management.md)

### 4. Cost Control
Target: ¥8-12/active user/month. Every LLM call must be justified.

**Strategy:** [guidelines/02_cost_optimization.md](guidelines/02_cost_optimization.md)

### 5. Privacy Promise
Chat history encrypted, never used for training, never sold. This is product trust foundation.

**Requirements:** [quality/03_security_privacy.md](quality/03_security_privacy.md)

---

## 📊 Key Metrics & Targets

| Metric | MVP Target | Year 1 Target | Doc Reference |
|--------|-----------|---------------|---------------|
| D30 Retention | >35% | >45% | [00_北极星宪章.md](../00_北极星宪章.md) |
| Conversation Depth | >15 rounds/mo | >25 rounds/mo | [quality/02_performance_targets.md](quality/02_performance_targets.md) |
| "AI Detection" Rate | <5% | <3% | [quality/00_authenticity_checks.md](quality/00_authenticity_checks.md) |
| Response Latency | <1s (typing start) | <800ms | [quality/02_performance_targets.md](quality/02_performance_targets.md) |
| LLM Cost/User | ¥12-15/mo | ¥8-10/mo | [guidelines/02_cost_optimization.md](guidelines/02_cost_optimization.md) |

---

## 🔄 Document Maintenance Strategy

### Update Triggers

**Architecture documents** update when:
- Major service boundaries change
- New infrastructure components added
- Deployment strategy changes

**Specifications** update when:
- API contracts change (versioned)
- Database schema migrations
- Event bus protocol changes

**Guidelines** update when:
- New best practices emerge from testing
- Cost optimization discoveries
- Prompt engineering breakthroughs

**Quality standards** update when:
- New failure modes discovered
- User feedback reveals authenticity issues
- Performance bottlenecks identified

### Ownership

- **Architecture:** Lead Backend Engineer + Technical Lead
- **Specifications:** API changes require PR review + doc update
- **Guidelines:** Collective ownership, updated through retrospectives
- **Quality:** PM + QA Lead
- **Operations:** DevOps + On-call rotation

### Version Control

- All docs versioned in Git
- Breaking API changes require version bumps in both code AND docs
- Use `[OUTDATED]` tag in doc headers when implementation diverges
- Link to implementation code where applicable

---

## 🛠️ Tech Stack Summary

**Backend:** Python + FastAPI (monolith → microservices)  
**Task Queue:** Celery + Redis  
**Databases:** PostgreSQL (primary), Redis (cache/locks), Qdrant (vectors)  
**Frontend:** React Native (iOS + Android)  
**LLM:** Anthropic Claude (Sonnet/Haiku) + DeepSeek (fallback)  
**Deployment:** Docker + AWS/Aliyun + GitHub Actions

**Full details:** [architecture/00_system_overview.md](architecture/00_system_overview.md#tech-stack)

---

## 📞 Getting Help

**Stuck on architecture decisions?** → Post in `#architecture` channel  
**Agent personality issues?** → Ask PM or AI/Prompt Engineer  
**Production incident?** → Follow [operations/03_incident_response.md](operations/03_incident_response.md)  
**Documentation unclear?** → Open a docs improvement issue

---

**Document Status:** ✅ Active  
**Maintainer:** Technical Lead  
**Last Audit:** 2026-06-10  
**Next Review:** At MVP completion