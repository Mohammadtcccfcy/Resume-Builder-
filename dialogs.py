from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
    QDialogButtonBox,
)

from PySide6.QtGui import QTextDocument
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QMessageBox

from config import (
    ALL_SECTIONS,
    BACKGROUND,
    PURPLE,
    PURPLE_DARK,
    RED,
    SECTION_FIELDS,
    SECTION_ICONS,
    SINGLE_SECTIONS,
)
from widgets import EntryCard
from storage import neutral_button, primary_button
from html_utils import SafeExternalLinkPage

from template_engine import (
    apply_template_bundle,
    list_template_folders,
    read_template_bundle,
)
import html
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)


class SectionDialog(QDialog):
    def __init__(
        self,
        section_name,
        records,
        parent=None,
    ):
        super().__init__(parent)

        self.section_name = section_name

        if section_name not in ALL_SECTIONS:
            raise ValueError(
                f"Unknown resume section: {section_name}"
            )

        source_records = (
            records
            if isinstance(records, list)
            else []
        )

        self.records = [
            dict(item)
            for item in source_records
            if isinstance(item, dict)
        ]

        if not self.records:
            self.records = [
                self.empty_record()
            ]

        if section_name in SINGLE_SECTIONS:
            self.records = [
                self.records[0]
            ]

        self.cards = []

        self.setWindowTitle(section_name)
        self.resize(480, 760)
        self.setMinimumSize(390, 600)

        self.setStyleSheet(f"""
            QDialog {{
                background: {BACKGROUND};
            }}
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

                  
        header = QFrame()
        header.setFixedHeight(58)

        header.setStyleSheet(f"""
            QFrame {{
                background: {PURPLE};
                border: none;
            }}
        """)

        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(8, 0, 8, 0)
        header_layout.setSpacing(4)

        save_button = QPushButton("✓")
        save_button.setToolTip("Save and close")
        save_button.setFixedSize(38, 38)
        save_button.setCursor(
            Qt.PointingHandCursor
        )
        save_button.setStyleSheet(
            self.top_button_style()
        )
        save_button.clicked.connect(
            self.save_and_accept
        )

        info_button = QPushButton("●")
        info_button.setToolTip(
            "Add, remove or reorder records."
        )
        info_button.setFixedSize(38, 38)
        info_button.setCursor(
            Qt.PointingHandCursor
        )
        info_button.setStyleSheet(
            self.top_button_style()
        )
        info_button.clicked.connect(
            self.show_info
        )

        title = QLabel(section_name)
        title.setAlignment(Qt.AlignCenter)

        title.setStyleSheet("""
            QLabel {
                color: white;
                background: transparent;
                border: none;
                font-size: 17px;
                font-weight: bold;
            }
        """)

        back_button = QPushButton("←")
        back_button.setToolTip("Save and close")
        back_button.setFixedSize(38, 38)
        back_button.setCursor(
            Qt.PointingHandCursor
        )
        back_button.setStyleSheet(
            self.top_button_style()
        )
        back_button.clicked.connect(
            self.save_and_accept
        )

        header_layout.addWidget(save_button)
        header_layout.addWidget(info_button)
        header_layout.addStretch()
        header_layout.addWidget(title)
        header_layout.addStretch()
        header_layout.addWidget(back_button)

        root.addWidget(header)

                              
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(
            QFrame.NoFrame
        )

        self.scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        self.cards_container = QWidget()

        self.cards_container.setStyleSheet(
            f"background: {BACKGROUND};"
        )

        self.cards_layout = QVBoxLayout(
            self.cards_container
        )

        self.cards_layout.setContentsMargins(
            10,
            10,
            10,
            90,
        )

        self.cards_layout.setSpacing(10)

        self.scroll.setWidget(
            self.cards_container
        )

        root.addWidget(self.scroll)

                           
        self.add_button = QPushButton(
            "ADD  +",
            self,
        )

        self.add_button.setFixedSize(
            92,
            48,
        )

        self.add_button.setCursor(
            Qt.PointingHandCursor
        )

        self.add_button.setStyleSheet(f"""
            QPushButton {{
                background: {PURPLE};
                color: white;
                border: none;
                border-radius: 24px;
                font-size: 13px;
                font-weight: bold;
            }}

            QPushButton:hover {{
                background: {PURPLE_DARK};
            }}

            QPushButton:pressed {{
                background: #4527A0;
            }}
        """)

        self.add_button.clicked.connect(
            self.add_record
        )

        self.add_button.setVisible(
            section_name not in SINGLE_SECTIONS
        )

        self.refresh_cards()

    def closeEvent(self, event):
        self.collect_card_values()
        event.accept()

    @staticmethod
    def top_button_style():
        return """
            QPushButton {
                color: white;
                background: transparent;
                border: none;
                font-size: 23px;
                font-weight: bold;
                padding: 0;
            }

            QPushButton:hover {
                background: rgba(255, 255, 255, 40);
                border-radius: 19px;
            }
        """

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if hasattr(self, "add_button"):
            right_margin = 18
            bottom_margin = 18

            x = (
                self.width()
                - self.add_button.width()
                - right_margin
            )

            y = (
                self.height()
                - self.add_button.height()
                - bottom_margin
            )

            self.add_button.move(x, y)
            self.add_button.raise_()

    def empty_record(self):
        if self.section_name == "Personal Details":
            record = {
                "Photo": "",
            }

            for field, _ in SECTION_FIELDS[
                "Personal Details"
            ]:
                record[field] = ""

            return record

        if self.section_name == "Professional Summary":
            return {
                "Summary": "",
            }

        if self.section_name == "Signature":
            return {
                "image": "",
            }

        fields = SECTION_FIELDS.get(
            self.section_name,
            [],
        )

        return {
            field: ""
            for field, _ in fields
        }

    def clear_cards(self):
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

        self.cards.clear()

    def refresh_cards(self, focus_index=None):
        self.clear_cards()

        for index, record in enumerate(
            self.records
        ):
            card = EntryCard(
                section_name=self.section_name,
                index=index,
                record=record,
                move_up_callback=(
                    self.move_record_up
                ),
                move_down_callback=(
                    self.move_record_down
                ),
                delete_callback=(
                    self.delete_record
                ),
                parent=self.cards_container,
            )

            self.cards.append(card)
            self.cards_layout.addWidget(card)

        self.cards_layout.addStretch()

        if (
            focus_index is not None
            and 0 <= focus_index < len(self.cards)
        ):
            card = self.cards[focus_index]

            QTimer.singleShot(
                0,
                lambda:
                self.focus_and_scroll_to_card(
                    card
                ),
            )

    def focus_and_scroll_to_card(self, card):
        self.scroll.ensureWidgetVisible(
            card,
            0,
            20,
        )

        card.focus_first_input()

    def collect_card_values(self):
        self.records = [
            card.get_record()
            for card in self.cards
        ]

    def add_record(self):
        if self.section_name in SINGLE_SECTIONS:
            return

        self.collect_card_values()

        self.records.append(
            self.empty_record()
        )

        new_index = len(self.records) - 1

        self.refresh_cards(
            focus_index=new_index
        )

    def delete_record(self, index):
        self.collect_card_values()

        if (
            index < 0
            or index >= len(self.records)
        ):
            return

        if len(self.records) == 1:
            self.records = [
                self.empty_record()
            ]

            self.refresh_cards(
                focus_index=0
            )

            return

        self.records.pop(index)

        next_index = min(
            index,
            len(self.records) - 1,
        )

        self.refresh_cards(
            focus_index=next_index
        )

    def move_record_up(self, index):
        self.collect_card_values()

        if (
            index <= 0
            or index >= len(self.records)
        ):
            return

        self.records[index - 1], self.records[index] = (
            self.records[index],
            self.records[index - 1],
        )

        self.refresh_cards(
            focus_index=index - 1
        )

    def move_record_down(self, index):
        self.collect_card_values()

        if (
            index < 0
            or index >= len(self.records) - 1
        ):
            return

        self.records[index + 1], self.records[index] = (
            self.records[index],
            self.records[index + 1],
        )

        self.refresh_cards(
            focus_index=index + 1
        )

    def show_info(self):
        message = (
            "Press ✓ to save all changes.\n\n"
            "Use ADD + to create a new item.\n\n"
            "Use ↑ and ↓ to reorder items.\n\n"
            "Use the delete button to remove an item."
        )

        if self.section_name == "Personal Details":
            message += (
                "\n\nThe photo is optional and is automatically "
                "converted to a standard 3:4 portrait format."
            )

        QMessageBox.information(
            self,
            self.section_name,
            message,
        )
        
    def collect_card_values(self):
        self.records = [
            card.get_record()
            for card in self.cards
        ]

    def save_and_accept(self):
        self.collect_card_values()

        if self.section_name in SINGLE_SECTIONS:
            self.records = [
                self.records[0]
            ]

        self.accept()

class AddSectionDialog(QDialog):
    def __init__(
        self,
        active_sections,
        parent=None,
    ):
        super().__init__(parent)

        self.selected_sections = []

        self.setWindowTitle(
            "Add More Sections"
        )

        self.resize(360, 550)

        root = QVBoxLayout(self)

        label = QLabel("Select sections:")

        label.setStyleSheet(
            "font-weight: bold;"
            "font-size: 15px;"
        )

        root.addWidget(label)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(
            QFrame.NoFrame
        )

        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(
            scroll_content
        )

        self.checkboxes = []

        for section in ALL_SECTIONS:
            if section == "Personal Details":
                continue

            checkbox = QPushButton(section)
            checkbox.setCheckable(True)

            checkbox.setChecked(
                section in active_sections
            )

            checkbox.setStyleSheet("""
                QPushButton {
                    text-align: left;
                    padding: 10px;
                    background: #EEEEEE;
                    border-radius: 6px;
                    border: none;
                }

                QPushButton:checked {
                    background: #D1C4E9;
                    color: #311B92;
                    font-weight: bold;
                }
            """)

            self.checkboxes.append(checkbox)

            scroll_layout.addWidget(
                checkbox
            )

        scroll_layout.addStretch()

        self.scroll.setWidget(
            scroll_content
        )

        root.addWidget(self.scroll)

        buttons = QHBoxLayout()

        cancel = QPushButton("Cancel")
        add = QPushButton("Add")

        cancel.setStyleSheet(
            neutral_button()
        )

        add.setStyleSheet(
            primary_button()
        )

        cancel.clicked.connect(
            self.reject
        )

        add.clicked.connect(
            self.accept_selection
        )

        buttons.addWidget(cancel)
        buttons.addWidget(add)

        root.addLayout(buttons)

    def accept_selection(self):
        self.selected_sections = [
            button.text()
            for button in self.checkboxes
            if button.isChecked()
        ]

        self.accept()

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

        self.preview = QWebEngineView()
        self.preview.loadStarted.connect(
            self._on_preview_load_started
        )
        self.preview.loadFinished.connect(
            self._on_preview_load_finished
        )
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

        self.template_list.currentRowChanged.connect(self.update_preview)

        self.reload_templates()

    def _on_preview_load_started(self):
        logger.debug(
            "Template preview loading started"
        )

    def _on_preview_load_finished(self, success):
        if success:
            logger.debug(
                "Template preview loaded successfully: "
                "html_length=%d",
                len(self._selected_html),
            )
            return

        logger.error(
            "Template preview failed to load: "
            "base_url=%s, html_length=%d",
            self._selected_base_url.toString(),
            len(self._selected_html),
        )

        self.status_label.setText(
            "Preview could not be loaded. "
            "Please check the application log."
        )
        self.status_label.show()

    def reload_templates(self):
        current = self.template_list.currentItem()
        current_text = (
            self.initial_template_name
            or (current.text() if current else self.DEFAULT_ITEM)
        )

        self.template_list.blockSignals(True)

        try:
            self.template_list.clear()
            self.template_paths.clear()

            self.template_list.addItem(self.DEFAULT_ITEM)

            for folder in list_template_folders():
                self.template_paths[folder.name] = folder
                self.template_list.addItem(folder.name)

            found_items = self.template_list.findItems(
                current_text,
                Qt.MatchExactly,
            )

            if found_items:
                self.template_list.setCurrentItem(found_items[0])
            else:
                self.template_list.setCurrentRow(0)

        finally:
            self.template_list.blockSignals(False)

        self.update_preview()

    def update_preview(self, *_args):
        item = self.template_list.currentItem()

        if item is None:
            self._set_preview_html(
                self.fallback_html,
                QUrl(),
            )
            self.status_label.hide()
            return

        template_name = item.text()
        rendered_html = self.fallback_html
        warning = ""
        base_url = QUrl()

        try:
            if template_name != self.DEFAULT_ITEM:
                folder = self.template_paths[template_name]

                rendered_html, warning = apply_template_bundle(
                    folder,
                    self.resume,
                    self.fallback_html,
                )

                bundle = read_template_bundle(folder)
                base_url = bundle.get("base_url", QUrl())

                if isinstance(base_url, str):
                    base_url = QUrl(base_url)

            self._set_preview_html(
                rendered_html,
                base_url,
            )

            if warning:
                self.status_label.setText(warning)
                self.status_label.show()
            else:
                self.status_label.clear()
                self.status_label.hide()

        except Exception as exc:
            logger.exception(
                "Template preview failed: template=%r",
                template_name,
            )
            self._set_preview_html(
                self.fallback_html,
                QUrl(),
            )
            self.status_label.setText(
                f"Template could not be loaded: {exc}. Default layout is used."
            )
            self.status_label.show()

    def _set_preview_html(self, html, base_url):
        if not isinstance(html, str) or not html.strip():
            html = (
                "<!doctype html>"
                "<html>"
                "<head><meta charset='utf-8'></head>"
                "<body>"
                "<p>Preview content is empty.</p>"
                "</body>"
                "</html>"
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
        item = self.template_list.currentItem()

        if item is None or item.text() == self.DEFAULT_ITEM:
            return ""

        return item.text().strip()

    def get_selected_template_info(self):
        item = self.template_list.currentItem()

        if item is None or item.text() == self.DEFAULT_ITEM:
            return None, None

        folder = self.template_paths.get(item.text())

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

