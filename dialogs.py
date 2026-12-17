import logging

from PySide6.QtCore import QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QKeySequence, QShortcut, QTextDocument
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from config import (
    ALL_SECTIONS,
    BACKGROUND,
    REQUIRED_SECTIONS,
    SECTION_DESCRIPTIONS,
    SECTION_FIELDS,
    SECTION_ICONS,
    SINGLE_SECTIONS,
    TEMPLATE_CATEGORIES,
    TEMPLATE_CATEGORY_LABELS,
    TEMPLATE_DISPLAY_NAMES,
)
from storage import neutral_button, primary_button
from template_engine import (
    apply_template_bundle,
    list_template_folders,
    read_template_bundle,
)
from theme import (
    BRAND_DARK,
    BRAND_SOFT,
    DANGER,
    MUTED,
    TEXT,
)
from widgets import EntryCard

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Shared building blocks
# ---------------------------------------------------------------------------


class DialogHeader(QFrame):
    """White header bar used by every dialog."""

    def __init__(self, title, subtitle="", parent=None):
        super().__init__(parent)
        self.setObjectName("dialogHeader")
        self.setFixedHeight(78)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(22, 13, 18, 13)
        layout.setSpacing(12)

        text_column = QVBoxLayout()
        text_column.setSpacing(2)

        self.title_label = QLabel(title)
        self.title_label.setStyleSheet(
            f"color: {TEXT}; font-size: 18px; font-weight: 700;"
        )

        self.subtitle_label = QLabel(subtitle)
        self.subtitle_label.setWordWrap(True)
        self.subtitle_label.setStyleSheet(
            f"color: {MUTED}; font-size: 11.5px;"
        )
        self.subtitle_label.setVisible(bool(subtitle))

        text_column.addWidget(self.title_label)
        text_column.addWidget(self.subtitle_label)

        layout.addLayout(text_column, 1)

        self.actions = QHBoxLayout()
        self.actions.setSpacing(8)
        layout.addLayout(self.actions)

    def add_action(self, widget):
        self.actions.addWidget(widget)
        return widget

    def set_subtitle(self, text):
        self.subtitle_label.setText(text)
        self.subtitle_label.setVisible(bool(text))


class DialogFooter(QFrame):
    """White footer bar with left and right action slots."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("dialogFooter")
        self.setFixedHeight(68)

        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(22, 12, 22, 12)
        self.layout.setSpacing(10)

        self.left = QHBoxLayout()
        self.left.setSpacing(10)
        self.layout.addLayout(self.left)

        self.layout.addStretch()

        self.right = QHBoxLayout()
        self.right.setSpacing(10)
        self.layout.addLayout(self.right)


def _make_button(text, kind="neutral", min_height=38):
    button = QPushButton(text)
    button.setCursor(Qt.PointingHandCursor)
    button.setMinimumHeight(min_height)
    if kind == "primary":
        button.setStyleSheet(primary_button())
    else:
        button.setStyleSheet(neutral_button())
    return button


def _icon_bubble(icon_text, size=28, font_size=14):
    label = QLabel(icon_text)
    label.setFixedSize(size, size)
    label.setAlignment(Qt.AlignCenter)
    label.setStyleSheet(
        f"""
        QLabel {{
            background: {BRAND_SOFT};
            color: {BRAND_DARK};
            border-radius: {max(7, size // 3)}px;
            font-size: {font_size}px;
        }}
        """
    )
    return label


# ---------------------------------------------------------------------------
# Section editor dialog
# ---------------------------------------------------------------------------


class SectionDialog(QDialog):
    def __init__(self, section_name, records, parent=None):
        super().__init__(parent)

        self.section_name = section_name

        if section_name not in ALL_SECTIONS:
            raise ValueError(f"Unknown resume section: {section_name}")

        source_records = records if isinstance(records, list) else []

        self.records = [
            dict(item) for item in source_records if isinstance(item, dict)
        ]

        if not self.records:
            self.records = [self.empty_record()]

        if section_name in SINGLE_SECTIONS:
            self.records = [self.records[0]]

        self.cards = []

        self.setWindowTitle(section_name)
        self.resize(580, 820)
        self.setMinimumSize(440, 620)
        self.setStyleSheet(f"QDialog {{ background: {BACKGROUND}; }}")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = DialogHeader(
            f"{SECTION_ICONS.get(section_name, '▣')}  {section_name}",
            SECTION_DESCRIPTIONS.get(section_name, ""),
        )

        self.save_button = _make_button("Done", "primary")
        self.save_button.setDefault(True)
        self.save_button.setAutoDefault(False)
        self.save_button.setToolTip("Save changes and close (Ctrl+S)")
        self.save_button.clicked.connect(self.save_and_accept)
        header.add_action(self.save_button)

        root.addWidget(header)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self.cards_container = QWidget()
        self.cards_container.setStyleSheet(f"background: {BACKGROUND};")

        self.cards_layout = QVBoxLayout(self.cards_container)
        self.cards_layout.setContentsMargins(20, 18, 20, 20)
        self.cards_layout.setSpacing(14)

        self.scroll.setWidget(self.cards_container)
        root.addWidget(self.scroll, 1)

        if section_name not in SINGLE_SECTIONS:
            footer = DialogFooter()

            self.add_button = _make_button("＋  Add entry", "primary")
            self.add_button.clicked.connect(self.add_record)
            footer.left.addWidget(self.add_button)

            self.count_label = QLabel("")
            self.count_label.setStyleSheet(
                f"color: {MUTED}; font-size: 11.5px;"
            )
            footer.right.addWidget(self.count_label)

            root.addWidget(footer)

        self._save_shortcut = QShortcut(QKeySequence("Ctrl+S"), self)
        self._save_shortcut.activated.connect(self.save_and_accept)

        self.refresh_cards()

    # -- data -------------------------------------------------------------

    def empty_record(self):
        if self.section_name == "Personal Details":
            record = {"Photo": ""}
            for field, _ in SECTION_FIELDS["Personal Details"]:
                record[field] = ""
            return record

        if self.section_name == "Professional Summary":
            return {"Summary": ""}

        if self.section_name == "Signature":
            return {"image": ""}

        fields = SECTION_FIELDS.get(self.section_name, [])
        return {field: "" for field, _ in fields}

    def collect_card_values(self):
        self.records = [card.get_record() for card in self.cards]

    def clear_cards(self):
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.cards.clear()

    # -- card list --------------------------------------------------------

    def refresh_cards(self, focus_index=None):
        self.clear_cards()

        for index, record in enumerate(self.records):
            card = EntryCard(
                section_name=self.section_name,
                index=index,
                record=record,
                move_up_callback=self.move_record_up,
                move_down_callback=self.move_record_down,
                delete_callback=self.delete_record,
                total_count=len(self.records),
                parent=self.cards_container,
            )
            self.cards.append(card)
            self.cards_layout.addWidget(card)

        self.cards_layout.addStretch()

        if hasattr(self, "count_label"):
            count = len(self.records)
            self.count_label.setText(
                "1 entry" if count == 1 else f"{count} entries"
            )

        if focus_index is not None and 0 <= focus_index < len(self.cards):
            card = self.cards[focus_index]
            QTimer.singleShot(
                0,
                lambda: self.focus_and_scroll_to_card(card),
            )

    def focus_and_scroll_to_card(self, card):
        self.scroll.ensureWidgetVisible(card, 0, 20)
        card.focus_first_input()

    def add_record(self):
        if self.section_name in SINGLE_SECTIONS:
            return

        self.collect_card_values()
        self.records.append(self.empty_record())
        self.refresh_cards(focus_index=len(self.records) - 1)

    def delete_record(self, index):
        self.collect_card_values()

        if index < 0 or index >= len(self.records):
            return

        if len(self.records) == 1:
            self.records = [self.empty_record()]
            self.refresh_cards(focus_index=0)
            return

        self.records.pop(index)
        next_index = min(index, len(self.records) - 1)
        self.refresh_cards(focus_index=next_index)

    def move_record_up(self, index):
        self.collect_card_values()

        if index <= 0 or index >= len(self.records):
            return

        self.records[index - 1], self.records[index] = (
            self.records[index],
            self.records[index - 1],
        )
        self.refresh_cards(focus_index=index - 1)

    def move_record_down(self, index):
        self.collect_card_values()

        if index < 0 or index >= len(self.records) - 1:
            return

        self.records[index + 1], self.records[index] = (
            self.records[index],
            self.records[index + 1],
        )
        self.refresh_cards(focus_index=index + 1)

    # -- lifecycle --------------------------------------------------------

    def show_info(self):
        message = (
            "Press Done to save all changes.\n\n"
            "Use “Add entry” to create a new item, the arrows to reorder "
            "items and the trash button to remove one."
        )

        if self.section_name == "Personal Details":
            message += (
                "\n\nThe photo is optional and is automatically converted "
                "to a standard 3:4 portrait format."
            )

        QMessageBox.information(self, self.section_name, message)

    def closeEvent(self, event):
        self.collect_card_values()
        event.accept()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.save_and_accept()
            return
        super().keyPressEvent(event)

    def save_and_accept(self):
        self.collect_card_values()

        if self.section_name in SINGLE_SECTIONS:
            self.records = [self.records[0]]

        self.accept()


# ---------------------------------------------------------------------------
# Add sections dialog
# ---------------------------------------------------------------------------


class AddSectionDialog(QDialog):
    def __init__(self, active_sections, parent=None):
        super().__init__(parent)

        self.selected_sections = []
        self.active_sections = list(active_sections or [])

        self.setWindowTitle("Add sections")
        self.resize(460, 640)
        self.setMinimumSize(400, 520)
        self.setStyleSheet(f"QDialog {{ background: {BACKGROUND}; }}")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = DialogHeader(
            "Add sections",
            "Pick the sections you want in your resume. You can reorder or "
            "hide them later from Manage.",
        )
        root.addWidget(header)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)

        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(20, 16, 20, 16)
        scroll_layout.setSpacing(9)

        self.checkboxes = []

        for section in ALL_SECTIONS:
            if section == "Personal Details":
                continue
            if section in REQUIRED_SECTIONS:
                continue

            checkbox = QPushButton(
                f"{SECTION_ICONS.get(section, '▣')}    {section}"
            )
            checkbox.setObjectName("sectionChoice")
            checkbox.setCheckable(True)
            checkbox.setChecked(section in self.active_sections)
            checkbox.setCursor(Qt.PointingHandCursor)
            checkbox.setToolTip(SECTION_DESCRIPTIONS.get(section, ""))
            checkbox.setMinimumHeight(46)
            checkbox.toggled.connect(self._update_submit_button)

            self.checkboxes.append(checkbox)
            scroll_layout.addWidget(checkbox)

        note = QLabel(
            "ℹ  Professional Summary and Signature are always included."
        )
        note.setWordWrap(True)
        note.setStyleSheet(
            f"color: {MUTED}; font-size: 11px; padding: 6px 2px 0 2px;"
        )
        scroll_layout.addWidget(note)
        scroll_layout.addStretch()

        self.scroll.setWidget(scroll_content)
        root.addWidget(self.scroll, 1)

        footer = DialogFooter()

        cancel = _make_button("Cancel")
        cancel.clicked.connect(self.reject)

        self.add_button = _make_button("Apply selection", "primary")
        self.add_button.clicked.connect(self.accept_selection)

        footer.right.addWidget(cancel)
        footer.right.addWidget(self.add_button)
        root.addWidget(footer)

        self._update_submit_button()

    def selected_count(self):
        return sum(1 for button in self.checkboxes if button.isChecked())

    def _update_submit_button(self, *_args):
        count = self.selected_count()
        suffix = f" ({count})" if count else ""
        self.add_button.setText(f"Apply selection{suffix}")
        self.add_button.setEnabled(count > 0)

    def accept_selection(self):
        selectable_sections = [
            section
            for section in ALL_SECTIONS
            if section != "Personal Details"
            and section not in REQUIRED_SECTIONS
        ]
        self.selected_sections = [
            section
            for button, section in zip(self.checkboxes, selectable_sections)
            if button.isChecked()
        ]
        self.accept()


# ---------------------------------------------------------------------------
# Manage sections dialog
# ---------------------------------------------------------------------------


class ManageSectionsDialog(QDialog):
    def __init__(self, active_sections, parent=None):
        super().__init__(parent)

        self.selected_sections = []
        self.items = [
            {"section": section, "visible": True}
            for section in (active_sections or [])
            if section != "Personal Details"
        ]

        self.setWindowTitle("Manage sections")
        self.resize(500, 640)
        self.setMinimumSize(420, 520)
        self.setStyleSheet(f"QDialog {{ background: {BACKGROUND}; }}")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = DialogHeader(
            "Manage sections",
            "Reorder sections or hide the ones you do not need. Required "
            "sections stay visible.",
        )
        root.addWidget(header)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)

        self.list_container = QWidget()
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setContentsMargins(20, 16, 20, 16)
        self.list_layout.setSpacing(9)

        self.scroll.setWidget(self.list_container)
        root.addWidget(self.scroll, 1)

        footer = DialogFooter()

        cancel = _make_button("Cancel")
        cancel.clicked.connect(self.reject)

        save = _make_button("Save changes", "primary")
        save.clicked.connect(self._apply)

        footer.right.addWidget(cancel)
        footer.right.addWidget(save)
        root.addWidget(footer)

        self._rebuild_rows()

    def _clear_rows(self):
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _rebuild_rows(self):
        self._clear_rows()

        for index, item in enumerate(self.items):
            section = item["section"]
            required = section in REQUIRED_SECTIONS

            row = QFrame()
            row.setObjectName("manageRow")
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(10, 8, 8, 8)
            row_layout.setSpacing(8)

            checkbox = QCheckBox()
            checkbox.setChecked(item["visible"])
            checkbox.setToolTip(
                "Always included in your resume"
                if required
                else "Show this section in your resume"
            )
            if required:
                checkbox.setEnabled(False)
            else:
                checkbox.toggled.connect(
                    lambda checked, target=item: target.__setitem__(
                        "visible", checked
                    )
                )

            row_layout.addWidget(checkbox)
            row_layout.addWidget(
                _icon_bubble(SECTION_ICONS.get(section, "▣"))
            )

            name = QLabel(section)
            name.setStyleSheet(
                f"color: {TEXT}; font-size: 13px; font-weight: 600;"
            )
            name.setToolTip(SECTION_DESCRIPTIONS.get(section, ""))
            row_layout.addWidget(name, 1)

            if required:
                badge = QLabel("Required")
                badge.setStyleSheet(
                    f"""
                    QLabel {{
                        background: {BRAND_SOFT};
                        color: {BRAND_DARK};
                        border-radius: 8px;
                        padding: 3px 8px;
                        font-size: 10.5px;
                        font-weight: 600;
                    }}
                    """
                )
                row_layout.addWidget(badge)

            up = QPushButton("↑")
            up.setObjectName("iconButton")
            up.setFixedSize(30, 30)
            up.setCursor(Qt.PointingHandCursor)
            up.setToolTip("Move up")
            up.setEnabled(index > 0)
            up.clicked.connect(
                lambda checked=False, i=index: self._move(i, -1)
            )

            down = QPushButton("↓")
            down.setObjectName("iconButton")
            down.setFixedSize(30, 30)
            down.setCursor(Qt.PointingHandCursor)
            down.setToolTip("Move down")
            down.setEnabled(index < len(self.items) - 1)
            down.clicked.connect(
                lambda checked=False, i=index: self._move(i, 1)
            )

            row_layout.addWidget(up)
            row_layout.addWidget(down)
            self.list_layout.addWidget(row)

        self.list_layout.addStretch()

    def _move(self, index, delta):
        target = index + delta
        if target < 0 or target >= len(self.items):
            return
        self.items[index], self.items[target] = (
            self.items[target],
            self.items[index],
        )
        self._rebuild_rows()

    def _apply(self):
        ordered = [
            item["section"] for item in self.items if item["visible"]
        ]
        for section in REQUIRED_SECTIONS:
            if section not in ordered:
                ordered.append(section)
        self.selected_sections = ordered
        self.accept()


# ---------------------------------------------------------------------------
# Template picker / PDF export dialog
# ---------------------------------------------------------------------------


class TemplateDialog(QDialog):
    DEFAULT_ITEM = "Default layout"

    def __init__(
        self,
        resume,
        fallback_html,
        initial_template_name="",
        parent=None,
    ):
        super().__init__(parent)

        self.initial_template_name = (
            initial_template_name.strip()
            if isinstance(initial_template_name, str)
            else ""
        )

        self.resume = resume
        self.fallback_html = fallback_html
        self.template_paths = {}

        self._document = QTextDocument()
        self._selected_html = fallback_html
        self._selected_base_url = QUrl()

        self.setWindowTitle("Preview & export PDF")
        self.resize(1040, 740)
        self.setMinimumSize(820, 600)
        self.setStyleSheet(f"QDialog {{ background: {BACKGROUND}; }}")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = DialogHeader(
            "Preview & export PDF",
            "Choose a template, check the live preview and export a "
            "print-ready A4 PDF.",
        )
        root.addWidget(header)

        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(20, 18, 20, 14)
        body_layout.setSpacing(16)

        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)

        # -- left panel ---------------------------------------------------
        left = QFrame()
        left.setObjectName("sidePanel")
        left.setMinimumWidth(220)
        left.setMaximumWidth(280)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(12, 14, 12, 12)
        left_layout.setSpacing(10)

        templates_title = QLabel("LAYOUTS")
        templates_title.setStyleSheet(
            f"color: {MUTED}; font-size: 10.5px; font-weight: 700; "
            "letter-spacing: 1px; padding-left: 2px;"
        )
        left_layout.addWidget(templates_title)

        self.filter_combo = QComboBox()
        self.filter_combo.setToolTip("Show layouts from one collection")
        self.filter_combo.addItem("All layouts", "")
        self.filter_combo.addItem("Designed", "Designed")
        self.filter_combo.addItem("Formal (LaTeX-style)", "Formal")
        self.filter_combo.currentIndexChanged.connect(self._apply_filter)
        left_layout.addWidget(self.filter_combo)

        self.template_list = QListWidget()
        self.template_list.setSpacing(4)
        self.template_list.setCursor(Qt.PointingHandCursor)
        self.template_list.itemDoubleClicked.connect(
            lambda _item: self.accept()
        )
        left_layout.addWidget(self.template_list, 1)

        refresh_button = _make_button("↻  Refresh templates", "neutral", 34)
        refresh_button.clicked.connect(self.reload_templates)
        left_layout.addWidget(refresh_button)

        splitter.addWidget(left)

        # -- right preview ------------------------------------------------
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(8)

        preview_toolbar = QHBoxLayout()
        preview_toolbar.setSpacing(8)

        self.preview_name_label = QLabel(self.DEFAULT_ITEM)
        self.preview_name_label.setStyleSheet(
            f"color: {TEXT}; font-size: 13px; font-weight: 700;"
        )
        preview_toolbar.addWidget(self.preview_name_label)
        preview_toolbar.addStretch(1)

        zoom_label = QLabel("Zoom")
        zoom_label.setStyleSheet(f"color: {MUTED}; font-size: 11.5px;")
        preview_toolbar.addWidget(zoom_label)

        self.zoom_combo = QComboBox()
        self.zoom_combo.setToolTip("Preview zoom level")
        self.zoom_combo.setMinimumWidth(108)
        self.zoom_combo.addItem("Fit width", None)
        for percent in (75, 100, 125, 150):
            self.zoom_combo.addItem(f"{percent}%", percent / 100.0)
        self.zoom_combo.currentIndexChanged.connect(self._apply_zoom)
        preview_toolbar.addWidget(self.zoom_combo)

        right_layout.addLayout(preview_toolbar)

        preview_card = QFrame()
        preview_card.setObjectName("previewCard")
        preview_layout = QVBoxLayout(preview_card)
        preview_layout.setContentsMargins(1, 1, 1, 1)

        self.preview = QWebEngineView()
        self.preview.setContextMenuPolicy(Qt.NoContextMenu)
        self.preview.loadStarted.connect(self._on_preview_load_started)
        self.preview.loadFinished.connect(self._on_preview_load_finished)
        preview_layout.addWidget(self.preview)

        right_layout.addWidget(preview_card, 1)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet(
            f"color: {DANGER}; font-size: 11.5px;"
        )
        self.status_label.hide()
        right_layout.addWidget(self.status_label)

        splitter.addWidget(right)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([240, 760])

        body_layout.addWidget(splitter, 1)
        root.addWidget(body, 1)

        footer = DialogFooter()

        hint = QLabel("Tip: double-click a layout to export right away.")
        hint.setStyleSheet(f"color: {MUTED}; font-size: 11.5px;")
        footer.left.addWidget(hint)

        cancel = _make_button("Cancel")
        cancel.clicked.connect(self.reject)

        self.export_button = _make_button("Export PDF", "primary")
        self.export_button.clicked.connect(self.accept)

        footer.right.addWidget(cancel)
        footer.right.addWidget(self.export_button)
        root.addWidget(footer)

        self.template_list.currentRowChanged.connect(self.update_preview)

        self.reload_templates()

    def _on_preview_load_started(self):
        logger.debug("Template preview loading started")

    def _on_preview_load_finished(self, success):
        if success:
            logger.debug(
                "Template preview loaded successfully: html_length=%d",
                len(self._selected_html),
            )
            try:
                self.preview.page().runJavaScript("window.scrollTo(0, 0);")
            except Exception:
                pass
            return

        logger.error(
            "Template preview failed to load: base_url=%s, html_length=%d",
            self._selected_base_url.toString(),
            len(self._selected_html),
        )

        self.status_label.setText(
            "Preview could not be loaded. Please check the application log."
        )
        self.status_label.show()

    def _add_template_item(self, display_name, folder_name=""):
        item = QListWidgetItem(display_name)
        item.setData(Qt.UserRole, folder_name)
        item.setSizeHint(QSize(0, 42))
        if folder_name:
            category = TEMPLATE_CATEGORIES.get(folder_name, "")
            category_label = TEMPLATE_CATEGORY_LABELS.get(category, "")
            tooltip = f"Template folder: {folder_name}"
            if category_label:
                tooltip = f"{category_label} · {tooltip}"
            item.setToolTip(tooltip)
        self.template_list.addItem(item)
        return item

    def reload_templates(self):
        current = self.template_list.currentItem()
        if current is not None:
            current_name = current.data(Qt.UserRole) or ""
        else:
            current_name = self.initial_template_name

        self.template_list.blockSignals(True)

        try:
            self.template_list.clear()
            self.template_paths.clear()

            self._add_template_item(self.DEFAULT_ITEM, "")

            for folder in list_template_folders():
                self.template_paths[folder.name] = folder
                display_name = TEMPLATE_DISPLAY_NAMES.get(
                    folder.name,
                    folder.name,
                )
                self._add_template_item(display_name, folder.name)
        finally:
            self.template_list.blockSignals(False)

        self._apply_filter(preserve_current=current_name)

    def _apply_filter(self, *_args, preserve_current=None):
        if not hasattr(self, "template_list"):
            return

        category = (
            self.filter_combo.currentData()
            if hasattr(self, "filter_combo")
            else ""
        )
        current_name = (
            preserve_current
            if preserve_current is not None
            else self._current_folder_name()
        )

        self.template_list.blockSignals(True)

        try:
            first_visible = None
            match_row = None

            for row in range(self.template_list.count()):
                item = self.template_list.item(row)
                folder_name = item.data(Qt.UserRole) or ""

                if not folder_name:
                    visible = not category
                else:
                    item_category = TEMPLATE_CATEGORIES.get(folder_name, "")
                    visible = (not category) or item_category == category

                item.setHidden(not visible)

                if visible:
                    if first_visible is None:
                        first_visible = row
                    if folder_name == current_name:
                        match_row = row

            if match_row is None:
                match_row = first_visible if first_visible is not None else 0

            self.template_list.setCurrentRow(match_row)
        finally:
            self.template_list.blockSignals(False)

        self.update_preview()

    def _apply_zoom(self, *_args):
        if not hasattr(self, "preview") or not hasattr(self, "zoom_combo"):
            return

        zoom = self.zoom_combo.currentData()

        if zoom is None:
            width = max(320, self.preview.width() - 24)
            factor = max(0.55, min(1.0, width / 840.0))
        else:
            factor = float(zoom)

        self.preview.setZoomFactor(factor)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._apply_zoom()

    def _current_folder_name(self):
        item = self.template_list.currentItem()
        if item is None:
            return ""
        return item.data(Qt.UserRole) or ""

    def update_preview(self, *_args):
        item = self.template_list.currentItem()
        folder_name = item.data(Qt.UserRole) if item is not None else ""

        if hasattr(self, "preview_name_label"):
            self.preview_name_label.setText(
                item.text() if item is not None else self.DEFAULT_ITEM
            )

        rendered_html = self.fallback_html
        warning = ""
        base_url = QUrl()

        try:
            if folder_name:
                folder = self.template_paths[folder_name]

                rendered_html, warning = apply_template_bundle(
                    folder,
                    self.resume,
                    self.fallback_html,
                )

                bundle = read_template_bundle(folder)
                base_url = bundle.get("base_url", QUrl())

                if isinstance(base_url, str):
                    base_url = QUrl(base_url)

            self._set_preview_html(rendered_html, base_url)

            if warning:
                self.status_label.setText(warning)
                self.status_label.show()
            else:
                self.status_label.clear()
                self.status_label.hide()

        except Exception as exc:
            logger.exception(
                "Template preview failed: template=%r",
                folder_name,
            )
            self._set_preview_html(self.fallback_html, QUrl())
            self.status_label.setText(
                f"Template could not be loaded: {exc}. Default layout is used."
            )
            self.status_label.show()

    def _set_preview_html(self, html, base_url):
        if not isinstance(html, str) or not html.strip():
            html = (
                "<!doctype html><html><head><meta charset='utf-8'></head>"
                "<body><p>Preview content is empty.</p></body></html>"
            )

        if not isinstance(base_url, QUrl):
            base_url = QUrl()

        self._selected_html = html
        self._selected_base_url = base_url

        self._document.setHtml(html)
        self.preview.setHtml(html, base_url)

    def selected_document(self):
        return self._document

    def selected_html(self):
        return self._selected_html

    def selected_base_url(self):
        return self._selected_base_url

    def selected_template_name(self):
        folder_name = self._current_folder_name()
        return folder_name.strip() if isinstance(folder_name, str) else ""

    def get_selected_template_info(self):
        folder_name = self._current_folder_name()
        if not folder_name:
            return None, None

        folder = self.template_paths.get(folder_name)
        if folder is None:
            return None, None

        background = None
        for filename in (
            "background.jpg",
            "background.jpeg",
            "background.png",
            "background.webp",
        ):
            candidate = folder / filename
            if candidate.is_file():
                background = candidate
                break

        return folder, background


def ensure_required_sections_in_order(active_sections):
    """Return sections with required items present, preserving order."""

    merged = []
    for section in ["Personal Details", *(active_sections or [])]:
        if isinstance(section, str) and section not in merged:
            merged.append(section)

    for section in REQUIRED_SECTIONS:
        if section not in merged:
            merged.append(section)

    return merged
