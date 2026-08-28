"""Canonical skill vocabulary used by the deterministic fallback extractor and
by normalization in the matching engine."""

SKILL_VOCAB = [
    # languages
    "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "Go", "Rust", "Ruby",
    "PHP", "Kotlin", "Swift", "Scala", "R", "MATLAB", "SQL", "Bash",
    # frameworks / libraries
    "React", "Next.js", "Angular", "Vue", "Node.js", "Express", "Spring Boot", "Spring",
    "Django", "Flask", "FastAPI", "Rails", ".NET", "Laravel", "Redux", "TailwindCSS",
    "GraphQL", "REST", "gRPC", "Kafka", "RabbitMQ", "Celery",
    # ai/ml
    "TensorFlow", "PyTorch", "scikit-learn", "Pandas", "NumPy", "Keras", "OpenCV",
    "NLP", "Machine Learning", "Deep Learning", "LLM", "Hugging Face", "LangChain",
    # data / db
    "PostgreSQL", "MySQL", "MongoDB", "Redis", "Elasticsearch", "Cassandra",
    "DynamoDB", "Snowflake", "BigQuery", "Spark", "Hadoop", "Airflow",
    # cloud / devops
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform", "Jenkins",
    "GitHub Actions", "CI/CD", "Linux", "Nginx", "Ansible", "Prometheus", "Grafana",
    # misc
    "Git", "Agile", "Scrum", "Microservices", "System Design", "Data Structures",
    "Algorithms", "OOP", "Unit Testing", "Selenium",
]

SKILL_LOOKUP = {s.lower(): s for s in SKILL_VOCAB}
