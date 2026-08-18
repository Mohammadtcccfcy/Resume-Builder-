import sys
import json
import html
import uuid
from pathlib import Path
from datetime import datetime
from PySide6.QtPrintSupport import QPrinter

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

from html_utils import (
    ask_for_url,
    normalize_external_url,
    sanitize_limited_html,
    _unwrap_legacy_html_document,
)

from storage import danger_button, ensure_directories, neutral_button, primary_button

from config import (
    CARD_HEADER,
    PHOTOS_DIR,
    PURPLE,
    SECTION_FIELDS,
    SECTION_ICONS,
    SIGNATURES_DIR,
    SINGLE_SECTIONS,
)

import re
from html.parser import HTMLParser
from urllib.parse import urlparse
import logging

logger = logging.getLogger(__name__)

def _safe_existing_path(value, base_dir):
    if not value:
        return ""

    try:
        path = Path(str(value)).expanduser().resolve()
        base = Path(base_dir).resolve()
    except (OSError, RuntimeError, ValueError):
        return ""

    try:
        path.relative_to(base)
    except ValueError:
        return ""

    if not path.is_file():
        return ""

    return str(path)


class LinkTextEdit(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptRichText(True)

    def contextMenuEvent(self, event):
        menu = QMenu(self)

        undo_action = menu.addAction("Undo")
        undo_action.triggered.connect(self.undo)

        redo_action = menu.addAction("Redo")
        redo_action.triggered.connect(self.redo)

        menu.addSeparator()

        cut_action = menu.addAction("Cut")
        cut_action.triggered.connect(self.cut)

        copy_action = menu.addAction("Copy")
        copy_action.triggered.connect(self.copy)

        paste_action = menu.addAction("Paste")
        paste_action.triggered.connect(self.paste)

        menu.addSeparator()

        select_all_action = menu.addAction("Select All")
        select_all_action.triggered.connect(self.selectAll)

        menu.addSeparator()

        link_action = menu.addAction("🔗 Link it")
        link_action.triggered.connect(self.add_edit_link)

        remove_action = menu.addAction("❌ Remove Link")
        remove_action.triggered.connect(self.remove_link)

        menu.setStyleSheet("""
            QMenu {
                background-color: white;
                color: black;
                border: 1px solid #ccc;
            }
            QMenu::item {
                padding: 6px 24px 6px 24px;
                background-color: transparent;
                color: black;
            }
            QMenu::item:selected {
                background-color: #e6f0ff;
                color: black;
            }
        """)

        menu.exec(event.globalPos())

    def add_edit_link(self):
        cursor = self.textCursor()

        if not cursor.hasSelection():
            QMessageBox.information(
                self,
                "Link it",
                "Select some text first.",
            )
            return

        url, ok = ask_for_url(self)
        if not ok:
            return

        url = normalize_external_url(url.strip())
        if not url:
            return

        if not url.lower().startswith(("http://", "https://")):
            url = "https://" + url

        fmt = QTextCharFormat()
        fmt.setAnchor(True)
        fmt.setAnchorHref(url)
        fmt.setForeground(QColor("#0066cc"))
        fmt.setFontUnderline(True)

        cursor.mergeCharFormat(fmt)
        self.setTextCursor(cursor)


    def remove_link(self):
        cursor = self.textCursor()

        if not cursor.hasSelection():
            return

        fmt = QTextCharFormat()
        fmt.setAnchor(False)
        fmt.setAnchorHref("")
        fmt.setFontUnderline(False)
        fmt.setForeground(QColor("#202020"))

        cursor.mergeCharFormat(fmt)
        self.setTextCursor(cursor)




class SingleLineLinkTextEdit(LinkTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.setFixedHeight(32)
        self.setLineWrapMode(QTextEdit.NoWrap)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setTabChangesFocus(True)

        self.setStyleSheet("""
            QTextEdit {
                background-color: #ffffff;
                color: #202020;
                border: 1px solid #a0a0a0;
                border-radius: 3px;
                padding: 3px 5px;
            }
            QTextEdit:focus {
                border-color: #4c8ed9;
            }
        """)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            event.accept()
            self.focusNextChild()
            return

        super().keyPressEvent(event)

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)

        if event.modifiers() & Qt.ControlModifier:
            url = self.anchorAt(event.position().toPoint())
            if url:
                safe_url = normalize_external_url(url)
                if safe_url:
                    QDesktopServices.openUrl(QUrl(url))
                    return



class OutlinedInput(QFrame):
    def __init__(
        self,
        label_text,
        multiline=False,
        value="",
        parent=None,
    ):
        super().__init__(parent)

        self.label_text = label_text
        self.multiline = multiline

        self.setObjectName("outlinedContainer")

        self.setStyleSheet("""
            QFrame#outlinedContainer {
                background-color: #ffffff;
                border: 1px solid #BDBDBD;
                border-radius: 6px;
            }

            QFrame#outlinedContainer QLabel {
                color: #666666;
                background-color: #ffffff;
                border: none;
                font-size: 11px;
                padding-left: 2px;
                padding-right: 2px;
            }

            QFrame#outlinedContainer QTextEdit {
                color: #303030;
                background-color: #ffffff;
                border: none;
                padding: 2px;
                font-size: 12px;
                selection-background-color: #D1C4E9;
            }

            QFrame#outlinedContainer QTextEdit:focus {
                border: none;
            }
        """)

        self.input_layout = QVBoxLayout(self)
        self.input_layout.setContentsMargins(8, 4, 8, 4)
        self.input_layout.setSpacing(2)

        self.label = QLabel(label_text, self)
        self.label.setSizePolicy(
            QSizePolicy.Maximum,
            QSizePolicy.Fixed,
        )

        self.input_layout.addWidget(self.label)

        if multiline:
            self.input = LinkTextEdit(self)

            self.input.setMinimumHeight(78)
            self.input.setMaximumHeight(130)
            self.input.setAcceptRichText(True)

        else:
            self.input = SingleLineLinkTextEdit(self)

            self.input.setMinimumHeight(30)
            self.input.setFixedHeight(30)
            self.input.setAcceptRichText(True)
            self.input.setLineWrapMode(QTextEdit.NoWrap)
            self.input.setVerticalScrollBarPolicy(
                Qt.ScrollBarAlwaysOff
            )
            self.input.setHorizontalScrollBarPolicy(
                Qt.ScrollBarAlwaysOff
            )

        self.input.setStyleSheet("""
            QTextEdit {
                color: #303030;
                background-color: #ffffff;
                border: none;
                padding: 2px;
                font-size: 12px;
                selection-background-color: #D1C4E9;
            }

            QTextEdit:focus {
                border: none;
                outline: none;
            }
        """)

        self.input_layout.addWidget(self.input)

        self.set_value(value)

    def value(self):
        if hasattr(self.input, "toHtml"):
            return sanitize_limited_html(self.input.toHtml())
        if hasattr(self.input, "text"):
            return self.input.text()
        return ""

    def set_value(self, value):
        val_str = str(value or "")
        if hasattr(self.input, "setHtml"):
            cleaned = sanitize_limited_html(val_str)
            if cleaned:
                self.input.setHtml(cleaned)
            else:
                self.input.setPlainText(_unwrap_legacy_html_document(val_str))
        elif hasattr(self.input, "setText"):
            self.input.setText(val_str)

    def setPlainText(self, text):
        """
        Sets plain text manually when needed.
        """
        self.input.setPlainText(str(text or ""))

    def setHtml(self, value):
        self.set_value(value)

    def toHtml(self):
        return self.value()

    def toPlainText(self):
        """
        Returns the current content as plain text.
        """
        return self.input.toPlainText()

                                                         

class PhotoWidget(QFrame):
    """
    مدیریت عکس حرفه‌ای رزومه.

    تصویر انتخاب‌شده:
        1. از مرکز با نسبت 3:4 برش می‌خورد.
        2. به اندازه 750×1000 تبدیل می‌شود.
        3. در resume_data/photos ذخیره می‌شود.
    """

    TARGET_WIDTH = 750
    TARGET_HEIGHT = 1000

    PREVIEW_WIDTH = 120
    PREVIEW_HEIGHT = 160

    def __init__(self, image_path="", parent=None):
        super().__init__(parent)

        self.image_path = str(image_path or "")

        self.setObjectName("photoWidget")

        self.setStyleSheet("""
            QFrame#photoWidget {
                background: #FAFAFA;
                border: 1px solid #D3D3D3;
                border-radius: 7px;
            }
        """)

        root = QHBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(15)

        self.preview = QLabel()
        self.preview.setFixedSize(
            self.PREVIEW_WIDTH,
            self.PREVIEW_HEIGHT,
        )
        self.preview.setAlignment(Qt.AlignCenter)

        self.preview.setStyleSheet("""
            QLabel {
                background: white;
                color: #888888;
                border: 1px dashed #9E9E9E;
                border-radius: 5px;
                font-size: 11px;
            }
        """)

        controls = QVBoxLayout()
        controls.setSpacing(8)

        title = QLabel("Professional Photo")

        title.setStyleSheet("""
            QLabel {
                color: #333333;
                font-size: 13px;
                font-weight: bold;
                border: none;
                background: transparent;
            }
        """)

        description = QLabel(
            "Optional professional headshot.\n"
            "The image will be center-cropped to a 3:4 portrait ratio."
        )

        description.setWordWrap(True)

        description.setStyleSheet("""
            QLabel {
                color: #666666;
                font-size: 10px;
                border: none;
                background: transparent;
            }
        """)

        self.select_button = QPushButton("Choose Photo")
        self.select_button.setCursor(Qt.PointingHandCursor)
        self.select_button.setStyleSheet(primary_button())
        self.select_button.clicked.connect(
            self.choose_photo
        )

        self.remove_button = QPushButton("Remove Photo")
        self.remove_button.setCursor(Qt.PointingHandCursor)
        self.remove_button.setStyleSheet(danger_button())
        self.remove_button.clicked.connect(
            self.remove_photo
        )

        controls.addWidget(title)
        controls.addWidget(description)
        controls.addStretch()
        controls.addWidget(self.select_button)
        controls.addWidget(self.remove_button)

        root.addWidget(self.preview)
        root.addLayout(controls, 1)

        self.refresh_preview()

    def choose_photo(self):
        source_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Professional Photo",
            "",
            (
                "Image Files (*.jpg *.jpeg *.png *.webp);;"
                "JPEG Files (*.jpg *.jpeg);;"
                "PNG Files (*.png);;"
                "WebP Files (*.webp);;"
                "All Files (*.*)"
            ),
        )

        if not source_path:
            return

        source_pixmap = QPixmap(source_path)

        if source_pixmap.isNull():
            QMessageBox.warning(
                self,
                "Invalid Image",
                "The selected file is not a valid or supported image.",
            )
            return

        try:
            saved_path = self.create_standard_photo(
                source_pixmap
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Photo Error",
                (
                    "The photo could not be processed.\n\n"
                    f"Details: {error}"
                ),
            )
            return

        self.image_path = saved_path
        self.refresh_preview()

    def create_standard_photo(self, pixmap):
        ensure_directories()

        source_width = pixmap.width()
        source_height = pixmap.height()

        if source_width <= 0 or source_height <= 0:
            raise ValueError("The image has invalid dimensions.")

        target_ratio = (
            self.TARGET_WIDTH /
            self.TARGET_HEIGHT
        )

        source_ratio = (
            source_width /
            source_height
        )

        if source_ratio > target_ratio:
                                       
            crop_height = source_height
            crop_width = int(
                crop_height * target_ratio
            )

            crop_x = (
                source_width - crop_width
            ) // 2

            crop_y = 0

        else:
                                       
            crop_width = source_width
            crop_height = int(
                crop_width / target_ratio
            )

            crop_x = 0

            crop_y = (
                source_height - crop_height
            ) // 2

        cropped = pixmap.copy(
            crop_x,
            crop_y,
            crop_width,
            crop_height,
        )

        normalized = cropped.scaled(
            self.TARGET_WIDTH,
            self.TARGET_HEIGHT,
            Qt.IgnoreAspectRatio,
            Qt.SmoothTransformation,
        )

        destination = (
            PHOTOS_DIR /
            f"photo_{uuid.uuid4().hex}.jpg"
        )

        saved = normalized.save(
            str(destination),
            "JPG",
            92,
        )

        if not saved:
            raise IOError(
                "The standardized photo could not be saved."
            )

        return str(destination)

    def remove_photo(self):
        self.image_path = ""
        self.refresh_preview()

    def refresh_preview(self):
        if (
            self.image_path
            and Path(self.image_path).exists()
        ):
            pixmap = QPixmap(self.image_path)

            if not pixmap.isNull():
                preview_pixmap = pixmap.scaled(
                    self.PREVIEW_WIDTH,
                    self.PREVIEW_HEIGHT,
                    Qt.IgnoreAspectRatio,
                    Qt.SmoothTransformation,
                )

                self.preview.setText("")
                self.preview.setPixmap(preview_pixmap)

                self.select_button.setText(
                    "Change Photo"
                )

                self.remove_button.setVisible(True)
                return

        self.preview.clear()
        self.preview.setText(
            "No Photo\n\n3:4"
        )

        self.select_button.setText(
            "Choose Photo"
        )

        self.remove_button.setVisible(False)

    def value(self):
        return _safe_existing_path(self.image_path, PHOTOS_DIR)


                                                           
                
                                                           

class SignatureWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(440, 180)
        self.setMaximumHeight(180)
        self.canvas_size = QSize(440, 180)
        self.pixmap = QPixmap(self.canvas_size)
        self.pixmap.fill(Qt.transparent)
        self.last_point = QPoint()
        self.drawing = False
        self.has_signature = False
        self.saved_path = ""
        self.dirty = False
        self.pen = QPen(
            Qt.black,
            3,
            Qt.SolidLine,
            Qt.RoundCap,
            Qt.RoundJoin,
        )
        self.setStyleSheet(
            "SignatureWidget { background: white; border: 1px solid #D0D5DD; border-radius: 8px; }"
        )

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drawing = True
            self.last_point = event.position().toPoint()
            self.has_signature = True
            self.dirty = True
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.drawing and event.buttons() & Qt.LeftButton:
            painter = QPainter(self.pixmap)
            painter.setRenderHint(QPainter.Antialiasing, True)
            painter.setPen(self.pen)
            current_point = event.position().toPoint()
            painter.drawLine(self.last_point, current_point)
            painter.end()
            self.last_point = current_point
            self.has_signature = True
            self.dirty = True
            self.update()
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drawing = False
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        painter.drawPixmap(0, 0, self.pixmap)
        painter.end()

    def resizeEvent(self, event):
        super().resizeEvent(event)

    def clear(self):
        self.pixmap = QPixmap(self.canvas_size)
        self.pixmap.fill(Qt.transparent)
        self.has_signature = False
        self.saved_path = ""
        self.dirty = False
        self.update()

    def select_image(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Signature Image",
            "",
            "Images (*.png *.jpg *.jpeg *.webp *.bmp)",
        )
        if file_path:
            self.set_uploaded_image(file_path)

    def _transparent_signature_image(self, file_path):
        image = QImage(file_path)
        if image.isNull():
            return QImage()
        image = image.convertToFormat(QImage.Format_RGBA8888)
        if image.width() > 1600 or image.height() > 900:
            image = image.scaled(
                1600,
                900,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        result = QImage(image.size(), QImage.Format_RGBA8888)
        result.fill(Qt.transparent)
        for y in range(image.height()):
            for x in range(image.width()):
                color = image.pixelColor(x, y)
                original_alpha = color.alpha()
                if original_alpha == 0:
                    continue
                red = color.red()
                green = color.green()
                blue = color.blue()
                luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
                saturation = max(red, green, blue) - min(red, green, blue)
                darkness = 255.0 - luminance
                if luminance >= 246 and saturation <= 22:
                    alpha = 0
                else:
                    alpha = int(max(0.0, min(255.0, (darkness - 8.0) * 1.55)))
                    if saturation > 70 and luminance > 150:
                        alpha = int(alpha * 0.35)
                alpha = int(alpha * original_alpha / 255)
                if alpha > 0:
                    result.setPixelColor(x, y, QColor(0, 0, 0, alpha))
        return result

    def _place_image(self, image):
        if image.isNull():
            return False
        content = QPixmap.fromImage(image).scaled(
            self.canvas_size,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        canvas = QPixmap(self.canvas_size)
        canvas.fill(Qt.transparent)
        painter = QPainter(canvas)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        x = (canvas.width() - content.width()) // 2
        y = (canvas.height() - content.height()) // 2
        painter.drawPixmap(x, y, content)
        painter.end()
        self.pixmap = canvas
        self.has_signature = True
        self.dirty = True
        self.saved_path = ""
        self.update()
        return True

    def set_uploaded_image(self, file_path):
        image = self._transparent_signature_image(file_path)
        return self._place_image(image)

    def save_signature(self):
        if not self.has_signature:
            return ""
        if not self.dirty and self.saved_path and Path(self.saved_path).exists():
            return self.saved_path
        SIGNATURES_DIR.mkdir(parents=True, exist_ok=True)
        path = SIGNATURES_DIR / f"signature_{uuid.uuid4().hex}.png"
        image = self.pixmap.toImage().convertToFormat(QImage.Format_RGBA8888)
        if not image.save(str(path), "PNG"):
            logger.error(
                "Failed to save signature image to %s",
                path,
            )
            return ""
        self.saved_path = str(path)
        self.dirty = False
        return self.saved_path

    def to_base64_like_string(self):
        return self.save_signature()

    def load_image(self, image_path):
        if not image_path:
            self.clear()
            return
        path = Path(image_path)
        if not path.exists():
            self.clear()
            return
        image = self._transparent_signature_image(str(path))
        if self._place_image(image):
            self.saved_path = str(path)
            self.dirty = False
        else:
            self.clear()

class EntryCard(QFrame):
    def __init__(
        self,
        section_name,
        index,
        record,
        move_up_callback,
        move_down_callback,
        delete_callback,
        parent=None,
    ):
        super().__init__(parent)

        self.section_name = section_name
        self.index = index
        self.record = dict(record or {})

        self.move_up_callback = move_up_callback
        self.move_down_callback = move_down_callback
        self.delete_callback = delete_callback

        self.inputs = {}
        self.signature = None
        self.photo_widget = None

        self.setObjectName("entryCard")

        self.setStyleSheet("""
            QFrame#entryCard {
                background: white;
                border: 1px solid #D8D8D8;
                border-radius: 7px;
            }
        """)

        self.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Maximum,
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 10)
        root.setSpacing(9)

                  
        header = QFrame()
        header.setObjectName("cardHeader")
        header.setFixedHeight(35)

        header.setStyleSheet(f"""
            QFrame#cardHeader {{
                background: {CARD_HEADER};
                border: none;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
            }}
        """)

        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(10, 0, 5, 0)
        header_layout.setSpacing(2)

        title = QLabel(
            f"{section_name} {index + 1}"
        )

        title.setStyleSheet("""
            QLabel {
                color: white;
                background: transparent;
                border: none;
                font-size: 13px;
                font-weight: bold;
            }
        """)

        header_layout.addWidget(title)
        header_layout.addStretch()

        if section_name not in SINGLE_SECTIONS:
            delete_button = QPushButton("▣")
            delete_button.setToolTip(
                "Delete this item"
            )
            delete_button.setFixedSize(27, 27)
            delete_button.setCursor(
                Qt.PointingHandCursor
            )
            delete_button.setStyleSheet(
                self.header_button_style()
            )
            delete_button.clicked.connect(
                lambda:
                self.delete_callback(self.index)
            )

            up_button = QPushButton("↑")
            up_button.setToolTip("Move up")
            up_button.setFixedSize(27, 27)
            up_button.setCursor(
                Qt.PointingHandCursor
            )
            up_button.setEnabled(index > 0)
            up_button.setStyleSheet(
                self.header_button_style()
            )
            up_button.clicked.connect(
                lambda:
                self.move_up_callback(self.index)
            )

            down_button = QPushButton("↓")
            down_button.setToolTip("Move down")
            down_button.setFixedSize(27, 27)
            down_button.setCursor(
                Qt.PointingHandCursor
            )
            down_button.setStyleSheet(
                self.header_button_style()
            )
            down_button.clicked.connect(
                lambda:
                self.move_down_callback(self.index)
            )

            header_layout.addWidget(delete_button)
            header_layout.addWidget(up_button)
            header_layout.addWidget(down_button)

        root.addWidget(header)

        form_container = QWidget()

        form_layout = QVBoxLayout(form_container)
        form_layout.setContentsMargins(10, 2, 10, 0)
        form_layout.setSpacing(10)

        if section_name in SECTION_FIELDS:
                                                            
            if section_name == "Personal Details":
                self.photo_widget = PhotoWidget(
                    image_path=self.record.get(
                        "Photo",
                        "",
                    ),
                    parent=form_container,
                )

                form_layout.addWidget(
                    self.photo_widget
                )

            for field, field_type in SECTION_FIELDS[
                section_name
            ]:
                input_widget = OutlinedInput(
                    field,
                    multiline=(
                        field_type == "text"
                    ),
                    value=self.record.get(
                        field,
                        "",
                    ),
                )

                self.inputs[field] = input_widget

                form_layout.addWidget(
                    input_widget
                )

        elif section_name == "Professional Summary":
            input_widget = OutlinedInput(
                "Summary",
                multiline=True,
                value=self.record.get(
                    "Summary",
                    "",
                ),
            )

            self.inputs["Summary"] = input_widget

            form_layout.addWidget(
                input_widget
            )

        elif section_name == "Signature":
            signature_label = QLabel(
                "Draw your signature"
            )

            signature_label.setStyleSheet("""
                QLabel {
                    color: #555555;
                    font-size: 11px;
                    font-weight: bold;
                }
            """)

            self.signature = SignatureWidget()

            self.signature.load_image(
                self.record.get(
                    "image",
                    "",
                )
            )

            upload_button = QPushButton(


                "Select or Replace Signature Image"


            )



            upload_button.setStyleSheet(


                neutral_button()


            )



            upload_button.clicked.connect(


                self.signature.select_image


            )



            clear_button = QPushButton(
                "Clear Signature"
            )

            clear_button.setStyleSheet(
                neutral_button()
            )

            clear_button.clicked.connect(
                self.signature.clear
            )

            form_layout.addWidget(
                signature_label
            )

            form_layout.addWidget(
                self.signature
            )

            form_layout.addWidget(
                upload_button
            )

            form_layout.addWidget(
                clear_button
            )

        root.addWidget(form_container)

    @staticmethod
    def header_button_style():
        return """
            QPushButton {
                color: white;
                background: transparent;
                border: none;
                font-size: 18px;
                font-weight: bold;
                padding: 0;
            }

            QPushButton:hover {
                background: rgba(255, 255, 255, 45);
                border-radius: 4px;
            }

            QPushButton:disabled {
                color: rgba(255, 255, 255, 90);
            }
        """

    def get_record(self):
        if self.section_name == "Signature":
            image_path = ""

            if self.signature is not None:
                saved_path = (
                    self.signature.save_signature()
                )

                if saved_path:
                    image_path = _safe_existing_path(
                        saved_path,
                        SIGNATURES_DIR,
                    )

                if (
                    self.signature.has_signature
                    and not image_path
                ):
                    QMessageBox.warning(
                        self,
                        "Signature Error",
                        (
                            "The signature image could not "
                            "be saved."
                        ),
                    )

            return {
                "image": image_path,
            }

        record = {}

                                                          
        if (
            self.section_name == "Personal Details"
            and self.photo_widget is not None
        ):
            record["Photo"] = _safe_existing_path(
                self.photo_widget.value(),
                PHOTOS_DIR,
            )

        for field, input_widget in self.inputs.items():
            value = input_widget.value()
            record[field] = value if isinstance(value, str) else str(value or "")

        return record

    def focus_first_input(self):
        if self.inputs:
            first_input = next(
                iter(self.inputs.values())
            )

            first_input.input.setFocus()

class SectionTile(QFrame):
    def __init__(
        self,
        title,
        callback,
    ):
        super().__init__()

        self.title = title
        self.callback = callback

        self.setFixedSize(120, 110)
        self.setCursor(
            Qt.PointingHandCursor
        )

        self.setStyleSheet("""
            QFrame {
                background: white;
                border: 1px solid #DDDDDD;
                border-radius: 8px;
            }

            QFrame:hover {
                background: #EEEEEE;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        icon = QLabel(
            SECTION_ICONS.get(
                title,
                "▣",
            )
        )

        icon.setAlignment(Qt.AlignCenter)

        icon.setStyleSheet(
            f"font-size: 25px; color: {PURPLE};"
        )

        label = QLabel(title)
        label.setAlignment(Qt.AlignCenter)
        label.setWordWrap(True)

        label.setStyleSheet(
            "font-size: 11px;"
            "font-weight: bold;"
            "color: #444444;"
        )

        layout.addWidget(icon)
        layout.addWidget(label)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.callback(self.title)

