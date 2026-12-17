<p align="center">
  <img src="docs/banner.svg" alt="Resume Builder — Craft a resume that gets you noticed." width="100%">
</p>

<p align="center">
  <a href="#screenshots">Screenshots</a> ·
  <a href="#features">Features</a> ·
  <a href="#built-in-templates">Templates</a> ·
  <a href="#installation">Installation</a> ·
  <a href="#usage">Usage</a> ·
  <a href="#project-structure">Project structure</a> ·
  <a href="#custom-templates">Custom templates</a> ·
  <a href="#troubleshooting">Troubleshooting</a> ·
  <a href="#شروع-سریع-فارسی">فارسی</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/PySide6-Qt%206-41CD52?logo=qt&logoColor=white" alt="PySide6 / Qt 6">
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-6C4CF5" alt="Windows, macOS, Linux">
  <img src="https://img.shields.io/badge/License-GPL--3.0-blue.svg" alt="License: GPL-3.0">
</p>

<p align="center">
  <b>Resume Builder</b> is a clean, friendly and completely offline desktop app for building,
  importing and exporting professional resumes — built with Python and PySide6 (Qt 6).
</p>

---

## Screenshots

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screenshots/main-page.png" alt="Dashboard with resume cards, search and sort" width="420"><br>
      <sub><b>Your resumes</b> — search, sort, open, duplicate or export</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screenshots/editor.png" alt="Resume editor with completeness meter, next step and section tiles" width="420"><br>
      <sub><b>Editor</b> — completeness meter, smart next step and section tiles</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screenshots/section-dialog.png" alt="Experience section editor dialog" width="420"><br>
      <sub><b>Section editor</b> — focused cards for every entry</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screenshots/add-sections.png" alt="Add sections dialog" width="420"><br>
      <sub><b>Add sections</b> — pick what belongs in your resume</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/screenshots/manage-sections.png" alt="Manage sections dialog" width="420"><br>
      <sub><b>Manage sections</b> — reorder or hide sections</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/screenshots/template-dialog.png" alt="Template preview dialog with collection filter, zoom and LaTeX Classic layout" width="420"><br>
      <sub><b>Preview &amp; export</b> — filter layouts, zoom and export a print-ready PDF</sub>
    </td>
  </tr>
</table>

---

## Features

### Friendly resume dashboard
- **All your resumes in one place** with an initials avatar, job title, last-edited time and the saved template badge.
- **Instant search** by name, job title or email.
- **Sort dropdown** — recently edited, oldest first, name A–Z or by template.
- **Handy `⋯` menu on every card** — open, preview & export, duplicate (creates a `(copy)` with a fresh ID) or delete with a named confirmation.
- **Friendly empty state** with *Create resume* and *Import a file* shortcuts.

### Structured resume editor
- **15 resume sections** — Personal Details, Professional Summary, Experiences, Skills, Courses, Education, Languages, Projects, Interests, Additional Information, Activities, Achievements, Objectives, References and Signature.
- **Completeness meter** with a **smart next step**: it points at the first empty section (*Next: Signature →*) or invites you to preview once everything is filled.
- **Responsive section tiles** (2 or 3 columns depending on window width) with entry counts and a green check when a section is complete.
- **Manage ▾ dropdown** and an **Add section** tile — show or hide optional sections and reorder them with ↑ / ↓. Professional Summary and Signature are always included.
- **Focused entry cards** with reorder controls and *Add entry* support.
- **Rich-text fields** with safe HTML sanitization and right-click links (add, edit or remove).
- **Profile photo** picker with automatic centre-crop to a 3:4 portrait.
- **Signature** pad — draw with the mouse or upload an image.
- **Autosave on navigation**, an explicit **Save** button with a subtle toast confirmation and a **`⋯` actions menu** in the header.

### Import existing resumes
- Import **PDF** (selectable text via PyMuPDF), **DOCX** (via python-docx) or **TXT** files.
- Detects **English and Persian** section headings and maps them to the right fields.
- Splits entries for experience, education, skills, languages and more, then opens the result in the editor for review.

### Templates & PDF export
- **Eight built-in templates** in two collections — 4 colorful *Designed* layouts and 4 formal, print-first *LaTeX-style* layouts — plus the clean *Default layout* (9 layouts total).
- **Collection filter & zoom dropdown** in the Preview dialog (All layouts / Designed / Formal, and Fit width / 75% / 100% / 125% / 150%).
- **Live preview** rendered with Qt WebEngine.
- **Print-ready A4 PDF export** with embedded photos, signatures and vector-crisp text.
- Choose a layout once and it is remembered for that resume.
- **Refresh templates** without restarting the app.

### Private by design
- Everything runs **locally** — no accounts, no cloud, no telemetry.
- Resumes are stored as readable JSON, so you can back them up or sync the folder yourself.

---

## Built-in templates

| # | Name | Collection | Folder | Style |
| :-: | --- | --- | :-: | --- |
| — | **Default layout** | Built-in | — | Clean, neutral fallback that always works |
| 1 | **Midnight Gold** | Designed | `templates/1/` | Dark navy sidebar with warm gold accents (classic HTML/CSS layout) |
| 2 | **Emerald** | Designed | `templates/2/` | Modern green two-column layout with a tinted header band |
| 3 | **Graphite** | Designed | `templates/3/` | Minimal, print-friendly monochrome design |
| 4 | **Heritage** | Designed | `templates/4/` | Deep navy, gold and green with ornamental SVG assets |
| 5 | **LaTeX Classic** | Formal | `templates/5/` | Centered single-column Computer Modern serif with thin rules — the classic LaTeX article look |
| 6 | **Scholar** | Formal | `templates/6/` | Two-column academic CV with a slim sidebar for education, skills, languages & references |
| 7 | **Editorial** | Formal | `templates/7/` | Elegant Harvard-style serif with burgundy accents and room for a photo |
| 8 | **Nordic** | Formal | `templates/8/` | ATS-friendly single-column sans with a calm teal accent and two-column skill grid |

### Designed collection

<table>
  <tr>
    <td align="center" width="25%">
      <img src="docs/screenshots/template-midnight-gold.png" alt="Midnight Gold template preview" width="220"><br>
      <sub><b>Midnight Gold</b></sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/screenshots/template-emerald.png" alt="Emerald template preview" width="220"><br>
      <sub><b>Emerald</b></sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/screenshots/template-graphite.png" alt="Graphite template preview" width="220"><br>
      <sub><b>Graphite</b></sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/screenshots/template-heritage.png" alt="Heritage template preview" width="220"><br>
      <sub><b>Heritage</b></sub>
    </td>
  </tr>
</table>

### Formal collection (LaTeX-style)

<table>
  <tr>
    <td align="center" width="25%">
      <img src="docs/screenshots/template-latex-classic.png" alt="LaTeX Classic template preview" width="220"><br>
      <sub><b>LaTeX Classic</b></sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/screenshots/template-scholar.png" alt="Scholar template preview" width="220"><br>
      <sub><b>Scholar</b></sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/screenshots/template-editorial.png" alt="Editorial template preview" width="220"><br>
      <sub><b>Editorial</b></sub>
    </td>
    <td align="center" width="25%">
      <img src="docs/screenshots/template-nordic.png" alt="Nordic template preview" width="220"><br>
      <sub><b>Nordic</b></sub>
    </td>
  </tr>
</table>

> All previews above were rendered from the same sample resume using the built-in PDF export pipeline.

---

## Installation

### Prerequisites
- **Python 3.10 or newer**
- A desktop environment with OpenGL support (Qt WebEngine is used for template previews and PDF export)
- On Linux: the usual Qt/XCB runtime libraries (see [Troubleshooting](#troubleshooting))

### Steps

```bash
git clone git@github.com:hesamkharazmi/Resume-Builder-.git
cd Resume-Builder-

python -m venv .venv

# Linux / macOS
source .venv/bin/activate
# Windows (PowerShell)
# .venv\Scripts\Activate.ps1

pip install -r requirements.txt
python main.py
```

### Dependencies

| Package | Purpose |
| --- | --- |
| `PySide6>=6.6` | Qt 6 widgets, WebEngine preview and PDF printing |
| `pymupdf>=1.24` | Text extraction for PDF import |
| `python-docx>=1.1` | Text extraction for DOCX import |

> TXT import has no extra dependencies.

---

## Usage

1. **Create a resume** with **＋ New resume** on the dashboard (`Ctrl+N`), or **Import** an existing PDF, DOCX or TXT file (`Ctrl+I`).
2. **Fill in your details.** The editor always starts with *Personal Details*, *Professional Summary* and *Signature*; open any tile to edit its entries in a focused dialog and press **Done** (or `Ctrl+S`) to save. The completeness card always suggests the next empty section.
3. **Organise sections** from the **Manage ▾** menu or the **Add section** tile — reorder with ↑ / ↓ or hide optional sections.
4. **Preview and export.** Press **Preview** (`Ctrl+P`), filter by collection, zoom if needed, pick a layout (for example *LaTeX Classic* or *Scholar*) and click **Export PDF** — or double-click a layout to export right away.
5. **Stay organised.** Search and sort your dashboard, duplicate a resume to tailor it for a new role, or keep everything backed up by copying the `resume_data/` folder.

### Keyboard shortcuts

| Shortcut | Where | Action |
| --- | --- | --- |
| `Ctrl+N` | Dashboard | New resume |
| `Ctrl+I` | Dashboard | Import a resume |
| `Ctrl+S` | Editor | Save current resume |
| `Ctrl+P` | Editor | Preview templates & export PDF |
| `Esc` | Editor | Save and go back to dashboard |
| `Ctrl+S` | Section editor | Save section and close |
| `Esc` | Section editor | Save section and close |
| Right-click | Text fields | Add, edit or remove a link |

---

## Project structure

```text
Resume-Builder-/
├── main.py                 # Application window, default HTML layout and PDF export pipeline
├── pages.py                # Dashboard (MainPage) and editor (EditorPage)
├── dialogs.py              # Section, Add sections, Manage sections and Template dialogs
├── widgets.py              # Reusable UI: OutlinedInput, EntryCard, SectionTile, Toast, Photo/Signature widgets
├── theme.py                # Design tokens, global stylesheet, font fallback and generated app icon
├── config.py               # Paths, section definitions, placeholders, template names & collections
├── storage.py              # JSON persistence in resume_data/
├── template_engine.py      # Template discovery, rendering and asset URL injection
├── resume_template_kit.py  # Shared print-first renderers for the formal (LaTeX-style) templates
├── resume_importer.py      # PDF / DOCX / TXT text extraction and resume parsing
├── html_utils.py           # Rich-text sanitization, link helpers and plain-text extraction
├── assets/                 # SVG assets used by the stylesheet (check mark, chevron)
├── templates/              # Built-in templates (folders 1–8; add your own here)
│   ├── 1/                  # Midnight Gold (layout.html + style.css)
│   ├── 2/                  # Emerald (template.py)
│   ├── 3/                  # Graphite (template.py)
│   ├── 4/                  # Heritage (template.py + assets/)
│   └── 5/ … 8/             # LaTeX Classic, Scholar, Editorial, Nordic (thin wrappers)
├── docs/
│   ├── banner.svg
│   └── screenshots/        # README screenshots
├── requirements.txt
├── LICENSE
└── README.md

resume_data/                # Created automatically on first run (git-ignored)
├── resumes.json
├── photos/
└── signatures/
```

---

## Data & privacy

- All data is stored **locally** in `resume_data/` next to the app:
  - `resumes.json` — resumes and their sections
  - `photos/` — cropped profile photos
  - `signatures/` — saved signatures
- Nothing is uploaded anywhere; the app makes **no network requests**.
- To back up or migrate your resumes, copy the whole `resume_data/` folder.
- Imported files are read locally; the original file is never modified.

---

## Custom templates

Templates are discovered automatically from any folder inside `templates/` that contains either `template.py` or `layout.html`.

### Option A — Python template (recommended)

Create `templates/9/template.py` with a `render(resume_data)` function that returns a complete HTML document:

```python
import html


def render(resume_data):
    sections = resume_data.get("sections", {})
    personal_list = sections.get("Personal Details") or [{}]
    personal = personal_list[0] if isinstance(personal_list[0], dict) else {}
    name = html.escape(str(personal.get("Full Name") or "Untitled Resume"))

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>{name} — Resume</title>
  <style>
    @page {{ size: A4 portrait; margin: 0; }}
    body {{ font-family: "Latin Modern Roman", Georgia, serif;
           width: 190mm; min-height: 277mm; margin: 0 auto; padding: 0; }}
  </style>
</head>
<body>
  <h1>{name}</h1>
  <!-- render the rest of resume_data["sections"] here -->
</body>
</html>
"""


# Optional: import shared helpers from the built-in formal templates
# from resume_template_kit import render_tex
```

- `resume_data` is a deep-copied, JSON-safe dictionary with `sections`, `active_sections`, `template_name` and metadata.
- Optional `style.css` in the same folder is injected into `<head>` automatically.
- A `<base>` tag is added so relative asset paths (for example `assets/logo.svg`) resolve from the template folder.
- Built-in formal templates (`templates/5`–`templates/8`) are thin wrappers around the shared renderers in `resume_template_kit.py` (`render_tex`, `render_academic`, `render_editorial`, `render_nordic`) — handy starting points for your own formal template.
- If rendering fails and a `layout.html` exists in the same folder, the engine falls back to it; otherwise the *Default layout* is used and a warning appears in the preview.

### Option B — HTML layout template

A folder with `layout.html` (plus optional `style.css` and `background.jpg/png/webp`). Use `{{placeholders}}`; `{{content}}` is required and receives the structured sections generated by the app.

| Placeholder | Description |
| --- | --- |
| `{{content}}` | Structured sections (headings, entries, bullets, links) |
| `{{full_name}}`, `{{professional_title}}`, `{{title}}` | Header fields from Personal Details |
| `{{email}}`, `{{phone}}`, `{{location}}`, `{{linkedin}}`, `{{github}}`, `{{website}}` | Plain, escaped contact values |
| `{{contact}}` | All contact values joined with `\|` |
| `{{photo}}` | `<img>` tag for the profile photo (empty if none) |
| `{{photo_url}}` | Local file URL of the profile photo |
| `{{email_link}}`, `{{phone_link}}`, `{{linkedin_link}}`, `{{github_link}}`, `{{website_link}}` | Ready-made `<a>` tags |
| `{{background}}`, `{{background_url}}`, `{{background_css}}` | Background image URL / CSS `url("…")` value |
| `{{template_name}}`, `{{template_folder}}`, `{{template_base_url}}` | Template metadata |

### Display names, collections & refreshing

- Give a template a friendly name by adding its folder name to `TEMPLATE_DISPLAY_NAMES` in `config.py`. Built-ins map `1` → *Midnight Gold*, `2` → *Emerald*, `3` → *Graphite*, `4` → *Heritage*, `5` → *LaTeX Classic*, `6` → *Scholar*, `7` → *Editorial*, `8` → *Nordic*.
- Add it to `TEMPLATE_CATEGORIES` (`"Designed"` or `"Formal"`) to place it under a collection filter in the Preview dialog; unknown folders simply show under *All layouts*.
- New folders appear in the Preview dialog immediately after clicking **Refresh templates** (no restart needed).
- Keep assets inside the template folder; they are served to the preview and PDF engine through the template's local base URL.

---

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `qt.qpa.plugin: Could not load the Qt platform plugin "xcb"` on Linux | Install missing libraries: `sudo apt install libxcb-cursor0 libxkbcommon-x11-0 libegl1 libgl1 libnss3 libxcomposite1 libxdamage1 libxrandr2 libxtst6 libasound2` |
| Preview stays blank or PDF looks wrong on VMs / remote desktops | Start with software rendering: `QTWEBENGINE_CHROMIUM_FLAGS="--disable-gpu" python main.py` |
| WebEngine / window glitches on Wayland | Force X11: `QT_QPA_PLATFORM=xcb python main.py` |
| `PyMuPDF is required to import PDF files` | Run `pip install -r requirements.txt` (or `pip install pymupdf`) inside the active virtual environment |
| `python-docx is required to import DOCX files` | Run `pip install -r requirements.txt` (or `pip install python-docx`) |
| PDF import finds no text | Scanned/image-only PDFs need OCR first; the importer reads selectable text only |
| Section icons look like boxes on Linux | Install an emoji font such as Noto Color Emoji (`sudo apt install fonts-noto-color-emoji`) |
| Formal templates look different from the previews | They use Latin Modern / Linux Libertine / Liberation fonts with system fallbacks; install `fonts-lmodern` / `fonts-linuxlibertine` for the closest LaTeX look |

---

## Roadmap

Ideas that would fit nicely — contributions are welcome:

- [ ] Drag-and-drop section and entry reordering
- [ ] Template import/export bundles
- [ ] DOCX export alongside PDF
- [ ] Cover letter builder
- [ ] Light / dark UI theme switch
- [ ] Native RTL editing mode for Persian and Arabic resumes

---

## Contributing

1. Fork the repository and create a branch: `git checkout -b feature/my-improvement`
2. Keep changes focused and consistent with the existing naming and UI patterns.
3. Verify everything compiles and the app launches:
   ```bash
   python -m py_compile *.py templates/*/template.py
   python main.py
   ```
4. Open a pull request describing what changed and why. Screenshots are very welcome for UI changes.

---

## License

Released under the **GNU General Public License v3.0** — see [LICENSE](LICENSE) for details.

---

## شروع سریع (فارسی)

<div dir="rtl">

**Resume Builder** یک اپلیکیشن دسکتاپ کاملاً آفلاین با **Python** و **PySide6 (Qt 6)** است که برای ساخت، ویرایش، ایمپورت و خروجی PDF رزومه‌های حرفه‌ای طراحی شده است. همه اطلاعات فقط روی سیستم خودتان ذخیره می‌شود.

### نصب و اجرا

```bash
git clone git@github.com:hesamkharazmi/Resume-Builder-.git
cd Resume-Builder-
python -m venv .venv
source .venv/bin/activate        # ویندوز: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### امکانات کلیدی

- **داشبورد رزومه‌ها:** جستجو بر اساس نام، عنوان شغلی یا ایمیل، مرتب‌سازی (جدیدترین، قدیمی‌ترین، نام، قالب)، منوی `⋯` روی هر کارت برای باز کردن، خروجی PDF، کپی رزومه و حذف.
- **ویرایشگر ساختاریافته:** ۱۵ بخش رزومه، نوار تکمیل رزومه با پیشنهاد هوشمند «قدم بعدی»، کاشی‌های واکنش‌گرا (۲ یا ۳ ستونه) و منوی کشویی **Manage ▾** برای افزودن، جابجایی یا مخفی کردن بخش‌ها.
- **۸ قالب داخلی در دو مجموعه:** ۴ قالب طراحی‌شده (Midnight Gold، Emerald، Graphite، Heritage) و ۴ قالب رسمی و LaTeX-style (LaTeX Classic، Scholar، Editorial، Nordic) به‌همراه چیدمان پیش‌فرض؛ با فیلتر مجموعه و انتخاب بزرگ‌نمایی در پنجره پیش‌نمایش.
- **ایمپورت رزومه:** از فایل‌های PDF، DOCX و TXT (با تشخیص سرتیترهای انگلیسی و فارسی) و باز کردن مستقیم در ویرایشگر.
- **جزئیات حرفه‌ای:** ویرایشگر متن غنی با لینک، عکس پروفایل با برش خودکار ۳:۴ و پد امضای دستی یا آپلودی.
- **حریم خصوصی:** بدون حساب کاربری، بدون کلاد و بدون ارسال داده؛ ذخیره‌سازی در پوشه `resume_data/` کنار برنامه.

### میانبرهای صفحه‌کلید

| میانبر | محل | عملکرد |
| --- | --- | --- |
| `Ctrl+N` | داشبورد | رزومه جدید |
| `Ctrl+I` | داشبورد | ایمپورت رزومه |
| `Ctrl+S` | ویرایشگر / دیالوگ بخش | ذخیره |
| `Ctrl+P` | ویرایشگر | پیش‌نمایش قالب و خروجی PDF |
| `Esc` | ویرایشگر / دیالوگ بخش | بازگشت (با ذخیره خودکار) |

### پشتیبانی و مشارکت

برای قالب‌سازی سفارشی به بخش [Custom templates](#custom-templates) سریع‌خوان مراجعه کنید. اگر ایده یا بهبودی دارید، خوشحال می‌شوم Pull Request بفرستید. پروژه تحت لایسنس **GPL-3.0** منتشر شده است.

</div>
