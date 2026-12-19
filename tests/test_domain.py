"""Field of a posting, from phrases in real postings. Run: python tests/test_domain.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import analyze

BENEFITS = " We offer medical, dental and vision insurance. Our recruiting team and human resources will contact you. " * 3
CASES = [
    ("Clinical Apps Technical Support Specialist", "Support radiologists and technologists using our mammography and breast imaging systems, PACS and DICOM workflows." + BENEFITS, "no_lab"),
    ("Technical Services Engineer", "Install and support our AI platform for radiology practices. Experience with PACS, RIS and DICOM required." + BENEFITS, "no_lab"),
    ("Support Engineer III", "Help developers use our platform for source code, pull requests and CI pipelines." + BENEFITS, "no_lab"),
    ("Technical Support Specialist", "Troubleshoot clinical chemistry and immunoassay analyzers in hospital laboratories, reagents and calibration." + BENEFITS, "lab"),
    ("Informatics Technical Service Specialist", "Support laboratory middleware and LIS interfaces (AlinIQ) connecting analyzers in the laboratory." + BENEFITS, "lab_it"),
    ("Technical Support Partner", "Field service for Roche Diagnostics digital products. Reporting to the Technical Support Lead for Lab-IT, install lab software." + BENEFITS, "lab_it"),
    ("Technical Support Engineer - Central CL", "執行設備之日常維護、校正與維修。依產品規格完成儀器安裝及驗證，支援醫院實驗室。" + BENEFITS, "lab"),
    ("Сервисный инженер", "Подразделение лабораторной диагностики. Ремонт лабораторного оборудования и анализаторов." + BENEFITS, "lab"),
    ("Technical Support Specialist", "Short.", "sin_texto"),
]
GENERIC = "Join a company recognized as a great place to work. Plan the service team schedule and coordinate spare parts logistics with operations." * 3 + BENEFITS
CASES += [
    ("Services & Support Specialist", GENERIC, "no_lab"),
]
LAB_CO = [("Services & Support Specialist", GENERIC, "lab_rel"),
          ("Clinical Apps Technical Support Specialist", CASES[0][1], "no_lab")]
ROLES = [
    ("Senior Program Discovery Consultant", "Assess laboratory workflow, run throughput analysis and lab layout planning for hospital labs." + BENEFITS, "consultoria"),
    ("Technical Support Specialist", "Our labs run lean. Troubleshoot analyzers and reagents by phone." + BENEFITS, "soporte"),
    ("Customer Support Partner (Application)", "Remote support for hospital laboratories, troubleshoot analyzers." + BENEFITS, "otro_rol"),
    ("Sr. Scientific Support Specialist", "Provide scientific support, assay development advice, method development and customer training." + BENEFITS, "otro_rol"),
    ("Technical Support Scientist", "Troubleshoot molecular instruments by phone, escalate hardware issues, help with assay performance questions." + BENEFITS, "soporte"),
    ("Technical Support Specialist", "Support workflow design: space planning, capacity planning and analyzer selection for each lab's workload." + BENEFITS, "consultoria"),
]
MINE = {"english", "spanish"}
EN = "We are hiring a support engineer to troubleshoot instruments for our customers. You will work with the team and we offer training. " * 3
BLOCKS = [
    ("T&E Support Specialist - Japanese Speaker", EN, "", "unknown", "idioma"),
    ("Technical Service Engineer", "Être responsable de l'installation des systèmes sur les sites clients et de la maintenance. Vous travaillez avec les équipes pour la satisfaction des clients dans le secteur. " * 3, "Rabat, Morocco", "unknown", "idioma"),
    ("Сервисный инженер", "Ремонт лабораторного оборудования и анализаторов. Работа с клиентами в регионе. " * 5, "Russia - Moscow", "unknown", "idioma"),
    ("Technical Service Specialist", EN + "Fluent in Swedish. Good English skills.", "Sweden - Solna", "unknown", "idioma"),
    ("Technical Support Specialist", EN + "Fluent English required. German is a plus.", "Wuppertal, Germany", "remote", None),
    ("Technical Support Specialist", "Search Jobs English Chinese English Japanese Menu. " + EN + "Fluent English required.", "", "remote", None),
    ("Technical Support Specialist", EN + "Fluent in Spanish and Portuguese.", "", "remote", None),
    ("Специалист по технической поддержке / Customer support specialist", "", "", "unknown", "idioma"),
    ("Technical Support Specialist, PPA", EN, "Beijing, China", "remote", "horario"),
    ("Remote Support Engineer", EN + "You will cover APAC business hours.", "", "remote", "horario"),
    ("Remote Support Engineer", EN, "Remote, Germany", "remote", None),
    ("Technical Support Engineer", EN, "Sydney, Australia", "hybrid", "horario"),
    ("Customer Support Specialist", EN, "Kuala Lumpur", "unknown", "horario"),
    ("Technical Support Service Desk Specialist", EN, "Vienna", "unknown", None),
]
bad = 0
for title, text, loc, state, want in BLOCKS:
    got = analyze.blocker(title, text, loc, MINE)[0]
    if got != want:
        bad += 1
        print("FAIL blocker", title, loc, "->", got, "want", want)
for title, text, want in LAB_CO:
    got = analyze.domain(title, text, lab_company=True)[0]
    if got != want:
        bad += 1
        print("FAIL lab company", title, "->", got, "want", want)
for title, text, want in ROLES:
    got = analyze.role(title, text)[0]
    if got != want:
        bad += 1
        print("FAIL role", title, "->", got, "want", want)
CASES += LAB_CO + ROLES
for title, text, want in CASES[:-len(LAB_CO + ROLES)]:
    got = analyze.domain(title, text)[0]
    if got != want:
        bad += 1
        print("FAIL", title, "->", got, "want", want)
total = len(CASES) + len(BLOCKS)
print(f"{total - bad}/{total} ok")
sys.exit(1 if bad else 0)
