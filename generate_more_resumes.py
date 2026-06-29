import os
import sys

from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

def create_resume_pdf(filename, name, role, email, experience_desc, skills_text):
    print(f"Generating resume PDF for {name}: {filename}...")
    doc = SimpleDocTemplate(filename, pagesize=letter,
                            rightMargin=54, leftMargin=54,
                            topMargin=54, bottomMargin=54)
    
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=22,
        leading=26,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=4
    )
    
    contact_style = ParagraphStyle(
        'ContactInfo',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#475569"),
        spaceAfter=15
    )
    
    section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=17,
        textColor=colors.HexColor("#4f46e5"),
        spaceBefore=10,
        spaceAfter=5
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
    
    story.append(Paragraph(name, title_style))
    story.append(Paragraph(f"Email: {email}   |   Phone: +1 (555) 019-9999   |   LinkedIn: linkedin.com/in/{name.lower().replace(' ', '')}", contact_style))
    
    story.append(Paragraph("Professional Summary", section_heading))
    story.append(Paragraph(f"Energetic and detail-oriented professional working as a {role}. Looking to bring skills and experience to a growing technical organization.", body_style))
    story.append(Spacer(1, 8))
    
    story.append(Paragraph("Technical Skills", section_heading))
    story.append(Paragraph(skills_text, body_style))
    story.append(Spacer(1, 8))
    
    story.append(Paragraph("Work Experience", section_heading))
    for exp in experience_desc:
        story.append(Paragraph(f"<b>{exp['title']}</b>  |  {exp['company']}   ({exp['duration']})", body_style))
        for bullet in exp['bullets']:
            story.append(Paragraph(f"• {bullet}", bullet_style))
        story.append(Spacer(1, 6))
        
    story.append(Paragraph("Education", section_heading))
    story.append(Paragraph("<b>B.S. in Information Technology</b>  |  State University  (2017 - 2021)", body_style))

    doc.build(story)
    print(f"Resume PDF for {name} generated successfully.")

if __name__ == "__main__":
    # Resume 2: Bob (Junior Front End / Full Stack - lower fit due to years of experience)
    create_resume_pdf(
        "Sample_Resume_Bob_Junior_Dev.pdf",
        "Bob Jenkins",
        "Junior Web Developer",
        "bob.jenkins@email.com",
        [
            {
                "title": "Junior Web Developer",
                "company": "AppStudio LLC",
                "duration": "Jul 2021 - Present",
                "bullets": [
                    "Developed responsive web interfaces using HTML, CSS, JavaScript, and React.",
                    "Collaborated with backend engineers to integrate REST APIs in web applications.",
                    "Participated in agile ceremonies and logged tasks in Jira."
                ]
            }
        ],
        "<b>Technologies:</b> HTML5, CSS3, JavaScript, React, Git, Bootstrap"
    )
    
    # Resume 3: Charlie (DevOps / Infrastructure Engineer - high skills, but doesn't focus on React UI)
    create_resume_pdf(
        "Sample_Resume_Charlie_DevOps.pdf",
        "Charlie Vance",
        "DevOps Engineer",
        "charlie.vance@email.com",
        [
            {
                "title": "Senior Site Reliability Engineer",
                "company": "CloudNet Systems",
                "duration": "Mar 2020 - Present",
                "bullets": [
                    "Managed and automated Kubernetes container deployment workflows in multi-region AWS environments.",
                    "Configured CI/CD infrastructure using Terraform, Jenkins, and Ansible.",
                    "Maintained server configurations, security compliance, and network firewalls."
                ]
            }
        ],
        "<b>Technologies:</b> AWS, Terraform, Docker, Kubernetes, Ansible, Linux, Bash, Git, Python"
    )
    print("\nMore test files created!")
