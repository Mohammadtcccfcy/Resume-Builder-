import json
import logging
import uuid
from datetime import datetime
from urllib.parse import urlparse

from PySide6.QtWidgets import QDialog, QInputDialog

from config import (
    DATA_DIR,
    DATA_FILE,
    PHOTOS_DIR,
    PURPLE,
    PURPLE_DARK,
    SECTION_FIELDS,
    SIGNATURES_DIR,
    TEMPLATES_DIR,
)

logger = logging.getLogger(__name__)


def ensure_directories():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    SIGNATURES_DIR.mkdir(parents=True, exist_ok=True)
    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)


def _normalize_legacy_value(value):
    if isinstance(value, list):
        return [_normalize_legacy_value(item) for item in value]

    if isinstance(value, dict):
        return {str(key): _normalize_legacy_value(item) for key, item in value.items()}

    return value

def _normalize_template_name(value):
    if not isinstance(value, str):
        return ""

    return value.strip()

def _empty_section_record(section_name):
    if section_name == "Personal Details":
        record = {
            field_name: ""
            for field_name, _ in SECTION_FIELDS.get(section_name, [])
        }
        record["Photo"] = ""
        return record

    if section_name == "Professional Summary":
        return {"Summary": ""}

    if section_name == "Signature":
        return {"image": ""}

    return {
        field_name: ""
        for field_name, _ in SECTION_FIELDS.get(section_name, [])
    }



def _ensure_section_items(section_name, items):
    if not isinstance(items, list):
        items = []

    defaults = _empty_section_record(section_name)
    normalized_items = []

    for item in items:
        if isinstance(item, dict):
            normalized_item = _normalize_legacy_value(item)
            merged_item = dict(defaults)
            merged_item.update(normalized_item)
            normalized_items.append(merged_item)
        else:
            normalized_items.append(dict(defaults))

    if not normalized_items:
        normalized_items = [dict(defaults)]

    return normalized_items



def _migrate_resume(resume):
    if not isinstance(resume, dict):
        return create_resume()

    resume = _normalize_legacy_value(resume)

    if "id" not in resume or not resume.get("id"):
        resume["id"] = str(uuid.uuid4())

    if "created_at" not in resume or not resume.get("created_at"):
        resume["created_at"] = datetime.now().isoformat(timespec="seconds")

    if "updated_at" not in resume or not resume.get("updated_at"):
        resume["updated_at"] = resume.get("created_at") or datetime.now().isoformat(
            timespec="seconds"
        )

    resume["template_name"] = _normalize_template_name(
        resume.get("template_name", "")
    )

    active_sections = resume.get("active_sections")
    if not isinstance(active_sections, list) or not active_sections:
        resume["active_sections"] = [
            "Personal Details",
            "Professional Summary",
            "Experiences",
            "Education",
            "Skills",
        ]

    sections = resume.get("sections")
    if not isinstance(sections, dict):
        sections = {}

    migrated_sections = {}
    for section_name in SECTION_FIELDS:
        migrated_sections[section_name] = _ensure_section_items(
            section_name,
            sections.get(section_name, []),
        )

    if "Personal Details" not in migrated_sections:
        migrated_sections["Personal Details"] = [
            _empty_section_record("Personal Details")
        ]
    migrated_sections["Professional Summary"] = _ensure_section_items(
        "Professional Summary",
        sections.get("Professional Summary", []),
    )

    migrated_sections["Signature"] = _ensure_section_items(
        "Signature",
        sections.get("Signature", []),
    )

    resume["sections"] = migrated_sections
    return resume


def load_resumes():
    ensure_directories()

    if not DATA_FILE.exists():
        return []

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, list):
            return []

        return [_migrate_resume(item) for item in data if isinstance(item, dict)]

    except (OSError, UnicodeError, json.JSONDecodeError):
        logger.exception("Failed to load resumes from %s", DATA_FILE)
        return []


def save_resumes(resumes):
    ensure_directories()

    normalized = []
    if isinstance(resumes, list):
        for resume in resumes:
            normalized.append(_migrate_resume(resume))

    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(
            normalized,
            file,
            ensure_ascii=False,
            indent=2,
        )


def create_resume():
    sections = {}

    for section in SECTION_FIELDS:
        sections[section] = [_empty_section_record(section)]

    sections["Professional Summary"] = [
        _empty_section_record("Professional Summary")
    ]

    sections["Signature"] = [
        _empty_section_record("Signature")
    ]

    now = datetime.now().isoformat(timespec="seconds")

    return {
        "id": str(uuid.uuid4()),
        "created_at": now,
        "updated_at": now,
        "template_name": "",
        "active_sections": [
            "Personal Details",
            "Professional Summary",
            "Experiences",
            "Education",
            "Skills",
        ],
        "sections": sections,
    }



def get_resume_name(resume):
    personal = resume.get("sections", {}).get("Personal Details", [{}])

    if personal and isinstance(personal[0], dict) and personal[0].get("Full Name"):
        return personal[0]["Full Name"]

    return "Untitled Resume"


def primary_button():
    return f"""
        QPushButton {{
            background: {PURPLE};
            color: white;
            border: none;
            border-radius: 9px;
            padding: 10px 16px;
            font-weight: 600;
        }}

        QPushButton:hover {{
            background: {PURPLE_DARK};
        }}

        QPushButton:pressed {{
            background: #4527A0;
        }}

        QPushButton:disabled {{
            background: #D9D3EA;
            color: #FFFFFF;
        }}
    """


def neutral_button():
    return """
        QPushButton {
            background: #FFFFFF;
            color: #4B4562;
            border: 1px solid #E7E3F1;
            border-radius: 9px;
            padding: 9px 15px;
            font-weight: 600;
        }

        QPushButton:hover {
            background: #F1EDFF;
            border-color: #D7D1E8;
        }

        QPushButton:pressed {
            background: #E3DBFF;
        }

        QPushButton:disabled {
            background: #F3F1FA;
            color: #A8A2BA;
            border-color: #E7E3F1;
        }
    """


def danger_button():
    return """
        QPushButton {
            background: #FDECEE;
            color: #B42332;
            border: 1px solid #F7CDD2;
            border-radius: 9px;
            padding: 9px 15px;
            font-weight: 600;
        }

        QPushButton:hover {
            background: #FBD9DE;
            border-color: #F2B6BE;
        }

        QPushButton:pressed {
            background: #F7C4CB;
        }
    """


def success_button():
    return """
        QPushButton {
            background: #159A55;
            color: white;
            border: none;
            border-radius: 9px;
            padding: 10px 16px;
            font-weight: 600;
        }

        QPushButton:hover {
            background: #0F7A42;
        }
    """


def ghost_button():
    return """
        QPushButton {
            background: transparent;
            color: #7B7590;
            border: none;
            border-radius: 8px;
            padding: 7px 10px;
            font-weight: 600;
        }

        QPushButton:hover {
            background: #F1EDFF;
            color: #5636E0;
        }
    """


def _is_valid_url(url):
    if not url:
        return False
    parsed = urlparse(url.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def ask_for_url(parent):
    dialog = QInputDialog(parent)
    dialog.setWindowTitle("Link it")
    dialog.setLabelText("Enter URL:")
    dialog.setTextValue("")

    dialog.setStyleSheet("""
        QInputDialog {
            background-color: #ffffff;
            color: #202020;
        }

        QInputDialog QLabel {
            background-color: #ffffff;
            color: #202020;
        }

        QInputDialog QLineEdit {
            min-height: 28px;
            padding: 3px 6px;
            background-color: #ffffff;
            color: #202020;
            border: 1px solid #9a9a9a;
            border-radius: 3px;
            selection-background-color: #bcd7ff;
            selection-color: #101010;
        }

        QInputDialog QPushButton {
            min-width: 70px;
            min-height: 26px;
            padding: 2px 10px;
            background-color: #f3f3f3;
            color: #202020;
            border: 1px solid #999999;
            border-radius: 3px;
        }

        QInputDialog QPushButton:hover {
            background-color: #e7f0ff;
            border-color: #4c8ed9;
        }
    """)

    accepted = dialog.exec() == QDialog.Accepted
    value = dialog.textValue().strip()
    if accepted and value and not _is_valid_url(value):
        return value, False
    return value, accepted
