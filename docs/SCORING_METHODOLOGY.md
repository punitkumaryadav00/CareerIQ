# Transparent Scoring Methodology

CareerIQ never returns arbitrary or randomized scores. Every score is computed from documented, reproducible formulas.

## 1. Resume Quality Score (0–100)

| Criterion | Max Points | Evaluation Signals |
|---|---:|---|
| Technical Skills | 20 | Skill breadth (40%), target-role required coverage (45%), preferred bonus (15%) |
| Experience & Internships | 20 | Adapted by user category (`student` rewards internships & strong projects; `experienced` weights tenure & bullets) |
| Education | 10 | Section presence, recognized degree, institution name, graduation year |
| Projects | 15 | Section presence, project count, bullet depth, GitHub/portfolio URL |
| Structure & Completeness | 15 | Core section headings, contact info (email, phone, LinkedIn), certifications |
| Quantified Impact & Verbs | 10 | Bullets with measurable numbers (%, $, latency, users) + strong action verbs |
| Grammar & Readability | 10 | Ideal word count range, sentence conciseness, absence of passive cliché phrases |

## 2. ATS Compatibility Estimate (0–100)

| Criterion | Weight |
|---|---:|
| Technical Skill Coverage | 30% |
| Keyword Coverage | 25% |
| Relevant Experience | 15% |
| Educational Requirements | 10% |
| Job Title Relevance | 10% |
| Certifications | 5% |
| Formatting & Readability | 5% |

> **Disclaimer:** Analytical estimate only. It does not guarantee acceptance or scoring parity with any proprietary third-party ATS product.

## 3. Semantic Job Matching Model (0–100)

Configurable via `.env` or runtime API overrides (auto-normalized to sum to `1.0`):

- **Semantic Similarity (35%)** — Cosine similarity between cached candidate and job dense embeddings (`all-MiniLM-L6-v2` when Sentence Transformers is installed, or deterministic 384-d semantic feature-hashing with canonical skill & role-domain expansion offline).
- **Technical Skills Overlap (30%)** — `80%` required skills coverage + `20%` preferred skills coverage.
- **Experience Relevance (15%)** — Compares candidate years against `min_experience_years` / `max_experience_years`.
- **Education Relevance (10%)** — Degree tier comparison.
- **Preferences Compatibility (10%)** — Work mode, location, salary expectation, and target job title Jaccard similarity.

## 4. Interview Answer Evaluation (0–100)

Weighted across 5 dimensions:
- Technical Accuracy (`30%`)
- Completeness (`25%`)
- Clarity (`15%`)
- Communication (`15%`)
- Practical Understanding (`15%`)

> Subjective coaching feedback intended strictly for interview practice.
