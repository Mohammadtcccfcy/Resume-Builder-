import html
import importlib.util
import json
import re
import sys
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from types import ModuleType
from urllib.parse import urlparse

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QTextDocument
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QListWidget,
    QPushButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from config import JSON_ENCODING, TEMPLATES_DIR
from html_utils import sanitize_limited_html


_LAYOUT_FILENAME = "layout.html"
_TEMPLATE_MODULE_FILENAME = "template.py"
_STYLE_FILENAME = "style.css"
_BACKGROUND_FILENAMES = (
    "background.jpg",
    "background.jpeg",
    "background.png",
    "background.webp",
)
_PLACEHOLDER_PATTERN = re.compile(
    r"{{\s*([A-Za-z_][A-Za-z0-9_]*)\s*}}"
)


def list_template_folders() -> list[Path]:
    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)

    return sorted(
        (
            path
            for path in TEMPLATES_DIR.iterdir()
            if path.is_dir()
            and (
                (path / _TEMPLATE_MODULE_FILENAME).is_file()
                or (path / _LAYOUT_FILENAME).is_file()
            )
        ),
        key=lambda path: path.name.casefold(),
    )

def list_template_files() -> list[Path]:
    return list_template_folders()


def get_template_folder(template_name: str) -> Path:
    if not isinstance(template_name, str) or not template_name.strip():
        raise ValueError("Template name cannot be empty.")

    requested_name = template_name.strip()

    for folder in list_template_folders():
        if folder.name == requested_name:
            return folder

    raise FileNotFoundError(f"Template folder not found: {requested_name}")


def read_template_file(path: str | Path) -> str:
    template_path = Path(path)

    if not template_path.is_file():
        raise FileNotFoundError(
            f"Template file does not exist: {template_path}"
        )

    return template_path.read_text(encoding=JSON_ENCODING)

def _load_template_module(template_path: Path) -> ModuleType:
    template_path = Path(template_path).resolve()

    if not template_path.is_file():
        raise FileNotFoundError(
            f"Template module does not exist: {template_path}"
        )

    module_digest = sha256(
        str(template_path).encode("utf-8")
    ).hexdigest()[:16]
    module_name = f"_resume_template_{module_digest}"

    spec = importlib.util.spec_from_file_location(
        module_name,
        template_path,
    )
    if spec is None or spec.loader is None:
        raise ImportError(
            f"Could not create an import specification for: {template_path}"
        )

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module

    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(module_name, None)
        raise

    return module


def _get_template_renderer(module: ModuleType):
    renderer = getattr(module, "render", None)

    if renderer is None:
        raise AttributeError(
            "template.py must define render(resume_data: dict) -> str."
        )

    if not callable(renderer):
        raise TypeError(
            "The render attribute in template.py must be callable."
        )

    return renderer


def _find_background_file(folder: Path) -> Path | None:
    for filename in _BACKGROUND_FILENAMES:
        candidate = folder / filename
        if candidate.is_file():
            return candidate.resolve()

    return None


def read_template_bundle(template_folder) -> dict:
    template_folder = Path(template_folder).resolve()

    if not template_folder.is_dir():
        raise FileNotFoundError(
            f"Template folder does not exist: {template_folder}"
        )

    template_path = template_folder / _TEMPLATE_MODULE_FILENAME
    layout_path = template_folder / _LAYOUT_FILENAME
    style_path = template_folder / _STYLE_FILENAME

    has_python_template = template_path.is_file()
    has_legacy_layout = layout_path.is_file()

    if not has_python_template and not has_legacy_layout:
        raise FileNotFoundError(
            "Template folder must contain template.py or layout.html: "
            f"{template_folder}"
        )

    return {
        "name": template_folder.name,
        "folder": template_folder,
        "entrypoint": (
            _TEMPLATE_MODULE_FILENAME
            if has_python_template
            else _LAYOUT_FILENAME
        ),
        "template_path": template_path if has_python_template else None,
        "layout_path": layout_path if has_legacy_layout else None,
        "style_path": style_path if style_path.is_file() else None,
        "layout_html": (
            read_template_file(layout_path)
            if has_legacy_layout
            else ""
        ),
        "style_css": (
            read_template_file(style_path)
            if style_path.is_file()
            else ""
        ),
        "background": _find_background_file(template_folder),
        "base_url": QUrl.fromLocalFile(
            str(template_folder) + "/"
        ).toString(),
    }


class _PlainTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def get_text(self):
        return "".join(self.parts).strip()


def _plain_text(value) -> str:
    parser = _PlainTextExtractor()

    try:
        parser.feed(str(value or ""))
        parser.close()
    except Exception:
        return str(value or "").strip()

    return parser.get_text()


def _first_section_record(sections: dict, section_name: str) -> dict:
    records = sections.get(section_name, [])

    if not isinstance(records, list) or not records:
        return {}

    first_record = records[0]
    return first_record if isinstance(first_record, dict) else {}


def _extract_resume_content(fallback_html: str) -> str:
    source = fallback_html if isinstance(fallback_html, str) else ""

    body_match = re.search(
        r"<body\b[^>]*>(.*?)</body\s*>",
        source,
        flags=re.IGNORECASE | re.DOTALL,
    )
    raw_body = body_match.group(1) if body_match else source

    section_matches = re.findall(
        r"(<section\b[^>]*class=[\"'][^\"']*\bsection\b[^\"']*[\"'][^>]*>.*?</section\s*>)",
        raw_body,
        flags=re.IGNORECASE | re.DOTALL,
    )

    raw_content = (
        "\n".join(section_matches).strip()
        if section_matches
        else raw_body
    )

    return sanitize_limited_html(raw_content)


def _local_file_url(path_value) -> str:
    if not path_value:
        return ""

    path = Path(str(path_value)).expanduser()

    if not path.is_file():
        return ""

    return QUrl.fromLocalFile(str(path.resolve())).toString()


def _safe_external_url(value) -> str:
    raw_value = _plain_text(value).strip()

    if not raw_value:
        return ""

    parsed = urlparse(raw_value)

    if parsed.scheme.lower() not in {"http", "https", "mailto", "tel"}:
        return ""

    if parsed.scheme.lower() in {"http", "https"} and not parsed.netloc:
        return ""

    return raw_value


def _link_html(value, label=None) -> str:
    safe_url = _safe_external_url(value)

    if not safe_url:
        return html.escape(_plain_text(label or value), quote=True)

    safe_label = html.escape(
        _plain_text(label or value),
        quote=True,
    )
    escaped_url = html.escape(safe_url, quote=True)

    return (
        f'<a href="{escaped_url}" '
        f'target="_blank" rel="noopener noreferrer">{safe_label}</a>'
    )


def _photo_html(personal: dict) -> str:
    photo_url = _local_file_url(personal.get("Photo", ""))

    if not photo_url:
        return ""

    return (
        '<img class="profile-photo" '
        f'src="{html.escape(photo_url, quote=True)}" '
        'alt="Profile photo">'
    )


def _background_values(background: Path | None) -> tuple[str, str]:
    if background is None:
        return "", ""

    background_url = QUrl.fromLocalFile(
        str(background.resolve())
    ).toString()
    escaped_url = html.escape(background_url, quote=True)

    return escaped_url, f'url("{escaped_url}")'

def _build_resume_data(resume) -> dict:
    if resume is None:
        return {}

    if not isinstance(resume, dict):
        raise TypeError(
            "Resume data passed to template.py must be a dictionary."
        )

    try:
        serialized = json.dumps(
            resume,
            ensure_ascii=False,
            allow_nan=False,
        )
        resume_data = json.loads(serialized)
    except (TypeError, ValueError) as error:
        raise TypeError(
            "Resume data must contain only JSON-safe values."
        ) from error

    if not isinstance(resume_data, dict):
        raise TypeError(
            "Serialized resume data must remain a dictionary."
        )

    return resume_data


def _resume_template_values(
    resume,
    fallback_html,
    background: Path | None = None,
) -> dict[str, str]:
    resume_data = resume if isinstance(resume, dict) else {}
    sections = resume_data.get("sections", {})

    if not isinstance(sections, dict):
        sections = {}

    personal = _first_section_record(
        sections,
        "Personal Details",
    )

    full_name = personal.get("Full Name", "") or "Untitled Resume"
    professional_title = personal.get("Professional Title", "")
    email = personal.get("Email", "")
    phone = personal.get("Phone", "")
    location = personal.get("City / Country", "")
    linkedin = personal.get("LinkedIn", "")
    github = personal.get("GitHub", "")
    website = personal.get("Personal Website", "")

    plain_fields = {
        "full_name": full_name,
        "professional_title": professional_title,
        "title": professional_title,
        "email": email,
        "phone": phone,
        "location": location,
        "linkedin": linkedin,
        "github": github,
        "website": website,
    }

    values = {
        key: html.escape(_plain_text(value), quote=True)
        for key, value in plain_fields.items()
    }

    contact_parts = [
        _plain_text(value)
        for value in (
            email,
            phone,
            location,
            linkedin,
            github,
            website,
        )
        if _plain_text(value)
    ]

    background_url, background_css = _background_values(background)

    values.update(
        {
            "contact": html.escape(
                " | ".join(contact_parts),
                quote=True,
            ),
            "photo": _photo_html(personal),
            "photo_url": html.escape(
                _local_file_url(personal.get("Photo", "")),
                quote=True,
            ),
            "email_link": _link_html(
                f"mailto:{_plain_text(email)}" if email else "",
                email,
            ),
            "phone_link": _link_html(
                f"tel:{_plain_text(phone)}" if phone else "",
                phone,
            ),
            "linkedin_link": _link_html(linkedin),
            "github_link": _link_html(github),
            "website_link": _link_html(website),
            "content": _extract_resume_content(fallback_html),
            "background": background_url,
            "background_url": background_url,
            "background_css": background_css,
        }
    )

    return values


def _replace_placeholders(
    source: str,
    values: dict[str, str],
) -> tuple[str, list[str]]:
    unresolved = set()

    def replace(match):
        key = match.group(1)

        if key not in values:
            unresolved.add(key)
            return match.group(0)

        return str(values[key])

    rendered = _PLACEHOLDER_PATTERN.sub(replace, source)
    return rendered, sorted(unresolved)


def _inject_head_content(rendered: str, content: str) -> str:
    if not content:
        return rendered

    if re.search(r"</head\s*>", rendered, flags=re.IGNORECASE):
        return re.sub(
            r"</head\s*>",
            content + "\n</head>",
            rendered,
            count=1,
            flags=re.IGNORECASE,
        )

    if re.search(r"<html\b[^>]*>", rendered, flags=re.IGNORECASE):
        return re.sub(
            r"(<html\b[^>]*>)",
            r"\1\n<head>\n" + content + "\n</head>",
            rendered,
            count=1,
            flags=re.IGNORECASE,
        )

    return content + "\n" + rendered


def _inject_base_url(rendered: str, base_url: str) -> str:
    if not base_url:
        return rendered

    if re.search(r"<base\b", rendered, flags=re.IGNORECASE):
        return rendered

    base_tag = f'<base href="{html.escape(base_url, quote=True)}">'

    if re.search(r"<head\b[^>]*>", rendered, flags=re.IGNORECASE):
        return re.sub(
            r"(<head\b[^>]*>)",
            r"\1\n" + base_tag,
            rendered,
            count=1,
            flags=re.IGNORECASE,
        )

    return _inject_head_content(rendered, base_tag)


def _inject_style(rendered: str, style_css: str) -> str:
    if not style_css.strip():
        return rendered

    style_tag = f"<style>\n{style_css}\n</style>"
    return _inject_head_content(rendered, style_tag)


def apply_template(
    template_html,
    resume,
    fallback_html,
    extra_values: dict | None = None,
):
    if not isinstance(template_html, str) or not template_html.strip():
        return (
            fallback_html,
            "The selected template is empty; default layout is used.",
        )

    if not re.search(
        r"{{\s*content\s*}}",
        template_html,
        flags=re.IGNORECASE,
    ):
        return (
            fallback_html,
            "The selected template has no {{content}} placeholder; default layout is used.",
        )

    values = _resume_template_values(resume, fallback_html)

    if isinstance(extra_values, dict):
        values.update(
            {
                str(key): str(value)
                for key, value in extra_values.items()
            }
        )

    rendered, unresolved = _replace_placeholders(
        template_html,
        values,
    )

    warning = ""

    if unresolved:
        warning = (
            "Unknown placeholders were left unchanged: "
            + ", ".join(unresolved)
        )

    return rendered, warning

def _render_python_template(
    template_path: Path,
    resume,
) -> str:
    module = _load_template_module(template_path)
    renderer = _get_template_renderer(module)
    resume_data = _build_resume_data(resume)

    try:
        rendered = renderer(resume_data)
    except Exception as error:
        raise RuntimeError(
            f"Template render failed: {template_path}"
        ) from error

    if not isinstance(rendered, str):
        raise TypeError(
            "render(resume_data) must return a string."
        )

    if not rendered.strip():
        raise ValueError(
            "render(resume_data) returned empty HTML."
        )

    return rendered


def apply_template_bundle(
    template_folder,
    resume,
    fallback_html,
):
    bundle = read_template_bundle(template_folder)
    template_path = bundle["template_path"]

    if template_path is not None:
        try:
            rendered = _render_python_template(
                template_path,
                resume,
            )
            rendered = _inject_base_url(
                rendered,
                bundle["base_url"],
            )
            rendered = _inject_style(
                rendered,
                bundle["style_css"],
            )
            return rendered, ""
        except (
            AttributeError,
            ImportError,
            OSError,
            RuntimeError,
            TypeError,
            ValueError,
        ) as error:
            if not bundle["layout_html"]:
                return (
                    fallback_html,
                    "Python template could not be rendered. "
                    f"Default layout was used. Reason: {error}",
                )

            python_warning = (
                "Python template could not be rendered. "
                "The legacy layout.html fallback was used. "
                f"Reason: {error}"
            )
        else:
            python_warning = ""
    else:
        python_warning = ""

    layout_html = bundle["layout_html"]

    if not layout_html.strip():
        return (
            fallback_html,
            "Template layout is empty. Default layout was used.",
        )

    if not re.search(
        r"{{\s*content\s*}}",
        layout_html,
        flags=re.IGNORECASE,
    ):
        return (
            fallback_html,
            "Template layout does not contain {{content}}. "
            "Default layout was used.",
        )

    background_url, background_css = _background_values(
        bundle["background"]
    )
    values = _resume_template_values(
        resume,
        fallback_html,
        bundle["background"],
    )
    values.update(
        {
            "template_name": html.escape(
                str(bundle["name"]),
                quote=True,
            ),
            "template_folder": html.escape(
                str(bundle["folder"]),
                quote=True,
            ),
            "template_base_url": html.escape(
                str(bundle["base_url"]),
                quote=True,
            ),
            "background": background_url,
            "background_url": background_url,
            "background_css": background_css,
        }
    )

    rendered, unresolved = _replace_placeholders(
        layout_html,
        values,
    )
    rendered = _inject_base_url(
        rendered,
        bundle["base_url"],
    )
    rendered = _inject_style(
        rendered,
        bundle["style_css"],
    )

    warnings = []

    if python_warning:
        warnings.append(python_warning)

    if unresolved:
        warnings.append(
            "Unresolved template placeholders: "
            + ", ".join(unresolved)
        )

    return rendered, " ".join(warnings)



def render_template(
    template_name,
    resume,
    fallback_html,
):
    if not template_name:
        return fallback_html, ""

    folder = get_template_folder(str(template_name))
    return apply_template_bundle(
        folder,
        resume,
        fallback_html,
    )


class TemplateDialog(QDialog):
    DEFAULT_ITEM = "Default layout"

    def __init__(self, resume, fallback_html, parent=None):
        super().__init__(parent)

        self.resume = resume
        self.fallback_html = fallback_html
        self.template_paths = {}
        self._document = QTextDocument()
        self._selected_html = fallback_html
        self._selected_template_folder = None

        self.setWindowTitle("Choose Resume Template")
        self.resize(1000, 700)

        root = QVBoxLayout(self)
        splitter = QSplitter(Qt.Horizontal)
        root.addWidget(splitter, 1)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.addWidget(QLabel("Templates"))

        self.template_list = QListWidget()
        self.template_list.addItem(self.DEFAULT_ITEM)
        left_layout.addWidget(self.template_list, 1)

        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self.reload_templates)
        left_layout.addWidget(refresh_button)

        splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.addWidget(QLabel("Preview"))

        self.preview = QTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setDocument(self._document)
        right_layout.addWidget(self.preview, 1)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("color: #a33;")
        right_layout.addWidget(self.status_label)

        splitter.addWidget(right)
        splitter.setSizes([260, 740])

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        self.template_list.currentRowChanged.connect(
            self.update_preview
        )

        self.reload_templates()

    def reload_templates(self):
        current_item = self.template_list.currentItem()
        selected_name = (
            current_item.text()
            if current_item
            else self.DEFAULT_ITEM
        )

        self.template_list.blockSignals(True)
        self.template_list.clear()
        self.template_paths.clear()
        self.template_list.addItem(self.DEFAULT_ITEM)

        for folder in list_template_folders():
            self.template_paths[folder.name] = folder
            self.template_list.addItem(folder.name)

        matches = self.template_list.findItems(
            selected_name,
            Qt.MatchExactly,
        )
        selected_item = (
            matches[0]
            if matches
            else self.template_list.item(0)
        )
        self.template_list.setCurrentItem(selected_item)
        self.template_list.blockSignals(False)

        self.update_preview()

    def update_preview(self, *_args):
        item = self.template_list.currentItem()
        name = item.text() if item else self.DEFAULT_ITEM

        warning = ""
        rendered = self.fallback_html
        selected_folder = None

        if name != self.DEFAULT_ITEM:
            try:
                selected_folder = self.template_paths[name]
                rendered, warning = apply_template_bundle(
                    selected_folder,
                    self.resume,
                    self.fallback_html,
                )
            except (
                AttributeError,
                ImportError,
                KeyError,
                OSError,
                RuntimeError,
                TypeError,
                UnicodeError,
                ValueError,
            ) as error:
                warning = f"{exc} Default layout is used."
                rendered = self.fallback_html
                selected_folder = None

        self._selected_html = rendered
        self._selected_template_folder = selected_folder
        self._document.setBaseUrl(
            QUrl.fromLocalFile(
                str(selected_folder.resolve()) + "/"
            )
            if selected_folder
            else QUrl()
        )
        self._document.setHtml(rendered)
        self.status_label.setText(warning)

    def selected_document(self):
        return self._document

    def selected_html(self):
        return self._selected_html

    def selected_template_folder(self):
        return self._selected_template_folder

    def selected_template_name(self):
        if self._selected_template_folder is None:
            return ""

        return self._selected_template_folder.name
