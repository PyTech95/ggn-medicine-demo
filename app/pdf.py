"""Turn a PDF into lines that remember where they sit on the page, then into passages."""
import csv
import io
import re
import subprocess
import threading
from collections import Counter
from dataclasses import dataclass, field
from statistics import median

import pypdfium2 as pdfium
import pypdfium2.raw as raw

_lock = threading.Lock()  # PDFium is not thread safe
MAX_CHARS = 850
NUMBERED = re.compile(r"^\d{1,2}(\.\d{1,2}){0,2}\.?\s+[^\W\d_]")


class BadPdf(Exception):
    """The message is a code that the page translates for the reader."""


@dataclass
class Line:
    text: str
    box: tuple[float, float, float, float]  # left, top, right, bottom as fractions of the page
    height: float = 0.0


@dataclass
class Page:
    number: int
    lines: list[Line]
    ocr: bool = False


@dataclass
class Passage:
    page: int
    section: str
    lines: list[Line] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(line.text for line in self.lines)


def open_pdf(data: bytes) -> pdfium.PdfDocument:
    if b"%PDF-" not in data[:1024]:
        raise BadPdf("not_pdf")
    try:
        return pdfium.PdfDocument(data)
    except pdfium.PdfiumError as exc:
        raise BadPdf("password" if "assword" in str(exc) else "damaged") from exc


def page_count(data: bytes) -> int:
    with _lock:
        doc = open_pdf(data)
        try:
            return len(doc)
        finally:
            doc.close()


def render(data: bytes, number: int, scale: float = 1.7) -> bytes:
    with _lock:
        doc = open_pdf(data)
        try:
            image = doc[number - 1].render(scale=scale).to_pil().convert("RGB")
        finally:
            doc.close()
    out = io.BytesIO()
    image.save(out, "WEBP", quality=82, method=2)
    return out.getvalue()


def read_page(data: bytes, number: int, allow_ocr: bool) -> Page:
    with _lock:
        doc = open_pdf(data)
        try:
            page = doc[number - 1]
            lines = _text_lines(page)
            image = None
            if sum(len(line.text) for line in lines) < 25 and allow_ocr:
                image = page.render(scale=2.1, grayscale=True).to_pil()
        finally:
            doc.close()
    if image is None:
        return Page(number, lines)
    return Page(number, _ocr(image), ocr=True)


def _text_lines(page) -> list[Line]:
    width, height = page.get_size()
    left0, bottom0, _, _ = page.get_cropbox()
    upright = page.get_rotation() == 0
    tp = page.get_textpage()
    get_char, get_box = raw.FPDFText_GetUnicode, page_box(tp)
    runs, current = [], []
    for i in range(tp.count_chars()):
        ch = chr(get_char(tp, i))
        if ch in "\r\n":
            if current:
                runs.append(current)
                current = []
        elif ch >= " " and ch not in "\ufffe\uffff":
            current.append((ch, get_box(i)))
    if current:
        runs.append(current)

    lines: list[Line] = []
    for run in runs:
        solid = [b for ch, b in run if ch != " " and b[2] > b[0]]
        if not solid:
            continue
        size = median(b[3] - b[1] for b in solid)
        text, previous = "", None
        for ch, b in run:
            if ch == " ":
                text += ch
                continue
            if previous is not None and b[0] - previous > 2.2 * size:
                text = text.rstrip() + " | "  # a wide gap is a new table column
            text += ch
            previous = b[2]
        text = re.sub(r"\s+", " ", text).strip()
        l, b, r, t = (min(x[0] for x in solid), min(x[1] for x in solid),
                      max(x[2] for x in solid), max(x[3] for x in solid))
        box = ((l - left0) / width, 1 - (t - bottom0) / height,
               (r - left0) / width, 1 - (b - bottom0) / height) if upright else (0, 0, 0, 0)
        line = Line(text, box, t - b)
        last = lines[-1] if lines else None
        # Cells of one table row often arrive as separate runs at the same height.
        if last and upright and box[0] >= last.box[2] and _same_row(last.box, box):
            gap = (box[0] - last.box[2]) * width
            last.text += (" | " if gap > 0.9 * size else " ") + text
            last.box = (last.box[0], min(last.box[1], box[1]), box[2], max(last.box[3], box[3]))
        else:
            lines.append(line)
    tp.close()
    return lines


def page_box(tp):
    import ctypes

    l, r, b, t = (ctypes.c_double() for _ in range(4))

    def box(i):
        raw.FPDFText_GetCharBox(tp, i, l, r, b, t)
        return l.value, b.value, r.value, t.value
    return box


def _same_row(a, b) -> bool:
    overlap = min(a[3], b[3]) - max(a[1], b[1])
    return overlap > 0.5 * min(a[3] - a[1], b[3] - b[1])


def _ocr(image) -> list[Line]:
    buffer = io.BytesIO()
    image.save(buffer, "PNG", compress_level=1)
    try:
        done = subprocess.run(
            ["tesseract", "-", "-", "-l", "spa+eng", "--psm", "3", "tsv"], input=buffer.getvalue(),
            capture_output=True, timeout=300, check=True, env={"OMP_THREAD_LIMIT": "1", "PATH": "/usr/bin:/usr/local/bin"})
    except (OSError, subprocess.SubprocessError) as exc:
        raise BadPdf("ocr_failed") from exc
    grouped: dict[tuple, list] = {}
    for word in csv.DictReader(io.StringIO(done.stdout.decode()), delimiter="\t", quoting=csv.QUOTE_NONE):
        if word["text"] and word["text"].strip() and float(word["conf"]) > 25:
            grouped.setdefault((word["block_num"], word["par_num"], word["line_num"]), []).append(word)
    lines = []
    for words in grouped.values():
        x0 = min(int(w["left"]) for w in words)
        y0 = min(int(w["top"]) for w in words)
        x1 = max(int(w["left"]) + int(w["width"]) for w in words)
        y1 = max(int(w["top"]) + int(w["height"]) for w in words)
        lines.append(Line(" ".join(w["text"] for w in words),
                          (x0 / image.width, y0 / image.height, x1 / image.width, y1 / image.height),
                          (y1 - y0) / 2.1))
    return lines


def drop_running_heads(pages: list[Page]) -> None:
    """Remove headers and footers: the same words near the same edge on most pages."""
    if len(pages) < 3:
        return

    def key(line):
        return re.sub(r"\d+", "#", line.text), round(line.box[1], 2)

    def at_edge(line):
        return line.box[1] < 0.09 or line.box[3] > 0.91

    seen = Counter(k for p in pages for k in {key(l) for l in p.lines if at_edge(l)})
    for p in pages:
        p.lines = [l for l in p.lines if not (at_edge(l) and seen[key(l)] >= max(3, 0.6 * len(pages)))]


def passages(pages: list[Page]) -> list[Passage]:
    heights = [l.height for p in pages for l in p.lines if l.height and not p.ocr]
    body = median(heights) if heights else 0
    out: list[Passage] = []
    section = ""
    for page in pages:
        current = Passage(page.number, section)
        for line in page.lines:
            if _is_heading(line, body, page.ocr):
                if current.lines:
                    out.append(current)
                section = line.text
                current = Passage(page.number, section)
            elif current.lines and len(current.text) + len(line.text) > MAX_CHARS:
                out.append(current)
                # Repeat the last line, so a sentence cut in two is still whole in one passage.
                keep = current.lines[-1:] if len(current.lines[-1].text) < 200 else []
                current = Passage(page.number, section, list(keep))
            current.lines.append(line)
        if current.lines:
            out.append(current)
    return _join_headings(out)


def _is_heading(line: Line, body: float, ocr: bool) -> bool:
    if len(line.text) > 90 or line.text.endswith((".", ",", ";", ":")) or " | " in line.text:
        return False
    if NUMBERED.match(line.text):
        return True
    return not ocr and body > 0 and line.height > 1.22 * body


def _join_headings(items: list[Passage]) -> list[Passage]:
    """A heading alone (a chapter title before its first section) joins what follows it."""
    out: list[Passage] = []
    for item in items:
        last = out[-1] if out else None
        if last and last.page == item.page and len(last.lines) <= 2 and len(last.text) < 120:
            item.lines = last.lines + item.lines
            out[-1] = item
        else:
            out.append(item)
    return out
