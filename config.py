from pathlib import Path

PURPLE = "#673AB7"
PURPLE_DARK = "#512DA8"
BACKGROUND = "#F4F4F4"
RED = "#E85C65"
TEXT = "#333333"
BORDER = "#DDDDDD"
CARD_HEADER = "#90A4AE"

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "resume_data"
DATA_FILE = DATA_DIR / "resumes.json"
PHOTOS_DIR = DATA_DIR / "photos"
SIGNATURES_DIR = DATA_DIR / "signatures"
TEMPLATES_DIR = BASE_DIR / "templates"

TEMPLATE_LAYOUT_FILE = "layout.html"
TEMPLATE_STYLE_FILE = "style.css"

JSON_ENCODING = "utf-8"
TEMPLATE_ENCODING = "utf-8"

PDF_FILE_EXTENSION = ".pdf"
PDF_PAGE_SIZE = "A4"
PDF_ORIENTATION = "portrait"
PDF_MARGIN_TOP_MM = 0.0
PDF_MARGIN_RIGHT_MM = 0.0
PDF_MARGIN_BOTTOM_MM = 0.0
PDF_MARGIN_LEFT_MM = 0.0

SECTION_FIELDS = {
    "Personal Details": [
        ("Full Name", "line"),
        ("Professional Title", "line"),
        ("Email", "line"),
        ("Phone", "line"),
        ("Date of Birth", "line"),
        ("City / Country", "line"),
        ("Address", "line"),
        ("LinkedIn", "line"),
        ("GitHub", "line"),
        ("Personal Website", "line"),
    ],

    "Experiences": [
        ("Job Title", "line"),
        ("Company / Organization", "line"),
        ("Location", "line"),
        ("Start Date", "line"),
        ("End Date", "line"),
        ("Description and Achievements", "text"),
    ],

    "Skills": [
        ("Skill Name", "line"),
        ("Skill Level", "line"),
        ("Description", "text"),
    ],

    "Courses": [
        ("Course Name", "line"),
        ("Provider / Institute", "line"),
        ("Date", "line"),
        ("Certificate Link", "line"),
        ("Description", "text"),
    ],

    "Education": [
        ("Degree", "line"),
        ("Field of Study", "line"),
        ("University / Institute", "line"),
        ("Location", "line"),
        ("Start Date", "line"),
        ("End Date", "line"),
        ("GPA / Grade", "line"),
        ("Thesis / Description", "text"),
    ],

    "Languages": [
        ("Language", "line"),
        ("Level", "line"),
        ("Certificate / Score", "line"),
        ("Description", "text"),
    ],

    "Projects": [
        ("Project Name", "line"),
        ("Role", "line"),
        ("Technologies", "line"),
        ("Project Link", "line"),
        ("Start Date", "line"),
        ("End Date", "line"),
        ("Description", "text"),
    ],

    "Interests": [
        ("Interest", "line"),
        ("Description", "text"),
    ],

    "Additional Information": [
        ("Title", "line"),
        ("Information", "text"),
    ],

    "Activities": [
        ("Activity Title", "line"),
        ("Organization", "line"),
        ("Role", "line"),
        ("Start Date", "line"),
        ("End Date", "line"),
        ("Description", "text"),
    ],

    "Achievements": [
        ("Achievement Title", "line"),
        ("Organization", "line"),
        ("Date", "line"),
        ("Description", "text"),
    ],

    "Objectives": [
        ("Objective Title", "line"),
        ("Objective Description", "text"),
    ],

    "References": [
        ("Full Name", "line"),
        ("Job Title", "line"),
        ("Company / Organization", "line"),
        ("Email", "line"),
        ("Phone", "line"),
        ("Relationship", "line"),
    ],
}

SINGLE_SECTIONS = {
    "Personal Details",
    "Professional Summary",
    "Signature",
}

SECTION_ICONS = {
    "Personal Details": "👤",
    "Professional Summary": "📝",
    "Experiences": "💼",
    "Skills": "🛠",
    "Courses": "📚",
    "Education": "🎓",
    "Languages": "🌐",
    "Projects": "📁",
    "Interests": "⭐",
    "Additional Information": "ℹ",
    "Activities": "⚽",
    "Achievements": "🏆",
    "Objectives": "🎯",
    "References": "👥",
    "Signature": "✍",
}

ALL_SECTIONS = [
    "Personal Details",
    "Professional Summary",
    "Experiences",
    "Skills",
    "Courses",
    "Education",
    "Languages",
    "Projects",
    "Interests",
    "Additional Information",
    "Activities",
    "Achievements",
    "Objectives",
    "References",
    "Signature",
]
