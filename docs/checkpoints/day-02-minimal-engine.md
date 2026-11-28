# Axiom — Day 2 Checkpoint: Minimal Engine Working

## Goal of this checkpoint
Validate that Axiom can:
- Accept a user profile + topic
- Return a fully structured JSON response
- Enforce schema correctness (no missing fields)

This checkpoint is about **structure**, not correctness of content.

---

## Test Input

```json
{
  "topic": "LangGraph",
  "user_profile": "3rd-year CS student interested in backend + AI, preparing for job market"
}

Output (Observed)
{
  "summary": "LangGraph is a graph-based language model that combines the strengths of both graph neural networks and transformer models...",
  "current_status": "Relevant to your background as a 3rd-year CS student...",
  "future_advice": "To get started with LangGraph, explore its implementation..."
}

### What Works ✅
- FastAPI endpoint is stable  
- Prompt → LLM → JsonOutputParser → Pydantic schema works  
- All schema fields are always returned  
- No null values after enforcing required fields  
- This validates the Axiom decision pipeline skeleton  

### What Is Wrong (Known Issues) ❌
- The model hallucinates the definition of LangGraph  
- LangGraph is incorrectly described as a “graph-based language model”  
- No factual guardrails are enforced yet  
- This is expected at this stage  

### Why This Is Acceptable Right Now
- Current milestone is pipeline correctness, not truthfulness  
- Guardrails, definitions, and verification require:  
  - multi-step reasoning  
  - tool checks  
  - evaluation logic  
- These will be added after LangGraph orchestration is introduced  
