"""PDFs and the share picture: incident report, certificate and score card. fpdf2 with HarfBuzz
shaping and Noto fonts, so Hindi and right-to-left Urdu print correctly."""

from __future__ import annotations

from datetime import datetime

from fpdf import FPDF

from . import APP_NAME, APP_URL, COMPANY, FONTS, STATIC, content
from .content import tr

NAVY, AMBER, INK, MUTED, RED, SOFT = (15, 71, 132), (242, 169, 59), (20, 35, 31), (91, 107, 122), (179, 38, 30), (238, 243, 250)
FONT_FILES = {"Latin": ("NotoSans-Regular.ttf", "NotoSans-Bold.ttf"), "Deva": ("NotoSansDevanagari-Regular.ttf", "NotoSansDevanagari-Bold.ttf"), "Arab": ("NotoNaskhArabic-Regular.ttf", "NotoNaskhArabic-Bold.ttf")}


def has_arabic(text: str) -> bool:
    return any("\u0600" <= ch <= "\u06ff" or "\ufb50" <= ch <= "\ufeff" for ch in text or "")


def family(text: str) -> str:
    return "Arab" if has_arabic(text) else "Deva" if any("\u0900" <= ch <= "\u097f" for ch in text or "") else "Latin"


class Doc(FPDF):
    def __init__(self, fmt="A4", margin: float = 16, orientation: str = "P"):
        super().__init__(orientation=orientation, unit="mm", format=fmt)
        for fam, (reg, bold) in FONT_FILES.items():
            self.add_font(fam, "", str(FONTS / reg))
            self.add_font(fam, "B", str(FONTS / bold))
        self.set_fallback_fonts(["Latin", "Deva", "Arab"], exact_match=False)
        self.set_auto_page_break(True, margin=margin)
        self.set_margins(margin, margin, margin)

    def line_of(self, text: str, size: float = 11, bold: bool = False, color=INK, align: str = "L", h: float | None = None, x: float | None = None, w: float | None = None):
        rtl = has_arabic(text)
        self.set_text_shaping(True, direction="rtl" if rtl else "ltr")
        self.set_font(family(text), "B" if bold else "", size)
        self.set_text_color(*color)
        if x is not None:
            self.set_x(x)
        self.multi_cell(w or self.epw, h or size * 0.52, text, align="R" if rtl and align == "L" else align, new_x="LMARGIN", new_y="NEXT")

    def logo(self, x: float, y: float, w: float) -> None:
        self.image(str(STATIC / "img" / "icon-192.png"), x=x, y=y, w=w, h=w)


def incident(d: dict, t: dict, practice: bool) -> bytes:
    """A plain incident report. Practice copies say so on every page, so nobody can mistake one for real."""
    pdf = Doc()
    pdf.add_page()
    pdf.set_fill_color(*NAVY)
    pdf.rect(0, 0, pdf.w, 22, "F")
    pdf.set_fill_color(*AMBER)
    pdf.rect(0, 22, pdf.w, 1.2, "F")
    pdf.logo(16, 4.5, 13)
    pdf.set_y(6)
    pdf.line_of("Cyber incident report", 15, True, (255, 255, 255), x=33)
    pdf.line_of(f"Prepared with {APP_NAME} by {COMPANY['name']}", 9, False, (220, 232, 247), x=33)
    pdf.set_y(29)
    if practice:
        pdf.line_of("PRACTICE COPY. This is a training exercise about a made-up organisation. Do not send it to CERT-In.", 11, True, RED)
        pdf.ln(2)

    def row(label: str, value: str) -> None:
        if pdf.get_y() > pdf.h - 32:
            pdf.add_page()
        pdf.line_of(label, 9.5, True, NAVY)
        pdf.line_of(value or "Not filled in", 11, False, INK if value else MUTED)
        pdf.ln(2.2)

    when = lambda v: v.replace("T", " ") + " IST" if v else ""  # noqa: E731
    row("Organisation", d["org"])
    row("Contact person", d["contact"])
    row("Type of incident (CERT-In Directions of 28 April 2022, Annexure I)", "\n".join(f"- {x}" for x in d["types"]))
    row("Started", when(d["started"]))
    row("Noticed", when(d["noticed"]))
    row("6-hour limit ends", t["due"] + " IST" if t["due"] else "")
    row("Reported", when(d["reported"]))
    row("Systems affected", d["systems"])
    row("Addresses or accounts involved", d["sources"])
    row("Log lines kept as evidence", d["lines"])
    row("What happened", d["what"])
    row("Impact", d["impact"])
    row("Actions taken so far", d["actions"])
    pdf.ln(2)
    pdf.line_of("Where to report in India: incident@cert-in.org.in, toll-free 1800-11-4949. Money fraud: 1930 and cybercrime.gov.in. Check cert-in.org.in for the current official form. Keep logs for 180 days.", 9, False, MUTED)
    return bytes(pdf.output())


def certificate(c: dict) -> bytes:
    pdf = Doc(orientation="L", margin=18)
    pdf.set_auto_page_break(False)
    pdf.add_page()
    pdf.set_draw_color(*NAVY)
    pdf.set_line_width(1.6)
    pdf.rect(8, 8, pdf.w - 16, pdf.h - 16)
    pdf.set_draw_color(*AMBER)
    pdf.set_line_width(0.6)
    pdf.rect(11, 11, pdf.w - 22, pdf.h - 22)
    pdf.logo(pdf.w / 2 - 11, 20, 22)
    pdf.set_y(47)
    pdf.line_of(f"{APP_NAME} by {COMPANY['name']}", 13, True, NAVY, "C")
    pdf.ln(4)
    pdf.line_of("Log Analyst Practice Certificate", 27, True, NAVY, "C", 13)
    pdf.ln(5)
    pdf.line_of("This certificate is given to", 12, False, MUTED, "C")
    pdf.line_of(c["name"], 25, True, INK, "C", 14)
    pdf.ln(2)
    pdf.line_of(f"for an average score of {100 * c['score']:.0f} out of 100 in {c['cases']} unseen practice cases, with {c['solved']} solved completely.", 12.5, False, INK, "C")
    if c["families"]:
        pdf.line_of("Solved areas: " + ", ".join(content.FAMILIES[f][0] for f in c["families"] if f in content.FAMILIES), 11, False, MUTED, "C")
    pdf.ln(7)
    pdf.line_of(f"{datetime.fromisoformat(c['date']):%d %B %Y}   ·   Certificate {c['id']}", 11, True, INK, "C")
    pdf.line_of(f"Check it at {APP_URL}/verify/{c['id']}", 10.5, False, NAVY, "C")
    pdf.set_y(pdf.h - 33)
    pdf.line_of("A practice certificate from a free learning site. The name was typed by the holder and was not checked, and the test was not supervised. It is not an accredited qualification.", 9, False, MUTED, "C")
    pdf.line_of("SDG 4 Quality Education · SDG 9 Industry, Innovation and Infrastructure · SDG 16 Peace, Justice and Strong Institutions", 8.5, False, MUTED, "C")
    pdf.set_title(f"{APP_NAME} certificate {c['id']}")
    return bytes(pdf.output())


def card(c: dict, lang: str = "en") -> bytes:
    """1200 x 630 picture for WhatsApp, LinkedIn and Instagram. It never gives the answer of a case away."""
    pdf = Doc(fmt=(90, 171.43), margin=8, orientation="L")
    pdf.set_auto_page_break(False)
    pdf.add_page()
    pdf.set_fill_color(*NAVY)
    pdf.rect(0, 0, pdf.w, pdf.h, "F")
    pdf.set_fill_color(10, 51, 97)
    pdf.ellipse(pdf.w - 62, -30, 100, 100, "F")
    pdf.set_fill_color(*AMBER)
    pdf.rect(0, pdf.h - 2.4, pdf.w, 2.4, "F")
    pdf.logo(8, 7, 12)
    pdf.set_y(8)
    pdf.line_of(APP_NAME, 15, True, (255, 255, 255), x=23)
    pdf.line_of(f"by {COMPANY['name']}", 8, False, (205, 221, 242), x=23)
    pdf.set_y(26)
    pdf.line_of(card_title(c, lang), 13, False, (220, 232, 247))
    pdf.line_of(f"{100 * c['score']:.0f}/100", 44, True, AMBER, "L" if lang != "ur" else "R", 19)
    solved = ("Case solved", "केस सुलझा", "کیس حل") if c["solved"] else ("Not solved this time", "इस बार नहीं सुलझा", "اس بار حل نہیں ہوا")
    pdf.line_of(f"{tr(solved, lang)} · {tr(content.LEVELS[c['level']], lang)}", 14, True, (255, 255, 255))
    pdf.set_y(pdf.h - 19)
    pdf.line_of(tr(("Can you find the attacker in the logs?", "क्या आप लॉग में हमलावर को ढूँढ सकते हैं?", "کیا آپ لاگ میں حملہ آور کو ڈھونڈ سکتے ہیں؟"), lang), 10, True, (255, 226, 176))
    pdf.line_of(APP_URL.replace("https://", ""), 9, False, (205, 221, 242))
    import pymupdf

    with pymupdf.open(stream=bytes(pdf.output()), filetype="pdf") as doc:
        page = doc[0]
        return page.get_pixmap(matrix=pymupdf.Matrix(1200 / page.rect.width, 1200 / page.rect.width), alpha=False).tobytes("png")


def card_title(c: dict, lang: str) -> str:
    if c["mode"] == "daily" and c["day"]:
        return tr(("Daily case", "आज का केस", "آج کا کیس"), lang) + f" {c['day']}"
    return tr(("My log investigation", "मेरी लॉग जाँच", "میری لاگ جانچ"), lang)


