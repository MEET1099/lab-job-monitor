"""Application emails, from real confirmations and rejections (names removed). Run: python tests/test_mail.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import mail

CASES = [
    ("Your application to 4040928 Remote Service Engineer (Open)", "Thank you for your interest in the Remote Service Engineer position at Agilent. This position is filled. We are no longer reviewing application for this role.", "Remote Service Engineer", "rejected"),
    ("Your Application Status for the Position of Associate Technical Specialist - Automation - ADD – 31163466", "Thank you for your interest in the Associate Technical Specialist - Automation - ADD – 31163466 position with Abbott. We appreciate the time", "Associate Technical Specialist - Automation - ADD", "applied"),
    ("Thank you for your application with Siemens Healthineers", "Thank you for applying for our Remote Support Engineer - Laboratory - Atellica R-32479position. You're now one step closer", "Remote Support Engineer - Laboratory - Atellica", "applied"),
    ("Thank you for your application to Agilent - Remote Service Engineer", "Thank you for your application to Remote Service Engineer - Req 4040928. We will review your application", "Remote Service Engineer", "applied"),
    ("Application Received", "Thank you for applying to the Technical Assistance Center Specialist Europe, m/f/d position at SCIEX . We appreciate", "Technical Assistance Center Specialist Europe, m/f/d", "applied"),
    ("Thank you for applying to DeepHealth!", "Thank you for applying for the Technical Services Engineer position at DeepHealth. We have received", "Technical Services Engineer", "applied"),
    ("Application Status Update", "We appreciate your interest in Cepheid and the time you've invested in applying for the Instruments Support Engineer position. We decided to move forward with other candidates", "Instruments Support Engineer", "rejected"),
    ("Estado de la solicitud de empleo de BD", "Gracias por su interés en BD y por su consideración para el puesto Technical Support Service Desk Specialist - Level 2. Después de una cuidadosa consideración, hemos determinado que otros candidatos", "Technical Support Service Desk Specialist - Level 2", "rejected"),
    ("Thank you for your application", "Thank you for applying to Technical Support Specialist 2 (Fixed Term 24 months) and for your interest in joining us", "Technical Support Specialist 2 (Fixed Term 24 months)", "applied"),
    ("Tu postulación a Associate Technical Specialist - Automation - ADD – 31163466", "Hemos recibido tu postulación a Associate Technical Specialist - Automation - ADD – 31163466 y, en este momento", "Associate Technical Specialist - Automation - ADD", "applied"),
    ("Your application at Hamilton as Field Service Engineer Switzerland 80 - 100 % (f/m/d)", "Thank you for applying for the position of Field Service Engineer Switzerland 80 - 100 % (f/m/d) and for your interest in our company. After carefully reviewing your", "Field Service Engineer Switzerland 80 - 100 % (f/m/d)", "rejected"),
]
bad = 0
for subj, body, title, status in CASES:
    got = mail.parse_application(subj, body)
    if got != {"title": title, "status": status}:
        bad += 1
        print("FAIL", subj[:50], "->", got)
print(f"{len(CASES) - bad}/{len(CASES)} ok")
sys.exit(1 if bad else 0)
