"""Minimal HTML allowlist sanitizer for rich post content."""
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit


ALLOWED_TAGS = {"p", "br", "strong", "b", "em", "i", "u", "ul", "ol", "li", "blockquote", "h2", "h3", "a"}
VOID_TAGS = {"br"}


class _Sanitizer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.output = []
        self.open_tags = []
        self.drop_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "iframe", "object"}:
            self.drop_depth += 1
            return
        if self.drop_depth or tag not in ALLOWED_TAGS:
            return
        rendered_attrs = ""
        if tag == "a":
            values = dict(attrs)
            href = values.get("href", "").strip()
            scheme = urlsplit(href).scheme.lower()
            if href and (not scheme or scheme in {"https", "http", "mailto"}):
                rendered_attrs += f' href="{escape(href, quote=True)}"'
            if values.get("title"):
                rendered_attrs += f' title="{escape(values["title"], quote=True)}"'
        self.output.append(f"<{tag}{rendered_attrs}>")
        if tag not in VOID_TAGS:
            self.open_tags.append(tag)

    def handle_endtag(self, tag):
        if tag in {"script", "style", "iframe", "object"} and self.drop_depth:
            self.drop_depth -= 1
            return
        if self.drop_depth or tag not in self.open_tags:
            return
        while self.open_tags:
            current = self.open_tags.pop()
            self.output.append(f"</{current}>")
            if current == tag:
                break

    def handle_data(self, data):
        if not self.drop_depth:
            self.output.append(escape(data))


def sanitize_html(value):
    parser = _Sanitizer()
    parser.feed(value or "")
    parser.close()
    while parser.open_tags:
        parser.output.append(f"</{parser.open_tags.pop()}>")
    return "".join(parser.output)
