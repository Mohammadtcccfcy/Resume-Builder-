from pathlib import Path

from theme import (
    BACKGROUND,
    BORDER,
    BRAND as PURPLE,
    BRAND_DARK as PURPLE_DARK,
    BRAND_SOFT as CARD_HEADER,
    DANGER as RED,
    TEXT,
)

APP_NAME = "Resume Builder"
APP_TAGLINE = "Craft a resume that gets you noticed."
APP_VERSION = "1.1.0"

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

REQUIRED_SECTIONS = [
    "Professional Summary",
    "Signature",
]

SECTION_DESCRIPTIONS = {
    "Personal Details": "Name, contact information and a professional photo.",
    "Professional Summary": "A short, punchy introduction at the top of your CV.",
    "Experiences": "Jobs, internships and freelance work.",
    "Skills": "Tools, technologies and strengths you bring.",
    "Courses": "Courses, bootcamps and certifications.",
    "Education": "Degrees, schools and academic highlights.",
    "Languages": "Languages you speak and your proficiency.",
    "Projects": "Personal, open-source or client projects.",
    "Interests": "A few human details that round out your story.",
    "Additional Information": "Anything that does not fit elsewhere.",
    "Activities": "Volunteering, clubs and community work.",
    "Achievements": "Awards, honours and proud moments.",
    "Objectives": "What you are looking for next.",
    "References": "People who can vouch for your work.",
    "Signature": "Draw or upload a handwritten signature.",
}

FIELD_PLACEHOLDERS = {
    "Full Name": "e.g. Alex Morgan",
    "Professional Title": "e.g. Senior Product Designer",
    "Email": "e.g. alex@example.com",
    "Phone": "e.g. +1 (415) 555-0132",
    "Date of Birth": "e.g. 12 March 1994",
    "City / Country": "e.g. San Francisco, CA",
    "Address": "Street address (optional)",
    "LinkedIn": "linkedin.com/in/alexmorgan",
    "GitHub": "github.com/alexmorgan",
    "Personal Website": "alexmorgan.design",
    "Job Title": "e.g. Senior Product Designer",
    "Company / Organization": "e.g. Northwind Labs",
    "Location": "e.g. Remote / Berlin",
    "Start Date": "e.g. Jan 2021",
    "End Date": "e.g. Present",
    "Description and Achievements": (
        "Describe what you built, the impact you had and the tools you used."
    ),
    "Skill Name": "e.g. Design Systems",
    "Skill Level": "e.g. Expert",
    "Description": "Add a short description.",
    "Course Name": "e.g. Advanced UX Research",
    "Provider / Institute": "e.g. Interaction Design Foundation",
    "Date": "e.g. 2023",
    "Certificate Link": "Link to the certificate",
    "Degree": "e.g. BFA Interaction Design",
    "Field of Study": "e.g. Interaction Design",
    "University / Institute": "e.g. California College of the Arts",
    "GPA / Grade": "e.g. 3.8 / 4.0",
    "Thesis / Description": "Thesis title or a short description.",
    "Language": "e.g. Spanish",
    "Level": "e.g. Professional",
    "Certificate / Score": "e.g. DELE B2",
    "Project Name": "e.g. Atlas Design System",
    "Role": "e.g. Lead Designer",
    "Technologies": "e.g. Figma, React, Storybook",
    "Project Link": "Link to the live project or repository",
    "Interest": "e.g. Ceramics",
    "Title": "e.g. Availability",
    "Information": "Add the details here.",
    "Activity Title": "e.g. Mentorship Program",
    "Organization": "e.g. Design Buddies",
    "Achievement Title": "e.g. Best Product Design",
    "Objective Title": "e.g. Product Design roles",
    "Objective Description": "Describe the role or opportunity you want.",
    "Relationship": "e.g. Former manager",
    "Summary": (
        "Write 2–4 sentences about who you are, what you do best and "
        "what you are looking for."
    ),
}

TEMPLATE_DISPLAY_NAMES = {
    "1": "Midnight Gold",
    "2": "Emerald",
    "3": "Graphite",
    "4": "Heritage",
    "5": "LaTeX Classic",
    "6": "Scholar",
    "7": "Editorial",
    "8": "Nordic",
}

# Groups layouts in the Preview dialog filter. Unknown folders fall back to
# "More".
TEMPLATE_CATEGORIES = {
    "1": "Designed",
    "2": "Designed",
    "3": "Designed",
    "4": "Designed",
    "5": "Formal",
    "6": "Formal",
    "7": "Formal",
    "8": "Formal",
}

TEMPLATE_CATEGORY_LABELS = {
    "Designed": "Designed",
    "Formal": "Formal (LaTeX-style)",
}
