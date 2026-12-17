import html
import logging
import sys
from datetime import datetime
from pathlib import Path
import base64
import mimetypes

from PySide6.QtCore import QMarginsF, QUrl
from PySide6.QtGui import QPageLayout, QPageSize
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
)
from PySide6.QtWebEngineCore import QWebEnginePage
from config import (
    APP_NAME,
    APP_VERSION,
    BORDER,
    PURPLE,
    TEXT,
)

from storage import (
    create_resume,
    ensure_directories,
    get_resume_name,
    load_resumes,
    save_resumes,
)

from pages import MainPage, EditorPage
from dialogs import TemplateDialog
from html_utils import (
    _unwrap_legacy_html_document,
    is_supported_rich_html,
    plain_text_from_html,
    sanitize_limited_html,
)
from theme import apply_theme, app_icon

logger = logging.getLogger(__name__)

class ResumeBuilder(QMainWindow):
    def __init__(self):
        super().__init__()

        ensure_directories()

        self.setWindowTitle(f"{APP_NAME} — {APP_VERSION}")
        self.setMinimumSize(460, 680)
        self.setWindowIcon(app_icon())

        self.resize(560, 880)

        self.resumes = load_resumes()
        self._pdf_page = None
        self._pdf_output_path = None

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.main_page = MainPage(
            self.create_new_resume,
            self.open_resume,
            self.delete_resume,
            self.export_pdf,
            self.reload_resumes_from_disk,
        )

        self.editor_page = EditorPage(
            self.show_main_page,
            self.save_resume,
            self.export_pdf,
        )

        self.stack.addWidget(
            self.main_page
        )

        self.stack.addWidget(
            self.editor_page
        )

        self.refresh_main_page()

        QApplication.instance().aboutToQuit.connect(
            self.save_current_resume
        )


    @staticmethod
    def safe_pdf_filename(name):
        safe_name = "".join(
            character
            if character.isalnum() or character in "._-"
            else "_"
            for character in str(name)
        ).strip("._")

        return (safe_name or "resume") + ".pdf"

    def reload_resumes_from_disk(self):
        self.resumes = load_resumes()

    def refresh_main_page(self):
        self.main_page.set_resumes(
            self.resumes
        )

    def create_new_resume(self):
        resume = create_resume()

        self.resumes.append(resume)

        save_resumes(self.resumes)

        self.editor_page.set_resume(
            resume
        )

        self.stack.setCurrentWidget(
            self.editor_page
        )

    def find_resume(self, resume_id):
        for resume in self.resumes:
            if isinstance(resume, dict) and resume.get("id") == resume_id:
                return resume

        return None


    def open_resume(self, resume_id):
        resume = self.find_resume(resume_id)

        if not resume:
            # The resume may have been imported directly to disk.
            self.resumes = load_resumes()
            resume = self.find_resume(resume_id)

        if not resume:
            return

        self.editor_page.set_resume(resume)
        self.stack.setCurrentWidget(self.editor_page)

    def save_current_resume(self):
        resume = getattr(
            self.editor_page,
            "resume",
            None,
        )

        if (
            not isinstance(resume, dict)
            or not resume.get("id")
        ):
            return

        self.editor_page.collect_active_section_dialog()

        self.save_resume(resume)

    def save_resume(self, resume):
        if not isinstance(resume, dict) or not resume.get("id"):
            raise ValueError(
                "Resume must be a dictionary with a valid id."
            )

        resume["updated_at"] = datetime.now().isoformat(
            timespec="seconds"
        )

        known_ids = {
            item.get("id")
            for item in self.resumes
            if isinstance(item, dict)
        }

        # Keep resumes that were imported directly to disk in the list.
        try:
            disk_resumes = load_resumes()
        except Exception:
            disk_resumes = []

        for item in disk_resumes:
            if (
                isinstance(item, dict)
                and item.get("id")
                and item.get("id") not in known_ids
            ):
                self.resumes.append(item)
                known_ids.add(item.get("id"))

        for index, item in enumerate(self.resumes):
            if (
                isinstance(item, dict)
                and item.get("id") == resume["id"]
            ):
                self.resumes[index] = resume
                break
        else:
            self.resumes.append(resume)

        save_resumes(self.resumes)
        self.refresh_main_page()

    def delete_resume(self, resume_id):
        resume = self.find_resume(resume_id)
        display_name = (
            plain_text_from_html(get_resume_name(resume))
            if isinstance(resume, dict)
            else "this resume"
        )

        answer = QMessageBox.question(
            self,
            "Delete resume",
            f'Delete "{display_name}"?\n\n'
            "This action cannot be undone.",
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel,
        )

        if answer != QMessageBox.Yes:
            return

        self.resumes = [
            resume
            for resume in self.resumes
            if not isinstance(resume, dict)
            or resume.get("id") != resume_id
        ]

        save_resumes(self.resumes)

        self.refresh_main_page()

    def show_main_page(self):
        self.refresh_main_page()

        self.stack.setCurrentWidget(
            self.main_page
        )

    def export_pdf(self, resume):
        if not isinstance(resume, dict):
            logger.error(
                "PDF export aborted: resume is not a dictionary"
            )
            QMessageBox.warning(
                self,
                "Export failed",
                "Resume data is invalid.",
            )
            return

        try:
            fallback_html = self.resume_html(resume)
        except Exception:
            logger.exception(
                "PDF export failed while generating resume HTML"
            )
            QMessageBox.critical(
                self,
                "PDF Error",
                "Resume HTML could not be generated.",
            )
            return

        if not isinstance(fallback_html, str) or not fallback_html.strip():
            logger.error(
                "PDF export aborted: resume_html returned empty HTML"
            )
            QMessageBox.critical(
                self,
                "PDF Error",
                "Resume HTML could not be generated.",
            )
            return

        template_dialog = TemplateDialog(
            resume,
            fallback_html,
            resume.get("template_name", ""),
            self,
        )

        if template_dialog.exec() != QDialog.Accepted:
            return

        selected_html = template_dialog.selected_html()
        base_url = template_dialog.selected_base_url()
        selected_template_name = (
            template_dialog.selected_template_name()
        )
        normalized_template_name = (
            selected_template_name.strip()
            if isinstance(selected_template_name, str)
            else ""
        )

        if resume.get("template_name", "") != normalized_template_name:
            resume["template_name"] = normalized_template_name
            self.save_resume(resume)

        if not isinstance(selected_html, str) or not selected_html.strip():
            QMessageBox.warning(
                self,
                "Export failed",
                "No HTML document is available for export.",
            )
            return

        if not isinstance(base_url, QUrl):
            base_url = QUrl()

        default_name = self.safe_pdf_filename(
            plain_text_from_html(get_resume_name(resume)) or "resume"
        )

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save PDF",
            default_name,
            "PDF Files (*.pdf)",
        )
    
        if not path:
            return

        if not path.lower().endswith(".pdf"):
            path += ".pdf"

        try:
            output_path = Path(path).expanduser().resolve()
            output_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )
        except (OSError, RuntimeError, ValueError) as exc:
            QMessageBox.critical(
                self,
                "PDF Error",
                f"Invalid output path:\n{exc}",
            )
            return

        if self._pdf_page is not None:
            QMessageBox.information(
                self,
                "PDF Export",
                "Another PDF export is still in progress.",
            )
            return

        page = QWebEnginePage(self)
        self._pdf_page = page
        self._pdf_output_path = output_path

        page.loadFinished.connect(
            lambda success, current_page=page: self._on_pdf_html_loaded(
                current_page,
                success,
            )
        )

        page.pdfPrintingFinished.connect(
            lambda file_path, success, current_page=page:
            self._on_pdf_printing_finished(
                current_page,
                file_path,
                success,
            )
        )

        try:
            page.setHtml(
                selected_html,
                base_url,
            )
        except Exception:
            logger.exception(
                "PDF export failed while setting HTML"
            )
            self._finish_pdf_export()
            QMessageBox.critical(
                self,
                "PDF Error",
                "The selected resume HTML could not be loaded.",
            )

    def _on_pdf_html_loaded(self, page, success):
        if page is not self._pdf_page:
            return

        if not success:
            logger.error(
                "Chromium failed to load resume HTML for PDF export"
            )
            self._finish_pdf_export()
            QMessageBox.critical(
                self,
                "PDF Error",
                "Chromium could not load the selected resume template.",
            )
            return

        output_path = self._pdf_output_path

        if output_path is None:
            logger.error(
                "PDF export aborted: output path is unavailable"
            )
            self._finish_pdf_export()
            QMessageBox.critical(
                self,
                "PDF Error",
                "The PDF output path is unavailable.",
            )
            return

        page_layout = QPageLayout(
            QPageSize(QPageSize.A4),
            QPageLayout.Portrait,
            QMarginsF(10, 10, 10, 10),
            QPageLayout.Millimeter,
        )

        try:
            page.printToPdf(
                str(output_path),
                page_layout,
            )
        except Exception:
            logger.exception(
                "PDF printing could not be started"
            )
            self._finish_pdf_export()
            QMessageBox.critical(
                self,
                "PDF Error",
                "PDF printing could not be started.",
            )

            
    def _on_pdf_printing_finished(
        self,
        page,
        file_path,
        success,
    ):
        if page is not self._pdf_page:
            return

        output_path = self._pdf_output_path
        self._finish_pdf_export()

        if not success:
            logger.error(
                "Chromium failed to create PDF: file_path=%r",
                file_path,
            )
            QMessageBox.critical(
                self,
                "PDF Error",
                "Chromium could not create the PDF file.",
            )
            return

        if output_path is None:
            QMessageBox.critical(
                self,
                "PDF Error",
                "The PDF output path is unavailable.",
            )
            return

        try:
            file_is_valid = (
                output_path.is_file()
                and output_path.stat().st_size > 0
            )
        except OSError:
            file_is_valid = False

        if not file_is_valid:
            logger.error(
                "PDF output is missing or empty: %s",
                output_path,
            )
            QMessageBox.critical(
                self,
                "PDF Error",
                "The PDF file was not created or is empty.",
            )
            return
        
        QMessageBox.information(
            self,
            "PDF Created",
            f"PDF saved successfully:\n{output_path}",
        )


    def _finish_pdf_export(self):
        page = self._pdf_page

        self._pdf_page = None
        self._pdf_output_path = None

        if page is not None:
            page.deleteLater()



    def resume_html(self, resume):
        if not isinstance(resume, dict):
            return ""

        sections = resume.get(
            "sections",
            {},
        )

        if not isinstance(sections, dict):
            sections = {}

        active_sections = resume.get(
            "active_sections",
            [],
        )

        if not isinstance(active_sections, list):
            active_sections = []

        personal_records = sections.get(
            "Personal Details",
            [],
        )

        personal = (
            personal_records[0]
            if (
                isinstance(personal_records, list)
                and personal_records
                and isinstance(personal_records[0], dict)
            )
            else {}
        )

        name = personal.get(
            "Full Name",
            "Untitled Resume",
        )

        title = personal.get(
            "Professional Title",
            "",
        )

        contact_values = [
            personal.get("Email", ""),
            personal.get("Phone", ""),
            personal.get(
                "City / Country",
                "",
            ),
            personal.get("LinkedIn", ""),
            personal.get("GitHub", ""),
            personal.get(
                "Personal Website",
                "",
            ),
        ]

        contact = " | ".join(
            str(value)
            for value in contact_values
            if value
        )

        photo_path = personal.get(
            "Photo",
            "",
        )

        photo_html = ""

        photo_file = (
            Path(str(photo_path)).expanduser()
            if photo_path
            else None
        )

        if photo_file is not None and photo_file.is_file():
            try:
                image_bytes = photo_file.read_bytes()

                mime_type, _encoding = (
                    mimetypes.guess_type(
                        str(photo_file)
                    )
                )

                if not mime_type:
                    mime_type = "application/octet-stream"

                encoded_image = base64.b64encode(
                    image_bytes
                ).decode("ascii")

                image_src = (
                    f"data:{mime_type};base64,"
                    f"{encoded_image}"
                )

                photo_html = f"""
                    <td class="photo-cell"
                        width="120"
                        align="right"
                        valign="top">
                        <img
                            class="profile-photo"
                            src="{html.escape(
                                image_src,
                                quote=True,
                            )}"
                            width="105"
                            height="140"
                            alt="Profile photo"
                        />
                    </td>
                """

            except OSError:
                logger.exception(
                    "Could not read profile photo: %s",
                    photo_file,
                )

        result = f"""
        <html>
        <head>
            <meta charset="utf-8">

            <style>
                body {{
                    font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;
                    color: {TEXT};
                    font-size: 10pt;
                    line-height: 1.45;
                    margin: 0;
                    -webkit-print-color-adjust: exact;
                    print-color-adjust: exact;
                }}

                .resume-document {{
                    padding: 2px 0;
                }}

                table.header-table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin: 0 0 6px 0;
                    padding: 0;
                }}

                td.header-info {{
                    vertical-align: top;
                    padding: 0;
                }}

                td.photo-cell {{
                    vertical-align: top;
                    text-align: right;
                    padding: 0 0 0 14px;
                }}

                .profile-photo {{
                    border: 1px solid {BORDER};
                    border-radius: 6px;
                    object-fit: cover;
                }}

                h1 {{
                    font-size: 24pt;
                    letter-spacing: -0.4px;
                    color: {TEXT};
                    margin: 0 0 2px 0;
                    padding: 0;
                }}

                .professional-title {{
                    color: {PURPLE};
                    font-size: 11.5pt;
                    font-weight: 600;
                    margin-top: 2px;
                    margin-bottom: 7px;
                }}

                .contact {{
                    color: #5B5670;
                    font-size: 9pt;
                    margin-top: 4px;
                    margin-bottom: 6px;
                }}

                .contact a {{
                    color: {PURPLE};
                    text-decoration: none;
                }}

                h1 a {{
                    color: {TEXT};
                    text-decoration: none;
                }}

                h2 {{
                    color: {PURPLE};
                    font-size: 11.5pt;
                    font-weight: 700;
                    letter-spacing: 0.6px;
                    text-transform: uppercase;
                    border-bottom: 1.5px solid {PURPLE};
                    padding-bottom: 3px;
                    margin-top: 16px;
                    margin-bottom: 8px;
                }}

                .entry {{
                    margin-top: 0;
                    margin-bottom: 10px;
                    page-break-inside: avoid;
                }}

                .entry-title {{
                    color: {TEXT};
                    font-weight: 700;
                    font-size: 10.5pt;
                }}

                .meta {{
                    color: #6B6680;
                    font-size: 8.8pt;
                    margin-top: 1px;
                }}

                .description {{
                    color: #3D3A4E;
                    margin-top: 4px;
                }}

                .signature-image {{
                    margin-top: 4px;
                }}
            </style>
        </head>

        <body>
            <table
                class="header-table"
                width="100%"
                cellspacing="0"
                cellpadding="0"
            >
                <tr>
                    <td
                        class="header-info"
                        valign="top"
                    >
                        <h1>
                            {self.sanitize_rich_text(name)}
                        </h1>

                        <div class="professional-title">
                            {html.escape(str(title))}
                        </div>

                        <div class="contact">
                            {self.sanitize_rich_text(contact)}
                        </div>
                    </td>

                    {photo_html}
                </tr>
            </table>
        """

        for section in active_sections:
            if section in {
                "Personal Details",
                "Signature",
            }:
                continue

            records = sections.get(
                section,
                [],
            )

            non_empty_records = [
                record
                for record in records
                if isinstance(record, dict)
                and any(record.values())
            ]

            if not non_empty_records:
                continue

            result += (
                f"<h2>{html.escape(section)}</h2>"
            )

            for record in non_empty_records:
                result += self.record_html(
                    record
                )

        if "Signature" in active_sections:
            signature_records = sections.get(
                "Signature",
                [{}],
            )

            signature_path = ""

            if signature_records:
                signature_path = (
                    signature_records[0].get(
                        "image",
                        "",
                    )
                )

            if (
                signature_path
                and Path(signature_path).exists()
            ):
                absolute_signature_path = (
                    Path(signature_path)
                    .resolve()
                )

                signature_url = QUrl.fromLocalFile(
                    str(absolute_signature_path)
                ).toString()

                result += f"""
                    <h2>Signature</h2>

                    <div class="signature-image">
                        <img
                            src="{html.escape(signature_url, quote=True)}"
                            width="220"
                            height="90"
                            style="background: transparent;"
                        />
                    </div>
                """

        result += """
            </body>
        </html>
        """

        return result

    @staticmethod
    def is_likely_html(text):
    
        import re
    
        return bool(re.search(r'<(p|a|br|div|span|strong|em|ul|li)\b', text, re.IGNORECASE))

    @staticmethod
    def sanitize_rich_text(value):
        text = str(value or "").strip()
        if not text:
            return ""

        cleaned = _unwrap_legacy_html_document(text)
        if is_supported_rich_html(cleaned):
            sanitized = sanitize_limited_html(cleaned)
            if sanitized:
                return sanitized

        return html.escape(cleaned).replace("\n", "<br>")

    def record_html(self, record):
        values = []

        preferred_title_fields = [
            "Job Title",
            "Degree",
            "Skill Name",
            "Course Name",
            "Project Name",
            "Language",
            "Interest",
            "Achievement Title",
            "Objective Title",
            "Activity Title",
            "Title",
            "Full Name",
        ]

        title = ""

        for key in preferred_title_fields:
            if record.get(key):
                title = str(record[key])
                break

        excluded = {
            "Description",
            "Description and Achievements",
            "Thesis / Description",
            "Objective Description",
            "Information",
            "Summary",
            "image",
            "Photo",
        }

        description_fields = (
            "Description",
            "Description and Achievements",
            "Thesis / Description",
            "Objective Description",
            "Information",
            "Summary",
        )

        for key, value in record.items():
            if key in excluded:
                continue

            if (
                value
                and str(value) != title
            ):
                values.append(str(value))

        descriptions = []

        for key in description_fields:
            if record.get(key):
                descriptions.append(
                    str(record[key])
                )


        result = '<div class="entry">'

        if title:
            result += (
                '<div class="entry-title">'
                + self.sanitize_rich_text(title)
                + "</div>"
            )

        if values:
            result += (
                '<div class="meta">'
                + self.sanitize_rich_text(" | ".join(values))
                + "</div>"
            )

        if descriptions:
            formatted_desc = "<br>".join(
                self.sanitize_rich_text(d)
                for d in descriptions
            )
            result += (
                '<div class="description">'
                + formatted_desc
                + "</div>"
            )

        result += "</div>"

        return result

                                                    

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s | %(levelname)s | "
            "%(name)s | %(message)s"
        ),
    )

    ensure_directories()

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName("Resume Builder")

    apply_theme(app)
    app.setWindowIcon(app_icon())

    window = ResumeBuilder()
    window.show()

    sys.exit(app.exec())
