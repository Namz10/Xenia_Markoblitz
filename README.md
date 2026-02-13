# 🦅 Xenia Agent | Offline LLM Cold Outreach System

Xenia is an autonomous, privacy-first cold outreach system that builds hyper-personalized messages using local LLMs. It scrapes public data, builds deep psychological profiles, and generates platform-specific outreach (Email, LinkedIn, WhatsApp) without sending private data to the cloud.

---

## 🏗 Architecture & Tech Stack

The system follows a modular 3-stage pipeline design:

### 1. **OSINT & Data Ingestion**
*   **Scrapers:** Multi-source data gathering (GitHub, LinkedIn, Company Sites) using `requests`, `BeautifulSoup`, and `Apify` (optional enrichment).
*   **Vector Store:** `ChromaDB` for semantic search and relevant content retrieval.
*   **Processing:** `spaCy` for entity extraction and `transformers` for text embedding.

### 2. **Cognitive Architecture (Persona Pipeline)**
*   **Analysis Layer:** Deconstructs text into specific psychographics:
    *   **Linguistic Fingerprint:** Analyzes tone, formality, emoji usage, and slang.
    *   **Interest Clustering:** Maps technical tokens to professional interests (e.g., "pytorch" → "Deep Learning").
    *   **Identity Extraction:** Heuristic engine to extract Role/Company from unstructured text.
*   **Synthesis Layer:** Fuses signals into a structured `PersonaProfile` (Pydantic model) containing inferred seniority, industry, and communication preferences.

### 3. **Offline Generative Engine**
*   **Orchestration:** Python-based state management.
*   **Inference:** Locally hosted LLM via `Ollama`.
*   **Prompt Engineering:** 6-layer prompt builder enforcing strict grounding (anti-hallucination), channel-specific formatting, and anti-AI detection rules.

---

## 🤖 Offline LLM: Why Llama 3?

We selected **Meta Llama 3 (8B)** running on **Ollama** as the core inference engine.

### Why Offline?
1.  **Privacy:** No prospect data (PII) ever leaves your local machine.
2.  **Cost:** Zero per-token costs; runs on consumer hardware (16GB RAM recommended).
3.  **Control:** Full control over system prompts and temperature without API rate limits.

### Why Llama 3?
*   **Reasoning Capability:** Superior instruction-following for complex constraints (e.g., "no buzzwords", "match this specific tone").
*   **Efficiency:** The 8B parameter model is the "sweet spot" for local inference speed vs. quality.

---

## 🔄 Data Processing Flow

1.  **Input:** User provides a target (GitHub ID, LinkedIn URL) and a pitch.
2.  **Scraping:** System scrapes public profiles (Bio, Repos, Tweets, About sections).
3.  **Cleaning:** HTML tags, emojis, and noise are stripped; identity heuristics run.
4.  **Profiling:** Pipeline analyzes text to determine:
    *   *Who they are* (Seniority, Role)
    *   *What they care about* (Professional Interests)
    *   *How they talk* (Formality Score `0-100`, Slang, Emoji usage)
5.  **Generation:**
    *   System passes the `PersonaProfile` + `Pitch` to Llama 3.
    *   Llama 3 generates unique draughts for Email, LinkedIn, and WhatsApp.
    *   Messages are grounded using strictly extracted facts ("Verified Interests").

---

## ⚡ Demo Flow

### 1. Input Command
Targeting **Guido van Rossum** (Creator of Python) with a technical pitch.

```bash
python main.py \
  --github gvanrossum \
  --linkedin-text "Creator of Python. Distinguished Engineer at Microsoft working on Faster CPython." \
  --user-name "Aarush" --user-company "Markoblitz" \
  --pitch "Building a zero-copy CV pipeline mostly in Rust to bypass GIL. Seeking architectural feedback." \
  --outreach
```

### 2. Pipeline Output (Simplified)

**Step 1: Scraper Results**
```
✓ GITHUB SUCCESS (1111 chars extracted)
✓ LINKEDIN_MANUAL SUCCESS (140 chars extracted)
```

**Step 2: Persona Analysis**
```
Role: Distinguished Engineer @ Microsoft
Seniority: Executive
Interests: ["language design", "systems programming", "open source"]
Tone: 85/100 (Formal) | Emojis: None
```

**Step 3: Generated Outreach (Email)**

> **Subject:** GIL-free concurrency for CV pipelines
>
> Guido,
>
> Your work on the Faster CPython project at Microsoft is defining the next era of our ecosystem.
>
> We're hitting the limits of the GIL with a 120 FPS manufacturing inspection pipeline. Instead of moving entirely to Rust, we’re experimenting with a zero-copy shared memory architecture.
>
> Would you be open to a quick async exchange on whether Subinterpreters could be a viable alternative here?
>
> Best,
> Aarush

### 3. Key Observations
*   **Grounded:** References "Faster CPython" and "Microsoft" correctly (no hallucinations).
*   **Tone Matched:** Professional, concise, no emojis (matches his high formality score).
*   **Relevant Hook:** Connects the pitch (GIL limits) effectively to his active work.
