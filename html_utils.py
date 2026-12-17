import html
import re
from html.parser import HTMLParser
from urllib.parse import urlparse, urlunparse

from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QDialog, QInputDialog

try:
    from PySide6.QtWebEngineCore import QWebEnginePage

    _HAS_WEBENGINE = True
except ImportError:
    QWebEnginePage = None  # type: ignore[misc, assignment]
    _HAS_WEBENGINE = False

_SAFE_URL_SCHEMES = frozenset({"http", "https"})
_BLOCKED_URL_SCHEMES = frozenset(
    {
        "javascript",
        "data",
        "vbscript",
        "file",
        "about",
        "blob",
    }
)


def normalize_external_url(value):
    """Return a safe http(s) URL string, or None if invalid or disallowed."""
    text = str(value or "").strip()
    if not text:
        return None

  # Common user input without scheme
    if not re.match(r"^[a-zA-Z][a-zA-Z\d+\-.]*:", text):
        text = f"https://{text}"

    try:
        parsed = urlparse(text)
    except ValueError:
        return None

    scheme = (parsed.scheme or "").lower()
    if scheme in _BLOCKED_URL_SCHEMES or scheme not in _SAFE_URL_SCHEMES:
        return None

    if parsed.username or parsed.password:
        return None

    hostname = (parsed.hostname or "").strip()
    if not hostname:
        return None

    # Reject obvious script / control injection in the raw href
    if re.search(r"[\s<>\"']", text):
        return None

    netloc = hostname
    if parsed.port is not None:
        netloc = f"{hostname}:{parsed.port}"

    normalized = urlunparse(
        (
            scheme,
            netloc,
            parsed.path or "",
            parsed.params or "",
            parsed.query or "",
            parsed.fragment or "",
        )
    )
    return normalized


def is_safe_qurl(url):
    if isinstance(url, QUrl):
        qurl = url
    else:
        qurl = QUrl(str(url or ""))

    if not qurl.isValid():
        return False

    scheme = qurl.scheme().lower()
    if scheme in _BLOCKED_URL_SCHEMES or scheme not in _SAFE_URL_SCHEMES:
        return False

    if qurl.userName() or qurl.password():
        return False

    host = (qurl.host() or "").strip()
    return bool(host)


class _RichTextSanitizer(HTMLParser):
    ALLOWED_TAGS = {"a", "br", "strong", "b", "em", "i", "u"}
    BLOCK_TAGS = {"p", "div", "li", "ul", "ol"}
    INLINE_TAGS = {"strong", "b", "em", "i", "u"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.href_stack = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()

        if tag in self.BLOCK_TAGS:
            if self.parts and not self.parts[-1].endswith("<br>"):
                self.parts.append("<br>")
            return

        if tag == "br":
            self.parts.append("<br>")
            return

        if tag in self.INLINE_TAGS:
            self.parts.append(f"<{tag}>")
            return

        if tag == "a":
            href = None
            for key, value in attrs:
                if key.lower() == "href" and value:
                    safe = normalize_external_url(value)
                    if safe:
                        href = html.escape(safe, quote=True)
                    break

            if href:
                self.parts.append(f'<a href="{href}">')
                self.href_stack.append(True)
            else:
                self.href_stack.append(False)
            return

    def handle_endtag(self, tag):
        tag = tag.lower()

        if tag in self.BLOCK_TAGS:
            if self.parts and not self.parts[-1].endswith("<br>"):
                self.parts.append("<br>")
            return

        if tag in self.INLINE_TAGS:
            self.parts.append(f"</{tag}>")
            return

        if tag == "a":
            if self.href_stack:
                opened = self.href_stack.pop()
                if opened:
                    self.parts.append("</a>")

    def handle_data(self, data):
        if data:
            self.parts.append(html.escape(data))

    def handle_entityref(self, name):
        self.parts.append(f"&{name};")

    def handle_charref(self, name):
        self.parts.append(f"&#{name};")

    def get_html(self):
        result = "".join(self.parts)

        result = re.sub(r"(<br>\s*){3,}", "<br><br>", result)
        result = result.strip()

        result = re.sub(r"^(<br>\s*)+", "", result)
        result = re.sub(r"(<br>\s*)+$", "", result)
        return result


def _unwrap_legacy_html_document(value):
    """Remove Qt/full-document wrappers while preserving the field body markup."""
    text = str(value or "").strip()
    if not text:
        return ""

    for _ in range(3):
        body_match = re.search(
            r"<body\b[^>]*>(.*?)</body\s*>",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )
        if body_match:
            text = body_match.group(1).strip()

        text = re.sub(
            r"<!DOCTYPE\b[^>]*>",
            "",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )
        text = re.sub(
            r"&lt;!DOCTYPE\b.*?(?:&gt;|>)",
            "",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )
        text = re.sub(
            r"<style\b[^>]*>.*?</style\s*>",
            "",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )
        text = re.sub(
            r"<script\b[^>]*>.*?</script\s*>",
            "",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )
        text = re.sub(
            r"<(?:html|head|body|title|meta|link|xml)\b[^>]*>",
            "",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )
        text = re.sub(
            r"</(?:html|head|body|title|meta|link|xml)\s*>",
            "",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )

    return text.strip()


def sanitize_limited_html(value):
    text = _unwrap_legacy_html_document(value)
    if not text:
        return ""

    for _ in range(2):
        decoded = html.unescape(text)
        if decoded == text:
            break
        text = decoded

    parser = _RichTextSanitizer()
    parser.feed(text)
    parser.close()
    return parser.get_html()


def is_supported_rich_html(text):
    if not text:
        return False

    text = str(text)
    return bool(
        re.search(
            r"</?(a|br|strong|b|em|i|u|p|div|ul|ol|li)\b",
            text,
            re.IGNORECASE,
        )
    )


class _PlainTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        if data:
            self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag.lower() in {"br", "p", "div", "li"}:
            self.parts.append(" ")

    def text(self):
        return " ".join("".join(self.parts).split())


def plain_text_from_html(value):
    """Convert rich-text/HTML fields into a clean single-line string."""

    raw = _unwrap_legacy_html_document(str(value or "")).strip()
    if not raw:
        return ""
    if not is_supported_rich_html(raw):
        return " ".join(html.unescape(raw).split())

    parser = _PlainTextExtractor()
    try:
        parser.feed(raw)
        parser.close()
        return parser.text()
    except Exception:
        return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", raw)).split())


def ask_for_url(parent):
    dialog = QInputDialog(parent)
    dialog.setWindowTitle("Add link")
    dialog.setLabelText("Enter a URL (https:// will be added automatically):")
    dialog.setOkButtonText("Insert link")
    dialog.setCancelButtonText("Cancel")
    dialog.setTextValue("")
    dialog.resize(420, dialog.sizeHint().height())

    if dialog.exec() != QDialog.Accepted:
        return "", False

    raw = dialog.textValue().strip()
    safe = normalize_external_url(raw)
    if not safe:
        return "", False

    return safe, True


if _HAS_WEBENGINE:

    class SafeExternalLinkPage(QWebEnginePage):
        """Only allow http(s) top-level navigations inside WebEngine."""

        def acceptNavigationRequest(self, url, nav_type, is_main_frame):
            if not is_main_frame:
                return super().acceptNavigationRequest(url, nav_type, is_main_frame)

            if is_safe_qurl(url):
                return super().acceptNavigationRequest(url, nav_type, is_main_frame)

            return False

else:

    class SafeExternalLinkPage:  # type: ignore[no-redef]
        """Placeholder when QtWebEngine is not installed."""

        def __init__(self, *args, **kwargs):
            raise RuntimeError(
                "QtWebEngineCore is required for SafeExternalLinkPage"
            )


def create_safe_web_page(profile, parent=None):
    """Factory for preview pages that block unsafe navigations."""
    if not _HAS_WEBENGINE:
        raise RuntimeError("QtWebEngineCore is not available")
    return SafeExternalLinkPage(profile, parent)
