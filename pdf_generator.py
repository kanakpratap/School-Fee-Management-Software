from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A5
import sqlite3

def generate_receipt(student_id, amount, month):
    # Fetch School Branding
    conn = sqlite3.connect('school_data.db')
    curr = conn.cursor()
    curr.execute("SELECT school_name, address FROM school_settings WHERE id=1")
    school = curr.fetchone()
    
    # Fetch Student Details
    curr.execute("SELECT name, class FROM students WHERE student_id=?", (student_id,))
    student = curr.fetchone()
    conn.close()

    filename = f"receipts/Receipt_{student_id}_{month}.pdf"
    c = canvas.Canvas(filename, pagesize=A5)
    
    # --- Dynamic Branding ---
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(210, 550, school[0]) # School Name
    c.setFont("Helvetica", 10)
    c.drawCentredString(210, 535, school[1]) # Address
    
    c.line(50, 520, 370, 520)
    
    # --- Content ---
    c.setFont("Helvetica", 12)
    c.drawString(50, 480, f"Student: {student[0]}")
    c.drawString(50, 460, f"Class: {student[1]}")
    c.drawString(50, 440, f"Month: {month}")
    c.drawString(50, 420, f"Total Paid: ${amount}")
    
    c.setFont("Helvetica-Oblique", 10)
    c.drawString(50, 350, "This is a computer-generated receipt.")
    
    c.save()
    return filename