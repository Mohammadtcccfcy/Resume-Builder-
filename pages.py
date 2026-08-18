import sys
import json
import html
import uuid
from pathlib import Path
from datetime import datetime
from PySide6.QtPrintSupport import QPrinter
from PySide6.QtWebEngineCore import QWebEnginePage

from PySide6.QtWidgets import QMenu, QInputDialog
from PySide6.QtGui import QTextCursor, QTextCharFormat, QColor, QDesktopServices
from PySide6.QtCore import QUrl, Qt

from PySide6.QtCore import (
    Qt,
    QPoint,
    QSize,
    QSizeF,
    QTimer,
    QMarginsF,
    QUrl,
)
from PySide6.QtGui import (
    QPainter,
    QPen,
    QPixmap,
    QTextDocument,
    QPageLayout,
    QPageSize,
    QImage,
    QColor,
)

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QTextEdit, QScrollArea, QFrame,
    QFileDialog, QMessageBox, QComboBox, QCheckBox, QDialog, QSplitter,
    QStackedWidget, QMenu, QInputDialog, QGridLayout, QSpacerItem, 
    QSizePolicy, QDialogButtonBox, QListWidget
)

from PySide6.QtGui import QTextCursor, QTextCharFormat, QColor
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QStackedWidget
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import (
    QColor,
    QDesktopServices,
    QTextCharFormat,
    QTextCursor,
)

import re
from html.parser import HTMLParser
from urllib.parse import urlparse
                                                                                                      
from config import BACKGROUND, PURPLE
from dialogs import AddSectionDialog, SectionDialog
from widgets import SectionTile

from resume_importer import (
    ResumeImportError,
    import_resume as import_resume_file,
)

from storage import (
    danger_button,
    ensure_directories,
    get_resume_name,
    load_resumes,
    neutral_button,
    primary_button,
    save_resumes,
)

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
from template_engine import list_template_files, read_template_file


class EditorPage(QWidget):
    def __init__(
        self,
        back_callback,
        save_callback,
        pdf_callback,
    ):
        super().__init__()
        
        self.active_section_dialog = None

        self.resume = None

        self.back_callback = back_callback
        self.save_callback = save_callback
        self.pdf_callback = pdf_callback

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QFrame()
        header.setFixedHeight(58)

        header.setStyleSheet(
            f"background: {PURPLE};"
        )

        header_layout = QHBoxLayout(header)

        view_button = QPushButton("View CV")

        view_button.setStyleSheet("""
            QPushButton {
                color: white;
                background: transparent;
                border: none;
                font-weight: bold;
            }
        """)

        view_button.clicked.connect(
            self.export_pdf
        )

        title = QLabel("Profile")
        title.setAlignment(Qt.AlignCenter)

        title.setStyleSheet(
            "color: white;"
            "font-size: 18px;"
            "font-weight: bold;"
        )

        back_button = QPushButton("←")

        back_button.setStyleSheet("""
            QPushButton {
                color: white;
                background: transparent;
                border: none;
                font-size: 24px;
                font-weight: bold;
            }
        """)

        back_button.clicked.connect(
            self.go_back
        )

        header_layout.addWidget(view_button)
        header_layout.addStretch()
        header_layout.addWidget(title)
        header_layout.addStretch()
        header_layout.addWidget(back_button)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(
            QFrame.NoFrame
        )

        self.content = QWidget()

        self.content.setStyleSheet(
            f"background: {BACKGROUND};"
        )

        self.content_layout = QVBoxLayout(
            self.content
        )

        self.content_layout.setContentsMargins(
            15,
            18,
            15,
            25,
        )

        self.grid = QGridLayout()
        self.grid.setSpacing(12)

        self.content_layout.addLayout(
            self.grid
        )

        add_more_button = QPushButton(
            "＋ Add More Sections"
        )

        add_more_button.setStyleSheet(
            primary_button()
        )

        add_more_button.clicked.connect(
            self.add_more_sections
        )

        self.content_layout.addWidget(
            add_more_button
        )

        self.manage_button = QPushButton(
            "Manage Sections"
        )

        self.manage_button.setStyleSheet(
            neutral_button()
        )

        self.manage_button.clicked.connect(
            self.manage_sections
        )

        self.content_layout.addWidget(
            self.manage_button
        )

        save_button = QPushButton(
            "Save Resume"
        )

        save_button.setStyleSheet("""
            QPushButton {
                background: #388E3C;
                color: white;
                border: none;
                border-radius: 7px;
                padding: 12px;
                font-weight: bold;
            }

            QPushButton:hover {
                background: #2E7D32;
            }
        """)

        save_button.clicked.connect(
            self.save_resume
        )

        self.content_layout.addWidget(
            save_button
        )

        self.content_layout.addStretch()

        self.scroll.setWidget(self.content)

        root.addWidget(header)
        root.addWidget(self.scroll)

    def sync_before_persist(self):
        self.collect_active_section_dialog()
        self.ensure_required_sections()

        
    def ensure_required_sections(self):
        if not self.resume:
            return

        active_sections = self.resume.get(
            "active_sections",
            [],
        )

        if not isinstance(active_sections, list):
            active_sections = []

        required_sections = [
            "Professional Summary",
            "Signature",
        ]

        merged = [
            "Personal Details",
        ]

        for section in active_sections:
            if (
                isinstance(section, str)
                and section not in merged
            ):
                merged.append(section)

        for section in required_sections:
            if section not in merged:
                merged.append(section)

        self.resume["active_sections"] = merged


    def set_resume(self, resume):
        self.resume = resume
        self.ensure_required_sections()
        self.refresh_tiles()

    def clear_grid(self):
        while self.grid.count():
            item = self.grid.takeAt(0)

            if item.widget():
                item.widget().deleteLater()

    def refresh_tiles(self):
        self.clear_grid()

        if not self.resume:
            return

        active_sections = self.resume.get(
            "active_sections",
            [],
        )

        for index, section in enumerate(
            active_sections
        ):
            tile = SectionTile(
                section,
                self.open_section,
            )

            self.grid.addWidget(
                tile,
                index // 3,
                index % 3,
            )

    def open_section(self, section):
        records = self.resume["sections"].setdefault(
            section,
            [{}],
        )

        dialog = SectionDialog(
            section,
            records,
            self,
        )

        self.active_section_dialog = dialog

        try:
            result = dialog.exec()

            if result == QDialog.Accepted:
                self.resume["sections"][section] = (
                    dialog.records
                )

                self.ensure_required_sections()
    
                self.resume["updated_at"] = (
                    datetime.now().isoformat(
                        timespec="seconds"
                    )
                )

                self.save_callback(self.resume)
                self.refresh_tiles()
    

        finally:
            if self.active_section_dialog is dialog:
                self.active_section_dialog = None

    def collect_active_section_dialog(self):
        dialog = self.active_section_dialog

        if dialog is None:
            return

        dialog.collect_card_values()

        self.resume["sections"][
            dialog.section_name
        ] = dialog.records

        self.ensure_required_sections()


    def add_more_sections(self):
        dialog = AddSectionDialog(
            self.resume.get(
                "active_sections",
                [],
            ),
            self,
        )

        if dialog.exec() == QDialog.Accepted:
            selected = dialog.selected_sections

            selected_sections = [
                section
                for section in selected
                if section != "Personal Details"
            ]

            for required_section in [
                "Professional Summary",
                "Signature",
            ]:
                if required_section not in selected_sections:
                    selected_sections.append(
                        required_section
                    )

            self.resume["active_sections"] = [
                "Personal Details"
            ] + selected_sections

            for section in selected:
                self.resume[
                    "sections"
                ].setdefault(
                    section,
                    [{}],
                )

            self.save_callback(
                self.resume
            )

            self.refresh_tiles()

    def manage_sections(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(
            "Manage Sections"
        )
        dialog.resize(350, 500)

        root = QVBoxLayout(dialog)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(
            QFrame.NoFrame
        )

        content = QWidget()
        content_layout = QVBoxLayout(
            content
        )

        checkboxes = []

        for section in self.resume[
            "active_sections"
        ]:
            if section == "Personal Details":
                continue

            checkbox = QPushButton(section)
            checkbox.setCheckable(True)
            checkbox.setChecked(True)

            checkbox.setStyleSheet("""
                QPushButton {
                    text-align: left;
                    padding: 9px;
                    background: #EEEEEE;
                    border-radius: 6px;
                    border: none;
                }

                QPushButton:checked {
                    background: #D1C4E9;
                    font-weight: bold;
                }
            """)

            checkboxes.append(checkbox)

            content_layout.addWidget(
                checkbox
            )

        content_layout.addStretch()

        scroll.setWidget(content)

        root.addWidget(scroll)

        save_button = QPushButton("Save")

        save_button.setStyleSheet(
            primary_button()
        )

        def apply_changes():
            selected = [
                button.text()
                for button in checkboxes
                if button.isChecked()
            ]

            self.resume["active_sections"] = [
                "Personal Details"
            ] + selected

            self.save_callback(
                self.resume
            )

            self.refresh_tiles()
            dialog.accept()

        save_button.clicked.connect(
            apply_changes
        )

        root.addWidget(save_button)

        dialog.exec()

    def save_resume(self):
        if not self.resume:
            return

        self.sync_before_persist()

        self.resume["updated_at"] = (
            datetime.now().isoformat(
                timespec="seconds"
            )
        )

        self.save_callback(self.resume)

        QMessageBox.information(
            self,
            "Saved",
            "Resume saved successfully.",
        )


    def export_pdf(self):
        if not self.resume:
            return

        self.sync_before_persist()
        self.pdf_callback(self.resume)


    def go_back(self):
        if self.resume:
            self.sync_before_persist()

            self.resume["updated_at"] = (
                datetime.now().isoformat(
                    timespec="seconds"
                )
            )

            self.save_callback(
                self.resume
            )

        self.back_callback()


class MainPage(QWidget):
    def __init__(
        self,
        create_callback,
        open_callback,
        delete_callback,
        pdf_callback,
    ):
        super().__init__()

        self.create_callback = create_callback
        self.open_callback = open_callback
        self.delete_callback = delete_callback
        self.pdf_callback = pdf_callback

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        header = QFrame()
        header.setFixedHeight(58)

        header.setStyleSheet(
            f"background: {PURPLE};"
        )

        header_layout = QHBoxLayout(header)

        title = QLabel("Resume Builder")

        title.setStyleSheet(
            "color: white;"
            "font-size: 18px;"
            "font-weight: bold;"
        )

        header_layout.addWidget(title)
        root.addWidget(header)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(
            QFrame.NoFrame
        )

        self.content = QWidget()

        self.content.setStyleSheet(
            f"background: {BACKGROUND};"
        )

        self.list_layout = QVBoxLayout(
            self.content
        )

        self.list_layout.setContentsMargins(
            15,
            20,
            15,
            100,
        )

        self.list_layout.setSpacing(12)

        self.scroll.setWidget(
            self.content
        )

        root.addWidget(self.scroll)

        self.plus_button = QPushButton(
            "+",
            self,
        )

        self.plus_button.setFixedSize(
            62,
            62,
        )

        self.plus_button.setStyleSheet(f"""
            QPushButton {{
                background: {PURPLE};
                color: white;
                border: none;
                border-radius: 31px;
                font-size: 34px;
                font-weight: bold;
            }}

            QPushButton:hover {{
                background: {PURPLE_DARK};
            }}
        """)

        self.plus_button.clicked.connect(
            create_callback
        )

        self.import_button = QPushButton(
            "Import Resume",
            self,
        )

        self.import_button.setStyleSheet(
            primary_button()
        )

        self.import_button.clicked.connect(
            self.import_resume
        )

        header_layout.addWidget(
            self.import_button
        )
    def import_resume(self):
        source_path, _ = QFileDialog.getOpenFileName(
            self,
            "Import Resume",
            "",
            "Documents (*.pdf *.docx *.txt);;All Files (*)",
        )

        if not source_path:
            return

        try:
            resume = import_resume_file(source_path)

        except ResumeImportError as exc:
            QMessageBox.warning(
                self,
                "Import Failed",
                str(exc),
            )
            return

        except (OSError, ValueError) as exc:
            QMessageBox.warning(
                self,
                "Import Failed",
                str(exc),
            )
            return

        try:
            resumes = load_resumes()
            resumes.append(resume)
            save_resumes(resumes)

        except OSError as exc:
            QMessageBox.critical(
                self,
                "Save Failed",
                str(exc),
            )
            return

        self.set_resumes(load_resumes())

        source_name = resume.get(
            "import_source",
            "selected file",
        )

        QMessageBox.information(
            self,
            "Import Complete",
            f"Resume imported successfully from:\n{source_name}",
        )

    def set_resumes(self, resumes):
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)

            if item.widget():
                item.widget().deleteLater()

        if not resumes:
            empty = QWidget()

            empty.setSizePolicy(
                QSizePolicy.Expanding,
                QSizePolicy.Expanding,
            )

            self.list_layout.addWidget(
                empty
            )

            return

        for resume in resumes:
            card = QFrame()

            card.setStyleSheet("""
                QFrame {
                    background: white;
                    border: 1px solid #DDDDDD;
                    border-radius: 10px;
                }
            """)

            layout = QVBoxLayout(card)

            name = QLabel(
                get_resume_name(resume)
            )

            name.setStyleSheet(
                "font-size: 16px;"
                "font-weight: bold;"
                "color: #222222;"
            )

            personal = resume.get(
                "sections",
                {},
            ).get(
                "Personal Details",
                [{}],
            )

            email = (
                personal[0].get(
                    "Email",
                    "",
                )
                if personal
                else ""
            )

            email_label = QLabel(email)

            email_label.setStyleSheet(
                "color: #777777;"
            )

            buttons = QHBoxLayout()

            edit = QPushButton("Edit")
            pdf = QPushButton("Save PDF")
            delete = QPushButton("Delete")

            edit.setStyleSheet(
                neutral_button()
            )

            pdf.setStyleSheet(
                primary_button()
            )

            delete.setStyleSheet(
                danger_button()
            )

            resume_id = resume["id"]

            edit.clicked.connect(
                lambda checked=False, rid=resume_id:
                self.open_callback(rid)
            )

            pdf.clicked.connect(
                lambda checked=False, rid=resume_id:
                self.pdf_callback(
                    self.get_resume(rid)
                )
            )

            delete.clicked.connect(
                lambda checked=False, rid=resume_id:
                self.delete_callback(rid)
            )

            buttons.addWidget(edit)
            buttons.addWidget(pdf)
            buttons.addWidget(delete)

            layout.addWidget(name)
            layout.addWidget(email_label)
            layout.addLayout(buttons)

            self.list_layout.addWidget(card)

        self.list_layout.addStretch()

    def get_resume(self, resume_id):
        for resume in load_resumes():
            if resume["id"] == resume_id:
                return resume

        return None

    def resizeEvent(self, event):
        super().resizeEvent(event)

        self.plus_button.move(
            (
                self.width()
                - self.plus_button.width()
            ) // 2,
            self.height() - 85,
        )

        self.plus_button.raise_()


def list_template_files():
    """Return custom HTML templates in a stable, case-insensitive order."""
    ensure_directories()
    files = list(TEMPLATES_DIR.glob("*.html"))
    files.extend(TEMPLATES_DIR.glob("*.htm"))
    return sorted(set(files), key=lambda path: path.name.casefold())


def read_template_file(template_path):
    """Read a template as UTF-8 and reject empty files."""
    path = Path(template_path)
    try:
        content = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        raise ValueError(f"Could not read template '{path.name}': {exc}") from exc
    if not content.strip():
        raise ValueError(f"Template '{path.name}' is empty.")
    return content


def _resume_template_values(resume, fallback_html):
    sections = resume.get("sections", {}) if isinstance(resume, dict) else {}
    records = sections.get("Personal Details", [{}])
    personal = records[0] if records and isinstance(records[0], dict) else {}

    body_match = re.search(
        r"<body\b[^>]*>(.*?)</body\s*>",
        fallback_html,
        flags=re.IGNORECASE | re.DOTALL,
    )
    content = body_match.group(1) if body_match else fallback_html

    photo_html = ""
    photo_path = personal.get("Photo", "")
    if photo_path and Path(str(photo_path)).exists():
        photo_url = QUrl.fromLocalFile(str(Path(str(photo_path)).resolve())).toString()
        photo_html = (
            '<img class="profile-photo" src="'
            + html.escape(photo_url, quote=True)
            + '" width="105" height="140" />'
        )

    plain_fields = {
        "full_name": personal.get("Full Name", "Untitled Resume"),
        "professional_title": personal.get("Professional Title", ""),
        "title": personal.get("Professional Title", ""),
        "email": personal.get("Email", ""),
        "phone": personal.get("Phone", ""),
        "location": personal.get("City / Country", ""),
        "linkedin": personal.get("LinkedIn", ""),
        "github": personal.get("GitHub", ""),
        "website": personal.get("Personal Website", ""),
    }
    values = {
        key: html.escape(str(value or ""), quote=True)
        for key, value in plain_fields.items()
    }
    contact = " | ".join(
        str(value) for value in (
            personal.get("Email", ""),
            personal.get("Phone", ""),
            personal.get("City / Country", ""),
            personal.get("LinkedIn", ""),
            personal.get("GitHub", ""),
            personal.get("Personal Website", ""),
        ) if value
    )
    values["contact"] = html.escape(contact, quote=True)
    values["photo"] = photo_html
    values["content"] = content
    return values


