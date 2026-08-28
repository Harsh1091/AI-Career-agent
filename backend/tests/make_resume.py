"""Generate demo resume fixtures (PDF + DOCX) used by backend/frontend tests."""
import os

RESUME_TEXT = [
    "Aarav Sharma",
    "Email: aarav.sharma.test@example.com | Phone: +91 98765 43210",
    "Location: Bengaluru, India | LinkedIn: linkedin.com/in/aaravsharma",
    "",
    "SUMMARY",
    "Fresh graduate software engineer with internship experience building REST APIs and React",
    "dashboards. Passionate about backend engineering, cloud and distributed systems.",
    "",
    "EDUCATION",
    "B.Tech in Computer Science, RV College of Engineering, Bengaluru, 2024, CGPA 8.6/10",
    "",
    "SKILLS",
    "Programming Languages: Java, Python, JavaScript, SQL",
    "Frameworks: React, Spring Boot, FastAPI, Node.js",
    "Databases: MySQL, PostgreSQL, MongoDB",
    "Cloud & DevOps: AWS, Docker, Kubernetes, Git, CI/CD, Linux",
    "Concepts: Data Structures, Algorithms, REST APIs, Microservices, System Design",
    "",
    "EXPERIENCE",
    "Software Engineer Intern, Infosys, Bengaluru (Jan 2024 - Jun 2024)",
    "- Built Spring Boot microservices serving 20k daily requests, reduced latency by 35%.",
    "- Developed React components and integrated REST APIs with JWT authentication.",
    "- Wrote unit tests with JUnit and automated deployments using Docker and Jenkins.",
    "",
    "Web Development Intern, Zoho, Chennai (Jun 2023 - Aug 2023)",
    "- Created Python FastAPI endpoints and MongoDB aggregation pipelines.",
    "",
    "PROJECTS",
    "JobTrackr - Full stack MERN application to track job applications with analytics dashboard.",
    "SmartParker - IoT parking system using Python, AWS Lambda and DynamoDB.",
    "",
    "CERTIFICATIONS",
    "AWS Certified Cloud Practitioner, Oracle Java SE 11 Developer",
]


def make_docx(path):
    import docx
    d = docx.Document()
    for line in RESUME_TEXT:
        d.add_paragraph(line)
    d.save(path)
    return path


def make_pdf(path):
    from reportlab.lib.pagesizes import LETTER
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(path, pagesize=LETTER)
    y = 750
    c.setFont("Helvetica", 10)
    for line in RESUME_TEXT:
        c.drawString(50, y, line)
        y -= 14
        if y < 60:
            c.showPage()
            c.setFont("Helvetica", 10)
            y = 750
    c.save()
    return path


def ensure_fixtures(dirpath="/app/test_reports/fixtures"):
    os.makedirs(dirpath, exist_ok=True)
    pdf = os.path.join(dirpath, "demo_resume.pdf")
    docx_path = os.path.join(dirpath, "demo_resume.docx")
    if not os.path.exists(pdf):
        make_pdf(pdf)
    if not os.path.exists(docx_path):
        make_docx(docx_path)
    return pdf, docx_path


if __name__ == "__main__":
    print(ensure_fixtures())
