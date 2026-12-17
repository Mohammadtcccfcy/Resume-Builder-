import html
import re
from pathlib import Path
from urllib.parse import urlparse
from PySide6.QtCore import QUrl


SIDEBAR_SECTIONS = {
    "Skills",
    "Languages",
    "References",
    "Interests",
    "Additional Information",
    "Activities",
    "Signature",
}

SECTION_TITLES = {
    "Professional Summary": "Profile",
    "Experiences": "Experience",
    "Education": "Education",
    "Skills": "Skills",
    "Courses": "Courses",
    "Languages": "Languages",
    "Projects": "Projects",
    "Interests": "Interests",
    "Additional Information": "Additional Information",
    "Activities": "Activities",
    "Achievements": "Achievements",
    "Objectives": "Objectives",
    "References": "References",
    "Signature": "Signature",
}

FIELD_LABELS = {
    "Full Name": "Full Name",
    "Skill Name": "Skill",
    "Skill Level": "Level",
    "Course Name": "Course",
    "Interest": "Interest",
    "Achievement Title": "Achievement",
    "Activity Title": "Activity",
    "Objective Title": "Objective",
    "Company / Organization": "Company",
    "University / Institute": "University",
    "Provider / Institute": "Provider",
    "Description and Achievements": "Description",
    "Thesis / Description": "Thesis",
    "Objective Description": "Description",
    "GPA / Grade": "GPA",
    "Field of Study": "Field of Study",
    "Certificate / Score": "Certificate",
    "Relationship": "Relationship",
    "Date of Birth": "Date of Birth",
    "Address": "Address",
    "Professional Title": "Professional Title",
    "Email": "Email",
    "Phone": "Phone",
    "City / Country": "Location",
    "LinkedIn": "LinkedIn",
    "GitHub": "GitHub",
    "Personal Website": "Website",
    "Website": "Website",
    "Institution": "Institution",
    "Company": "Company",
    "Position": "Position",
    "Degree": "Degree",
    "Start Date": "Start Date",
    "End Date": "End Date",
    "Location": "Location",
    "Description": "Description",
    "Summary": "Summary",
    "Name": "Name",
    "Title": "Title",
    "Level": "Level",
    "Language": "Language",
    "Skill": "Skill",
    "URL": "Link",
    "Link": "Link",
    "Role": "Role",
    "Project Role": "Role",
    "Technologies": "Technologies",
    "Technology": "Technologies",
    "Tech Stack": "Technologies",
    "Tech": "Technologies",
    "Tools": "Technologies",
    "Project Link": "Project Link",
}

HIDDEN_FIELDS = {
    "Photo",
    "image",
    "Image",
    "Signature",
    "id",
    "ID",
}

PRIMARY_FIELDS = (
    "Position",
    "Job Title",
    "Degree",
    "Course",
    "Course Name",
    "Project Name",
    "Title",
    "Name",
    "Full Name",
    "Skill",
    "Skill Name",
    "Language",
    "Interest",
    "Achievement",
    "Achievement Title",
    "Activity",
    "Activity Title",
    "Objective",
    "Objective Title",
)

SECONDARY_FIELDS = (
    "Company / Organization",
    "Company",
    "University / Institute",
    "Institution",
    "University",
    "School",
    "Provider / Institute",
    "Organization",
    "Issuer",
    "Location",
    "City / Country",
)

DESCRIPTION_FIELDS = (
    "Description",
    "Description and Achievements",
    "Summary",
    "Details",
    "Responsibilities",
    "Content",
    "Objective",
    "Objective Description",
    "Thesis / Description",
    "Information",
)

DATE_START_FIELDS = (
    "Start Date",
    "From",
    "Date From",
)

DATE_END_FIELDS = (
    "End Date",
    "To",
    "Date To",
)

URL_FIELDS = {
    "Email",
    "Phone",
    "LinkedIn",
    "GitHub",
    "Personal Website",
    "Website",
    "URL",
    "Link",
}

PROJECT_NAME_FIELDS = (
    "Project Name",
    "Project",
    "Name",
    "Title",
)

PROJECT_ROLE_FIELDS = (
    "Role",
    "Project Role",
    "Position",
    "Job Title",
)

PROJECT_TECHNOLOGY_FIELDS = (
    "Technologies",
    "Technology",
    "Tech Stack",
    "Tech",
    "Tools",
    "Skills",
)

PROJECT_LINK_FIELDS = (
    "Project Link",
    "URL",
    "Link",
    "Website",
    "Personal Website",
)


def _text(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, (dict, list, tuple)):
        return ""
    return str(value).strip()

def _extract_anchor(value):
    raw = _text(value)

    if not raw:
        return "", ""

    match = re.search(
        r'<a\b[^>]*\bhref\s*=\s*["\']([^"\']+)["\'][^>]*>(.*?)</a\s*>',
        raw,
        flags=re.IGNORECASE | re.DOTALL,
    )

    if not match:
        return "", ""

    href = html.unescape(match.group(1)).strip()
    label = re.sub(r"<[^>]+>", "", match.group(2))
    label = html.unescape(label).strip()

    return href, label


def _escape(value):
    return html.escape(_text(value), quote=True)


def _safe_url(value, kind=""):
    raw = _text(value)
    if not raw:
        return ""

    lowered_kind = kind.casefold()

    if lowered_kind == "email" and "://" not in raw and not raw.lower().startswith("mailto:"):
        raw = f"mailto:{raw}"
    elif lowered_kind == "phone" and "://" not in raw and not raw.lower().startswith("tel:"):
        raw = f"tel:{raw}"
    elif lowered_kind in {
        "linkedin",
        "github",
        "personal website",
        "website",
        "url",
        "link",
    } and "://" not in raw:
        raw = f"https://{raw}"

    parsed = urlparse(raw)
    scheme = parsed.scheme.lower()

    if scheme not in {"http", "https", "mailto", "tel"}:
        return ""

    if scheme in {"http", "https"} and not parsed.netloc:
        return ""

    return raw


def _link(value, label=None, kind=""):
    raw_input = _text(value)
    anchor_href, anchor_label = _extract_anchor(raw_input)

    if anchor_href:
        raw_url = anchor_href
        shown = anchor_label or anchor_href
    else:
        raw_url = raw_input
        shown = _text(label) or raw_input

    safe_url = _safe_url(raw_url, kind)

    if not shown:
        return ""

    if not safe_url:
        return _rich_text(shown)

    return (
        f'<a href="{html.escape(safe_url, quote=True)}" '
        f'target="_blank" rel="noopener noreferrer">'
        f'{_escape(shown)}</a>'
    )


def _rich_text(value):
    """
    Render user text safely while preserving safe hyperlinks and line breaks.
    """
    raw = html.unescape(_text(value))

    if not raw:
        return ""

    raw = re.sub(
        r"<\s*br\s*/?\s*>",
        "\n",
        raw,
        flags=re.IGNORECASE,
    )

    raw = re.sub(
        r"</\s*(p|div|li)\s*>",
        "\n",
        raw,
        flags=re.IGNORECASE,
    )

    raw = re.sub(
        r"<\s*(p|div|ul|ol|li)\b[^>]*>",
        "",
        raw,
        flags=re.IGNORECASE,
    )

    anchor_pattern = re.compile(
        r'<a\b[^>]*\bhref\s*=\s*(["\'])(.*?)\1[^>]*>'
        r"(.*?)</a\s*>",
        flags=re.IGNORECASE | re.DOTALL,
    )

    def escape_with_line_breaks(text):
        return "<br>".join(
            _escape(part)
            for part in text.split("\n")
        )

    result = []
    position = 0

    for match in anchor_pattern.finditer(raw):
        result.append(
            escape_with_line_breaks(
                raw[position:match.start()]
            )
        )

        href = html.unescape(match.group(2)).strip()
        label = re.sub(r"<[^>]+>", "", match.group(3))
        label = html.unescape(label).strip()

        safe_url = _safe_url(href, "link")

        if safe_url:
            result.append(
                f'<a href="{html.escape(safe_url, quote=True)}" '
                f'target="_blank" rel="noopener noreferrer">'
                f'{escape_with_line_breaks(label or href)}</a>'
            )
        else:
            result.append(
                escape_with_line_breaks(label or href)
            )

        position = match.end()

    result.append(
        escape_with_line_breaks(raw[position:])
    )

    return "".join(result)



def _local_url(value):
    raw = _text(value)
    if not raw:
        return ""

    if raw.startswith(("data:", "file:", "http://", "https://")):
        return raw

    path = Path(raw).expanduser()

    if not path.is_file():
        return ""

    return QUrl.fromLocalFile(str(path.resolve())).toString()


def _first_record(sections, name):
    records = sections.get(name, [])
    if not isinstance(records, list) or not records:
        return {}
    record = records[0]
    return record if isinstance(record, dict) else {}


def _records(sections, name):
    records = sections.get(name, [])
    if not isinstance(records, list):
        return []
    return [record for record in records if isinstance(record, dict)]


def _first_value(record, names):
    for name in names:
        value = _text(record.get(name))
        if value:
            return value
    return ""


def _date_range(record):
    start = _first_value(record, DATE_START_FIELDS)
    end = _first_value(record, DATE_END_FIELDS)

    if start and end:
        return f"{_escape(start)} &ndash; {_escape(end)}"
    return _escape(start or end)


def _plain_lines(value):
    raw = _text(value)
    if not raw:
        return []

    raw = re.sub(r"<\s*br\s*/?\s*>", "\n", raw, flags=re.IGNORECASE)
    raw = re.sub(r"</\s*(p|div|li)\s*>", "\n", raw, flags=re.IGNORECASE)
    raw = re.sub(r"<[^>]+>", "", raw)
    raw = html.unescape(raw)

    parts = re.split(r"\r?\n|[•●▪]", raw)
    return [part.strip(" \t-*") for part in parts if part.strip(" \t-*")]


def _description_html(value):
    raw = html.unescape(_text(value))

    if not raw:
        return ""

    raw = re.sub(
        r"<\s*br\s*/?\s*>",
        "\n",
        raw,
        flags=re.IGNORECASE,
    )

    raw = re.sub(
        r"</\s*(p|div|li)\s*>",
        "\n",
        raw,
        flags=re.IGNORECASE,
    )

    raw = re.sub(
        r"<\s*(p|div|ul|ol|li)\b[^>]*>",
        "",
        raw,
        flags=re.IGNORECASE,
    )

    raw = re.sub(
        r"\n{3,}",
        "\n\n",
        raw,
    )

    lines = [
        line.strip()
        for line in raw.splitlines()
        if line.strip()
    ]

    if not lines:
        return ""

    if len(lines) == 1:
        return (
            '<p class="description">'
            f"{_rich_text(lines[0])}"
            "</p>"
        )

    items = "".join(
        f"<li>{_rich_text(line)}</li>"
        for line in lines
    )

    return (
        '<ul class="description-list">'
        f"{items}"
        "</ul>"
    )




def _visible_fields(record, excluded=()):
    excluded_names = set(excluded) | HIDDEN_FIELDS
    result = []

    for key, value in record.items():
        if key in excluded_names:
            continue

        text = _text(value)
        if not text:
            continue

        result.append((str(key), text))

    return result


def _generic_value(key, value):
    raw = _text(value)

    if not raw:
        return ""

    if _extract_anchor(raw)[0]:
        return _rich_text(raw)

    if key in URL_FIELDS:
        return _link(raw, raw, key)

    return _rich_text(raw)



def _render_contact(personal):
    items = []

    contact_fields = (
        ("Email", "MAIL"),
        ("Phone", "TEL"),
        ("City / Country", "LOC"),
        ("LinkedIn", "IN"),
        ("GitHub", "GH"),
        ("Personal Website", "WEB"),
    )

    for field, icon in contact_fields:
        value = _text(personal.get(field))
        if not value:
            continue

        content = (
            _link(value, value, field)
            if field != "City / Country"
            else _escape(value)
        )

        items.append(
            '<div class="contact-item">'
            f'<span class="contact-icon">{icon}</span>'
            '<div class="contact-copy">'
            f'<strong>{_escape(FIELD_LABELS.get(field, field))}</strong>'
            f'<span>{content}</span>'
            '</div>'
            '</div>'
        )

    if not items:
        return ""

    return (
        '<section class="sidebar-section contact-section">'
        '<h2>Contact</h2>'
        f'{"".join(items)}'
        '</section>'
    )

def _render_sidebar_section(name, records):
    if name == "Signature":
        return _render_signature(records)

    blocks = []

    for record in records:
        if name == "Languages":
            language = _first_value(record, ("Language", "Name", "Title"))
            level = _first_value(record, ("Level", "Proficiency"))

            if language:
                blocks.append(
                    '<div class="language-row">'
                    f'<span>{_rich_text(language)}</span>'
                    f'<span>{_rich_text(level)}</span>'
                    '</div>'
                )
                continue

        if name == "Skills":
            skill = _first_value(
                record,
                ("Skill Name", "Skill", "Name", "Title"),
            )
            level = _first_value(
                record,
                ("Skill Level", "Level", "Proficiency"),
            )
            description = _first_value(
                record,
                ("Description", "Details"),
            )

            if skill:
                row = (
                    '<div class="language-row">'
                    f'<span>{_rich_text(skill)}</span>'
                    f'<span>{_rich_text(level)}</span>'
                    '</div>'
                )
                if description:
                    row += (
                        f'<div class="sidebar-detail">'
                        f'<span>{_rich_text(description)}</span>'
                        '</div>'
                    )
                blocks.append(row)
                continue

        fields = _visible_fields(record)

        if not fields:
            continue

        if len(fields) == 1:
            key, value = fields[0]
            blocks.append(
                f'<li>{_generic_value(key, value)}</li>'
            )
            continue

        title = _first_value(record, PRIMARY_FIELDS)
        excluded = set(PRIMARY_FIELDS)
        details = []

        for key, value in fields:
            if key in excluded:
                continue

            details.append(
                '<div class="sidebar-detail">'
                f'<strong>{_escape(FIELD_LABELS.get(key, key))}</strong>'
                f'<span>{_generic_value(key, value)}</span>'
                '</div>'
            )

        blocks.append(
            '<article class="sidebar-record">'
            f'<h3>{_escape(title)}</h3>'
            f'{"".join(details)}'
            '</article>'
        )

    if not blocks:
        return ""

    title = SECTION_TITLES.get(name, name)

    return (
        '<section class="sidebar-section">'
        f'<h2>{_escape(title)}</h2>'
        f'<ul class="sidebar-list">{"".join(blocks)}</ul>'
        '</section>'
    )



def _render_summary(records):
    if not records:
        return ""

    summary = _first_value(
        records[0],
        ("Summary", "Description", "Profile", "Objective"),
    )

    if not summary:
        fields = _visible_fields(records[0])
        summary = " ".join(value for _, value in fields)

    if not summary:
        return ""

    return (
        '<section class="main-section profile-section">'
        '<h2>Profile</h2>'
        f'<div class="summary">{_description_html(summary)}</div>'
        '</section>'
    )

def _render_project_record(record):
    project_name = _first_value(record, PROJECT_NAME_FIELDS)
    project_role = _first_value(record, PROJECT_ROLE_FIELDS)
    project_technologies = _first_value(
        record,
        PROJECT_TECHNOLOGY_FIELDS,
    )
    project_link = _first_value(record, PROJECT_LINK_FIELDS)
    description = _first_value(record, DESCRIPTION_FIELDS)

    excluded = (
        set(PROJECT_NAME_FIELDS)
        | set(PROJECT_ROLE_FIELDS)
        | set(PROJECT_TECHNOLOGY_FIELDS)
        | set(PROJECT_LINK_FIELDS)
        | set(DESCRIPTION_FIELDS)
        | set(DATE_START_FIELDS)
        | set(DATE_END_FIELDS)
    )

    extra_fields = _visible_fields(record, excluded)
    extras = []

    for key, value in extra_fields:
        extras.append(
            '<div class="extra-line">'
            f'<strong>{_escape(FIELD_LABELS.get(key, key))}:</strong> '
            f'{_generic_value(key, value)}'
            '</div>'
        )

    if not any(
        (
            project_name,
            project_role,
            project_technologies,
            project_link,
            description,
            extras,
        )
    ):
        return ""

    parts = [
        '<article class="main-record project-record">',
    ]

    if project_name:
        parts.append(
            f'<h3>{_escape(project_name)}</h3>'
        )

    if project_role:
        parts.append(
            '<div class="project-role">'
            f'{_escape(project_role)}'
            '</div>'
        )

    if project_technologies:
        parts.append(
            '<div class="project-technologies">'
            '<strong>Technologies:</strong> '
            f'{_escape(project_technologies)}'
            '</div>'
        )

    if project_link:
        parts.append(
            '<div class="project-link">'
            f'{_link("Project Link", project_link)}'
            '</div>'
        )

    if description:
        parts.append(
            _description_html(description)
        )

    parts.extend(extras)
    parts.append("</article>")

    return "".join(parts)


def _render_main_record(record):
    primary = _first_value(record, PRIMARY_FIELDS)
    secondary = _first_value(record, SECONDARY_FIELDS)
    location = _first_value(record, ("Location", "City / Country"))
    dates = _date_range(record)
    description = _first_value(record, DESCRIPTION_FIELDS)

    if location and location != secondary:
        secondary = f"{secondary} · {location}" if secondary else location

    excluded = (
        set(PRIMARY_FIELDS)
        | set(SECONDARY_FIELDS)
        | {"Location", "City / Country"}
        | set(DATE_START_FIELDS)
        | set(DATE_END_FIELDS)
        | set(DESCRIPTION_FIELDS)
    )

    extra_fields = _visible_fields(record, excluded)
    extras = []

    for key, value in extra_fields:
        extras.append(
            '<div class="extra-line">'
            f'<strong>{_escape(FIELD_LABELS.get(key, key))}:</strong> '
            f'{_generic_value(key, value)}'
            '</div>'
        )

    if not primary and not secondary and not dates and not description and not extras:
        return ""

    return (
        '<article class="main-record">'
        '<div class="record-head">'
        '<div class="record-heading">'
        f'<h3>{_rich_text(primary)}</h3>'
        f'<div class="record-subtitle">{_rich_text(secondary)}</div>'
        '</div>'
        f'<div class="record-date">{dates}</div>'
        '</div>'
        f'{_description_html(description)}'
        f'{"".join(extras)}'
        '</article>'
    )


def _render_main_section(name, records):
    if name == "Professional Summary":
        return _render_summary(records)

    if name == "Projects":
        content = "".join(
            _render_project_record(record)
            for record in records
        )
    else:
        content = "".join(
            _render_main_record(record)
            for record in records
        )

    if not content:
        return ""

    return (
        '<section class="main-section">'
        f'<h2>{_escape(SECTION_TITLES.get(name, name))}</h2>'
        f'{content}'
        '</section>'
    )



def _render_signature(records):
    if not records:
        return ""

    record = records[0]

    image = (
        record.get("image")
        or record.get("Image")
        or record.get("Signature")
        or record.get("Signature Image")
        or record.get("signature_image")
        or record.get("signatureImage")
        or ""
    )

    image_url = _local_url(image)

    if not image_url:
        return ""

    return (
        '<section class="sidebar-section signature-section">'
        '<h2>Signature</h2>'
        '<div class="signature-content">'
        f'<img src="{html.escape(image_url, quote=True)}" '
        'alt="Signature">'
        '</div>'
        '</section>'
    )




def _scale_class(active_sections, sections):
    record_count = 0
    character_count = 0

    for name in active_sections:
        if name == "Personal Details":
            continue

        for record in _records(sections, name):
            record_count += 1

            for value in record.values():
                character_count += len(_text(value))

    score = record_count * 100 + character_count

    if score > 8000:
        return "scale-5"
    if score > 6200:
        return "scale-4"
    if score > 4600:
        return "scale-3"
    if score > 3200:
        return "scale-2"
    if score > 2100:
        return "scale-1"
    return "scale-0"


def render(resume_data: dict) -> str:
    resume = resume_data if isinstance(resume_data, dict) else {}
    sections = resume.get("sections", {})

    if not isinstance(sections, dict):
        sections = {}

    active_sections = resume.get("active_sections", [])

    if not isinstance(active_sections, list) or not active_sections:
        active_sections = [
            name
            for name, records in sections.items()
            if isinstance(records, list)
        ]

    ordered_sections = []

    if "Projects" in active_sections:
        ordered_sections.append("Projects")

    for section_name in active_sections:
        if section_name not in ordered_sections:
            ordered_sections.append(section_name)

    active_sections = ordered_sections

    personal = _first_record(sections, "Personal Details")
    full_name = _text(personal.get("Full Name")) or "Untitled Resume"
    professional_title = _text(personal.get("Professional Title"))
    summary_record = _first_record(sections, "Professional Summary")
    header_summary = _first_value(
        summary_record,
        ("Summary", "Description", "Profile", "Objective"),
    )

    photo_url = _local_url(personal.get("Photo", ""))

    if photo_url:
        header_media = (
            '<div class="header-photo-wrap">'
            f'<img class="header-photo" src="{html.escape(photo_url, quote=True)}" '
            f'alt="{_escape(full_name)}">'
            '</div>'
        )
    else:
        initials = "".join(
            part[0].upper()
            for part in full_name.split()
            if part
        )[:3]

        header_media = (
            '<div class="header-photo-wrap header-initials">'
            f'{_escape(initials)}'
            '</div>'
        )

    sidebar_parts = [_render_contact(personal)]
    main_parts = []

    for section_name in active_sections:
        if section_name == "Personal Details":
            continue

        records = _records(sections, section_name)

        if not records:
            continue

        if section_name == "Professional Summary":
            if not header_summary:
                main_parts.append(_render_summary(records))
            continue

        if section_name in SIDEBAR_SECTIONS:
            sidebar_parts.append(
                _render_sidebar_section(section_name, records)
            )
        else:
            main_parts.append(
                _render_main_section(section_name, records)
            )

    scale_class = _scale_class(active_sections, sections)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_escape(full_name)}</title>
<style>
@page {{
    size: A4 portrait;
    margin: 0;
}}

* {{
    box-sizing: border-box;
}}

html,
body {{
    width: 100%;
    min-height: 100%;
    height: auto;
    margin: 0;
    padding: 0;
    overflow-x: hidden;
    overflow-y: auto;
    background: #ffffff;
    color: #151a17;
    font-family: Arial, Helvetica, sans-serif;
    letter-spacing: 0;
}}

body {{
    print-color-adjust: exact;
    -webkit-print-color-adjust: exact;
}}

a,
a:link,
a:visited {{
    color: #333333;
    text-decoration-line: underline;
    text-decoration-style: solid;
    text-decoration-thickness: 0.2mm;
    text-underline-offset: 0.45mm;
    overflow-wrap: anywhere;
    cursor: pointer;
}}

a:hover,
a:focus {{
    color: #111111;
}}

.cv-page {{
    --base-font: 2.88mm;
    --small-font: 2.48mm;
    --heading-font: 3.65mm;
    --record-title-font: 3.02mm;
    --section-gap: 4.2mm;
    --record-gap: 3.25mm;
    width: 210mm;
    min-height: 297mm;
    height: auto;
    overflow: visible;
    background: #ffffff;
    margin: 0 auto;
}}

.cv-page.scale-1 {{
    --base-font: 2.72mm;
    --small-font: 2.36mm;
    --heading-font: 3.46mm;
    --record-title-font: 2.88mm;
    --section-gap: 3.6mm;
    --record-gap: 2.75mm;
}}

.cv-page.scale-2 {{
    --base-font: 2.55mm;
    --small-font: 2.22mm;
    --heading-font: 3.24mm;
    --record-title-font: 2.72mm;
    --section-gap: 3.1mm;
    --record-gap: 2.35mm;
}}

.cv-page.scale-3 {{
    --base-font: 2.37mm;
    --small-font: 2.08mm;
    --heading-font: 3.02mm;
    --record-title-font: 2.54mm;
    --section-gap: 2.65mm;
    --record-gap: 2mm;
}}

.cv-page.scale-4 {{
    --base-font: 2.2mm;
    --small-font: 1.94mm;
    --heading-font: 2.82mm;
    --record-title-font: 2.38mm;
    --section-gap: 2.25mm;
    --record-gap: 1.65mm;
}}

.cv-page.scale-5 {{
    --base-font: 2.02mm;
    --small-font: 1.8mm;
    --heading-font: 2.62mm;
    --record-title-font: 2.2mm;
    --section-gap: 1.9mm;
    --record-gap: 1.35mm;
}}

.cv-header {{
    position: relative;
    height: 65mm;
    padding: 11mm 55mm 8mm 10mm;
    background: #eeeeee;
    border-bottom: 2.5mm solid #333333;
    overflow: hidden;
}}

.cv-header h1 {{
    margin: 0;
    color: #111111;
    font-size: 10.4mm;
    font-weight: 800;
    line-height: 1;
    text-transform: uppercase;
}}

.professional-title {{
    margin-top: 3.4mm;
    color: #333333;
    font-size: 4mm;
    line-height: 1.2;
    text-transform: uppercase;
}}

.title-rule {{
    width: 18mm;
    height: 0.35mm;
    margin: 4mm 0 5mm;
    background: #777777;
}}

.header-summary {{
    max-width: 130mm;
    color: #172019;
    font-size: 3.05mm;
    line-height: 1.55;
}}

.header-photo-wrap {{
    position: absolute;
    top: 9mm;
    right: 10.5mm;
    width: 35mm;
    height: 44mm;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
    background: #f8f5eb;
    border: 0.4mm solid #c4d4cb;
    border-radius: 1.2mm;
    box-shadow: 0 0.6mm 1.5mm rgba(0, 0, 0, 0.12);
}}

.header-photo {{
    width: 100%;
    height: 100%;
    object-fit: cover;
}}

.header-initials {{
    color: #333333;
    font-size: 8mm;
    font-weight: 800;
}}

.cv-body {{
    display: grid;
    grid-template-columns: 72mm 138mm;
    min-height: 232mm;
    height: auto;
    align-items: stretch;
}}

.cv-sidebar {{
    min-height: 232mm;
    height: auto;
    padding: 8mm 7.5mm 7mm 10mm;
    overflow: visible;
    background: #f2f2f2;
    color: #333333;
    font-size: var(--base-font);
    line-height: 1.42;
}}

.cv-main {{
    min-height: 232mm;
    height: auto;
    padding: 8mm 10.5mm 6mm 9mm;
    overflow: visible;
    background: #ffffff;
    color: #111713;
    font-size: var(--base-font);
    line-height: 1.4;
}}

.sidebar-section,
.main-section {{
    margin: 0 0 var(--section-gap);
    break-inside: avoid;
}}

.sidebar-section:last-child,
.main-section:last-child {{
    margin-bottom: 0;
}}

.sidebar-section h2,
.main-section h2 {{
    margin: 0 0 3mm;
    padding-bottom: 2.1mm;
    color: #222222;
    border-bottom: 0.25mm solid #999999;
    font-size: var(--heading-font);
    font-weight: 800;
    line-height: 1;
    text-transform: uppercase;
}}

.contact-item {{
    display: grid;
    grid-template-columns: 7mm 1fr;
    gap: 1.2mm;
    align-items: start;
    margin-bottom: 3.1mm;
}}

.contact-icon {{
    width: 5mm;
    min-height: 5mm;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #ffffff;
    background: #555555;
    border-radius: 0.8mm;
    font-size: 1.65mm;
    font-weight: 800;
    line-height: 1;
}}

.contact-copy {{
    min-width: 0;
}}

.contact-copy strong {{
    display: block;
    margin-bottom: 0.45mm;
    color: #333333;
    font-size: var(--small-font);
    text-transform: uppercase;
}}

.contact-copy span {{
    display: block;
    color: #101813;
    font-size: var(--small-font);
    line-height: 1.35;
    overflow-wrap: anywhere;
}}

.sidebar-list {{
    margin: 0;
    padding-left: 4mm;
}}

.sidebar-list li {{
    margin: 0 0 1mm;
    padding-left: 0.5mm;
}}

.sidebar-list li::marker {{
    color: #666666;
}}

.sidebar-record {{
    margin-bottom: var(--record-gap);
}}

.sidebar-record h3 {{
    margin: 0 0 1mm;
    color: #333333;
    font-size: var(--record-title-font);
}}

.sidebar-detail {{
    margin-bottom: 1mm;
}}

.sidebar-detail strong {{
    display: block;
    color: #555555;
    font-size: var(--small-font);
}}

.sidebar-detail span {{
    display: block;
    overflow-wrap: anywhere;
}}

.language-row {{
    display: grid;
    grid-template-columns: 1fr auto;
    gap: 3mm;
    margin-bottom: 1.4mm;
}}

.summary .description {{
    margin-top: 0;
}}

.main-record {{
    margin-bottom: var(--record-gap);
    break-inside: avoid;
}}

.main-record:last-child {{
    margin-bottom: 0;
}}

.record-head {{
    display: grid;
    grid-template-columns: 1fr auto;
    gap: 4mm;
    align-items: start;
}}

.record-heading {{
    min-width: 0;
}}

.record-heading h3 {{
    margin: 0;
    color: #111713;
    font-size: var(--record-title-font);
    font-weight: 800;
    line-height: 1.22;
}}

.record-subtitle {{
    margin-top: 0.5mm;
    font-style: italic;
    line-height: 1.3;
}}

.record-date {{
    white-space: nowrap;
    text-align: right;
    font-size: var(--small-font);
    line-height: 1.3;
}}

.description {{
    margin: 1.1mm 0 0;
    line-height: 1.42;
}}

.description-list {{
    margin: 1.1mm 0 0;
    padding-left: 4mm;
}}

.description-list li {{
    margin-bottom: 0.65mm;
    padding-left: 0.4mm;
}}

.description-list li::marker {{
    color: #333333;
}}

.extra-line {{
    margin-top: 0.65mm;
    line-height: 1.35;
    overflow-wrap: anywhere;
}}

.extra-line strong {{
    color: #333333;
}}

.signature-section img {{
    display: block;
    width: auto;
    max-width: 36mm;
    max-height: 13mm;
    margin-left: auto;
    margin-right: 0;
    object-fit: contain;
}}

.signature-content {{
    display: flex;
    justify-content: flex-end;
    align-items: center;
    width: 100%;
}}

@media print {{
    html,
    body {{
        width: 210mm;
        min-height: 297mm;
        height: auto;
        overflow: visible;
    }}

    a,
    a:link,
    a:visited {{
        color: #333333 !important;
        text-decoration-line: underline !important;
        text-decoration-style: solid !important;
        -webkit-print-color-adjust: exact;
        print-color-adjust: exact;
    }}

    .cv-page {{
        width: 210mm;
        min-height: 297mm;
        height: auto;
        overflow: visible;
        margin: 0;
    }}

    .cv-header {{
        break-inside: avoid;
        page-break-inside: avoid;
    }}

    .main-section,
    .sidebar-section,
    .record,
    .entry {{
        break-inside: avoid;
        page-break-inside: avoid;
    }}
}}

</style>
</head>
<body>
<div class="cv-page {scale_class}">
<header class="cv-header">
<h1>{_rich_text(full_name)}</h1>
<div class="professional-title">{_rich_text(professional_title)}</div>
<div class="title-rule"></div>
<div class="header-summary">{_rich_text(header_summary)}</div>
{header_media}
</header>
<div class="cv-body">
<aside class="cv-sidebar">
{"".join(sidebar_parts)}
</aside>
<main class="cv-main">
{"".join(main_parts)}
</main>
</div>
</div>
</body>
</html>"""
