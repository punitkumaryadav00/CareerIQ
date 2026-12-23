"""Curated technical skill taxonomy, aliases, role templates, and verified learning resources."""
from __future__ import annotations

import re
from typing import Dict, List, Set, Tuple

# Canonical skill -> metadata (category, aliases, importance default, learning resource URL)
TECHNICAL_SKILLS: Dict[str, Dict] = {
    # Languages
    "Python": {"category": "Languages", "aliases": ["python3", "py"], "resource": ("Python Official Tutorial", "https://docs.python.org/3/tutorial/")},
    "JavaScript": {"category": "Languages", "aliases": ["js", "ecmascript", "es6"], "resource": ("MDN JavaScript Guide", "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide")},
    "TypeScript": {"category": "Languages", "aliases": ["ts"], "resource": ("TypeScript Handbook", "https://www.typescriptlang.org/docs/handbook/")},
    "Java": {"category": "Languages", "aliases": ["jvm", "java17", "java21"], "resource": ("Oracle Java Tutorials", "https://dev.java/learn/")},
    "C++": {"category": "Languages", "aliases": ["cpp"], "resource": ("LearnCpp", "https://www.learncpp.com/")},
    "C#": {"category": "Languages", "aliases": ["csharp", ".net"], "resource": ("Microsoft C# Docs", "https://learn.microsoft.com/en-us/dotnet/csharp/")},
    "Go": {"category": "Languages", "aliases": ["golang"], "resource": ("A Tour of Go", "https://go.dev/tour/")},
    "Rust": {"category": "Languages", "aliases": ["rustlang"], "resource": ("The Rust Book", "https://doc.rust-lang.org/book/")},
    "SQL": {"category": "Languages", "aliases": ["structured query language", "tsql", "plsql"], "resource": ("PostgreSQL Tutorial", "https://www.postgresql.org/docs/current/tutorial.html")},
    "PHP": {"category": "Languages", "aliases": [], "resource": ("PHP Manual", "https://www.php.net/manual/en/")},
    "Ruby": {"category": "Languages", "aliases": ["ruby on rails", "rails"], "resource": ("Ruby Guides", "https://www.ruby-lang.org/en/documentation/")},
    "Kotlin": {"category": "Languages", "aliases": [], "resource": ("Kotlin Docs", "https://kotlinlang.org/docs/home.html")},
    "Swift": {"category": "Languages", "aliases": ["swiftui"], "resource": ("Swift Documentation", "https://www.swift.org/documentation/")},
    "R": {"category": "Languages", "aliases": ["rlang", "rstudio"], "resource": ("R for Data Science", "https://r4ds.hadley.nz/")},
    "Bash": {"category": "Languages", "aliases": ["shell scripting", "shell", "sh"], "resource": ("GNU Bash Manual", "https://www.gnu.org/software/bash/manual/")},
    "HTML": {"category": "Frontend", "aliases": ["html5"], "resource": ("MDN HTML Guide", "https://developer.mozilla.org/en-US/docs/Web/HTML")},
    "CSS": {"category": "Frontend", "aliases": ["css3", "scss", "sass"], "resource": ("MDN CSS Guide", "https://developer.mozilla.org/en-US/docs/Web/CSS")},
    # Frontend
    "React": {"category": "Frontend", "aliases": ["reactjs", "react.js"], "resource": ("React Official Docs", "https://react.dev/learn")},
    "Next.js": {"category": "Frontend", "aliases": ["nextjs"], "resource": ("Next.js Learn", "https://nextjs.org/learn")},
    "Vue.js": {"category": "Frontend", "aliases": ["vue", "vuejs"], "resource": ("Vue.js Guide", "https://vuejs.org/guide/introduction.html")},
    "Angular": {"category": "Frontend", "aliases": ["angularjs"], "resource": ("Angular Docs", "https://angular.dev/overview")},
    "Tailwind CSS": {"category": "Frontend", "aliases": ["tailwindcss", "tailwind"], "resource": ("Tailwind CSS Docs", "https://tailwindcss.com/docs")},
    "Redux": {"category": "Frontend", "aliases": ["redux toolkit", "rtk"], "resource": ("Redux Toolkit Docs", "https://redux-toolkit.js.org/")},
    "Vite": {"category": "Frontend", "aliases": [], "resource": ("Vite Guide", "https://vite.dev/guide/")},
    "WebSockets": {"category": "Frontend", "aliases": ["websocket", "socket.io"], "resource": ("MDN WebSockets API", "https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API")},
    "Responsive Design": {"category": "Frontend", "aliases": ["mobile-first", "a11y", "accessibility", "wcag"], "resource": ("web.dev Learn Responsive Design", "https://web.dev/learn/design/")},
    "Figma": {"category": "Design", "aliases": ["ui design", "ux design", "wireframing", "prototyping"], "resource": ("Figma Learn", "https://help.figma.com/hc/en-us")},
    # Backend
    "Node.js": {"category": "Backend", "aliases": ["nodejs", "node"], "resource": ("Node.js Learn", "https://nodejs.org/en/learn")},
    "Express.js": {"category": "Backend", "aliases": ["expressjs", "express"], "resource": ("Express.js Guide", "https://expressjs.com/en/guide/routing.html")},
    "FastAPI": {"category": "Backend", "aliases": ["fast api"], "resource": ("FastAPI Tutorial", "https://fastapi.tiangolo.com/tutorial/")},
    "Django": {"category": "Backend", "aliases": ["django rest framework", "drf"], "resource": ("Django Documentation", "https://docs.djangoproject.com/en/stable/")},
    "Flask": {"category": "Backend", "aliases": [], "resource": ("Flask Quickstart", "https://flask.palletsprojects.com/")},
    "Spring Boot": {"category": "Backend", "aliases": ["spring", "spring framework"], "resource": ("Spring Boot Guides", "https://spring.io/guides")},
    "REST APIs": {"category": "Backend", "aliases": ["rest", "restful", "restful apis", "rest api"], "resource": ("RESTful API Guide", "https://restfulapi.net/")},
    "GraphQL": {"category": "Backend", "aliases": ["apollo"], "resource": ("GraphQL Learn", "https://graphql.org/learn/")},
    "gRPC": {"category": "Backend", "aliases": ["protobuf"], "resource": ("gRPC Documentation", "https://grpc.io/docs/")},
    "Microservices": {"category": "Backend", "aliases": ["distributed systems", "event-driven"], "resource": ("Microservices Patterns", "https://microservices.io/")},
    "Celery": {"category": "Backend", "aliases": ["message queue", "rabbitmq", "background jobs"], "resource": ("Celery Docs", "https://docs.celeryq.dev/")},
    "Kafka": {"category": "Backend", "aliases": ["apache kafka"], "resource": ("Apache Kafka Quickstart", "https://kafka.apache.org/quickstart")},
    "JWT": {"category": "Security", "aliases": ["oauth", "oauth2", "oidc", "authentication", "rbac"], "resource": ("Auth0 JWT Introduction", "https://jwt.io/introduction")},
    # Databases
    "MongoDB": {"category": "Databases", "aliases": ["mongo", "mongodb atlas", "mongoose"], "resource": ("MongoDB University", "https://learn.mongodb.com/")},
    "PostgreSQL": {"category": "Databases", "aliases": ["postgres", "psql"], "resource": ("PostgreSQL Docs", "https://www.postgresql.org/docs/")},
    "MySQL": {"category": "Databases", "aliases": ["mariadb"], "resource": ("MySQL Tutorial", "https://dev.mysql.com/doc/mysql-getting-started/en/")},
    "Redis": {"category": "Databases", "aliases": ["caching"], "resource": ("Redis University", "https://redis.io/learn/")},
    "Elasticsearch": {"category": "Databases", "aliases": ["opensearch", "elk"], "resource": ("Elastic Documentation", "https://www.elastic.co/guide/")},
    "Firebase": {"category": "Databases", "aliases": ["firestore"], "resource": ("Firebase Docs", "https://firebase.google.com/docs")},
    "SQLAlchemy": {"category": "Databases", "aliases": ["orm", "prisma"], "resource": ("SQLAlchemy Unified Tutorial", "https://docs.sqlalchemy.org/")},
    # Cloud & DevOps
    "Docker": {"category": "DevOps", "aliases": ["containers", "containerization", "dockerfile", "docker compose"], "resource": ("Docker Get Started", "https://docs.docker.com/get-started/")},
    "Kubernetes": {"category": "DevOps", "aliases": ["k8s", "helm", "eks", "gke"], "resource": ("Kubernetes Tutorials", "https://kubernetes.io/docs/tutorials/")},
    "AWS": {"category": "Cloud", "aliases": ["amazon web services", "ec2", "s3", "lambda", "rds", "iam"], "resource": ("AWS Skill Builder", "https://aws.amazon.com/training/")},
    "GCP": {"category": "Cloud", "aliases": ["google cloud", "google cloud platform", "bigquery", "cloud run"], "resource": ("Google Cloud Training", "https://cloud.google.com/learn/training")},
    "Azure": {"category": "Cloud", "aliases": ["microsoft azure", "aks"], "resource": ("Microsoft Learn Azure", "https://learn.microsoft.com/en-us/azure/")},
    "CI/CD": {"category": "DevOps", "aliases": ["cicd", "github actions", "gitlab ci", "jenkins", "continuous integration"], "resource": ("GitHub Actions Docs", "https://docs.github.com/en/actions")},
    "Terraform": {"category": "DevOps", "aliases": ["iac", "infrastructure as code", "cloudformation"], "resource": ("HashiCorp Terraform Tutorials", "https://developer.hashicorp.com/terraform/tutorials")},
    "Linux": {"category": "DevOps", "aliases": ["ubuntu", "unix", "systemd"], "resource": ("Linux Journey", "https://linuxjourney.com/")},
    "Nginx": {"category": "DevOps", "aliases": ["reverse proxy", "load balancing"], "resource": ("Nginx Docs", "https://nginx.org/en/docs/")},
    "Prometheus": {"category": "DevOps", "aliases": ["grafana", "observability", "monitoring", "opentelemetry"], "resource": ("Prometheus Overview", "https://prometheus.io/docs/introduction/overview/")},
    "Git": {"category": "Tools", "aliases": ["github", "gitlab", "version control"], "resource": ("Pro Git Book", "https://git-scm.com/book/en/v2")},
    # AI / ML / Data
    "Machine Learning": {"category": "AI/ML", "aliases": ["ml", "supervised learning", "unsupervised learning"], "resource": ("Google ML Crash Course", "https://developers.google.com/machine-learning/crash-course")},
    "Deep Learning": {"category": "AI/ML", "aliases": ["neural networks", "cnn", "rnn", "transformers"], "resource": ("DeepLearning.AI Courses", "https://www.deeplearning.ai/courses/")},
    "NLP": {"category": "AI/ML", "aliases": ["natural language processing", "text mining", "spacy", "nltk"], "resource": ("Hugging Face NLP Course", "https://huggingface.co/learn/nlp-course")},
    "LLMs": {"category": "AI/ML", "aliases": ["large language models", "rag", "prompt engineering", "langchain", "openai api", "gemini"], "resource": ("Hugging Face LLM Course", "https://huggingface.co/learn")},
    "Sentence Transformers": {"category": "AI/ML", "aliases": ["embeddings", "vector search", "semantic search", "faiss", "pinecone"], "resource": ("Sentence Transformers Docs", "https://www.sbert.net/")},
    "Scikit-learn": {"category": "AI/ML", "aliases": ["sklearn", "scikit learn"], "resource": ("Scikit-learn User Guide", "https://scikit-learn.org/stable/user_guide.html")},
    "PyTorch": {"category": "AI/ML", "aliases": ["torch"], "resource": ("PyTorch Tutorials", "https://pytorch.org/tutorials/")},
    "TensorFlow": {"category": "AI/ML", "aliases": ["keras"], "resource": ("TensorFlow Tutorials", "https://www.tensorflow.org/tutorials")},
    "Pandas": {"category": "Data", "aliases": ["dataframe"], "resource": ("Pandas Getting Started", "https://pandas.pydata.org/docs/getting_started/index.html")},
    "NumPy": {"category": "Data", "aliases": ["numpy"], "resource": ("NumPy Learn", "https://numpy.org/learn/")},
    "Data Visualization": {"category": "Data", "aliases": ["matplotlib", "seaborn", "plotly", "tableau", "power bi", "powerbi"], "resource": ("Kaggle Data Visualization", "https://www.kaggle.com/learn/data-visualization")},
    "Statistics": {"category": "Data", "aliases": ["probability", "a/b testing", "hypothesis testing", "bayesian"], "resource": ("Khan Academy Statistics", "https://www.khanacademy.org/math/statistics-probability")},
    "Apache Spark": {"category": "Data", "aliases": ["pyspark", "spark", "airflow", "etl", "data engineering"], "resource": ("Apache Spark Docs", "https://spark.apache.org/docs/latest/")},
    "Excel": {"category": "Data", "aliases": ["spreadsheets", "pivot tables"], "resource": ("Microsoft Excel Training", "https://support.microsoft.com/en-us/excel")},
    # Testing / Quality / Security / Mobile / PM
    "Unit Testing": {"category": "Testing", "aliases": ["pytest", "jest", "vitest", "junit", "mocha", "tdd"], "resource": ("Pytest Getting Started", "https://docs.pytest.org/en/stable/getting-started.html")},
    "End-to-End Testing": {"category": "Testing", "aliases": ["playwright", "cypress", "selenium", "qa automation"], "resource": ("Playwright Docs", "https://playwright.dev/docs/intro")},
    "System Design": {"category": "Architecture", "aliases": ["scalability", "high availability", "caching strategies", "architecture"], "resource": ("System Design Primer", "https://github.com/donnemartin/system-design-primer")},
    "Cybersecurity": {"category": "Security", "aliases": ["owasp", "penetration testing", "appsec", "siem", "soc", "vulnerability"], "resource": ("OWASP Top 10", "https://owasp.org/www-project-top-ten/")},
    "Network Security": {"category": "Security", "aliases": ["firewalls", "ids", "ips", "tcp/ip", "dns", "tls", "ssl"], "resource": ("Cloudflare Learning Center", "https://www.cloudflare.com/learning/")},
    "React Native": {"category": "Mobile", "aliases": ["expo"], "resource": ("React Native Docs", "https://reactnative.dev/docs/getting-started")},
    "Flutter": {"category": "Mobile", "aliases": ["dart"], "resource": ("Flutter Docs", "https://docs.flutter.dev/")},
    "Agile": {"category": "Process", "aliases": ["scrum", "kanban", "jira", "sprint planning"], "resource": ("Atlassian Agile Coach", "https://www.atlassian.com/agile")},
    "Product Strategy": {"category": "Product", "aliases": ["roadmapping", "user research", "kpi", "okrs", "product management"], "resource": ("SVPG Articles", "https://www.svpg.com/articles/")},
    "Data Structures & Algorithms": {"category": "CS Fundamentals", "aliases": ["dsa", "algorithms", "data structures", "leetcode", "problem solving"], "resource": ("NeetCode Roadmap", "https://neetcode.io/roadmap")},
}

SOFT_SKILLS: Dict[str, List[str]] = {
    "Communication": ["communication", "written communication", "verbal communication", "presentations", "storytelling"],
    "Leadership": ["leadership", "led team", "mentoring", "mentorship", "team lead", "ownership"],
    "Collaboration": ["collaboration", "cross-functional", "teamwork", "pair programming", "stakeholder"],
    "Problem Solving": ["problem solving", "analytical thinking", "debugging", "root cause", "critical thinking"],
    "Time Management": ["time management", "prioritization", "deadline", "multitasking"],
    "Adaptability": ["adaptability", "fast learner", "agile mindset", "ambiguity"],
    "Attention to Detail": ["attention to detail", "code review", "quality mindset", "thorough"],
    "Project Management": ["project management", "planning", "coordination", "execution"],
}

ROLE_TEMPLATES: Dict[str, Dict] = {
    "Full Stack Developer": {
        "required": ["HTML", "CSS", "JavaScript", "TypeScript", "React", "Node.js", "Express.js", "REST APIs", "MongoDB", "SQL", "Git", "Docker"],
        "preferred": ["Next.js", "PostgreSQL", "Redis", "AWS", "CI/CD", "Unit Testing", "JWT", "Tailwind CSS", "System Design"],
        "keywords": ["full stack", "web application", "api", "frontend", "backend", "database", "deployment", "responsive"],
        "domain": "web engineering full stack frontend backend apis databases cloud deployment",
    },
    "Frontend Developer": {
        "required": ["HTML", "CSS", "JavaScript", "TypeScript", "React", "Tailwind CSS", "Responsive Design", "REST APIs", "Git", "Unit Testing"],
        "preferred": ["Next.js", "Redux", "Vite", "End-to-End Testing", "Figma", "GraphQL", "CI/CD"],
        "keywords": ["ui", "ux", "accessibility", "performance", "core web vitals", "state management", "components"],
        "domain": "frontend user interface react typescript css accessibility web performance",
    },
    "Backend Developer": {
        "required": ["Python", "SQL", "PostgreSQL", "REST APIs", "FastAPI", "Docker", "Git", "JWT", "Unit Testing", "Linux"],
        "preferred": ["MongoDB", "Redis", "Microservices", "Kafka", "AWS", "CI/CD", "System Design", "Celery", "GraphQL"],
        "keywords": ["backend", "scalability", "concurrency", "latency", "api design", "database indexing", "security"],
        "domain": "backend server api microservices database distributed systems caching security",
    },
    "Python Developer": {
        "required": ["Python", "FastAPI", "Django", "SQL", "PostgreSQL", "REST APIs", "Git", "Unit Testing", "Docker"],
        "preferred": ["Flask", "MongoDB", "Redis", "Celery", "AWS", "CI/CD", "Linux", "Pandas", "Scikit-learn"],
        "keywords": ["python", "typing", "asyncio", "automation", "testing", "pytest", "clean code", "pep8"],
        "domain": "python software engineering apis automation testing backend data",
    },
    "Data Scientist": {
        "required": ["Python", "SQL", "Statistics", "Pandas", "NumPy", "Machine Learning", "Scikit-learn", "Data Visualization", "Git"],
        "preferred": ["Deep Learning", "PyTorch", "NLP", "AWS", "GCP", "Apache Spark", "Docker", "LLMs"],
        "keywords": ["modeling", "feature engineering", "a/b testing", "experimentation", "metrics", "predictive analytics", "insights"],
        "domain": "data science statistics machine learning modeling experimentation analytics python",
    },
    "Machine Learning Engineer": {
        "required": ["Python", "Machine Learning", "Deep Learning", "PyTorch", "Scikit-learn", "Docker", "SQL", "Git", "Linux"],
        "preferred": ["NLP", "LLMs", "Sentence Transformers", "FastAPI", "AWS", "GCP", "Kubernetes", "CI/CD", "Prometheus"],
        "keywords": ["mlops", "model deployment", "inference", "vector search", "training pipeline", "evaluation", "latency"],
        "domain": "machine learning deep learning mlops nlp embeddings deployment pytorch python",
    },
    "Data Analyst": {
        "required": ["SQL", "Excel", "Python", "Pandas", "Statistics", "Data Visualization"],
        "preferred": ["NumPy", "PostgreSQL", "GCP", "Git", "Apache Spark", "Agile"],
        "keywords": ["dashboards", "reporting", "kpi", "business intelligence", "sql queries", "stakeholders", "insights"],
        "domain": "data analytics sql visualization reporting dashboards kpi statistics",
    },
    "DevOps Engineer": {
        "required": ["Linux", "Docker", "Kubernetes", "CI/CD", "AWS", "Terraform", "Git", "Bash", "Nginx", "Prometheus"],
        "preferred": ["GCP", "Azure", "Python", "Go", "PostgreSQL", "Redis", "Cybersecurity"],
        "keywords": ["sre", "infrastructure", "automation", "observability", "reliability", "incident response", "deployments"],
        "domain": "devops sre cloud infrastructure containers kubernetes ci/cd terraform monitoring",
    },
    "Cloud Engineer": {
        "required": ["AWS", "Linux", "Docker", "Terraform", "CI/CD", "Network Security", "Git", "Python"],
        "preferred": ["Kubernetes", "GCP", "Azure", "Bash", "Prometheus", "SQL", "System Design"],
        "keywords": ["cloud architecture", "iam", "vpc", "cost optimization", "serverless", "high availability"],
        "domain": "cloud engineering aws gcp azure infrastructure networking security iac",
    },
    "Cybersecurity Analyst": {
        "required": ["Cybersecurity", "Network Security", "Linux", "Python", "Bash", "JWT"],
        "preferred": ["AWS", "Docker", "SQL", "Git", "CI/CD"],
        "keywords": ["threat hunting", "incident response", "siem", "owasp", "compliance", "vulnerability assessment"],
        "domain": "cybersecurity security operations network owasp incident response compliance",
    },
    "Mobile Developer": {
        "required": ["JavaScript", "TypeScript", "React Native", "REST APIs", "Git", "Unit Testing"],
        "preferred": ["Flutter", "Kotlin", "Swift", "Firebase", "Redux", "CI/CD", "Responsive Design"],
        "keywords": ["ios", "android", "mobile app", "app store", "offline first", "push notifications"],
        "domain": "mobile engineering ios android react native flutter apps apis",
    },
    "QA Automation Engineer": {
        "required": ["Python", "JavaScript", "Unit Testing", "End-to-End Testing", "REST APIs", "Git", "CI/CD", "SQL"],
        "preferred": ["TypeScript", "Docker", "Linux", "Agile"],
        "keywords": ["test automation", "regression", "bug tracking", "qa", "test plans", "quality assurance"],
        "domain": "qa quality assurance test automation playwright selenium pytest ci/cd",
    },
    "Product Manager": {
        "required": ["Product Strategy", "Agile", "Data Visualization", "SQL"],
        "preferred": ["Figma", "Statistics", "Python", "Excel"],
        "keywords": ["roadmap", "prd", "user discovery", "prioritization", "metrics", "go-to-market", "stakeholders"],
        "domain": "product management strategy roadmap analytics agile user research",
    },
    "UI/UX Designer": {
        "required": ["Figma", "Responsive Design", "HTML", "CSS"],
        "preferred": ["JavaScript", "React", "Tailwind CSS", "Agile"],
        "keywords": ["user research", "wireframes", "design systems", "usability testing", "prototyping", "accessibility"],
        "domain": "ui ux design figma prototypes design systems accessibility research",
    },
}

ACTION_VERBS = {
    "built", "designed", "developed", "implemented", "engineered", "architected", "launched",
    "optimized", "reduced", "increased", "improved", "automated", "led", "mentored", "delivered",
    "deployed", "scaled", "migrated", "integrated", "created", "accelerated", "streamlined",
    "refactored", "analyzed", "trained", "evaluated", "published", "coordinated", "managed",
}

WEAK_PHRASES = [
    "responsible for", "worked on", "helped with", "assisted in", "duties included",
    "various tasks", "hard worker", "team player", "go-getter", "synergy", "results-driven",
]


def _build_skill_patterns() -> List[Tuple[str, re.Pattern[str]]]:
    patterns: List[Tuple[str, re.Pattern[str]]] = []
    for canonical, meta in TECHNICAL_SKILLS.items():
        terms = [canonical] + list(meta.get("aliases", []))
        terms_sorted = sorted(set(t.lower() for t in terms if t), key=len, reverse=True)
        escaped = [re.escape(t) for t in terms_sorted]
        # Avoid matching single-letter 'R' inside random words
        regex_str = r"(?<![A-Za-z0-9+#])(?:" + "|".join(escaped) + r")(?![A-Za-z0-9+#])"
        patterns.append((canonical, re.compile(regex_str, re.IGNORECASE)))
    return patterns


_SKILL_PATTERNS = _build_skill_patterns()


def normalize_skill(raw: str) -> str:
    """Map a skill string or alias to its canonical taxonomy name when known."""
    cleaned = raw.strip()
    if not cleaned:
        return ""
    low = cleaned.lower()
    for canonical, meta in TECHNICAL_SKILLS.items():
        if low == canonical.lower() or low in [a.lower() for a in meta.get("aliases", [])]:
            return canonical
    return cleaned


def extract_technical_skills(text: str) -> List[str]:
    """Extract canonical technical skills present in text, ordered by first appearance."""
    if not text:
        return []
    found: List[Tuple[int, str]] = []
    for canonical, pattern in _SKILL_PATTERNS:
        if canonical == "R":
            # Guard against false positives like "R. Smith" or "R & D"
            match = re.search(r"(?:language|programming|skills?|python|sql|studio)[\s,:/-]{0,18}\bR\b|\bR\b[\s,:/-]{1,10}(?:programming|language|studio|shiny|ggplot)", text, re.IGNORECASE)
            if match:
                found.append((match.start(), canonical))
            continue
        match = pattern.search(text)
        if match:
            found.append((match.start(), canonical))
    found.sort(key=lambda item: item[0])
    return [name for _, name in found]


def extract_soft_skills(text: str) -> List[str]:
    """Extract soft skills mentioned in text."""
    low = (text or "").lower()
    found: List[str] = []
    for canonical, phrases in SOFT_SKILLS.items():
        if any(phrase in low for phrase in phrases):
            found.append(canonical)
    return found


def get_role_template(target_role: str) -> Dict:
    """Retrieve the closest matching role template or dynamically build a sensible baseline."""
    if not target_role:
        return ROLE_TEMPLATES["Full Stack Developer"]
    target_low = target_role.strip().lower()
    for role_name, template in ROLE_TEMPLATES.items():
        if role_name.lower() == target_low:
            return {"role": role_name, **template}
    # Fuzzy token match
    target_tokens = set(re.findall(r"[a-z]+", target_low))
    best_name = "Full Stack Developer"
    best_score = 0
    for role_name in ROLE_TEMPLATES:
        role_tokens = set(re.findall(r"[a-z]+", role_name.lower()))
        overlap = len(target_tokens & role_tokens)
        if overlap > best_score:
            best_score = overlap
            best_name = role_name
    return {"role": target_role if best_score == 0 else best_name, **ROLE_TEMPLATES[best_name]}


def get_skill_resource(skill: str) -> Tuple[str, str]:
    canonical = normalize_skill(skill)
    meta = TECHNICAL_SKILLS.get(canonical)
    if meta and "resource" in meta:
        return meta["resource"]
    slug = re.sub(r"[^a-z0-9]+", "+", canonical.lower()).strip("+")
    return (f"{canonical} Official Documentation Search", f"https://developer.mozilla.org/en-US/search?q={slug}")


def get_skill_category(skill: str) -> str:
    canonical = normalize_skill(skill)
    return TECHNICAL_SKILLS.get(canonical, {}).get("category", "Other")


def list_supported_roles() -> List[str]:
    return list(ROLE_TEMPLATES.keys())
