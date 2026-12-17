import copy
import html
import re
import uuid
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QUrl, Qt
from PySide6.QtGui import QAction, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from config import (
    APP_NAME,
    APP_TAGLINE,
    BACKGROUND,
    REQUIRED_SECTIONS,
    TEMPLATES_DIR,
    TEMPLATE_DISPLAY_NAMES,
)
from dialogs import AddSectionDialog, ManageSectionsDialog, SectionDialog
from html_utils import plain_text_from_html
from resume_importer import ResumeImportError, import_resume as import_resume_file
from storage import (
    ensure_directories,
    get_resume_name,
    load_resumes,
    neutral_button,
    primary_button,
    save_resumes,
)
from theme import (
    BRAND_DARK,
    BRAND_SOFT,
    FAINT,
    MUTED,
    TEXT,
)
from widgets import AddSectionTile, SectionTile, Toast, section_record_count


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def _resume_display_name(resume):
    raw = get_resume_name(resume)
    name = plain_text_from_html(raw)
    return name or "Untitled Resume"


def _initials(name):
    words = [word for word in re.split(r"\s+", str(name or "").strip()) if word]
    if not words:
        return "CV"
    if len(words) == 1:
        return words[0][:2].upper()
    return (words[0][0] + words[-1][0]).upper()


def _format_updated(value):
    try:
        moment = datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return ""

    now = datetime.now()
    delta = now - moment

    if delta.total_seconds() < 60:
        return "Edited just now"
    if delta.total_seconds() < 3600:
        minutes = int(delta.total_seconds() // 60)
        return f"Edited {minutes} min ago"
    if delta.days == 0:
        return "Edited today"
    if delta.days == 1:
        return "Edited yesterday"
    if moment.year == now.year:
        return moment.strftime("Edited %b %d")
    return moment.strftime("Edited %b %d, %Y")


def _personal_record(resume):
    records = resume.get("sections", {}).get("Personal Details", [])
    if isinstance(records, list) and records and isinstance(records[0], dict):
        return records[0]
    return {}


def _plain(value):
    return plain_text_from_html(value)


def _pill_style(background, color):
    return (
        f"background: {background}; color: {color}; border-radius: 9px; "
        "padding: 2px 9px; font-size: 10.5px; font-weight: 600;"
    )


def _bind_shortcut(parent, sequence, callback):
    shortcut = QShortcut(QKeySequence(sequence), parent)
    shortcut.setContext(Qt.WidgetWithChildrenShortcut)
    shortcut.activated.connect(callback)
    return shortcut


# ---------------------------------------------------------------------------
# Editor page
# ---------------------------------------------------------------------------


class EditorPage(QWidget):
    def __init__(self, back_callback, save_callback, pdf_callback):
        super().__init__()

        self.active_section_dialog = None
        self.resume = None
        self.tiles = []
        self._columns = 0
        self._dirty_layout = True

        self.back_callback = back_callback
        self.save_callback = save_callback
        self.pdf_callback = pdf_callback

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # -- header ---------------------------------------------------------
        header = QFrame()
        header.setObjectName("appHeader")
        header.setFixedHeight(104)

        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 16, 18, 16)
        header_layout.setSpacing(10)

        self.back_button = QPushButton("←")
        self.back_button.setObjectName("headerIconButton")
        self.back_button.setFixedSize(38, 38)
        self.back_button.setCursor(Qt.PointingHandCursor)
        self.back_button.setToolTip("Back to my resumes (Esc)")
        self.back_button.clicked.connect(self.go_back)

        title_column = QVBoxLayout()
        title_column.setSpacing(1)

        self.title_label = QLabel("Untitled Resume")
        self.title_label.setStyleSheet(
            "color: white; font-size: 17px; font-weight: 700;"
        )
        self.title_label.setMinimumWidth(0)
        self.title_label.setSizePolicy(
            QSizePolicy.Ignored,
            QSizePolicy.Preferred,
        )

        self.subtitle_label = QLabel("Editing your resume")
        self.subtitle_label.setStyleSheet(
            "color: rgba(255, 255, 255, 0.82); font-size: 11.5px;"
        )

        title_column.addWidget(self.title_label)
        title_column.addWidget(self.subtitle_label)

        self.preview_button = QPushButton("Preview")
        self.preview_button.setObjectName("headerGhostButton")
        self.preview_button.setCursor(Qt.PointingHandCursor)
        self.preview_button.setToolTip("Preview templates and export PDF (Ctrl+P)")
        self.preview_button.clicked.connect(self.export_pdf)

        self.save_button = QPushButton("Save")
        self.save_button.setObjectName("headerPrimaryButton")
        self.save_button.setCursor(Qt.PointingHandCursor)
        self.save_button.setToolTip("Save your resume (Ctrl+S)")
        self.save_button.clicked.connect(self.save_resume)

        self.more_button = QToolButton()
        self.more_button.setObjectName("headerIconButton")
        self.more_button.setText("⋯")
        self.more_button.setFixedSize(38, 38)
        self.more_button.setCursor(Qt.PointingHandCursor)
        self.more_button.setPopupMode(QToolButton.InstantPopup)
        self.more_button.setToolTip("More actions")

        more_menu = QMenu(self.more_button)
        save_action = QAction("Save now", more_menu)
        save_action.triggered.connect(self.save_resume)
        preview_action = QAction("Preview & export PDF", more_menu)
        preview_action.triggered.connect(self.export_pdf)
        back_action = QAction("Back to my resumes", more_menu)
        back_action.triggered.connect(self.go_back)
        more_menu.addAction(save_action)
        more_menu.addAction(preview_action)
        more_menu.addSeparator()
        more_menu.addAction(back_action)
        self.more_button.setMenu(more_menu)

        header_layout.addWidget(self.back_button)
        header_layout.addLayout(title_column, 1)
        header_layout.addWidget(self.preview_button)
        header_layout.addWidget(self.save_button)
        header_layout.addWidget(self.more_button)

        root.addWidget(header)

        # -- scrollable body ------------------------------------------------
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)

        self.content = QWidget()
        self.content.setStyleSheet(f"background: {BACKGROUND};")

        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(20, 18, 20, 26)
        self.content_layout.setSpacing(14)

        # completeness card
        info_card = QFrame()
        info_card.setObjectName("infoCard")
        info_layout = QHBoxLayout(info_card)
        info_layout.setContentsMargins(16, 14, 16, 14)
        info_layout.setSpacing(14)

        info_left = QVBoxLayout()
        info_left.setSpacing(7)

        info_title = QLabel("Resume completeness")
        info_title.setStyleSheet(
            f"color: {TEXT}; font-size: 12.5px; font-weight: 600;"
        )

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)

        info_left.addWidget(info_title)
        info_left.addWidget(self.progress)

        info_right = QVBoxLayout()
        info_right.setSpacing(0)
        info_right.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        self.percent_label = QLabel("0%")
        self.percent_label.setAlignment(Qt.AlignRight)
        self.percent_label.setStyleSheet(
            f"color: {BRAND_DARK}; font-size: 21px; font-weight: 700;"
        )

        self.progress_text = QLabel("0 of 0 sections filled")
        self.progress_text.setAlignment(Qt.AlignRight)
        self.progress_text.setStyleSheet(
            f"color: {MUTED}; font-size: 11px;"
        )

        self.next_button = QPushButton("")
        self.next_button.setObjectName("linkButton")
        self.next_button.setCursor(Qt.PointingHandCursor)
        self.next_button.setToolTip("Continue where you left off")
        self.next_button.clicked.connect(self._open_next_step)
        self.next_button.hide()
        self._next_section = None

        info_right.addWidget(self.percent_label)
        info_right.addWidget(self.progress_text)
        info_right.addWidget(self.next_button, 0, Qt.AlignRight)

        info_layout.addLayout(info_left, 1)
        info_layout.addLayout(info_right)

        self.content_layout.addWidget(info_card)

        # sections heading row
        sections_row = QHBoxLayout()
        sections_row.setSpacing(8)

        sections_title = QLabel("Sections")
        sections_title.setStyleSheet(
            f"color: {TEXT}; font-size: 15px; font-weight: 700;"
        )

        sections_hint = QLabel("Tap a card to edit")
        sections_hint.setStyleSheet(f"color: {MUTED}; font-size: 11.5px;")

        self.manage_button = QToolButton()
        self.manage_button.setObjectName("softMenuButton")
        self.manage_button.setText("Manage")
        self.manage_button.setCursor(Qt.PointingHandCursor)
        self.manage_button.setPopupMode(QToolButton.InstantPopup)
        self.manage_button.setToolTip(
            "Add, reorder or hide sections — or preview your resume"
        )

        manage_menu = QMenu(self.manage_button)
        add_action = QAction("Add sections…", manage_menu)
        add_action.triggered.connect(self.add_more_sections)
        reorder_action = QAction("Reorder or hide sections…", manage_menu)
        reorder_action.triggered.connect(self.manage_sections)
        preview_action = QAction("Preview & export PDF", manage_menu)
        preview_action.triggered.connect(self.export_pdf)
        manage_menu.addAction(add_action)
        manage_menu.addAction(reorder_action)
        manage_menu.addSeparator()
        manage_menu.addAction(preview_action)
        self.manage_button.setMenu(manage_menu)

        sections_row.addWidget(sections_title)
        sections_row.addWidget(sections_hint)
        sections_row.addStretch()
        sections_row.addWidget(self.manage_button)

        self.content_layout.addLayout(sections_row)

        self.grid = QGridLayout()
        self.grid.setSpacing(12)
        self.grid.setHorizontalSpacing(12)
        self.grid.setVerticalSpacing(12)
        self.content_layout.addLayout(self.grid)

        self.content_layout.addStretch(1)

        self.scroll.setWidget(self.content)
        root.addWidget(self.scroll, 1)

        self.toast = Toast(self)

        # shortcuts
        self._save_shortcut = _bind_shortcut(self, "Ctrl+S", self.save_resume)
        self._preview_shortcut = _bind_shortcut(
            self,
            "Ctrl+P",
            self.export_pdf,
        )
        self._back_shortcut = _bind_shortcut(
            self,
            "Esc",
            self.go_back,
        )

    # -- resume data --------------------------------------------------------

    def sync_before_persist(self):
        self.collect_active_section_dialog()
        self.ensure_required_sections()

    def ensure_required_sections(self):
        if not self.resume:
            return

        active_sections = self.resume.get("active_sections", [])
        if not isinstance(active_sections, list):
            active_sections = []

        merged = ["Personal Details"]

        for section in active_sections:
            if isinstance(section, str) and section not in merged:
                merged.append(section)

        for section in REQUIRED_SECTIONS:
            if section not in merged:
                merged.append(section)

        self.resume["active_sections"] = merged

    def set_resume(self, resume):
        self.resume = resume
        self.ensure_required_sections()
        self.update_header()
        self.refresh_tiles()

    def update_header(self):
        if not self.resume:
            self.title_label.setText("Untitled Resume")
            self.subtitle_label.setText("Editing your resume")
            return

        name = _resume_display_name(self.resume)
        self.title_label.setText(name)
        self.title_label.setToolTip(name)
        self.subtitle_label.setText("Editing your resume · saved automatically")

    # -- tiles --------------------------------------------------------------

    def clear_grid(self):
        while self.grid.count():
            self.grid.takeAt(0)

    def refresh_tiles(self):
        self.clear_grid()
        self.tiles = []

        if not self.resume:
            self.update_completeness()
            return

        active_sections = self.resume.get("active_sections", [])
        sections = self.resume.get("sections", {})

        for section in active_sections:
            records = sections.get(section, [])
            count = section_record_count(section, records)
            tile = SectionTile(
                section,
                self.open_section,
                record_count=count,
                is_filled=count > 0,
            )
            self.tiles.append(tile)

        add_tile = AddSectionTile(self.add_more_sections)
        self.tiles.append(add_tile)

        self._dirty_layout = True
        self._layout_tiles()
        self.update_completeness()

    def _column_count(self):
        width = self.scroll.viewport().width() if self.scroll else self.width()
        available = max(300, width - 40)
        if available >= 500:
            return 3
        return 2

    def _layout_tiles(self):
        if not hasattr(self, "grid"):
            return

        columns = self._column_count()
        self._columns = columns

        while self.grid.count():
            self.grid.takeAt(0)

        for index, tile in enumerate(self.tiles):
            self.grid.addWidget(tile, index // columns, index % columns)

        for column in range(4):
            self.grid.setColumnStretch(
                column,
                1 if column < columns else 0,
            )

        self._dirty_layout = False

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if hasattr(self, "grid") and self.tiles:
            if self._column_count() != self._columns or self._dirty_layout:
                self._layout_tiles()

        if hasattr(self, "toast") and self.toast.isVisible():
            self.toast.reposition()

    def update_completeness(self):
        if not self.resume:
            self.progress.setValue(0)
            self.percent_label.setText("0%")
            self.progress_text.setText("0 of 0 sections filled")
            self._next_section = None
            self.next_button.hide()
            return

        active_sections = self.resume.get("active_sections", [])
        sections = self.resume.get("sections", {})

        total = len(active_sections)
        filled = 0
        next_section = None

        for section in active_sections:
            records = sections.get(section, [])
            if section_record_count(section, records) > 0:
                filled += 1
            elif next_section is None:
                next_section = section

        percent = round((filled / total) * 100) if total else 0
        self.progress.setValue(percent)
        self.percent_label.setText(f"{percent}%")
        self.progress_text.setText(
            f"{filled} of {total} sections filled"
        )

        if total and next_section:
            self._next_section = next_section
            self.next_button.setText(f"Next: {next_section}  →")
            self.next_button.setToolTip(
                f"Continue with {next_section} — the first empty section"
            )
            self.next_button.show()
        elif total and filled == total:
            self._next_section = ""
            self.next_button.setText("All set — preview & export  →")
            self.next_button.setToolTip(
                "Every section is filled in. Choose a template and export."
            )
            self.next_button.show()
        else:
            self._next_section = None
            self.next_button.hide()

    def _open_next_step(self):
        if self._next_section == "":
            self.export_pdf()
        elif self._next_section:
            self.open_section(self._next_section)

    # -- section dialogs ----------------------------------------------------

    def open_section(self, section):
        if not self.resume:
            return

        records = self.resume.setdefault("sections", {}).setdefault(
            section,
            [{}],
        )

        dialog = SectionDialog(section, records, self)
        self.active_section_dialog = dialog

        try:
            result = dialog.exec()

            if result == QDialog.Accepted:
                self.resume["sections"][section] = dialog.records
                self.ensure_required_sections()
                self.resume["updated_at"] = datetime.now().isoformat(
                    timespec="seconds"
                )

                self.save_callback(self.resume)
                self.update_header()
                self.refresh_tiles()

        finally:
            if self.active_section_dialog is dialog:
                self.active_section_dialog = None

    def collect_active_section_dialog(self):
        dialog = self.active_section_dialog

        if dialog is None:
            return

        dialog.collect_card_values()
        self.resume["sections"][dialog.section_name] = dialog.records
        self.ensure_required_sections()

    def add_more_sections(self):
        if not self.resume:
            return

        dialog = AddSectionDialog(
            self.resume.get("active_sections", []),
            self,
        )

        if dialog.exec() != QDialog.Accepted:
            return

        selected_sections = [
            section
            for section in dialog.selected_sections
            if section != "Personal Details"
        ]

        for required_section in REQUIRED_SECTIONS:
            if required_section not in selected_sections:
                selected_sections.append(required_section)

        self.resume["active_sections"] = [
            "Personal Details"
        ] + selected_sections

        for section in selected_sections:
            self.resume.setdefault("sections", {}).setdefault(
                section,
                [{}],
            )

        self.resume["updated_at"] = datetime.now().isoformat(
            timespec="seconds"
        )
        self.save_callback(self.resume)
        self.refresh_tiles()
        self.show_toast("Sections updated")

    def manage_sections(self):
        if not self.resume:
            return

        dialog = ManageSectionsDialog(
            self.resume.get("active_sections", []),
            self,
        )

        if dialog.exec() != QDialog.Accepted:
            return

        selected = [
            section
            for section in dialog.selected_sections
            if section != "Personal Details"
        ]

        self.resume["active_sections"] = [
            "Personal Details"
        ] + selected

        self.ensure_required_sections()
        self.resume["updated_at"] = datetime.now().isoformat(
            timespec="seconds"
        )
        self.save_callback(self.resume)
        self.refresh_tiles()
        self.show_toast("Sections updated")

    # -- save / export / back ----------------------------------------------

    def save_resume(self):
        if not self.resume:
            return

        self.sync_before_persist()
        self.resume["updated_at"] = datetime.now().isoformat(
            timespec="seconds"
        )
        self.save_callback(self.resume)
        self.update_completeness()
        self.show_toast("Resume saved")

    def export_pdf(self):
        if not self.resume:
            return

        self.sync_before_persist()
        self.pdf_callback(self.resume)

    def go_back(self):
        if self.resume:
            self.sync_before_persist()
            self.resume["updated_at"] = datetime.now().isoformat(
                timespec="seconds"
            )
            self.save_callback(self.resume)

        self.back_callback()

    def show_toast(self, message):
        self.toast.show_message(message)


# ---------------------------------------------------------------------------
# Main page
# ---------------------------------------------------------------------------


class MainPage(QWidget):
    def __init__(
        self,
        create_callback,
        open_callback,
        delete_callback,
        pdf_callback,
        resumes_changed_callback=None,
    ):
        super().__init__()

        self.create_callback = create_callback
        self.open_callback = open_callback
        self.delete_callback = delete_callback
        self.pdf_callback = pdf_callback
        self.resumes_changed_callback = resumes_changed_callback

        self.resumes = []
        self._query = ""
        self._sort_key = "recent"

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # -- hero header ----------------------------------------------------
        header = QFrame()
        header.setObjectName("appHeader")
        header.setFixedHeight(118)

        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(22, 20, 22, 20)
        header_layout.setSpacing(14)

        mark = QLabel("CV")
        mark.setFixedSize(46, 46)
        mark.setAlignment(Qt.AlignCenter)
        mark.setStyleSheet(
            """
            QLabel {
                background: rgba(255, 255, 255, 0.18);
                color: white;
                border: 1px solid rgba(255, 255, 255, 0.30);
                border-radius: 14px;
                font-size: 17px;
                font-weight: 800;
            }
            """
        )

        title_column = QVBoxLayout()
        title_column.setSpacing(2)

        title = QLabel(APP_NAME)
        title.setStyleSheet(
            "color: white; font-size: 21px; font-weight: 700;"
        )

        tagline = QLabel(APP_TAGLINE)
        tagline.setStyleSheet(
            "color: rgba(255, 255, 255, 0.82); font-size: 11.5px;"
        )

        title_column.addWidget(title)
        title_column.addWidget(tagline)

        self.import_button = QPushButton("Import")
        self.import_button.setObjectName("headerGhostButton")
        self.import_button.setCursor(Qt.PointingHandCursor)
        self.import_button.setToolTip(
            "Import a resume from PDF, DOCX or TXT (Ctrl+I)"
        )
        self.import_button.clicked.connect(self.import_resume)

        header_layout.addWidget(mark)
        header_layout.addLayout(title_column, 1)
        header_layout.addWidget(self.import_button)

        root.addWidget(header)

        # -- body -----------------------------------------------------------
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)

        self.content = QWidget()
        self.content.setStyleSheet(f"background: {BACKGROUND};")

        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(20, 18, 20, 26)
        self.content_layout.setSpacing(14)

        top_row = QHBoxLayout()
        top_row.setSpacing(9)

        section_title = QLabel("Your resumes")
        section_title.setStyleSheet(
            f"color: {TEXT}; font-size: 16px; font-weight: 700;"
        )

        self.count_label = QLabel("0")
        self.count_label.setStyleSheet(_pill_style(BRAND_SOFT, BRAND_DARK))

        self.new_button = QPushButton("＋  New resume")
        self.new_button.setCursor(Qt.PointingHandCursor)
        self.new_button.setMinimumHeight(38)
        self.new_button.setStyleSheet(primary_button())
        self.new_button.setToolTip("Create a new resume (Ctrl+N)")
        self.new_button.clicked.connect(self.create_callback)

        top_row.addWidget(section_title)
        top_row.addWidget(self.count_label)
        top_row.addStretch(1)
        top_row.addWidget(self.new_button)

        self.content_layout.addLayout(top_row)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(9)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by name, title or email…")
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumHeight(40)
        self.search.textChanged.connect(self._on_search)
        toolbar.addWidget(self.search, 1)

        self.sort_combo = QComboBox()
        self.sort_combo.setMinimumHeight(40)
        self.sort_combo.setToolTip("Sort your resumes")
        self.sort_combo.addItem("Recently edited", "recent")
        self.sort_combo.addItem("Oldest first", "oldest")
        self.sort_combo.addItem("Name A–Z", "name")
        self.sort_combo.addItem("By template", "template")
        self.sort_combo.currentIndexChanged.connect(self._on_sort_changed)
        toolbar.addWidget(self.sort_combo)

        self.content_layout.addLayout(toolbar)

        self.list_layout = QVBoxLayout()
        self.list_layout.setSpacing(12)
        self.content_layout.addLayout(self.list_layout)
        self.content_layout.addStretch(1)

        self.scroll.setWidget(self.content)
        root.addWidget(self.scroll, 1)

        self.toast = Toast(self)

        # shortcuts
        self._new_shortcut = _bind_shortcut(
            self,
            "Ctrl+N",
            self.create_callback,
        )
        self._import_shortcut = _bind_shortcut(
            self,
            "Ctrl+I",
            self.import_resume,
        )

    # -- data ---------------------------------------------------------------

    def set_resumes(self, resumes):
        self.resumes = [
            resume for resume in (resumes or []) if isinstance(resume, dict)
        ]
        self.count_label.setText(str(len(self.resumes)))
        self.search.setVisible(bool(self.resumes))
        self.sort_combo.setVisible(bool(self.resumes))
        self._render_list()

    def _on_search(self, text):
        self._query = str(text or "").strip().lower()
        self._render_list()

    def _on_sort_changed(self, _index):
        self._sort_key = self.sort_combo.currentData() or "recent"
        self._render_list()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "toast") and self.toast.isVisible():
            self.toast.reposition()

    def show_toast(self, message):
        self.toast.show_message(message)

    def _resume_search_blob(self, resume):
        personal = _personal_record(resume)
        parts = [
            _resume_display_name(resume),
            _plain(personal.get("Professional Title", "")),
            _plain(personal.get("Email", "")),
        ]
        return " ".join(parts).lower()

    def _filtered_resumes(self):
        if self._query:
            resumes = [
                resume
                for resume in self.resumes
                if self._query in self._resume_search_blob(resume)
            ]
        else:
            resumes = list(self.resumes)

        if self._sort_key == "oldest":
            return sorted(
                resumes,
                key=lambda resume: str(
                    resume.get("updated_at")
                    or resume.get("created_at")
                    or ""
                ),
            )
        if self._sort_key == "name":
            return sorted(
                resumes,
                key=lambda resume: _resume_display_name(resume).casefold(),
            )
        if self._sort_key == "template":
            def template_key(resume):
                folder = str(resume.get("template_name", "") or "")
                return (
                    TEMPLATE_DISPLAY_NAMES.get(folder, folder or "zzzz").casefold(),
                    _resume_display_name(resume).casefold(),
                )

            return sorted(resumes, key=template_key)

        return sorted(
            resumes,
            key=lambda resume: str(
                resume.get("updated_at")
                or resume.get("created_at")
                or ""
            ),
            reverse=True,
        )

    def _clear_list(self):
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _render_list(self):
        self._clear_list()

        if not self.resumes:
            self.list_layout.addWidget(self._build_empty_state())
            return

        filtered = self._filtered_resumes()

        if not filtered:
            empty_search = QLabel(
                "No resumes match your search.\nTry a different name, "
                "title or email."
            )
            empty_search.setAlignment(Qt.AlignCenter)
            empty_search.setWordWrap(True)
            empty_search.setStyleSheet(
                f"color: {MUTED}; font-size: 12.5px; padding: 40px 10px;"
            )
            self.list_layout.addWidget(empty_search)
            return

        for resume in filtered:
            self.list_layout.addWidget(self._build_resume_card(resume))

    # -- cards --------------------------------------------------------------

    def _build_resume_card(self, resume):
        card = QFrame()
        card.setObjectName("resumeCard")
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(11)

        personal = _personal_record(resume)
        name = _resume_display_name(resume)
        title = _plain(personal.get("Professional Title", ""))
        email = _plain(personal.get("Email", ""))

        top_row = QHBoxLayout()
        top_row.setSpacing(12)

        avatar = QLabel(_initials(name))
        avatar.setFixedSize(46, 46)
        avatar.setAlignment(Qt.AlignCenter)
        avatar.setStyleSheet(
            f"""
            QLabel {{
                background: {BRAND_SOFT};
                color: {BRAND_DARK};
                border-radius: 14px;
                font-size: 15px;
                font-weight: 700;
            }}
            """
        )

        text_column = QVBoxLayout()
        text_column.setSpacing(2)

        name_label = QLabel(name)
        name_label.setStyleSheet(
            f"color: {TEXT}; font-size: 15.5px; font-weight: 700;"
        )
        name_label.setToolTip(name)

        if title:
            subtitle_text = title
        elif email:
            subtitle_text = email
        else:
            subtitle_text = "Add your details to get started"

        subtitle = QLabel(subtitle_text)
        subtitle.setStyleSheet(
            f"color: {MUTED}; font-size: 12px;"
        )
        subtitle.setToolTip(subtitle_text)

        text_column.addWidget(name_label)
        text_column.addWidget(subtitle)

        resume_id = resume.get("id")
        more_button = QToolButton()
        more_button.setObjectName("menuDotButton")
        more_button.setText("⋯")
        more_button.setFixedSize(32, 32)
        more_button.setCursor(Qt.PointingHandCursor)
        more_button.setPopupMode(QToolButton.InstantPopup)
        more_button.setToolTip("More actions")

        card_menu = QMenu(more_button)
        open_action = QAction("Open resume", card_menu)
        open_action.triggered.connect(
            lambda checked=False, rid=resume_id: self.open_callback(rid)
        )
        export_action = QAction("Preview & export PDF", card_menu)
        export_action.triggered.connect(
            lambda checked=False, item=resume: self.pdf_callback(item)
        )
        duplicate_action = QAction("Duplicate resume", card_menu)
        duplicate_action.triggered.connect(
            lambda checked=False, item=resume: self.duplicate_resume(item)
        )
        delete_action = QAction("Delete resume", card_menu)
        delete_action.triggered.connect(
            lambda checked=False, rid=resume_id: self.delete_callback(rid)
        )
        card_menu.addAction(open_action)
        card_menu.addAction(export_action)
        card_menu.addAction(duplicate_action)
        card_menu.addSeparator()
        card_menu.addAction(delete_action)
        more_button.setMenu(card_menu)

        top_row.addWidget(avatar)
        top_row.addLayout(text_column, 1)
        top_row.addWidget(more_button, 0, Qt.AlignTop)

        layout.addLayout(top_row)

        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(8)

        updated_text = _format_updated(resume.get("updated_at", ""))
        if updated_text:
            updated_label = QLabel(updated_text)
            updated_label.setStyleSheet(
                f"color: {FAINT}; font-size: 11px;"
            )
            bottom_row.addWidget(updated_label)

        template_name = str(resume.get("template_name", "") or "").strip()
        if template_name:
            display_name = TEMPLATE_DISPLAY_NAMES.get(
                template_name,
                template_name,
            )
            template_pill = QLabel(display_name)
            template_pill.setStyleSheet(
                _pill_style(BRAND_SOFT, BRAND_DARK)
            )
            bottom_row.addWidget(template_pill)

        bottom_row.addStretch(1)

        pdf_button = QPushButton("Export PDF")
        pdf_button.setCursor(Qt.PointingHandCursor)
        pdf_button.setMinimumHeight(34)
        pdf_button.setStyleSheet(neutral_button())
        pdf_button.setToolTip("Preview templates and export this resume as PDF")
        pdf_button.clicked.connect(
            lambda checked=False, item=resume: self.pdf_callback(item)
        )

        open_button = QPushButton("Open")
        open_button.setCursor(Qt.PointingHandCursor)
        open_button.setMinimumHeight(34)
        open_button.setStyleSheet(primary_button())
        open_button.setToolTip("Edit this resume")
        open_button.clicked.connect(
            lambda checked=False, rid=resume_id: self.open_callback(rid)
        )

        bottom_row.addWidget(pdf_button)
        bottom_row.addWidget(open_button)

        layout.addLayout(bottom_row)
        return card

    def _build_empty_state(self):
        card = QFrame()
        card.setObjectName("emptyCard")
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(28, 34, 28, 34)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignCenter)

        icon = QLabel("📄")
        icon.setFixedSize(68, 68)
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet(
            f"""
            QLabel {{
                background: {BRAND_SOFT};
                border-radius: 34px;
                font-size: 28px;
            }}
            """
        )

        headline = QLabel("Start your first resume")
        headline.setAlignment(Qt.AlignCenter)
        headline.setStyleSheet(
            f"color: {TEXT}; font-size: 18px; font-weight: 700;"
        )

        description = QLabel(
            "Build one from scratch or import an existing PDF, DOCX or "
            "TXT file. Everything stays private on your computer."
        )
        description.setAlignment(Qt.AlignCenter)
        description.setWordWrap(True)
        description.setStyleSheet(
            f"color: {MUTED}; font-size: 12.5px;"
        )
        description.setMinimumWidth(300)
        description.setMaximumWidth(360)
        description.setMinimumHeight(58)

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        buttons.setAlignment(Qt.AlignCenter)

        create_button = QPushButton("＋  Create resume")
        create_button.setCursor(Qt.PointingHandCursor)
        create_button.setMinimumHeight(38)
        create_button.setStyleSheet(primary_button())
        create_button.clicked.connect(self.create_callback)

        import_button = QPushButton("Import a file")
        import_button.setCursor(Qt.PointingHandCursor)
        import_button.setMinimumHeight(38)
        import_button.setStyleSheet(neutral_button())
        import_button.clicked.connect(self.import_resume)

        buttons.addWidget(create_button)
        buttons.addWidget(import_button)

        layout.addWidget(icon, 0, Qt.AlignHCenter)
        layout.addWidget(headline)
        layout.addWidget(description, 0, Qt.AlignHCenter)
        layout.addSpacing(4)
        layout.addLayout(buttons)

        return card

    # -- import / lookup ----------------------------------------------------

    def import_resume(self):
        source_path, _ = QFileDialog.getOpenFileName(
            self,
            "Import resume",
            "",
            "Documents (*.pdf *.docx *.txt);;All files (*)",
        )

        if not source_path:
            return

        try:
            resume = import_resume_file(source_path)
        except ResumeImportError as exc:
            QMessageBox.warning(self, "Import failed", str(exc))
            return
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Import failed", str(exc))
            return

        try:
            resumes = load_resumes()
            resumes.append(resume)
            save_resumes(resumes)
        except OSError as exc:
            QMessageBox.critical(self, "Save failed", str(exc))
            return

        self.set_resumes(load_resumes())

        if callable(self.resumes_changed_callback):
            self.resumes_changed_callback()

        source_name = resume.get("import_source", "selected file")
        resume_id = resume.get("id")

        answer = QMessageBox.information(
            self,
            "Import complete",
            f"Resume imported successfully from:\n{source_name}\n\n"
            "Open it now to review and edit the imported details?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )

        if answer == QMessageBox.Yes and resume_id:
            self.open_callback(resume_id)

    def duplicate_resume(self, resume):
        if not isinstance(resume, dict):
            return

        duplicate = copy.deepcopy(resume)
        duplicate["id"] = str(uuid.uuid4())
        now = datetime.now().isoformat(timespec="seconds")
        duplicate["created_at"] = now
        duplicate["updated_at"] = now

        sections = duplicate.setdefault("sections", {})
        personal_list = sections.get("Personal Details")
        if isinstance(personal_list, list) and personal_list:
            personal = personal_list[0]
            if isinstance(personal, dict):
                current = _plain(personal.get("Full Name", "")).strip()
                if current:
                    personal["Full Name"] = f"{current} (copy)"

        try:
            resumes = load_resumes()
            resumes.append(duplicate)
            save_resumes(resumes)
        except OSError as exc:
            QMessageBox.critical(self, "Save failed", str(exc))
            return

        self.set_resumes(load_resumes())

        if callable(self.resumes_changed_callback):
            self.resumes_changed_callback()

        self.show_toast("Resume duplicated")

    def get_resume(self, resume_id):
        for resume in self.resumes:
            if resume.get("id") == resume_id:
                return resume

        for resume in load_resumes():
            if resume.get("id") == resume_id:
                return resume

        return None


# ---------------------------------------------------------------------------
# Legacy helpers kept for backwards compatibility
# ---------------------------------------------------------------------------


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
        raise ValueError(
            f"Could not read template '{path.name}': {exc}"
        ) from exc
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
        photo_url = QUrl.fromLocalFile(
            str(Path(str(photo_path)).resolve())
        ).toString()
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
        str(value)
        for value in (
            personal.get("Email", ""),
            personal.get("Phone", ""),
            personal.get("City / Country", ""),
            personal.get("LinkedIn", ""),
            personal.get("GitHub", ""),
            personal.get("Personal Website", ""),
        )
        if value
    )
    values["contact"] = html.escape(contact, quote=True)
    values["photo"] = photo_html
    values["content"] = content
    return values
