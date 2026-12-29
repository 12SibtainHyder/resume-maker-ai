# Engineering RFC: Smart Resume-to-Job Matching Assistant

**RFC-001 · Week 1, Task 2 · Status: Proposed · Author: Muhammad Sibtain**

**Scope:** Design a reproducible, CPU-first, explainable job recommendation system for 50,000 candidates and 5,000 active jobs. No paid APIs are required. Match scores represent job compatibility, not the probability of being hired.

## 1. Two-stage architecture flow

**Flow:** Resume → skill normalization → Stage 1 retrieval → Stage 2 re-ranking → ranked JSON response.

| Stage | Approach | Proposed latency |
|---|---|---:|
| 1 — Fast recall | Retrieve up to 100 relevant jobs from 5,000 active jobs using a skill inverted index and/or vector search. | <25 ms |
| 2 — Explainable re-ranking | Score those jobs from 0–100; return matched and missing mandatory skills, score components and recommendations. | <125 ms |

Build an inverted index mapping canonical skills to job IDs; precompute and cache job vectors. Normalize each resume, retrieve the union of matching job IDs from the skill index and vector search, then retain the top 100 jobs by a cheap combination of skill overlap and vector similarity. Re-rank only those jobs; sort by descending score, breaking ties by job ID. Cache resume vectors by content hash and model version, invalidating caches when data or models change.

The latency figures are proposed p95 targets for warm, single-request CPU inference, not measured performance. The two stages have a combined budget below 150 ms, excluding ingestion, network and cold-start overhead. Benchmark on a normal laptop at the stated scale and evaluate Stage 1 Recall@100 and Stage 2 NDCG@10 on held-out outcomes.

**Proposed scoring (points):** S = 60 × R + 20 × P + 20 × T, where R and P are fractions of matched required and preferred skills, respectively, and T is cosine similarity of cleaned resume and job text, clipped to [0, 1]. For an empty skill requirement list, its coverage is 1 (no unmet requirements). Round component points to two decimals and sum them for the final score. Missing required skills are displayed explicitly; scores support human decisions, not automatic rejection.

## 2. Canonical skill taxonomy design

Trim whitespace, case-fold, map known aliases to stable IDs, and deduplicate skills. Keep unknown skills as normalized strings for review; do not silently infer equivalence. Version the alias dictionary and use the same rules for resumes and job postings.

| Raw aliases → canonical ID | Raw aliases → canonical ID |
|---|---|
| Python / PYTHON / "python " → python | Vue3 / Vue.js → vue |
| Node.js / NodeJS → nodejs | scikit-learn / sklearn → scikit-learn |
| React.js / ReactJS → react | Postgres / PostgreSQL → postgresql |
| Power BI / PowerBI → power_bi | JavaScript / JS → javascript |
| MongoDB / Mongo DB → mongodb | MS Excel / Microsoft Excel → excel |

The employer provides separate required_skills (mandatory) and preferred_skills (nice-to-have) lists. Normalize each list and remove overlaps from the preferred list so a skill is not counted twice. Required skills receive 60 points of the score; preferred skills receive 20. Report missing mandatory skills even when semantic similarity is high.

## 3. Explainable API JSON contract

Week 3 proposed FastAPI endpoint: POST /match. Given a candidate ID and job ID, return the JSON below for one match (the same object can be reused by a ranked recommendations endpoint). Example: 3 of 4 required skills, 1 of 2 preferred skills, and similarity 0.80.

```json
{
  "candidate_id": "C001",
  "job_id": "J001",
  "score": 71.0,
  "matched_required": ["python", "sql", "excel"],
  "missing_required": ["power_bi"],
  "score_breakdown": {
    "required_skills": 45.0,
    "preferred_skills": 10.0,
    "semantic_similarity": 16.0
  },
  "model_version": "hybrid-v1.0",
  "upskilling_tip": "Learn Power BI to improve your match."
}
```

Score and breakdown values are numeric points, not probabilities; breakdown components sum to 71.0. Skill arrays contain canonical IDs in stable order. If no required skills are missing, return an empty array and an upskilling tip indicating no mandatory skill gaps. Keep the version explicit so results remain auditable.

## 4. Anti-leakage split, fairness & fallback policy

**Chronological split:** Sort applications by applied_at; use the first four months (e.g., Jan–Apr) for training, the fifth (May) for validation and the sixth (Jun) for final testing. Random splitting can leak future hiring patterns into earlier predictions and inflate evaluation results. Fit learned preprocessing on training data, tune only on validation, and keep test outcomes untouched until final evaluation. Use only resumes, job postings and features available as of each application date. shortlisted is the outcome label, never an input feature.

**Fairness:** Exclude city stereotypes and location, gender, age, candidate names and university names/prestige from scoring. Remove identifying or irrelevant personal information from text before generating similarity features. Base scores on demonstrated job-relevant skills and qualifications. Test that equivalent qualifications yield equivalent scores when excluded attributes change. Audit gaps across groups where appropriate data is available; historical shortlisting may itself contain bias.

**Fallback:** If the embedding model fails to load or inference fails, use the skill inverted index plus CPU-based TF-IDF cosine similarity on cleaned text. Keep the 60/20/20 formula, replacing only T with TF-IDF similarity; retain the JSON schema and report model_version as tfidf-fallback-v1.0. Log the fallback, benchmark it separately, and avoid claiming semantic equivalence or hiding degraded behavior. No paid keys or external inference are required.
