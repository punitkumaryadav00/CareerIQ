"""Interactive AI interview question generator and rubric-based answer evaluator."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from app.ai.llm_provider import llm_provider

QUESTION_BANK: Dict[str, List[Dict[str, Any]]] = {
    "Technical": [
        {
            "topic": "Python",
            "difficulty": "beginner",
            "question": "Explain the difference between a list and a tuple in Python, and describe when you would choose one over the other.",
            "expected_concepts": ["mutable", "immutable", "hashable", "dictionary key", "performance", "memory", "ordered"],
            "sample_answer": "Lists are mutable ordered sequences suited for dynamic collections that change over time. Tuples are immutable ordered sequences, slightly more memory-efficient, and can be used as dictionary keys or set elements when their items are hashable—ideal for fixed records such as coordinates or return values.",
        },
        {
            "topic": "Python",
            "difficulty": "intermediate",
            "question": "How does Python's GIL (Global Interpreter Lock) affect CPU-bound versus I/O-bound concurrency, and how do you work around it?",
            "expected_concepts": ["thread", "multiprocessing", "asyncio", "cpu-bound", "i/o-bound", "gil", "parallel"],
            "sample_answer": "The GIL allows only one thread to execute Python bytecode at a time in standard CPython. It limits CPU-bound multithreading, so use multiprocessing or native extensions for true CPU parallelism. For I/O-bound tasks (HTTP calls, database queries), threading or asyncio still improves throughput because the GIL is released while waiting on I/O.",
        },
        {
            "topic": "JavaScript",
            "difficulty": "intermediate",
            "question": "Explain the JavaScript event loop, microtasks, and macrotasks. Why does a resolved Promise run before setTimeout(fn, 0)?",
            "expected_concepts": ["call stack", "microtask", "macrotask", "promise", "queue", "event loop", "settimeout"],
            "sample_answer": "The event loop executes synchronous frames on the call stack, then drains the entire microtask queue (Promise callbacks, queueMicrotask) before pulling the next macrotask (setTimeout, I/O callbacks). That is why a resolved Promise executes before setTimeout(fn, 0).",
        },
        {
            "topic": "React",
            "difficulty": "intermediate",
            "question": "How do useMemo and useCallback differ in React, and when can overusing them hurt performance?",
            "expected_concepts": ["memoize", "value", "function", "reference", "re-render", "dependency", "overhead"],
            "sample_answer": "useMemo caches the result of an expensive computation between renders, whereas useCallback caches the function reference itself to avoid unnecessary child re-renders or effect triggers. Overusing them adds memory and dependency-comparison overhead without benefit when computations or child renders are already cheap.",
        },
        {
            "topic": "Databases",
            "difficulty": "intermediate",
            "question": "When would you choose MongoDB over PostgreSQL, and how does indexing affect both reads and writes?",
            "expected_concepts": ["schema", "document", "relational", "acid", "join", "index", "write overhead", "query"],
            "sample_answer": "PostgreSQL excels when strong relational integrity, complex joins, and multi-row ACID transactions are central. MongoDB shines with flexible, nested document models and horizontal scaling. Indexes dramatically speed up reads and sorting by avoiding full scans, at the cost of extra storage and slightly slower writes.",
        },
        {
            "topic": "Backend",
            "difficulty": "intermediate",
            "question": "Design secure JWT authentication with access and refresh tokens. How do you handle token revocation and storage safely?",
            "expected_concepts": ["expiration", "refresh", "rotation", "revoke", "httponly", "signature", "hash", "xss", "csrf"],
            "sample_answer": "Issue short-lived access JWTs (e.g., 15–30 minutes) signed securely, paired with longer-lived refresh tokens stored hashed server-side so they can be rotated and revoked on logout or compromise. On the web, prefer Secure HttpOnly SameSite cookies to mitigate XSS theft, plus CSRF protection for cookie-authenticated endpoints.",
        },
        {
            "topic": "AI/ML",
            "difficulty": "intermediate",
            "question": "How does semantic search using Sentence Transformers and cosine similarity outperform simple keyword search?",
            "expected_concepts": ["embedding", "vector", "cosine", "meaning", "synonym", "sparse", "dense", "latency", "cache"],
            "sample_answer": "Keyword search matches exact tokens, missing paraphrases and synonyms. Sentence Transformers map text into dense semantic vectors where conceptually similar phrases lie close together, so cosine similarity retrieves relevant matches despite wording differences. Caching precomputed embeddings keeps query latency fast at scale.",
        },
        {
            "topic": "DevOps",
            "difficulty": "advanced",
            "question": "How do you optimize a Docker image for production security and fast builds?",
            "expected_concepts": ["multi-stage", "slim", "alpine", "layer cache", "non-root", "dockerignore", "secret", "scan"],
            "sample_answer": "Use multi-stage builds to discard build tools, choose minimal base images (slim/distroless), order Dockerfile instructions to maximize layer caching, exclude noise via .dockerignore, avoid baking secrets into layers, run as a non-root user, and scan images for CVEs in CI.",
        },
    ],
    "HR": [
        {
            "topic": "Motivation",
            "difficulty": "beginner",
            "question": "Tell me about yourself and what sparked your interest in this career path.",
            "expected_concepts": ["background", "project", "impact", "skills", "goal", "growth", "relevant"],
            "sample_answer": "Structure your answer as Present (current studies/role & strengths), Past (key project or internship with measurable impact), and Future (why this role aligns with the value you want to build next).",
        },
        {
            "topic": "Strengths",
            "difficulty": "beginner",
            "question": "What is one professional weakness or skill gap you actively worked to improve, and what changed as a result?",
            "expected_concepts": ["honest", "action", "steps", "feedback", "improved", "example", "result"],
            "sample_answer": "Choose a genuine, non-fatal gap (e.g., over-scoping tasks or public speaking), describe the concrete system you introduced to improve it, and share a measurable outcome demonstrating growth.",
        },
        {
            "topic": "Alignment",
            "difficulty": "intermediate",
            "question": "Where do you see your technical career developing over the next two to three years?",
            "expected_concepts": ["depth", "ownership", "impact", "learning", "team", "growth", "realistic"],
            "sample_answer": "Highlight deepening core engineering skills, taking ownership of larger end-to-end features, mentoring peers, and solving meaningful customer or business problems.",
        },
    ],
    "Behavioral": [
        {
            "topic": "Conflict",
            "difficulty": "intermediate",
            "question": "Describe a time you disagreed with a teammate or stakeholder on a technical or product decision. How did you resolve it?",
            "expected_concepts": ["situation", "task", "action", "result", "listen", "data", "tradeoff", "compromise"],
            "sample_answer": "Use the STAR framework: describe the disagreement calmly, show how you listened to the other perspective, anchored the decision in objective data/tradeoffs/prototypes, and highlight the collaborative result.",
        },
        {
            "topic": "Debugging",
            "difficulty": "intermediate",
            "question": "Tell me about a high-pressure bug or missed deadline you faced. What actions did you take and what did you change afterward?",
            "expected_concepts": ["root cause", "communicate", "priority", "fix", "postmortem", "prevent", "result"],
            "sample_answer": "Take ownership without blaming others, explain transparent stakeholder communication, walk through your systematic root-cause investigation, and conclude with the preventive guardrails (tests, monitoring, earlier checkpoints) you added.",
        },
        {
            "topic": "Ownership",
            "difficulty": "beginner",
            "question": "Give an example of a project where you went beyond the minimum requirements to deliver real user value.",
            "expected_concepts": ["initiative", "user", "impact", "metric", "feedback", "action", "result"],
            "sample_answer": "State the baseline requirement, the user pain point you spotted, the practical improvement you shipped, and the measurable outcome (time saved, fewer bugs, faster load time).",
        },
    ],
    "Coding": [
        {
            "topic": "Algorithms",
            "difficulty": "beginner",
            "question": "How would you find two numbers in an unsorted array that add up to a target sum? State time and space complexity and edge cases.",
            "expected_concepts": ["hash map", "dictionary", "o(n)", "complement", "edge case", "duplicate", "space"],
            "sample_answer": "Use a single-pass hash map storing each seen value to its index. For each element x, check if target - x is already in the map; if so return both indices. Time complexity is O(n), space complexity is O(n). Edge cases: duplicates, negative numbers, no valid pair, and reusing the same index.",
        },
        {
            "topic": "Data Structures",
            "difficulty": "intermediate",
            "question": "How would you design an LRU (Least Recently Used) cache supporting O(1) get and put operations?",
            "expected_concepts": ["hash map", "doubly linked list", "o(1)", "evict", "capacity", "head", "tail"],
            "sample_answer": "Combine a hash map (key -> node pointer) with a doubly linked list ordered by recency. On get/put, move the accessed node to the head in O(1); when exceeding capacity, evict the tail node and delete its map entry in O(1).",
        },
        {
            "topic": "Strings",
            "difficulty": "intermediate",
            "question": "Explain how to find the length of the longest substring without repeating characters in linear time.",
            "expected_concepts": ["sliding window", "two pointer", "set", "map", "o(n)", "left", "right", "max"],
            "sample_answer": "Apply a sliding window with left/right pointers and a hash map recording each character's last seen index. Advance right; when a duplicate falls inside the window, jump left to last_index + 1. Track max(right - left + 1) across the single O(n) pass.",
        },
    ],
    "Project-Based": [
        {
            "topic": "Architecture",
            "difficulty": "intermediate",
            "question": "Walk through the most challenging project on your resume: its architecture, your specific contributions, and one tradeoff you would revisit today.",
            "expected_concepts": ["architecture", "tradeoff", "contribution", "scale", "bottleneck", "metric", "test"],
            "sample_answer": "Summarize the problem and users, sketch the data flow and key components you personally built, quantify one impact metric, and reflect candidly on a concrete tradeoff or scaling improvement you'd make next.",
        },
        {
            "topic": "Reliability",
            "difficulty": "intermediate",
            "question": "In a full-stack or ML project you built, how did you validate correctness, handle failures gracefully, and protect user data?",
            "expected_concepts": ["validation", "error handling", "test", "fallback", "security", "auth", "logging"],
            "sample_answer": "Detail schema validation, automated unit/integration tests, graceful fallback paths when external services fail, auth/ownership checks, secret management via env variables, and structured error logging.",
        },
        {
            "topic": "Performance",
            "difficulty": "advanced",
            "question": "If traffic to your flagship project grew 100x overnight, what would break first and how would you redesign it?",
            "expected_concepts": ["database", "index", "cache", "redis", "queue", "horizontal", "stateless", "monitor"],
            "sample_answer": "Identify the actual bottleneck first via profiling/metrics (often database queries, uncached compute, or synchronous external calls). Add indexing, caching (Redis), async background workers, stateless horizontal scaling behind a load balancer, and rate limiting.",
        },
    ],
}


def generate_interview_questions(
    role: str,
    interview_type: str = "Technical",
    experience_level: str = "junior",
    technology: Optional[str] = None,
    difficulty: str = "intermediate",
    count: int = 5,
) -> List[Dict[str, Any]]:
    """Select and customize role-relevant interview questions from the curated bank."""
    primary = list(QUESTION_BANK.get(interview_type, QUESTION_BANK["Technical"]))
    # Prefer matching technology or difficulty first
    tech_low = (technology or "").strip().lower()
    role_low = (role or "").strip().lower()

    def _priority(item: Dict[str, Any]) -> tuple:
        topic_match = 0 if (tech_low and tech_low in item["topic"].lower()) else (
            0 if any(tok in item["topic"].lower() for tok in role_low.split()) else 1
        )
        diff_match = 0 if item["difficulty"] == difficulty else 1
        return (topic_match, diff_match)

    primary.sort(key=_priority)

    # Top up with complementary cross-category questions if requested count exceeds bucket size
    if len(primary) < count:
        for fallback_type in ("Technical", "Behavioral", "Project-Based", "HR"):
            if fallback_type == interview_type:
                continue
            for q in QUESTION_BANK.get(fallback_type, []):
                if q not in primary:
                    primary.append(q)
                if len(primary) >= count:
                    break
            if len(primary) >= count:
                break

    selected = primary[:count]
    questions: List[Dict[str, Any]] = []
    for idx, q in enumerate(selected, start=1):
        questions.append({
            "order": idx,
            "topic": q["topic"],
            "interview_type": interview_type,
            "difficulty": q["difficulty"],
            "question_text": q["question"],
            "expected_concepts": q["expected_concepts"],
            "reference_answer": q["sample_answer"],
            "user_answer": None,
            "evaluation": None,
        })
    return questions


def evaluate_interview_answer(
    question_doc: Dict[str, Any],
    answer_text: str,
    role: str,
    use_external_llm: bool = False,
    external_ai_consent: bool = False,
) -> Dict[str, Any]:
    """Evaluate a candidate answer across 5 transparent dimensions (with optional external LLM)."""
    cleaned = (answer_text or "").strip()
    low = cleaned.lower()
    words = re.findall(r"\b[a-zA-Z0-9+#]+\b", cleaned)
    word_count = len(words)
    sentences = [s.strip() for s in re.split(r"[.!?]+", cleaned) if len(s.strip().split()) >= 3]

    expected = question_doc.get("expected_concepts", [])
    matched_concepts = [c for c in expected if c.lower() in low]
    missing_concepts = [c for c in expected if c.lower() not in low]

    concept_ratio = len(matched_concepts) / max(1, len(expected))
    has_example = bool(re.search(r"\b(for example|e\.g\.|such as|in my project|for instance|when i|we built|like)\b", low))
    has_structure = bool(re.search(r"\b(first|second|finally|because|therefore|however|tradeoff|while|whereas|result|situation|action)\b", low))
    has_metrics = bool(re.search(r"\d+%|\d+\s*(?:ms|s|x|users|requests|mb|gb|o\()", low))

    # 5 rubric dimensions (each 0–100)
    technical_accuracy = round(min(100.0, 25.0 + concept_ratio * 70.0 + (5.0 if has_metrics else 0.0)), 1)
    completeness = round(min(100.0, 20.0 + concept_ratio * 55.0 + min(25.0, word_count * 0.35)), 1)
    clarity = round(min(100.0, (70.0 if 35 <= word_count <= 260 else (45.0 if word_count >= 15 else 25.0)) + (18.0 if has_structure else 0.0) + (12.0 if len(sentences) >= 2 else 0.0)), 1)
    communication = round(min(100.0, 40.0 + (20.0 if has_structure else 0.0) + (20.0 if 2 <= len(sentences) <= 10 else 5.0) + (20.0 if word_count >= 25 else 0.0)), 1)
    practical_understanding = round(min(100.0, 30.0 + concept_ratio * 35.0 + (25.0 if has_example else 0.0) + (10.0 if has_metrics else 0.0)), 1)

    overall_score = round(
        0.30 * technical_accuracy
        + 0.25 * completeness
        + 0.15 * clarity
        + 0.15 * communication
        + 0.15 * practical_understanding,
        1,
    )

    feedback_items: List[str] = []
    if matched_concepts:
        feedback_items.append(f"You covered key concepts well: {', '.join(matched_concepts[:5])}.")
    if missing_concepts:
        feedback_items.append(f"To strengthen technical depth, mention: {', '.join(missing_concepts[:5])}.")
    if not has_example:
        feedback_items.append("Include a brief real-world example or project scenario to show practical understanding.")
    if not has_structure:
        feedback_items.append("Use clear signposting (e.g., core definition → tradeoff/how it works → concrete example).")
    if word_count < 30:
        feedback_items.append("Your answer is quite brief—aim for 4–6 concise sentences covering the 'what', 'why', and an example.")

    # Optional external LLM enrichment (only when configured & explicitly consented)
    external_feedback = llm_provider.generate_text(
        prompt=(
            f"Role: {role}\nQuestion: {question_doc.get('question_text')}\n"
            f"Candidate Answer: {cleaned}\n"
            f"Provide concise, constructive coaching feedback (max 120 words) highlighting 1 strength and 2 improvements."
        ),
        allow_external=use_external_llm,
        user_consented=external_ai_consent,
    )

    provider_label = external_feedback["provider"] if external_feedback else "local-rubric-evaluator"
    return {
        "overall_score": overall_score,
        "dimensions": {
            "technical_accuracy": technical_accuracy,
            "completeness": completeness,
            "clarity": clarity,
            "communication": communication,
            "practical_understanding": practical_understanding,
        },
        "matched_concepts": matched_concepts,
        "missing_concepts": missing_concepts,
        "feedback": feedback_items,
        "llm_coaching_note": external_feedback["text"] if external_feedback else None,
        "suggested_answer": question_doc.get("reference_answer", ""),
        "evaluator_provider": provider_label,
        "disclaimer": (
            "Subjective coaching estimate based on concept coverage, structure, and communication signals. "
            "Use it as structured practice feedback rather than a guaranteed interview outcome."
        ),
    }
