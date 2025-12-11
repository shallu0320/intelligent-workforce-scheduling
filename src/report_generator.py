# src/report_generator.py
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
from reportlab.lib.styles import getSampleStyleSheet

def save_schedule_pdf(filename, assignments):
    doc = SimpleDocTemplate(filename)
    styles = getSampleStyleSheet()
    story = []
    story.append(Paragraph("Optimized Shift Schedule", styles["Title"]))
    story.append(Spacer(1,12))
    data = [["Time Slot", "Assigned Employees"]]
    for dt, emps in assignments.items():
        data.append([str(dt), ", ".join(emps)])
    t = Table(data)
    story.append(t)
    doc.build(story)
