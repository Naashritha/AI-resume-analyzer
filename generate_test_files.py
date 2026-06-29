import os
import sys
import subprocess

def install_and_import(package):
    try:
        __import__(package)
    except ImportError:
        print(f"Installing {package} for test file generation...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])

# Ensure reportlab is installed to build the PDF
install_and_import('reportlab')

from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

def create_resume_pdf(filename):
    print(f"Generating professional resume PDF: {filename}...")
    doc = SimpleDocTemplate(filename, pagesize=letter,
                            rightMargin=54, leftMargin=54,
                            topMargin=54, bottomMargin=54)
    
    styles = getSampleStyleSheet()
    
    # Custom Styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=4
    )
    
    contact_style = ParagraphStyle(
        'ContactInfo',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#475569"),
        spaceAfter=15
    )
    
    section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#4f46e5"),
        spaceBefore=12,
        spaceAfter=6
    )
    
    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#334155"),
        spaceAfter=4
    )
    
    bullet_style = ParagraphStyle(
        'Bullet',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#334155"),
        leftIndent=15,
        firstLineIndent=-10,
        spaceAfter=3
    )

    story = []
    
    # Name
    story.append(Paragraph("Alex Mercer", title_style))
    story.append(Paragraph("Email: alex.mercer@email.com   |   Phone: +1 (555) 019-2834   |   GitHub: github.com/alexmercer   |   LinkedIn: linkedin.com/in/alexmercer", contact_style))
    
    # Summary
    story.append(Paragraph("Professional Summary", section_heading))
    story.append(Paragraph("Highly analytical and results-oriented Software Engineer with over 5 years of professional experience designing, building, and deploying scalable full-stack web applications. Expert in Python backend development using FastAPI, modern React frontends, and cloud migrations with AWS. Passionate about writing clean, testable code, optimizing API latency, and introducing modern developer tooling.", body_style))
    story.append(Spacer(1, 8))
    
    # Skills
    story.append(Paragraph("Technical Skills", section_heading))
    skills_text = (
        "<b>Programming Languages:</b> Python, JavaScript, TypeScript, SQL, Go (Golang)<br/>"
        "<b>Backend Frameworks:</b> FastAPI, Django, Express.js, RESTful Web Services<br/>"
        "<b>Frontend Library:</b> React, Next.js, HTML5, CSS3, Tailwind CSS<br/>"
        "<b>Cloud & DevOps:</b> Amazon Web Services (AWS), Docker, Kubernetes, Git, GitHub Actions (CI/CD)<br/>"
        "<b>Databases:</b> PostgreSQL, MongoDB, Redis caching, SQLite"
    )
    story.append(Paragraph(skills_text, body_style))
    story.append(Spacer(1, 8))
    
    # Experience
    story.append(Paragraph("Work Experience", section_heading))
    
    # Job 1
    story.append(Paragraph("<b>Senior Full Stack Developer</b>  |  TechCorp Solutions, Seattle WA   (Jan 2021 - Present)", body_style))
    story.append(Paragraph("• Architected and migrated legacy monolith components into containerized Python microservices using FastAPI, reducing average API response times by 35%.", bullet_style))
    story.append(Paragraph("• Led a team of 3 engineers in building a real-time data visualization dashboard with React, TypeScript, and WebSockets.", bullet_style))
    story.append(Paragraph("• Standardized Docker-based local environments and configured automated CI/CD deployment pipelines on AWS ECS via GitHub Actions, accelerating release cycles.", bullet_style))
    story.append(Paragraph("• Optimized complex PostgreSQL queries and integrated a Redis caching layer to support high concurrency during peak utilization.", bullet_style))
    story.append(Spacer(1, 6))
    
    # Job 2
    story.append(Paragraph("<b>Software Engineer</b>  |  StartUp Inc., San Francisco CA   (Sep 2018 - Dec 2020)", body_style))
    story.append(Paragraph("• Developed reliable API integrations and core features using Django, Express, and Go, handling over 100k daily active users.", bullet_style))
    story.append(Paragraph("• Constructed responsive UI forms, interactive charts, and page layouts using React, Redux Toolkit, and Tailwind CSS.", bullet_style))
    story.append(Paragraph("• Maintained server deployments on AWS EC2, managed security groups, and automated database backups.", bullet_style))
    story.append(Paragraph("• Participated in sprint planning meetings, reviewed peer pull requests, and maintained clean project documentation.", bullet_style))
    story.append(Spacer(1, 8))
    
    # Projects
    story.append(Paragraph("Projects", section_heading))
    story.append(Paragraph("<b>FastAPI Boilerplate (Open Source):</b> Built a production-ready FastAPI starter template featuring JWT auth, SQLAlchemy 2.0 async sessions, and Docker setups. Earned 400+ stars on GitHub.", bullet_style))
    story.append(Paragraph("<b>E-Commerce Analytics Engine:</b> Developed a serverless event listener on AWS Lambda using Python and MongoDB, parsing web traffic events in real-time.", bullet_style))
    story.append(Spacer(1, 8))
    
    # Education
    story.append(Paragraph("Education", section_heading))
    story.append(Paragraph("<b>B.S. in Computer Science</b>  |  Stanford University  (2014 - 2018)", body_style))
    story.append(Paragraph("• Graduated Cum Laude. Co-founder of Stanford Web Dev Club.", bullet_style))
    
    # Certifications
    story.append(Paragraph("Certifications", section_heading))
    story.append(Paragraph("• AWS Certified Solutions Architect - Associate (Credential ID: AWS-ASA-789)", bullet_style))
    story.append(Paragraph("• Certified ScrumMaster (CSM) - Scrum Alliance", bullet_style))

    doc.build(story)
    print("Resume PDF generated successfully.")

def create_jd_txt(filename):
    print(f"Generating mock Job Description text file: {filename}...")
    jd_content = """Senior Full Stack Engineer (Python & React)
TechCorp Solutions (Hybrid / Remote Option)

Role Summary:
We are seeking an experienced Senior Full Stack Engineer to lead the design and development of our cloud-native telemetry platform. In this role, you will build robust APIs and rich user interfaces that allow our enterprise clients to monitor their system health in real-time. You will work closely with product managers and junior developers to shape the technology stack, improve performance, and maintain automated deployments.

Technical Requirements:
- 5+ years of experience in full-stack software development.
- Deep expertise in backend development using Python (specifically FastAPI, Django, or Flask).
- Advanced knowledge of frontend libraries, particularly React and TypeScript.
- Strong knowledge of databases, including query tuning and indexing in PostgreSQL and Redis.
- Proven experience containerizing applications with Docker and deploying to AWS.
- Familiarity with CI/CD practices (GitHub Actions, Jenkins, or GitLab CI).

Preferred Qualifications:
- AWS Certified Solutions Architect designation.
- Experience with real-time web services (WebSockets, gRPC).
- Experience leading agile teams or scrum processes.

Key Competencies & Soft Skills:
- Problem Solving: Ability to debug complex production issues.
- Team Collaboration: Eager to mentor junior engineers and conduct thoughtful code reviews.
- Communication: Able to explain technical designs to non-technical stakeholders.
"""
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(jd_content.strip())
    print("Job Description text generated successfully.")

if __name__ == "__main__":
    create_resume_pdf("Sample_Resume_Software_Engineer.pdf")
    create_jd_txt("Sample_Job_Description.txt")
    print("\nVerification Files are ready for upload!")
