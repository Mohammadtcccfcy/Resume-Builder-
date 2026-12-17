import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from config import ALL_SECTIONS, SECTION_FIELDS


class ResumeImportError(Exception):
    pass


SECTION_ALIASES = {
    "Professional Summary": (
        "professional summary", "summary", "profile", "professional profile",
        "career profile", "about me", "personal profile", "executive summary",
        "خلاصه حرفه ای", "خلاصه حرفه‌ای", "خلاصه", "درباره من", "پروفایل",
    ),
    "Experiences": (
        "experience", "experiences", "work experience", "professional experience",
        "employment", "employment history", "work history", "career history",
        "سوابق کاری", "سابقه کاری", "تجربیات", "تجربه کاری", "تجارب کاری",
    ),
    "Skills": (
        "skills", "professional skills", "technical skills", "core skills",
        "core competencies", "competencies", "expertise", "مهارت ها", "مهارت‌ها", "مهارت",
    ),
    "Courses": (
        "courses", "training", "training courses", "certifications", "certificates",
        "licenses and certifications", "دوره ها", "دوره‌ها", "دوره های آموزشی", "گواهینامه ها",
    ),
    "Education": (
        "education", "academic background", "academic qualifications", "qualifications",
        "educational background", "تحصیلات", "سوابق تحصیلی", "مدارک تحصیلی",
    ),
    "Languages": (
        "languages", "language skills", "زبان ها", "زبان‌ها", "مهارت های زبانی",
    ),
    "Projects": (
        "projects", "selected projects", "personal projects", "academic projects",
        "پروژه ها", "پروژه‌ها", "پروژه های منتخب",
    ),
    "Interests": (
        "interests", "hobbies", "hobbies and interests", "علایق", "علاقه مندی ها", "سرگرمی ها",
    ),
    "Additional Information": (
        "additional information", "other information", "additional details", "miscellaneous",
        "اطلاعات تکمیلی", "سایر اطلاعات", "اطلاعات اضافی",
    ),
    "Activities": (
        "activities", "volunteer experience", "volunteering", "extracurricular activities",
        "فعالیت ها", "فعالیت‌ها", "فعالیت های داوطلبانه",
    ),
    "Achievements": (
        "achievements", "awards", "honors", "awards and honors", "accomplishments",
        "افتخارات", "دستاوردها", "جوایز",
    ),
    "Objectives": (
        "objective", "objectives", "career objective", "professional objective", "goal",
        "اهداف", "هدف شغلی", "اهداف شغلی",
    ),
    "References": (
        "references", "professional references", "referees", "معرف ها", "معرف‌ها", "مراجع",
    ),
}

DATE_PATTERN = re.compile(
    r"(?i)\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)?"
    r"\s*(?:19|20)\d{2}\b|\b(?:19|20)\d{2}\b|"
    r"(?:13|14)\d{2}(?:[/.-](?:0?[1-9]|1[0-2]))?(?:[/.-](?:0?[1-9]|[12]\d|3[01]))?"
)
EMAIL_PATTERN = re.compile(r"(?i)(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
URL_PATTERN = re.compile(r"(?i)\b(?:https?://|www\.)[^\s<>]+|\b(?:linkedin\.com|github\.com)/[^\s<>]+")
PHONE_PATTERN = re.compile(r"(?<!\w)(?:\+?\d[\d ()-]{6,}\d)(?!\w)")
BULLET_PATTERN = re.compile(r"^\s*(?:[•●▪◦■□◆◇*+]|[-–—])\s+")
PAGE_NUMBER_PATTERN = re.compile(r"^\s*(?:page\s+)?\d+(?:\s+(?:of|/)\s*\d+)?\s*$", re.I)


def _normalized_label(value: str) -> str:
    value = value.replace("\u200c", " ").replace("&", " and ")
    value = re.sub(r"[\s_:|/\-]+", " ", value.casefold()).strip()
    return re.sub(r"\s+", " ", value)


HEADING_MAP = {
    _normalized_label(alias): section
    for section, aliases in SECTION_ALIASES.items()
    for alias in aliases
}


def _clean_line(value: str) -> str:
    value = value.replace("\u00a0", " ").replace("\u200e", "").replace("\u200f", "")
    return re.sub(r"[ \t]+", " ", value).strip()


def _clean_text(value: str) -> str:
    lines = [_clean_line(line) for line in value.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    result = []
    previous_blank = True
    for line in lines:
        if PAGE_NUMBER_PATTERN.fullmatch(line):
            continue
        if not line:
            if not previous_blank:
                result.append("")
            previous_blank = True
            continue
        result.append(line)
        previous_blank = False
    while result and not result[-1]:
        result.pop()
    return "\n".join(result)


def _extract_pdf_text(path: Path) -> str:
    try:
        import pymupdf as fitz
    except ImportError as exc:
        raise ResumeImportError("PyMuPDF is required to import PDF files. Install it with: pip install pymupdf") from exc
    try:
        document = fitz.open(str(path))
    except Exception as exc:
        raise ResumeImportError(f"Unable to open PDF: {exc}") from exc
    try:
        if document.needs_pass:
            raise ResumeImportError("Password-protected PDF files are not supported.")
        pages = [page.get_text("text", sort=True) for page in document]
    finally:
        document.close()
    text = _clean_text("\n\n".join(pages))
    if not text:
        raise ResumeImportError("No selectable text was found in the PDF. OCR is required for scanned files.")
    return text


def _extract_docx_text(path: Path) -> str:
    try:
        from docx import Document
    except ImportError as exc:
        raise ResumeImportError("python-docx is required to import DOCX files. Install it with: pip install python-docx") from exc
    try:
        document = Document(str(path))
    except Exception as exc:
        raise ResumeImportError(f"Unable to open DOCX: {exc}") from exc
    blocks = []
    for paragraph in document.paragraphs:
        text = _clean_line(paragraph.text)
        if text:
            blocks.append(text)
    for table in document.tables:
        for row in table.rows:
            cells = [_clean_line(cell.text) for cell in row.cells]
            cells = [cell for cell in cells if cell]
            if cells:
                blocks.append(" | ".join(cells))
    text = _clean_text("\n".join(blocks))
    if not text:
        raise ResumeImportError("No text was found in the DOCX file.")
    return text


def _extract_txt_text(path: Path) -> str:
    data = path.read_bytes()
    content = None
    for encoding in ("utf-8-sig", "utf-16", "latin-1"):
        try:
            content = data.decode(encoding)
            break
        except UnicodeError:
            continue
    if content is None:
        raise ResumeImportError("Unable to read the text file.")
    text = _clean_text(content.replace("\r\n", "\n").replace("\r", "\n"))
    if not text:
        raise ResumeImportError("No text was found in the TXT file.")
    return text


def extract_text(source_path: str | Path) -> str:
    path = Path(source_path).expanduser().resolve()
    if not path.is_file():
        raise ResumeImportError("The selected file does not exist.")
    suffix = path.suffix.casefold()
    if suffix == ".pdf":
        return _extract_pdf_text(path)
    if suffix == ".docx":
        return _extract_docx_text(path)
    if suffix == ".txt":
        return _extract_txt_text(path)
    raise ResumeImportError("Unsupported file type. Select a PDF, DOCX or TXT file.")


def _heading_section(line: str) -> str | None:
    candidate = BULLET_PATTERN.sub("", line).strip().strip(":：|-–—")
    normalized = _normalized_label(candidate)
    if normalized in HEADING_MAP:
        return HEADING_MAP[normalized]
    if len(candidate) <= 55:
        for alias, section in HEADING_MAP.items():
            if normalized.startswith(alias + " ") and len(normalized) <= len(alias) + 3:
                return section
    return None


def _split_sections(text: str) -> tuple[list[str], dict[str, list[str]]]:
    preamble = []
    sections: dict[str, list[str]] = {}
    current = None
    for raw_line in text.splitlines():
        line = _clean_line(raw_line)
        if not line:
            target = preamble if current is None else sections[current]
            if target and target[-1] != "":
                target.append("")
            continue
        heading = _heading_section(line)
        if heading:
            current = heading
            sections.setdefault(heading, [])
            continue
        if current is None:
            preamble.append(line)
        else:
            sections[current].append(line)
    return preamble, sections


def _first_match(pattern: re.Pattern[str], text: str) -> str:
    match = pattern.search(text)
    return match.group(0).strip(" ,;|.") if match else ""


def _extract_personal_details(lines: list[str], full_text: str) -> dict[str, str]:
    record = {field: "" for field, _ in SECTION_FIELDS["Personal Details"]}
    record["Photo"] = ""
    record["Email"] = _first_match(EMAIL_PATTERN, full_text)
    record["Phone"] = _first_match(PHONE_PATTERN, full_text)
    urls = URL_PATTERN.findall(full_text)
    for url in urls:
        normalized = url if re.match(r"(?i)^https?://", url) else f"https://{url.lstrip('/')}"
        lowered = normalized.casefold()
        if "linkedin.com" in lowered and not record["LinkedIn"]:
            record["LinkedIn"] = normalized.rstrip(".,;)")
        elif "github.com" in lowered and not record["GitHub"]:
            record["GitHub"] = normalized.rstrip(".,;)")
        elif not record["Personal Website"]:
            record["Personal Website"] = normalized.rstrip(".,;)")
    candidates = []
    for line in lines[:12]:
        if not line or _heading_section(line):
            continue
        if EMAIL_PATTERN.search(line) or URL_PATTERN.search(line) or PHONE_PATTERN.search(line):
            continue
        if len(line) > 90 or len(line.split()) > 10:
            continue
        candidates.append(line.strip(" |,;"))
    if candidates:
        record["Full Name"] = candidates[0]
    if len(candidates) > 1:
        record["Professional Title"] = candidates[1]
    for line in lines[:15]:
        lowered = _normalized_label(line)
        if lowered.startswith(("location ", "address ", "city ", "آدرس ", "شهر ")):
            value = re.split(r"[:|]", line, maxsplit=1)
            record["City / Country"] = value[-1].strip()
            break
    return record


def _split_entries(lines: list[str]) -> list[list[str]]:
    cleaned = [line for line in lines if line is not None]
    groups = []
    current = []
    for line in cleaned:
        if not line:
            if current:
                groups.append(current)
                current = []
            continue
        current.append(BULLET_PATTERN.sub("", line).strip())
    if current:
        groups.append(current)
    return groups


def _date_values(text: str) -> list[str]:
    values = []
    for match in DATE_PATTERN.finditer(text):
        value = _clean_line(match.group(0))
        if value and value not in values:
            values.append(value)
    if re.search(r"(?i)\b(?:present|current|now)\b|تاکنون|اکنون", text):
        values.append("Present")
    return values


def _description(lines: list[str], skip: int = 0) -> str:
    return "\n".join(line for line in lines[skip:] if line).strip()


def _is_date_only(line: str) -> bool:
    if not line:
        return False
    remainder = DATE_PATTERN.sub("", line)
    remainder = re.sub(r"(?i)\b(?:present|current|now)\b", "", remainder)
    remainder = re.sub(r"[\s|,;:/–—()\[\]-]+", "", remainder)
    return not remainder and bool(
        DATE_PATTERN.search(line)
        or re.search(r"(?i)\b(?:present|current|now)\b", line)
    )


def _content_lines(lines: list[str], skip: int = 0) -> str:
    return "\n".join(
        line
        for line in lines[skip:]
        if line and not _is_date_only(line)
    ).strip()


def _parse_experiences(lines: list[str]) -> list[dict[str, str]]:
    records = []
    for group in _split_entries(lines):
        record = {field: "" for field, _ in SECTION_FIELDS["Experiences"]}
        header = group[0] if group else ""
        parts = [part.strip() for part in re.split(r"\s*[|]\s*|\s+[–—]\s+|\s+at\s+|\s+@\s+", header, maxsplit=2) if part.strip()]
        record["Job Title"] = parts[0] if parts else header
        if len(parts) > 1:
            record["Company / Organization"] = parts[1]
        consumed = 1
        if (
            not record["Company / Organization"]
            and len(group) > 1
            and group[1]
            and not _is_date_only(group[1])
            and len(group[1]) <= 70
            and not group[1].endswith(".")
        ):
            record["Company / Organization"] = group[1]
            consumed = 2
        dates = _date_values(" ".join(group))
        if dates:
            record["Start Date"] = dates[0]
        if len(dates) > 1:
            record["End Date"] = dates[-1]
        record["Description and Achievements"] = _content_lines(group, consumed)
        records.append(record)
    return records


def _parse_education(lines: list[str]) -> list[dict[str, str]]:
    records = []
    for group in _split_entries(lines):
        record = {field: "" for field, _ in SECTION_FIELDS["Education"]}
        parts = [part.strip() for part in re.split(r"\s*[|]\s*|\s+[–—]\s+|\s*,\s*", group[0], maxsplit=2) if part.strip()]
        record["Degree"] = parts[0] if parts else group[0]
        if len(parts) > 1:
            record["Field of Study"] = parts[1]
        consumed = 1
        if len(group) > 1:
            if not _is_date_only(group[1]):
                record["University / Institute"] = group[1]
            consumed = 2
        dates = _date_values(" ".join(group))
        if dates:
            record["Start Date"] = dates[0]
        if len(dates) > 1:
            record["End Date"] = dates[-1]
        record["Thesis / Description"] = _content_lines(group, consumed)
        records.append(record)
    return records


def _parse_list_section(section: str, lines: list[str]) -> list[dict[str, str]]:
    fields = [field for field, _ in SECTION_FIELDS[section]]
    primary = fields[0]
    description_field = next((field for field, kind in SECTION_FIELDS[section] if kind == "text"), "")
    items = []
    for group in _split_entries(lines):
        expanded = group
        if len(group) == 1 and section in {"Skills", "Languages", "Interests"}:
            expanded = [part.strip() for part in re.split(r"[,;|•]", group[0]) if part.strip()]
        for index, item in enumerate(expanded):
            record = {field: "" for field in fields}
            parts = [part.strip() for part in re.split(r"\s*[|:]\s*|\s+[–—]\s+", item, maxsplit=2) if part.strip()]
            record[primary] = parts[0] if parts else item
            if len(parts) > 1 and len(fields) > 1:
                record[fields[1]] = parts[1]
            if description_field and len(parts) > 2:
                record[description_field] = parts[2]
            if len(group) > 1 and index == 0 and description_field and not record[description_field]:
                record[description_field] = _description(group, 1)
            items.append(record)
        if items and len(group) > 1:
            continue
    return items


def _parse_generic_section(section: str, lines: list[str]) -> list[dict[str, str]]:
    fields = [field for field, _ in SECTION_FIELDS[section]]
    text_field = next((field for field, kind in SECTION_FIELDS[section] if kind == "text"), "")
    records = []
    for group in _split_entries(lines):
        record = {field: "" for field in fields}
        if group:
            record[fields[0]] = group[0]
        dates = _date_values(" ".join(group))
        date_fields = [field for field in fields if "Date" in field]
        if dates and date_fields:
            record[date_fields[0]] = dates[0]
        if len(dates) > 1 and len(date_fields) > 1:
            record[date_fields[1]] = dates[-1]
        if text_field:
            record[text_field] = _description(group, 1)
        records.append(record)
    return records


def _empty_sections() -> dict[str, list[dict[str, str]]]:
    sections = {
        section: [{field: "" for field, _ in fields}]
        for section, fields in SECTION_FIELDS.items()
    }
    sections["Personal Details"][0]["Photo"] = ""
    sections["Professional Summary"] = [{"Summary": ""}]
    sections["Signature"] = [{"image": ""}]
    return sections


def parse_resume_text(text: str, source_name: str = "") -> dict[str, Any]:
    text = _clean_text(text)
    if not text:
        raise ResumeImportError("The document contains no readable text.")
    preamble, detected = _split_sections(text)
    sections = _empty_sections()
    sections["Personal Details"] = [_extract_personal_details(preamble, text)]
    if "Professional Summary" in detected:
        summary = _description(detected["Professional Summary"])
    else:
        summary_lines = [line for line in preamble[2:] if line and not EMAIL_PATTERN.search(line) and not PHONE_PATTERN.search(line) and not URL_PATTERN.search(line)]
        summary = "\n".join(summary_lines[:4]).strip() if summary_lines else ""
    sections["Professional Summary"] = [{"Summary": summary}]
    parsers = {
        "Experiences": _parse_experiences,
        "Education": _parse_education,
    }
    list_sections = {"Skills", "Languages", "Interests"}
    for section, lines in detected.items():
        if section == "Professional Summary" or section not in SECTION_FIELDS:
            continue
        if section in parsers:
            records = parsers[section](lines)
        elif section in list_sections:
            records = _parse_list_section(section, lines)
        else:
            records = _parse_generic_section(section, lines)
        if records:
            sections[section] = records
    detected_content = [section for section in ALL_SECTIONS if section in detected and section not in {"Professional Summary", "Signature"}]
    active_sections = ["Personal Details", "Professional Summary"]
    active_sections.extend(section for section in detected_content if section not in active_sections)
    for default in ("Experiences", "Education", "Skills"):
        if default not in active_sections:
            active_sections.append(default)
    if "Signature" not in active_sections:
        active_sections.append("Signature")
    now = datetime.now().isoformat(timespec="seconds")
    return {
        "id": str(uuid.uuid4()),
        "created_at": now,
        "updated_at": now,
        "template_name": "",
        "active_sections": active_sections,
        "sections": sections,
        "import_source": source_name,
    }


def import_resume(source_path: str | Path) -> dict[str, Any]:
    path = Path(source_path).expanduser().resolve()
    return parse_resume_text(extract_text(path), path.name)
