from html import escape
from io import BytesIO

from django.conf import settings
from django.http import HttpResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _esc(val):
    if val in (None, ""):
        return "—"
    return escape(str(val), quote=False).replace("\n", "<br/>")


class PDFBuilder:
    """Builds consistently branded A4 documents (lab reports, discharge summaries, receipts)."""

    BRAND = colors.HexColor("#0f766e")

    def __init__(self, title):
        self.title = title
        self.styles = getSampleStyleSheet()
        self.styles.add(ParagraphStyle("Brand", parent=self.styles["Title"], textColor=self.BRAND, fontSize=16, spaceAfter=2))
        self.styles.add(ParagraphStyle("Small", parent=self.styles["Normal"], fontSize=8, textColor=colors.grey))
        self.story = [
            Paragraph(_esc(settings.HOSPITAL_NAME), self.styles["Brand"]),
            Paragraph(_esc(title), self.styles["Heading2"]),
            Spacer(1, 4 * mm),
        ]

    def heading(self, text):
        self.story += [Spacer(1, 3 * mm), Paragraph(_esc(text), self.styles["Heading3"])]
        return self

    def paragraph(self, text):
        self.story.append(Paragraph(_esc(text), self.styles["Normal"]))
        return self

    def key_values(self, pairs):
        data = [[Paragraph(f"<b>{_esc(k)}</b>", self.styles["Normal"]), Paragraph(_esc(v), self.styles["Normal"])] for k, v in pairs]
        table = Table(data, colWidths=[45 * mm, 120 * mm])
        table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
        self.story.append(table)
        return self

    def table(self, header, rows, col_widths=None, flag_col=None):
        data = [[Paragraph(f"<b>{_esc(h)}</b>", self.styles["Normal"]) for h in header]]
        for r in rows:
            data.append([Paragraph(_esc(c), self.styles["Normal"]) for c in r])
        table = Table(data, colWidths=col_widths, repeatRows=1)
        style = [
            ("BACKGROUND", (0, 0), (-1, 0), self.BRAND),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.lightgrey),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
        ]
        if flag_col is not None:
            for i, r in enumerate(rows, start=1):
                if str(r[flag_col]).lower() in ("high", "low", "critical"):
                    style.append(("TEXTCOLOR", (0, i), (-1, i), colors.HexColor("#b91c1c")))
        table.setStyle(TableStyle(style))
        self.story.append(table)
        return self

    def note(self, text):
        self.story += [Spacer(1, 6 * mm), Paragraph(_esc(text), self.styles["Small"])]
        return self

    def response(self, filename, download=False):
        buf = BytesIO()
        SimpleDocTemplate(
            buf,
            pagesize=A4,
            leftMargin=18 * mm,
            rightMargin=18 * mm,
            topMargin=16 * mm,
            bottomMargin=16 * mm,
            title=self.title,
        ).build(self.story)
        resp = HttpResponse(buf.getvalue(), content_type="application/pdf")
        disp = "attachment" if download else "inline"
        resp["Content-Disposition"] = f'{disp}; filename="{filename}"'
        return resp
