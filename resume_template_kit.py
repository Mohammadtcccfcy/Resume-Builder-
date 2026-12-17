"""Reusable, print-first resume renderers for the formal templates.

The templates shipped in ``templates/5`` … ``templates/8`` are thin wrappers
around the four renderers in this module.  Every renderer returns a complete
HTML document tuned for A4 PDF output (190 x 277 mm content area, which sits
inside the 10 mm print margins used by the application).
"""

import html
import re
from pathlib import Path
from urllib.parse import urlparse


SECTION_TITLES = {
    "Professional Summary": "Summary",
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
    "Objectives": "Objective",
    "References": "References",
    "Signature": "Signature",
}

SECTION_SLUGS = {
    "Professional Summary": "summary",
    "Experiences": "experience",
    "Education": "education",
    "Skills": "skills",
    "Courses": "courses",
    "Languages": "languages",
    "Projects": "projects",
    "Interests": "interests",
    "Additional Information": "additional",
    "Activities": "activities",
    "Achievements": "achievements",
    "Objectives": "objective",
    "References": "references",
    "Signature": "signature",
}

SIDEBAR_SECTIONS = {
    "Education",
    "Skills",
    "Languages",
    "Courses",
    "Interests",
    "References",
    "Signature",
}

LIST_SECTIONS = {"Skills", "Languages"}

HIDDEN_FIELDS = {"Photo", "image", "Image", "Signature", "id", "ID"}

DATE_FIELDS = {"Start Date", "End Date", "Date"}

SECTION_CONFIG = {
    "Experiences": {
        "title": ("Job Title", "Position", "Role", "Title"),
        "org": ("Company / Organization", "Company", "Organization", "Employer"),
        "meta": ("Location",),
        "dates": ("Start Date", "End Date"),
        "desc": (
            "Description and Achievements",
            "Description",
            "Responsibilities",
            "Details",
            "Summary",
            "Content",
        ),
        "link": ("Company Link", "Website", "Link", "URL"),
    },
    "Education": {
        "title": ("Degree", "Program", "Qualification", "Course"),
        "org": ("University / Institute", "University", "School", "Institution", "College"),
        "meta": ("Field of Study", "Location", "GPA / Grade", "Grade"),
        "dates": ("Start Date", "End Date"),
        "desc": (
            "Thesis / Description",
            "Description",
            "Details",
            "Honors",
            "Activities",
        ),
        "link": (),
    },
    "Projects": {
        "title": ("Project Name", "Name", "Title"),
        "org": ("Role", "Position"),
        "meta": ("Technologies", "Tech Stack", "Location"),
        "dates": ("Start Date", "End Date"),
        "desc": ("Description", "Details", "Summary"),
        "link": ("Project Link", "Link", "URL", "Repository"),
    },
    "Courses": {
        "title": ("Course Name", "Course", "Title"),
        "org": ("Provider / Institute", "Provider", "Institution", "Organization"),
        "meta": (),
        "dates": ("Date",),
        "desc": ("Description", "Details"),
        "link": ("Certificate Link", "Link", "URL"),
    },
    "Achievements": {
        "title": ("Achievement Title", "Achievement", "Title", "Name"),
        "org": ("Organization", "Issuer", "Institution", "Company"),
        "meta": (),
        "dates": ("Date",),
        "desc": ("Description", "Details"),
        "link": (),
    },
    "Activities": {
        "title": ("Activity Title", "Activity", "Title", "Name"),
        "org": ("Organization", "Company", "Institution"),
        "meta": ("Role",),
        "dates": ("Start Date", "End Date"),
        "desc": ("Description", "Details"),
        "link": (),
    },
    "Objectives": {
        "title": ("Objective Title", "Objective", "Title"),
        "org": (),
        "meta": (),
        "dates": (),
        "desc": ("Objective Description", "Description", "Details"),
        "link": (),
    },
    "Additional Information": {
        "title": ("Title",),
        "org": (),
        "meta": (),
        "dates": (),
        "desc": ("Information", "Description", "Details"),
        "link": (),
    },
    "References": {
        "title": ("Full Name", "Name"),
        "org": ("Job Title", "Title"),
        "meta": ("Company / Organization", "Company", "Relationship"),
        "dates": (),
        "desc": (),
        "link": (),
    },
    "Interests": {
        "title": ("Interest", "Name"),
        "org": (),
        "meta": (),
        "dates": (),
        "desc": ("Description", "Details"),
        "link": (),
    },
}


# ---------------------------------------------------------------------------
# Text & URL helpers
# ---------------------------------------------------------------------------


def _text(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, (dict, list, tuple)):
        return ""
    return str(value).strip()


def _escape(value):
    return html.escape(_text(value), quote=True)


def _plain(value):
    raw = html.unescape(_text(value))
    raw = re.sub(r"<\s*br\s*/?\s*>", " ", raw, flags=re.IGNORECASE)
    raw = re.sub(r"<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", raw).strip()


def _rich_text(value):
    """Return safe inline HTML: links and simple formatting survive."""
    raw = html.unescape(_text(value))
    if not raw:
        return ""

    raw = re.sub(r"<\s*br\s*/?\s*>", "\n", raw, flags=re.IGNORECASE)
    raw = re.sub(r"</\s*(?:p|div|li)\s*>", "\n", raw, flags=re.IGNORECASE)
    raw = re.sub(r"<\s*(?:p|div|ul|ol|li)\b[^>]*>", "", raw, flags=re.IGNORECASE)
    raw = raw.replace("\r\n", "\n").replace("\r", "\n")

    sentinels = (
        (r"<\s*(?:b|strong)\s*>", "\ue001"),
        (r"<\s*/\s*(?:b|strong)\s*>", "\ue002"),
        (r"<\s*(?:i|em)\s*>", "\ue003"),
        (r"<\s*/\s*(?:i|em)\s*>", "\ue004"),
        (r"<\s*u\s*>", "\ue005"),
        (r"<\s*/\s*u\s*>", "\ue006"),
    )
    for pattern, token in sentinels:
        raw = re.sub(pattern, token, raw, flags=re.IGNORECASE)

    def format_text(text):
        escaped = html.escape(text, quote=False)
        escaped = escaped.replace("\ue001", "<strong>").replace("\ue002", "</strong>")
        escaped = escaped.replace("\ue003", "<em>").replace("\ue004", "</em>")
        escaped = escaped.replace("\ue005", "<u>").replace("\ue006", "</u>")
        return escaped.replace("\n", "<br>")

    anchor_pattern = re.compile(
        r'<a\b[^>]*\bhref\s*=\s*(["\'])(.*?)\1[^>]*>(.*?)</a\s*>',
        flags=re.IGNORECASE | re.DOTALL,
    )

    parts = []
    position = 0
    for match in anchor_pattern.finditer(raw):
        parts.append(format_text(raw[position:match.start()]))
        href = html.unescape(match.group(2)).strip()
        label = re.sub(r"<[^>]+>", "", match.group(3))
        label = re.sub(r"[\ue001-\ue006]", "", html.unescape(label)).strip()
        safe = _safe_url(href, "link")
        if safe:
            parts.append(
                f'<a href="{html.escape(safe, quote=True)}" '
                f'target="_blank" rel="noopener noreferrer">'
                f'{html.escape(label or href, quote=False)}</a>'
            )
        else:
            parts.append(html.escape(label or href, quote=False))
        position = match.end()
    parts.append(format_text(raw[position:]))

    result = "".join(parts)
    result = re.sub(r"(?:<br>\s*){3,}", "<br><br>", result).strip()
    return result


def _rich_inline(value):
    return _rich_text(value).replace("<br>", " ").strip()


def _extract_anchor(value):
    raw = _text(value)
    match = re.search(
        r'<a\b[^>]*\bhref\s*=\s*["\']([^"\']+)["\'][^>]*>(.*?)</a\s*>',
        raw,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if not match:
        return "", ""
    href = html.unescape(match.group(1)).strip()
    label = re.sub(r"<[^>]+>", "", match.group(2))
    return href, html.unescape(label).strip()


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
        "website",
        "url",
        "link",
    } and "://" not in raw and not raw.lower().startswith(("mailto:", "tel:")):
        raw = f"https://{raw}"
    try:
        parsed = urlparse(raw)
    except ValueError:
        return ""
    scheme = parsed.scheme.lower()
    if scheme not in {"http", "https", "mailto", "tel"}:
        return ""
    if scheme in {"http", "https"} and not parsed.netloc:
        return ""
    return raw


def _display_url(value):
    raw = _plain(value)
    raw = re.sub(r"^https?://", "", raw, flags=re.IGNORECASE)
    return raw.rstrip("/")


def _link(value, label=None, kind=""):
    raw_input = _text(value)
    anchor_href, anchor_label = _extract_anchor(raw_input)
    if anchor_href:
        raw_url = anchor_href
        shown = anchor_label or anchor_href
    else:
        raw_url = raw_input
        shown = _plain(label) if label else _plain(raw_input)
    safe_url = _safe_url(raw_url, kind)
    if not shown:
        return ""
    if not safe_url:
        return html.escape(shown, quote=False)
    return (
        f'<a href="{html.escape(safe_url, quote=True)}" '
        f'target="_blank" rel="noopener noreferrer">'
        f'{html.escape(shown, quote=False)}</a>'
    )


def _local_url(value):
    raw = _text(value)
    if not raw:
        return ""
    try:
        path = Path(raw).expanduser()
        if path.is_file():
            return path.resolve().as_uri()
    except (OSError, RuntimeError, ValueError):
        return ""
    return ""


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------


def _first_record(sections, name):
    records = sections.get(name, [])
    if isinstance(records, list) and records and isinstance(records[0], dict):
        return records[0]
    return {}


def _records_for(sections, name):
    records = sections.get(name, [])
    if not isinstance(records, list):
        return []
    visible = []
    for record in records:
        if not isinstance(record, dict):
            continue
        if name == "Signature":
            image = (
                record.get("image")
                or record.get("Image")
                or record.get("Signature")
                or record.get("Signature Image")
                or record.get("signature_image")
                or ""
            )
            if _local_url(image):
                visible.append(record)
            continue
        if any(
            _text(value)
            for key, value in record.items()
            if key not in HIDDEN_FIELDS
        ):
            visible.append(record)
    return visible


def _active_sections(resume, sections):
    active = resume.get("active_sections", [])
    if not isinstance(active, list) or not active:
        active = [name for name, recs in sections.items() if isinstance(recs, list)]
    ordered = []
    seen = set()
    for name in active:
        if not isinstance(name, str) or name in seen:
            continue
        seen.add(name)
        ordered.append(name)
    return ordered


def _section_blocks(active_sections, sections):
    blocks = []
    for name in active_sections:
        if name == "Personal Details":
            continue
        records = _records_for(sections, name)
        if records:
            blocks.append((name, records))
    return blocks


def _take(record, keys):
    for key in keys:
        value = _text(record.get(key))
        if value:
            return value, key
    return "", ""


def _date_range(record, keys):
    if not keys:
        return ""
    if keys == ("Start Date", "End Date"):
        start = _text(record.get("Start Date"))
        end = _text(record.get("End Date"))
        if start and end:
            if start == end:
                return start
            return f"{start} – {end}"
        return start or end
    values = [_text(record.get(key)) for key in keys]
    values = [value for value in values if value]
    return " – ".join(dict.fromkeys(values))


def _contact_items(personal):
    items = []
    email = _text(personal.get("Email"))
    if email:
        items.append(_link(email, email, "email"))
    phone = _text(personal.get("Phone"))
    if phone:
        items.append(_link(phone, phone, "phone"))
    location = _plain(personal.get("City / Country"))
    if location:
        items.append(html.escape(location, quote=False))
    for field, kind in (
        ("LinkedIn", "linkedin"),
        ("GitHub", "github"),
        ("Personal Website", "website"),
    ):
        value = _text(personal.get(field))
        if value:
            items.append(_link(value, _display_url(value), kind))
    return [item for item in items if item]


def _photo_url(personal):
    return _local_url(personal.get("Photo", ""))


# ---------------------------------------------------------------------------
# Content rendering
# ---------------------------------------------------------------------------


def _render_description(value):
    rich = _rich_text(value)
    if not rich:
        return ""
    chunks = [chunk.strip() for chunk in rich.split("<br>") if chunk.strip()]
    if not chunks:
        return ""
    marker = re.compile(
        r"^(\s*(?:<[^>]+>\s*)*)(?:[•●▪◦■□◆◇*+\-–—])\s+"
    )
    has_marker = any(marker.match(chunk) for chunk in chunks)
    cleaned = [marker.sub(r"\1", chunk).strip() for chunk in chunks]
    if len(cleaned) > 1 or has_marker:
        items = "".join(f"<li>{line}</li>" for line in cleaned)
        return f'<div class="desc"><ul class="bullets">{items}</ul></div>'
    return f'<div class="desc"><p>{cleaned[0]}</p></div>'


def _render_summary(records):
    paragraphs = []
    for record in records:
        for key in ("Summary", "Description", "Profile", "Objective"):
            value = _text(record.get(key))
            if not value:
                continue
            rich = _rich_text(value)
            for chunk in rich.split("<br>"):
                chunk = chunk.strip()
                if chunk:
                    paragraphs.append(f"<p>{chunk}</p>")
            break
    if not paragraphs:
        return ""
    return '<div class="desc summary">' + "".join(paragraphs) + "</div>"


def _render_facts(section, records):
    if section == "Skills":
        name_keys = ("Skill Name", "Skill", "Name", "Title")
        detail_keys = ("Skill Level", "Level", "Proficiency", "Description", "Details")
    else:
        name_keys = ("Language", "Name", "Title")
        detail_keys = (
            "Level",
            "Proficiency",
            "Certificate / Score",
            "Certificate",
            "Score",
            "Description",
            "Details",
        )

    items = []
    for record in records:
        name, _ = _take(record, name_keys)
        details = []
        for key in detail_keys:
            value = _plain(record.get(key))
            if value and value not in details:
                details.append(value)
        if not name and not details:
            continue
        name_html = _rich_inline(name) or "—"
        detail_html = (
            f'<span class="fact-detail">{html.escape(" · ".join(details), quote=False)}</span>'
            if details
            else ""
        )
        items.append(
            f'<li><span class="fact-name">{name_html}</span>{detail_html}</li>'
        )
    if not items:
        return ""
    return '<ul class="facts">' + "".join(items) + "</ul>"


def _render_entry(section, record):
    conf = SECTION_CONFIG.get(section)
    if conf is None:
        return _render_generic_entry(record)

    title_val, _ = _take(record, conf["title"])
    org_val, _ = _take(record, conf["org"])
    if not title_val and org_val:
        title_val, org_val = org_val, ""

    meta_bits = []
    for key in conf["meta"]:
        value = _plain(record.get(key))
        if value:
            meta_bits.append(html.escape(value, quote=False))

    consumed = set(DATE_FIELDS) | set(HIDDEN_FIELDS)
    for key in ("title", "org", "meta", "dates", "desc", "link"):
        consumed.update(conf.get(key, ()))

    link_html = ""
    if section == "References":
        email = _text(record.get("Email"))
        phone = _text(record.get("Phone"))
        consumed.update({"Email", "Phone"})
        if email:
            meta_bits.append(_link(email, email, "email"))
        if phone:
            meta_bits.append(_link(phone, phone, "phone"))
    else:
        link_val, link_key = _take(record, conf.get("link", ()))
        if link_val:
            consumed.add(link_key)
            link_html = _link(link_val, _display_url(link_val), "url")

    for key, value in record.items():
        if key in consumed:
            continue
        text = _plain(value)
        if text:
            meta_bits.append(html.escape(text, quote=False))

    sub_bits = []
    if org_val:
        sub_bits.append(f'<span class="org">{_rich_inline(org_val)}</span>')
    sub_bits.extend(meta_bits)
    if link_html:
        sub_bits.append(link_html)
    sub_html = '<span class="dot">·</span>'.join(sub_bits)

    desc_val, _ = _take(record, conf["desc"])
    desc_html = _render_description(desc_val)
    dates = _date_range(record, conf["dates"])

    title_html = _rich_inline(title_val)
    if not (title_html or sub_html or desc_html or dates):
        return ""

    parts = ['<article class="entry">']
    parts.append('<div class="entry-top">')
    parts.append(f'<h3 class="entry-title">{title_html}</h3>')
    if dates:
        parts.append(f'<span class="entry-date">{html.escape(dates, quote=False)}</span>')
    parts.append("</div>")
    if sub_html:
        parts.append(f'<div class="entry-sub">{sub_html}</div>')
    if desc_html:
        parts.append(desc_html)
    parts.append("</article>")
    return "".join(parts)


def _render_generic_entry(record):
    values = [
        _text(value)
        for key, value in record.items()
        if key not in HIDDEN_FIELDS and _text(value)
    ]
    if not values:
        return ""
    title = _rich_inline(values[0])
    rest = "<br>".join(_rich_text(value) for value in values[1:])
    return (
        '<article class="entry">'
        f'<div class="entry-top"><h3 class="entry-title">{title}</h3></div>'
        + (f'<div class="entry-desc desc">{rest}</div>' if rest else "")
        + "</article>"
    )


def _render_section(section, records):
    title = SECTION_TITLES.get(section, section)

    if section == "Professional Summary":
        inner = _render_summary(records)
    elif section == "Signature":
        images = []
        for record in records:
            image = (
                record.get("image")
                or record.get("Image")
                or record.get("Signature")
                or record.get("Signature Image")
                or record.get("signature_image")
                or ""
            )
            url = _local_url(image)
            if url:
                images.append(
                    f'<img class="signature" src="{html.escape(url, quote=True)}" alt="Signature">'
                )
        inner = "".join(images)
    elif section in LIST_SECTIONS:
        inner = _render_facts(section, records)
    else:
        inner = "".join(_render_entry(section, record) for record in records)

    if not inner:
        return ""
    slug = SECTION_SLUGS.get(section, "section")
    return (
        f'<section class="cv-section section-{slug}">'
        f"<h2>{html.escape(title, quote=False)}</h2>"
        f"{inner}</section>"
    )


# ---------------------------------------------------------------------------
# Shared CSS
# ---------------------------------------------------------------------------


BASE_CSS = """
@page { size: A4 portrait; margin: 0; }
*, *::before, *::after { box-sizing: border-box; }
html, body {
    margin: 0;
    padding: 0;
    background: #ffffff;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
}
body { overflow-x: hidden; }
a, a:link, a:visited { color: inherit; text-decoration: none; cursor: pointer; }
.cv-page { width: 190mm; min-height: 277mm; margin: 0 auto; padding: 0; overflow-wrap: break-word; }
.cv-section { break-inside: auto; }
.entry { break-inside: avoid; page-break-inside: avoid; }
h2 { break-after: avoid; page-break-after: avoid; }
.entry-top { display: flex; justify-content: space-between; align-items: baseline; }
.entry-title { margin: 0; }
.entry-sub .dot { margin: 0 1.2mm; }
.desc p { margin: 0; }
.desc ul.bullets { margin: 1mm 0 0; padding-left: 4.4mm; list-style: disc outside; }
.desc li { margin-bottom: 0.4mm; }
.signature { max-width: 46mm; max-height: 19mm; display: block; margin-top: 1mm; }
.cv-section.section-signature { break-inside: avoid; }
"""

TEX_CSS = """
.variant-tex {
    font-family: "Latin Modern Roman", "CMU Serif", "STIX Two Text",
                 "Liberation Serif", "Times New Roman", Georgia, serif;
    color: #111111;
    font-size: 9.8pt;
    line-height: 1.38;
    padding: 0.5mm 0 3mm;
}
.variant-tex a, .variant-tex a:link, .variant-tex a:visited {
    color: #1f3a7a;
    text-decoration: underline;
    text-decoration-thickness: 0.15mm;
    text-underline-offset: 0.45mm;
}
.variant-tex .cv-header {
    text-align: center;
    padding: 0 0 2.6mm;
    border-bottom: 0.6pt solid #222222;
    margin-bottom: 4mm;
}
.variant-tex .cv-name {
    font-size: 21pt;
    font-weight: 700;
    letter-spacing: 0.02em;
    margin: 0 0 1mm;
    line-height: 1.12;
}
.variant-tex .cv-role {
    font-size: 10.6pt;
    font-style: italic;
    color: #222222;
    margin-bottom: 1.4mm;
}
.variant-tex .cv-contact {
    display: flex;
    justify-content: center;
    flex-wrap: wrap;
    gap: 0.4mm 1.8mm;
    font-size: 8.8pt;
    color: #222222;
}
.variant-tex .cv-contact .sep { color: #666666; }
.variant-tex .cv-section { margin-bottom: 3.4mm; }
.variant-tex h2 {
    font-size: 10.6pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin: 0 0 1.6mm;
    padding-bottom: 0.7mm;
    border-bottom: 0.5pt solid #222222;
}
.variant-tex .entry { margin-bottom: 2.6mm; }
.variant-tex .entry:last-child { margin-bottom: 0; }
.variant-tex .entry-top { gap: 4mm; }
.variant-tex .entry-title { font-size: 10.2pt; font-weight: 700; }
.variant-tex .entry-date {
    font-size: 9pt;
    color: #333333;
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
}
.variant-tex .entry-sub { font-size: 9.4pt; color: #222222; margin-top: 0.3mm; }
.variant-tex .entry-sub .org { font-style: italic; }
.variant-tex .entry-sub .dot { color: #777777; }
.variant-tex .entry-desc { margin-top: 0.9mm; color: #1a1a1a; }
.variant-tex .summary p { text-align: justify; hyphens: auto; }
.variant-tex .facts { list-style: none; margin: 0; padding: 0; }
.variant-tex .facts li { display: inline; }
.variant-tex .facts li + li::before { content: "·"; margin: 0 1.8mm; color: #555555; }
.variant-tex .fact-name { font-weight: 600; }
.variant-tex .fact-detail::before { content: " ("; }
.variant-tex .fact-detail::after { content: ")"; }
"""

ACADEMIC_CSS = """
.variant-academic {
    font-family: "Linux Libertine O", "Libertinus Serif", "TeX Gyre Pagella",
                 "Palatino Linotype", "Book Antiqua", "Liberation Serif", Georgia, serif;
    color: #1b1b1b;
    font-size: 9.6pt;
    line-height: 1.37;
    padding: 0.5mm 0 3mm;
}
.variant-academic a, .variant-academic a:link, .variant-academic a:visited {
    color: #234a6b;
    text-decoration: none;
    border-bottom: 0.15mm solid rgba(35, 74, 107, 0.45);
}
.variant-academic .cv-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    gap: 6mm;
    padding-bottom: 2.4mm;
    border-bottom: 1.1pt solid #234a6b;
    margin-bottom: 4mm;
}
.variant-academic .cv-name {
    font-size: 23pt;
    font-weight: 700;
    letter-spacing: 0.03em;
    margin: 0;
    line-height: 1.05;
    color: #142f47;
    text-transform: uppercase;
}
.variant-academic .cv-role {
    font-size: 10.6pt;
    font-style: italic;
    color: #3c4d5c;
    margin-top: 0.8mm;
}
.variant-academic .cv-contact {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 0.4mm;
    font-size: 8.4pt;
    color: #2b3a47;
    font-family: "Latin Modern Sans", "CMU Sans Serif", "Helvetica Neue",
                 "Liberation Sans", Arial, sans-serif;
    text-align: right;
}
.variant-academic .columns {
    display: grid;
    grid-template-columns: 57mm 1fr;
    column-gap: 7mm;
    align-items: start;
}
.variant-academic .columns.no-sidebar { grid-template-columns: 1fr; }
.variant-academic .side {
    border-right: 0.5pt solid #c9d2da;
    padding-right: 6mm;
}
.variant-academic h2 {
    font-family: "Latin Modern Sans", "CMU Sans Serif", "Helvetica Neue",
                 "Liberation Sans", Arial, sans-serif;
    font-size: 8.8pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.14em;
    color: #234a6b;
    margin: 0 0 1.4mm;
    padding-bottom: 0.7mm;
    border-bottom: 0.5pt solid #b6c2cc;
}
.variant-academic .cv-section { margin-bottom: 3.6mm; }
.variant-academic .side .cv-section { margin-bottom: 3.3mm; }
.variant-academic .side h2 { font-size: 8.2pt; letter-spacing: 0.11em; }
.variant-academic .entry { margin-bottom: 2.5mm; }
.variant-academic .entry:last-child { margin-bottom: 0; }
.variant-academic .entry-top { gap: 3mm; }
.variant-academic .entry-title { font-size: 10.1pt; font-weight: 700; color: #142f47; }
.variant-academic .entry-date {
    font-size: 8.4pt;
    color: #51606d;
    white-space: nowrap;
    font-family: "Latin Modern Sans", "CMU Sans Serif", "Helvetica Neue",
                 "Liberation Sans", Arial, sans-serif;
}
.variant-academic .entry-sub { font-size: 9pt; font-style: italic; color: #33424f; margin-top: 0.2mm; }
.variant-academic .entry-sub .org { font-style: italic; }
.variant-academic .entry-desc { margin-top: 0.7mm; }
.variant-academic .side .entry-top { flex-direction: column; gap: 0; }
.variant-academic .side .entry-title { font-size: 9.4pt; }
.variant-academic .side .entry-date { white-space: normal; font-size: 8.2pt; }
.variant-academic .side .entry-sub { font-size: 8.7pt; }
.variant-academic .side .entry-desc { font-size: 8.7pt; }
.variant-academic .side .facts {
    list-style: none;
    margin: 0;
    padding: 0;
}
.variant-academic .side .facts li {
    display: block;
    margin-bottom: 1mm;
}
.variant-academic .side .fact-name { display: block; font-weight: 600; }
.variant-academic .side .fact-detail { display: block; color: #4e5d6a; font-size: 8.5pt; }
.variant-academic .main .facts {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.8mm 6mm;
}
.variant-academic .main .facts li { display: flex; justify-content: space-between; gap: 2mm; }
.variant-academic .fact-detail { color: #4e5d6a; font-size: 8.6pt; }
"""

EDITORIAL_CSS = """
.variant-editorial {
    font-family: "Linux Libertine O", "EB Garamond", "Cormorant Garamond",
                 "Palatino Linotype", "Book Antiqua", Georgia, "Liberation Serif", serif;
    color: #1c1917;
    font-size: 10pt;
    line-height: 1.42;
    padding: 0.5mm 0 3mm;
}
.variant-editorial a, .variant-editorial a:link, .variant-editorial a:visited {
    color: #7a1f2b;
    text-decoration: none;
    border-bottom: 0.15mm solid rgba(122, 31, 43, 0.4);
}
.variant-editorial .cv-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 6mm;
    padding-bottom: 2.4mm;
    border-bottom: 2.2pt double #7a1f2b;
    margin-bottom: 4.2mm;
}
.variant-editorial .cv-name {
    font-size: 27pt;
    font-weight: 700;
    letter-spacing: 0.01em;
    margin: 0;
    line-height: 1.05;
    color: #171412;
}
.variant-editorial .cv-role {
    font-size: 11.2pt;
    font-style: italic;
    color: #57534e;
    margin-top: 1mm;
}
.variant-editorial .cv-contact {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4mm 2mm;
    font-size: 8.4pt;
    color: #44403c;
    margin-top: 2mm;
    font-family: "Latin Modern Sans", "CMU Sans Serif", "Helvetica Neue",
                 "Liberation Sans", Arial, sans-serif;
    letter-spacing: 0.01em;
}
.variant-editorial .cv-contact .sep { color: #a8a29e; }
.variant-editorial .cv-photo {
    width: 22mm;
    height: 28mm;
    object-fit: cover;
    border: 0.4pt solid #d6cfc4;
    border-radius: 0.8mm;
    flex: 0 0 auto;
}
.variant-editorial .cv-section { margin-bottom: 3.8mm; }
.variant-editorial h2 {
    font-family: "Latin Modern Sans", "CMU Sans Serif", "Helvetica Neue",
                 "Liberation Sans", Arial, sans-serif;
    font-size: 9pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.17em;
    color: #7a1f2b;
    margin: 0 0 1.6mm;
    padding-bottom: 0.8mm;
    border-bottom: 0.5pt solid #d6cfc4;
}
.variant-editorial .entry { margin-bottom: 2.7mm; }
.variant-editorial .entry:last-child { margin-bottom: 0; }
.variant-editorial .entry-top { gap: 4mm; }
.variant-editorial .entry-title { font-size: 10.6pt; font-weight: 700; color: #171412; }
.variant-editorial .entry-date {
    font-size: 8.4pt;
    color: #57534e;
    white-space: nowrap;
    font-family: "Latin Modern Sans", "CMU Sans Serif", "Helvetica Neue",
                 "Liberation Sans", Arial, sans-serif;
    letter-spacing: 0.02em;
}
.variant-editorial .entry-sub { font-style: italic; color: #44403c; margin-top: 0.2mm; }
.variant-editorial .entry-desc { margin-top: 0.8mm; }
.variant-editorial .summary p { text-align: justify; hyphens: auto; }
.variant-editorial .facts { list-style: none; margin: 0; padding: 0; }
.variant-editorial .facts li { display: inline; }
.variant-editorial .facts li + li::before { content: "·"; margin: 0 1.8mm; color: #a8a29e; }
.variant-editorial .fact-name { font-weight: 600; }
.variant-editorial .fact-detail { color: #44403c; }
.variant-editorial .fact-detail::before { content: " ("; }
.variant-editorial .fact-detail::after { content: ")"; }
"""

NORDIC_CSS = """
.variant-nordic {
    font-family: "Latin Modern Sans", "CMU Sans Serif", "Inter", "Segoe UI",
                 "Helvetica Neue", "Liberation Sans", Arial, sans-serif;
    color: #111827;
    font-size: 9.4pt;
    line-height: 1.45;
    padding: 0.5mm 0 3mm;
}
.variant-nordic a, .variant-nordic a:link, .variant-nordic a:visited {
    color: #0f766e;
    text-decoration: none;
    border-bottom: 0.2mm solid rgba(15, 118, 110, 0.35);
}
.variant-nordic .cv-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 6mm;
    padding-bottom: 2.8mm;
    margin-bottom: 4mm;
    border-bottom: 1.4pt solid #0f766e;
}
.variant-nordic .cv-name {
    font-size: 22pt;
    font-weight: 800;
    letter-spacing: -0.01em;
    margin: 0;
    line-height: 1.08;
    color: #0b1220;
}
.variant-nordic .cv-role {
    font-size: 10.6pt;
    font-weight: 600;
    color: #0f766e;
    margin-top: 0.8mm;
}
.variant-nordic .cv-contact {
    display: flex;
    flex-wrap: wrap;
    gap: 0.6mm 2.2mm;
    font-size: 8.5pt;
    color: #374151;
    margin-top: 2mm;
}
.variant-nordic .cv-contact .sep { color: #9ca3af; }
.variant-nordic .cv-photo {
    width: 21mm;
    height: 27mm;
    object-fit: cover;
    border: 0.4pt solid #d1d5db;
    border-radius: 1.4mm;
    flex: 0 0 auto;
}
.variant-nordic .cv-section { margin-bottom: 3.5mm; }
.variant-nordic h2 {
    display: flex;
    align-items: center;
    gap: 2.4mm;
    font-size: 9pt;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.13em;
    color: #0f766e;
    margin: 0 0 1.6mm;
}
.variant-nordic h2::after {
    content: "";
    flex: 1;
    height: 0.4pt;
    background: #d1d5db;
}
.variant-nordic .entry { margin-bottom: 2.7mm; }
.variant-nordic .entry:last-child { margin-bottom: 0; }
.variant-nordic .entry-top { gap: 4mm; }
.variant-nordic .entry-title { font-size: 10pt; font-weight: 700; color: #111827; }
.variant-nordic .entry-date { font-size: 8.4pt; color: #6b7280; white-space: nowrap; }
.variant-nordic .entry-sub { font-size: 8.9pt; color: #374151; margin-top: 0.2mm; }
.variant-nordic .entry-sub .org { font-weight: 600; color: #1f2937; }
.variant-nordic .entry-desc { margin-top: 0.7mm; }
.variant-nordic .facts {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.9mm 6mm;
}
.variant-nordic .facts li {
    display: flex;
    justify-content: space-between;
    gap: 2mm;
    break-inside: avoid;
}
.variant-nordic .fact-name { font-weight: 600; }
.variant-nordic .fact-detail { color: #4b5563; font-size: 8.6pt; text-align: right; }
"""


# ---------------------------------------------------------------------------
# Header builders & public renderers
# ---------------------------------------------------------------------------


def _contact_line(personal, separator=" · "):
    items = _contact_items(personal)
    sep = f'<span class="sep">{separator.strip()}</span>'
    return sep.join(items)


def _document(title, css, body):
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{_escape(title)}</title>\n"
        f"<style>\n{BASE_CSS}\n{css}\n</style>\n"
        "</head>\n<body>\n"
        f"{body}\n"
        "</body>\n</html>\n"
    )


def _prepare(resume_data):
    resume = resume_data if isinstance(resume_data, dict) else {}
    sections = resume.get("sections", {})
    if not isinstance(sections, dict):
        sections = {}
    active = _active_sections(resume, sections)
    personal = _first_record(sections, "Personal Details")
    return resume, sections, active, personal


def _name_and_role(personal):
    name = _rich_inline(personal.get("Full Name")) or "Untitled Resume"
    role = _escape(_plain(personal.get("Professional Title")))
    return name, role


def render_tex(resume_data):
    """Centered, single-column LaTeX-article style resume."""
    _resume, sections, active, personal = _prepare(resume_data)
    name, role = _name_and_role(personal)
    contacts = _contact_line(personal)

    header = ['<header class="cv-header">']
    header.append(f'<h1 class="cv-name">{name}</h1>')
    if role:
        header.append(f'<div class="cv-role">{role}</div>')
    if contacts:
        header.append(f'<div class="cv-contact">{contacts}</div>')
    header.append("</header>")

    body_sections = []
    for section, records in _section_blocks(active, sections):
        html_block = _render_section(section, records)
        if html_block:
            body_sections.append(html_block)

    body = (
        '<div class="cv-page variant-tex">'
        + "".join(header)
        + "".join(body_sections)
        + "</div>"
    )
    return _document(_plain(personal.get("Full Name")) or "Resume", TEX_CSS, body)


def render_academic(resume_data):
    """Two-column academic CV with a slim sidebar."""
    _resume, sections, active, personal = _prepare(resume_data)
    name, role = _name_and_role(personal)
    contacts = _contact_line(personal, separator="")

    header = ['<header class="cv-header">']
    header.append('<div class="cv-heading">')
    header.append(f'<h1 class="cv-name">{name}</h1>')
    if role:
        header.append(f'<div class="cv-role">{role}</div>')
    header.append("</div>")
    if contacts:
        items = _contact_items(personal)
        header.append(
            '<div class="cv-contact">'
            + "".join(f"<span>{item}</span>" for item in items)
            + "</div>"
        )
    header.append("</header>")

    sidebar_blocks = []
    main_blocks = []
    for section, records in _section_blocks(active, sections):
        html_block = _render_section(section, records)
        if not html_block:
            continue
        if section in SIDEBAR_SECTIONS:
            sidebar_blocks.append(html_block)
        else:
            main_blocks.append(html_block)

    has_sidebar = bool(sidebar_blocks)
    columns = (
        f'<div class="columns{" no-sidebar" if not has_sidebar else ""}">'
    )
    if has_sidebar:
        columns += f'<aside class="side">{"".join(sidebar_blocks)}</aside>'
    columns += f'<main class="main">{"".join(main_blocks)}</main></div>'

    body = (
        '<div class="cv-page variant-academic">'
        + "".join(header)
        + columns
        + "</div>"
    )
    return _document(_plain(personal.get("Full Name")) or "Resume", ACADEMIC_CSS, body)


def render_editorial(resume_data):
    """Elegant single-column editorial / Harvard-style CV."""
    _resume, sections, active, personal = _prepare(resume_data)
    name, role = _name_and_role(personal)
    contacts = _contact_line(personal)
    photo_url = _photo_url(personal)

    header = ['<header class="cv-header">', '<div class="cv-heading">']
    header.append(f'<h1 class="cv-name">{name}</h1>')
    if role:
        header.append(f'<div class="cv-role">{role}</div>')
    if contacts:
        header.append(f'<div class="cv-contact">{contacts}</div>')
    header.append("</div>")
    if photo_url:
        header.append(
            f'<img class="cv-photo" src="{html.escape(photo_url, quote=True)}" alt="Profile photo">'
        )
    header.append("</header>")

    body_sections = []
    for section, records in _section_blocks(active, sections):
        html_block = _render_section(section, records)
        if html_block:
            body_sections.append(html_block)

    body = (
        '<div class="cv-page variant-editorial">'
        + "".join(header)
        + "".join(body_sections)
        + "</div>"
    )
    return _document(_plain(personal.get("Full Name")) or "Resume", EDITORIAL_CSS, body)


def render_nordic(resume_data):
    """Clean, ATS-friendly single-column resume with a teal accent."""
    _resume, sections, active, personal = _prepare(resume_data)
    name, role = _name_and_role(personal)
    contacts = _contact_line(personal)
    photo_url = _photo_url(personal)

    header = ['<header class="cv-header">', '<div class="cv-heading">']
    header.append(f'<h1 class="cv-name">{name}</h1>')
    if role:
        header.append(f'<div class="cv-role">{role}</div>')
    if contacts:
        header.append(f'<div class="cv-contact">{contacts}</div>')
    header.append("</div>")
    if photo_url:
        header.append(
            f'<img class="cv-photo" src="{html.escape(photo_url, quote=True)}" alt="Profile photo">'
        )
    header.append("</header>")

    body_sections = []
    for section, records in _section_blocks(active, sections):
        html_block = _render_section(section, records)
        if html_block:
            body_sections.append(html_block)

    body = (
        '<div class="cv-page variant-nordic">'
        + "".join(header)
        + "".join(body_sections)
        + "</div>"
    )
    return _document(_plain(personal.get("Full Name")) or "Resume", NORDIC_CSS, body)
