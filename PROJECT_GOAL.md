# ReservoirAI — Project Goal

**Organizational Memory for AI-Native Engineering**

---

## Project Name & Tagline

**ReservoirAI**

**Tagline:** Organizational Memory for AI-Native Engineering

**Other strong options (backup list):**
- CodeReservoir
- OrgGraph
- ForgeMind
- CapStack
- Reposphere
- DevLake

ReservoirAI is clean and expandable.

---

## One-Sentence Summary

ReservoirAI gives AI coding tools full organizational context by detecting duplicate logic and mapping capabilities across GitHub repositories.

**Shorter:** We give engineering teams organizational memory.

---

## The Wedge (MVP Focus)

**We are NOT building:**
- A GitHub competitor
- A Copilot clone
- A knowledge graph platform

**We ARE building:**
- Cross-repo duplicate + capability detection for GitHub orgs.

That’s the wedge.

---

## 8–10 Week Scrappy Timeline

This assumes nights/weekends + strong focus.

### Week 1: GitHub App + Webhook
- Create GitHub App
- Handle PR merged events
- Fetch changed files
- Store raw file data  
**Deliverable:** ✔ Installable GitHub integration

### Week 2: Code Chunking Engine
- Parse files into functions/classes
- Generate SHA hash per chunk
- Store structured chunks in DB  
**Deliverable:** ✔ Structured code units stored (No AI yet.)

### Week 3: Database + Vector Setup
- Postgres
- pgvector extension
- Store embeddings
- Create similarity query  
**Deliverable:** ✔ You can run vector similarity queries

**Done criteria (implemented):**
- Manual flow works: ingest file → store/generate embedding → similarity search.
- Automated coverage exists for vector API/store and pgvector integration.

### Week 4: BYOM Adapter
- Define model interface:
  ```ts
  interface IntelligenceModel {
    embed(text: string): Promise<number[]>
    summarize(text: string): Promise<string>
  }
  ```
- Default: OpenAI
- Allow override: Custom endpoint, Custom key  
**Deliverable:** ✔ Model is pluggable — you are officially BYOM-ready.

### Week 5: Duplicate Detection
- Generate embeddings
- Compare against existing chunks
- Assign duplicate clusters
- Define threshold
- Store cluster relationships  
**Deliverable:** ✔ Cross-repo duplicate detection works — **this is your core value.**

### Week 6: Base Agent v1
- Agent does only:
  - Generate 5-word capability tag
  - Create short summary
  - Attach to chunk
  - Link duplicates
- No orchestration. No fancy agents.  
**Deliverable:** ✔ Every chunk has semantic meaning

### Week 7–8: Dashboard
Simple UI:
- **Org Overview** — repos indexed, chunks analyzed, % duplication
- **Duplicate clusters** — Duplicate Explorer: show similar chunks, similarity %, repo location
- **Capability View** — list of tags, where used  
**Deliverable:** ✔ Demo-ready product

### Optional Week 9: PR Comment Bot
- On merge: if duplicate detected → comment in PR: *"Similar logic exists in repo X (82% match)"*  
This makes it feel integrated.

---

## Implementation Stack (Keep It Lean)

- **Backend:** Python, FastAPI, GitHub API client
- **Database:** PostgreSQL + pgvector
- **Frontend:** Python, Streamlit
- **Deploy:** Vercel, Railway or Fly.io

Nothing exotic.

---

## How This Becomes Sellable

After indexing 5–10 repos, you can say:

- “You have 17% duplicate logic.”
- “JWT implemented 6 times.”
- “Pagination logic duplicated 14 times.”
- “AI is re-writing existing patterns.”

That is executive-level insight.

---

## Founder Mindset (Shamble Mode)

You are not building perfection.

You are building:
- A sharp wedge
- A measurable insight
- A story that scales

**Real goal in 90 days:**
- 5 beta users
- 2 paying customers
- 1 strong testimonial

That’s it.

---

## Long-Term Vision (Do NOT Build Yet)

Later:
- Architecture drift detection
- Policy agents
- Org knowledge graph
- AI governance overlay
- Multi-model orchestration
- VPC deployments
- Enterprise security layer

**But right now?** Duplicate + capability detection. Stay ruthless.

---

## Immediate Next 7-Day Plan

**Day 1–2:** Register domain, create GitHub App  

**Day 3–4:** Webhook + file fetch working  

**Day 5–7:** Basic chunk storage in DB  

That’s momentum.
