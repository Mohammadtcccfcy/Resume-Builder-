import logging
import uuid
from pathlib import Path

from PySide6.QtCore import QPoint, QRectF, QSize, QTimer, Qt, QUrl
from PySide6.QtGui import (
    QColor,
    QDesktopServices,
    QFont,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QTextCharFormat,
    QTextCursor,
)
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from config import (
    FIELD_PLACEHOLDERS,
    PHOTOS_DIR,
    SECTION_FIELDS,
    SECTION_ICONS,
    SIGNATURES_DIR,
    SINGLE_SECTIONS,
)
from html_utils import (
    _unwrap_legacy_html_document,
    ask_for_url,
    is_supported_rich_html,
    normalize_external_url,
    sanitize_limited_html,
)
from storage import ensure_directories, neutral_button, primary_button
from theme import (
    BORDER,
    BORDER_STRONG,
    BRAND,
    BRAND_DARK,
    BRAND_SOFT,
    BRAND_SOFT_2,
    FAINT,
    MUTED,
    SUCCESS,
    SUCCESS_SOFT,
    SURFACE,
    TEXT,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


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


def rounded_pixmap(source: QPixmap, width: int, height: int, radius: int) -> QPixmap:
    """Scale *source* to fill and return a pixmap with rounded corners."""

    scaled = source.scaled(
        width,
        height,
        Qt.KeepAspectRatioByExpanding,
        Qt.SmoothTransformation,
    )
    x = max(0, (scaled.width() - width) // 2)
    y = max(0, (scaled.height() - height) // 2)
    cropped = scaled.copy(x, y, width, height)

    result = QPixmap(width, height)
    result.fill(Qt.transparent)

    painter = QPainter(result)
    painter.setRenderHint(QPainter.Antialiasing, True)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, width, height), radius, radius)
    painter.setClipPath(path)
    painter.drawPixmap(0, 0, cropped)
    painter.end()
    return result


def section_record_count(section_name: str, records) -> int:
    """Count records in a section that contain at least one real value."""

    if not isinstance(records, list):
        return 0

    count = 0
    for record in records:
        if not isinstance(record, dict):
            continue
        if any(str(value).strip() for value in record.values()):
            count += 1
    return count


# ---------------------------------------------------------------------------
# Rich text inputs
# ---------------------------------------------------------------------------


class LinkTextEdit(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptRichText(True)

    def contextMenuEvent(self, event):
        menu = QMenu(self)

        undo_action = menu.addAction("Undo")
        undo_action.setEnabled(self.document().isUndoAvailable())
        undo_action.triggered.connect(self.undo)

        redo_action = menu.addAction("Redo")
        redo_action.setEnabled(self.document().isRedoAvailable())
        redo_action.triggered.connect(self.redo)

        menu.addSeparator()

        cut_action = menu.addAction("Cut")
        cut_action.setEnabled(self.textCursor().hasSelection())
        cut_action.triggered.connect(self.cut)

        copy_action = menu.addAction("Copy")
        copy_action.setEnabled(self.textCursor().hasSelection())
        copy_action.triggered.connect(self.copy)

        paste_action = menu.addAction("Paste")
        paste_action.triggered.connect(self.paste)

        menu.addSeparator()

        select_all_action = menu.addAction("Select All")
        select_all_action.triggered.connect(self.selectAll)

        menu.addSeparator()

        link_action = menu.addAction("🔗  Add or edit link")
        link_action.triggered.connect(self.add_edit_link)

        remove_action = menu.addAction("✂  Remove link")
        remove_action.triggered.connect(self.remove_link)

        menu.exec(event.globalPos())

    def add_edit_link(self):
        cursor = self.textCursor()

        if not cursor.hasSelection():
            QMessageBox.information(
                self,
                "Add link",
                "Select some text first, then right-click to add a link.",
            )
            return

        url, ok = ask_for_url(self)
        if not ok:
            return

        fmt = QTextCharFormat()
        fmt.setAnchor(True)
        fmt.setAnchorHref(url)
        fmt.setForeground(QColor(BRAND_DARK))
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
        fmt.setForeground(QColor(TEXT))

        cursor.mergeCharFormat(fmt)
        self.setTextCursor(cursor)


class SingleLineLinkTextEdit(LinkTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.setFixedHeight(38)
        self.setLineWrapMode(QTextEdit.NoWrap)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setTabChangesFocus(True)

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
                    QDesktopServices.openUrl(QUrl(safe_url))
                    return


class OutlinedInput(QFrame):
    """Label + rich-text input with a clean, consistent look."""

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

        self.input_layout = QVBoxLayout(self)
        self.input_layout.setContentsMargins(0, 0, 0, 0)
        self.input_layout.setSpacing(6)

        self.label = QLabel(label_text, self)
        self.label.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        self.label.setStyleSheet(
            f"color: {MUTED}; font-size: 11px; font-weight: 600; padding-left: 1px;"
        )

        self.input_layout.addWidget(self.label)

        if multiline:
            self.input = LinkTextEdit(self)
            self.input.setMinimumHeight(96)
            self.input.setMaximumHeight(190)
            self.input.setAcceptRichText(True)
        else:
            self.input = SingleLineLinkTextEdit(self)
            self.input.setAcceptRichText(True)

        self.input.setStyleSheet(
            f"""
            QTextEdit {{
                color: {TEXT};
                background-color: {SURFACE};
                border: 1px solid {BORDER};
                border-radius: 9px;
                padding: 7px 9px;
                font-size: 13px;
                selection-background-color: {BRAND_SOFT_2};
                selection-color: {TEXT};
            }}
            QTextEdit:focus {{
                border: 1px solid {BRAND};
                background-color: #FEFDFF;
            }}
            """
        )

        placeholder = FIELD_PLACEHOLDERS.get(
            label_text,
            "Write here…" if multiline else "",
        )
        self.input.setPlaceholderText(placeholder)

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
        if not hasattr(self.input, "setHtml"):
            if hasattr(self.input, "setText"):
                self.input.setText(val_str)
            return

        if is_supported_rich_html(val_str):
            cleaned = sanitize_limited_html(val_str)
            if cleaned:
                self.input.setHtml(cleaned)
                return

        # Plain text: keep existing line breaks intact.
        self.input.setPlainText(_unwrap_legacy_html_document(val_str))

    def setPlainText(self, text):
        self.input.setPlainText(str(text or ""))

    def setHtml(self, value):
        self.set_value(value)

    def toHtml(self):
        return self.value()

    def toPlainText(self):
        return self.input.toPlainText()


# ---------------------------------------------------------------------------
# Photo picker
# ---------------------------------------------------------------------------


class PhotoWidget(QFrame):
    """Pick, crop (3:4) and store a profile photo."""

    TARGET_WIDTH = 750
    TARGET_HEIGHT = 1000

    PREVIEW_WIDTH = 96
    PREVIEW_HEIGHT = 128

    def __init__(self, image_path="", parent=None):
        super().__init__(parent)

        self.image_path = str(image_path or "")
        self.setObjectName("photoWidget")

        root = QHBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(16)

        self.preview = QLabel()
        self.preview.setFixedSize(self.PREVIEW_WIDTH, self.PREVIEW_HEIGHT)
        self.preview.setAlignment(Qt.AlignCenter)

        controls = QVBoxLayout()
        controls.setSpacing(6)

        title = QLabel("Professional photo")
        title.setStyleSheet(
            f"color: {TEXT}; font-size: 13px; font-weight: 600;"
        )

        description = QLabel(
            "Optional. The image is center-cropped to a 3:4 portrait "
            "ratio automatically."
        )
        description.setWordWrap(True)
        description.setStyleSheet(f"color: {MUTED}; font-size: 11px;")

        self.select_button = QPushButton("Choose photo")
        self.select_button.setCursor(Qt.PointingHandCursor)
        self.select_button.setStyleSheet(primary_button())
        self.select_button.clicked.connect(self.choose_photo)

        self.remove_button = QPushButton("Remove")
        self.remove_button.setCursor(Qt.PointingHandCursor)
        self.remove_button.setStyleSheet(neutral_button())
        self.remove_button.clicked.connect(self.remove_photo)

        buttons_row = QHBoxLayout()
        buttons_row.setSpacing(8)
        buttons_row.addWidget(self.select_button)
        buttons_row.addWidget(self.remove_button)
        buttons_row.addStretch()

        controls.addWidget(title)
        controls.addWidget(description)
        controls.addStretch()
        controls.addLayout(buttons_row)

        root.addWidget(self.preview)
        root.addLayout(controls, 1)

        self.refresh_preview()

    def choose_photo(self):
        source_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select professional photo",
            "",
            (
                "Image files (*.jpg *.jpeg *.png *.webp);;"
                "JPEG files (*.jpg *.jpeg);;"
                "PNG files (*.png);;"
                "WebP files (*.webp);;"
                "All files (*.*)"
            ),
        )

        if not source_path:
            return

        source_pixmap = QPixmap(source_path)

        if source_pixmap.isNull():
            QMessageBox.warning(
                self,
                "Invalid image",
                "The selected file is not a valid or supported image.",
            )
            return

        try:
            saved_path = self.create_standard_photo(source_pixmap)
        except Exception as error:
            QMessageBox.critical(
                self,
                "Photo error",
                "The photo could not be processed.\n\n" f"Details: {error}",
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

        target_ratio = self.TARGET_WIDTH / self.TARGET_HEIGHT
        source_ratio = source_width / source_height

        if source_ratio > target_ratio:
            crop_height = source_height
            crop_width = int(crop_height * target_ratio)
            crop_x = (source_width - crop_width) // 2
            crop_y = 0
        else:
            crop_width = source_width
            crop_height = int(crop_width / target_ratio)
            crop_x = 0
            crop_y = (source_height - crop_height) // 2

        cropped = pixmap.copy(crop_x, crop_y, crop_width, crop_height)
        normalized = cropped.scaled(
            self.TARGET_WIDTH,
            self.TARGET_HEIGHT,
            Qt.IgnoreAspectRatio,
            Qt.SmoothTransformation,
        )

        destination = PHOTOS_DIR / f"photo_{uuid.uuid4().hex}.jpg"
        saved = normalized.save(str(destination), "JPG", 92)

        if not saved:
            raise IOError("The standardized photo could not be saved.")

        return str(destination)

    def remove_photo(self):
        self.image_path = ""
        self.refresh_preview()

    def refresh_preview(self):
        if self.image_path and Path(self.image_path).exists():
            pixmap = QPixmap(self.image_path)
            if not pixmap.isNull():
                self.preview.setPixmap(
                    rounded_pixmap(
                        pixmap,
                        self.PREVIEW_WIDTH,
                        self.PREVIEW_HEIGHT,
                        10,
                    )
                )
                self.preview.setStyleSheet(
                    f"border: 1px solid {BORDER}; border-radius: 10px; background: white;"
                )
                self.select_button.setText("Change photo")
                self.remove_button.setVisible(True)
                return

        self.preview.clear()
        self.preview.setText("No photo\n\n3 : 4")
        self.preview.setStyleSheet(
            f"""
            QLabel {{
                background: {SURFACE};
                color: {FAINT};
                border: 1px dashed {BORDER_STRONG};
                border-radius: 10px;
                font-size: 11px;
                font-weight: 600;
            }}
            """
        )
        self.select_button.setText("Choose photo")
        self.remove_button.setVisible(False)

    def value(self):
        return _safe_existing_path(self.image_path, PHOTOS_DIR)


# ---------------------------------------------------------------------------
# Signature pad
# ---------------------------------------------------------------------------


class SignatureWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(360, 160)
        self.setMaximumHeight(180)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setCursor(Qt.CrossCursor)
        self.setAttribute(Qt.WA_StyledBackground, True)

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
            f"""
            SignatureWidget {{
                background: {SURFACE};
                border: 1px dashed {BORDER_STRONG};
                border-radius: 12px;
            }}
            """
        )

    def _to_canvas(self, point):
        if self.width() <= 0 or self.height() <= 0:
            return QPoint()
        x = int(point.x() * self.canvas_size.width() / self.width())
        y = int(point.y() * self.canvas_size.height() / self.height())
        return QPoint(x, y)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drawing = True
            self.last_point = self._to_canvas(event.position().toPoint())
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
            current_point = self._to_canvas(event.position().toPoint())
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
        painter.drawPixmap(self.rect(), self.pixmap)

        if not self.has_signature:
            font = QFont(self.font())
            font.setPointSize(10)
            painter.setFont(font)
            painter.setPen(QColor(FAINT))
            painter.drawText(
                self.rect(),
                Qt.AlignCenter,
                "Draw your signature here",
            )

        painter.end()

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
            "Select signature image",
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
            logger.error("Failed to save signature image to %s", path)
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


# ---------------------------------------------------------------------------
# Entry card (used inside SectionDialog)
# ---------------------------------------------------------------------------


class EntryCard(QFrame):
    def __init__(
        self,
        section_name,
        index,
        record,
        move_up_callback,
        move_down_callback,
        delete_callback,
        total_count=None,
        parent=None,
    ):
        super().__init__(parent)

        self.section_name = section_name
        self.index = index
        self.record = dict(record or {})
        self.total_count = total_count

        self.move_up_callback = move_up_callback
        self.move_down_callback = move_down_callback
        self.delete_callback = delete_callback

        self.inputs = {}
        self.signature = None
        self.photo_widget = None

        self.setObjectName("entryCard")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QFrame()
        header.setObjectName("entryHeader")
        header.setFixedHeight(50)

        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(14, 0, 8, 0)
        header_layout.setSpacing(8)

        icon_bubble = QLabel(SECTION_ICONS.get(section_name, "▣"))
        icon_bubble.setFixedSize(30, 30)
        icon_bubble.setAlignment(Qt.AlignCenter)
        icon_bubble.setStyleSheet(
            f"""
            QLabel {{
                background: {BRAND_SOFT};
                color: {BRAND_DARK};
                border-radius: 9px;
                font-size: 15px;
            }}
            """
        )

        title = QLabel(f"{section_name} {index + 1}")
        title.setStyleSheet(
            f"color: {TEXT}; font-size: 13px; font-weight: 600;"
        )

        header_layout.addWidget(icon_bubble)
        header_layout.addWidget(title)
        header_layout.addStretch()

        if section_name not in SINGLE_SECTIONS:
            up_button = self._action_button(
                "↑",
                "Move up",
                self.move_up_callback,
                enabled=index > 0,
            )
            down_button = self._action_button(
                "↓",
                "Move down",
                self.move_down_callback,
                enabled=(
                    total_count is None or index < total_count - 1
                ),
            )
            delete_button = self._action_button(
                "🗑",
                "Delete this entry",
                self.delete_callback,
                danger=True,
            )

            header_layout.addWidget(up_button)
            header_layout.addWidget(down_button)
            header_layout.addWidget(delete_button)

        root.addWidget(header)

        form_container = QFrame()
        form_container.setObjectName("entryBody")

        form_layout = QVBoxLayout(form_container)
        form_layout.setContentsMargins(14, 14, 14, 16)
        form_layout.setSpacing(12)

        if section_name in SECTION_FIELDS:
            if section_name == "Personal Details":
                self.photo_widget = PhotoWidget(
                    image_path=self.record.get("Photo", ""),
                    parent=form_container,
                )
                form_layout.addWidget(self.photo_widget)

            for field, field_type in SECTION_FIELDS[section_name]:
                input_widget = OutlinedInput(
                    field,
                    multiline=(field_type == "text"),
                    value=self.record.get(field, ""),
                )
                self.inputs[field] = input_widget
                form_layout.addWidget(input_widget)

        elif section_name == "Professional Summary":
            input_widget = OutlinedInput(
                "Summary",
                multiline=True,
                value=self.record.get("Summary", ""),
            )
            self.inputs["Summary"] = input_widget
            form_layout.addWidget(input_widget)

        elif section_name == "Signature":
            hint = QLabel(
                "Draw with your mouse or trackpad, or upload an image. "
                "White backgrounds are removed automatically."
            )
            hint.setWordWrap(True)
            hint.setStyleSheet(f"color: {MUTED}; font-size: 11px;")

            self.signature = SignatureWidget()
            self.signature.load_image(self.record.get("image", ""))

            upload_button = QPushButton("Upload signature image")
            upload_button.setCursor(Qt.PointingHandCursor)
            upload_button.setStyleSheet(neutral_button())
            upload_button.clicked.connect(self.signature.select_image)

            clear_button = QPushButton("Clear")
            clear_button.setCursor(Qt.PointingHandCursor)
            clear_button.setStyleSheet(neutral_button())
            clear_button.clicked.connect(self.signature.clear)

            buttons_row = QHBoxLayout()
            buttons_row.setSpacing(8)
            buttons_row.addWidget(upload_button)
            buttons_row.addWidget(clear_button)
            buttons_row.addStretch()

            form_layout.addWidget(hint)
            form_layout.addWidget(self.signature)
            form_layout.addLayout(buttons_row)

        root.addWidget(form_container)

    def _action_button(self, glyph, tooltip, callback, enabled=True, danger=False):
        button = QPushButton(glyph)
        button.setToolTip(tooltip)
        button.setFixedSize(30, 30)
        button.setCursor(Qt.PointingHandCursor)
        button.setEnabled(enabled)
        button.setObjectName("dangerIconButton" if danger else "iconButton")
        button.clicked.connect(lambda: callback(self.index))
        return button

    @staticmethod
    def header_button_style():
        return """
            QPushButton {
                color: #7B7590;
                background: transparent;
                border: none;
                border-radius: 7px;
                font-size: 16px;
                font-weight: 600;
                padding: 0;
            }

            QPushButton:hover {
                background: #F1EDFF;
                color: #5636E0;
            }

            QPushButton:disabled {
                color: #CFCADD;
            }
        """

    def get_record(self):
        if self.section_name == "Signature":
            image_path = ""

            if self.signature is not None:
                saved_path = self.signature.save_signature()

                if saved_path:
                    image_path = _safe_existing_path(saved_path, SIGNATURES_DIR)

                if self.signature.has_signature and not image_path:
                    QMessageBox.warning(
                        self,
                        "Signature error",
                        "The signature image could not be saved.",
                    )

            return {"image": image_path}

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
            first_input = next(iter(self.inputs.values()))
            first_input.input.setFocus()
            cursor = first_input.input.textCursor()
            cursor.movePosition(QTextCursor.End)
            first_input.input.setTextCursor(cursor)


# ---------------------------------------------------------------------------
# Section tiles
# ---------------------------------------------------------------------------


class SectionTile(QFrame):
    """Clickable summary card for one resume section."""

    def __init__(
        self,
        title,
        callback,
        record_count=None,
        is_filled=None,
    ):
        super().__init__()

        self.title = title
        self.callback = callback

        if is_filled is None:
            is_filled = bool(record_count)

        self.setObjectName("sectionTile")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(116)
        self.setMaximumHeight(116)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setToolTip(f"Edit {title}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(13, 12, 13, 12)
        layout.setSpacing(6)

        top_row = QHBoxLayout()
        top_row.setSpacing(6)

        icon = QLabel(SECTION_ICONS.get(title, "▣"))
        icon.setFixedSize(36, 36)
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet(
            f"""
            QLabel {{
                background: {BRAND_SOFT};
                color: {BRAND_DARK};
                border-radius: 11px;
                font-size: 17px;
            }}
            """
        )

        top_row.addWidget(icon)
        top_row.addStretch()

        if is_filled:
            check = QLabel("✓")
            check.setFixedSize(20, 20)
            check.setAlignment(Qt.AlignCenter)
            check.setStyleSheet(
                f"""
                QLabel {{
                    background: {SUCCESS_SOFT};
                    color: {SUCCESS};
                    border-radius: 10px;
                    font-size: 11px;
                    font-weight: 700;
                }}
                """
            )
            top_row.addWidget(check)

        layout.addLayout(top_row)

        label = QLabel(title)
        label.setWordWrap(True)
        label.setStyleSheet(
            f"color: {TEXT}; font-size: 12.5px; font-weight: 600;"
        )

        layout.addWidget(label)

        if record_count is None:
            subtitle_text = "Tap to edit"
        elif record_count <= 0:
            subtitle_text = "Not started"
        elif record_count == 1:
            subtitle_text = "1 entry"
        else:
            subtitle_text = f"{record_count} entries"

        subtitle = QLabel(subtitle_text)
        subtitle.setStyleSheet(
            f"color: {SUCCESS if is_filled else FAINT}; font-size: 11px; font-weight: 500;"
        )
        layout.addWidget(subtitle)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.callback(self.title)
            event.accept()
            return
        super().mousePressEvent(event)


class AddSectionTile(QFrame):
    """Dashed tile that opens the 'Add sections' dialog."""

    def __init__(self, callback):
        super().__init__()
        self.callback = callback

        self.setObjectName("addSectionTile")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(116)
        self.setMaximumHeight(116)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setToolTip("Add more sections to your resume")

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(4)

        plus = QLabel("＋")
        plus.setAlignment(Qt.AlignCenter)
        plus.setStyleSheet(
            f"color: {BRAND}; font-size: 22px; font-weight: 400;"
        )

        label = QLabel("Add section")
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet(
            f"color: {BRAND_DARK}; font-size: 12.5px; font-weight: 600;"
        )

        layout.addWidget(plus)
        layout.addWidget(label)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.callback()
            event.accept()
            return
        super().mousePressEvent(event)


# ---------------------------------------------------------------------------
# Toast notification
# ---------------------------------------------------------------------------


class Toast(QLabel):
    """Small transient notification shown at the bottom of a page."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet(
            f"""
            QLabel {{
                background: {TEXT};
                color: #FFFFFF;
                border-radius: 11px;
                padding: 10px 18px;
                font-size: 12.5px;
                font-weight: 600;
            }}
            """
        )
        self.hide()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    def show_message(self, text, duration_ms=2000):
        self.setText(f"✓  {text}")
        self.adjustSize()
        self.reposition()
        self.show()
        self.raise_()
        self._timer.start(duration_ms)

    def reposition(self):
        parent = self.parentWidget()
        if parent is None:
            return
        x = (parent.width() - self.width()) // 2
        y = parent.height() - self.height() - 26
        self.move(max(12, x), max(12, y))
