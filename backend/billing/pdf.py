from decimal import Decimal
from io import BytesIO

from django.conf import settings
from django.http import HttpResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .models import HospitalSettings

PRIMARY = colors.HexColor("#0f766e")       # Deep Teal
PRIMARY_DARK = colors.HexColor("#115e59")  # Darker Teal
PRIMARY_LIGHT = colors.HexColor("#f0fdfa") # Ice Teal
BORDER_COLOR = colors.HexColor("#cbd5e1")  # Slate Border
TEXT_DARK = colors.HexColor("#1e293b")     # Slate 800
TEXT_MUTED = colors.HexColor("#64748b")    # Slate 500
BG_ZEBRA = colors.HexColor("#f8fafc")      # Slate 50
SUCCESS_COLOR = colors.HexColor("#15803d") # Green 700
DANGER_COLOR = colors.HexColor("#b91c1c")  # Red 700


def number_to_indian_words(num):
    """Converts a Decimal/numeric amount into Indian Rupee words (Lakhs & Crores)."""
    try:
        num = Decimal(str(num)).quantize(Decimal("0.01"))
    except Exception:
        return "Zero Rupees Only"

    units = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
             "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
             "Seventeen", "Eighteen", "Nineteen"]
    tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]

    def convert_two_digits(n):
        if n < 20:
            return units[n]
        return tens[n // 10] + (" " + units[n % 10] if n % 10 != 0 else "")

    def convert_three_digits(n):
        h = n // 100
        rem = n % 100
        res = ""
        if h > 0:
            res += units[h] + " Hundred"
            if rem > 0:
                res += " and "
        if rem > 0:
            res += convert_two_digits(rem)
        return res

    rupees = int(num)
    paise = int(round((num - rupees) * 100))

    if rupees == 0 and paise == 0:
        return "Zero Rupees Only"

    parts = []
    crore = rupees // 10000000
    rupees %= 10000000
    lakh = rupees // 100000
    rupees %= 100000
    thousand = rupees // 1000
    rupees %= 1000
    hundreds = rupees

    if crore > 0:
        parts.append(convert_two_digits(crore) + " Crore")
    if lakh > 0:
        parts.append(convert_two_digits(lakh) + " Lakh")
    if thousand > 0:
        parts.append(convert_two_digits(thousand) + " Thousand")
    if hundreds > 0:
        parts.append(convert_three_digits(hundreds))

    rupees_str = " ".join(parts).strip() + " Rupees" if parts else ""
    paise_str = (convert_two_digits(paise) + " Paise") if paise > 0 else ""

    if rupees_str and paise_str:
        return f"{rupees_str} and {paise_str} Only"
    elif rupees_str:
        return f"{rupees_str} Only"
    else:
        return f"{paise_str} Only"


class NumberedCanvas:
    """Canvas that performs a two-pass calculation to draw 'Page X of Y' in the running footer."""
    def __init__(self, *args, **kwargs):
        pass


class HospitalInvoicePDF:
    """Generates an executive Indian GST Hospital Invoice / Bill of Supply."""

    def __init__(self, invoice):
        self.inv = invoice
        self.patient = invoice.patient
        self.hs = HospitalSettings.get_settings()
        self.styles = getSampleStyleSheet()
        self._init_styles()

    def _init_styles(self):
        self.style_hosp_name = ParagraphStyle(
            "HospName", parent=self.styles["Normal"],
            fontName="Helvetica-Bold", fontSize=15, leading=18, textColor=PRIMARY, alignment=1
        )
        self.style_hosp_sub = ParagraphStyle(
            "HospSub", parent=self.styles["Normal"],
            fontName="Helvetica", fontSize=8, leading=11, textColor=TEXT_DARK, alignment=1
        )
        self.style_title_banner = ParagraphStyle(
            "TitleBanner", parent=self.styles["Normal"],
            fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=colors.white, alignment=1
        )
        self.style_meta_label = ParagraphStyle(
            "MetaLabel", parent=self.styles["Normal"],
            fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=TEXT_DARK
        )
        self.style_meta_val = ParagraphStyle(
            "MetaVal", parent=self.styles["Normal"],
            fontName="Helvetica", fontSize=8, leading=10, textColor=TEXT_DARK
        )
        self.style_th = ParagraphStyle(
            "TableHead", parent=self.styles["Normal"],
            fontName="Helvetica-Bold", fontSize=7.5, leading=9, textColor=colors.white, alignment=1
        )
        self.style_td = ParagraphStyle(
            "TableBody", parent=self.styles["Normal"],
            fontName="Helvetica", fontSize=7.5, leading=9.5, textColor=TEXT_DARK
        )
        self.style_td_right = ParagraphStyle(
            "TableBodyRight", parent=self.styles["Normal"],
            fontName="Helvetica", fontSize=7.5, leading=9.5, textColor=TEXT_DARK, alignment=2
        )
        self.style_td_center = ParagraphStyle(
            "TableBodyCenter", parent=self.styles["Normal"],
            fontName="Helvetica", fontSize=7.5, leading=9.5, textColor=TEXT_DARK, alignment=1
        )
        self.style_small = ParagraphStyle(
            "SmallMuted", parent=self.styles["Normal"],
            fontName="Helvetica", fontSize=7, leading=9, textColor=TEXT_MUTED
        )
        self.style_footer_bold = ParagraphStyle(
            "FooterBold", parent=self.styles["Normal"],
            fontName="Helvetica-Bold", fontSize=8, leading=11, textColor=PRIMARY_DARK
        )

    def _build_header(self):
        elements = []
        name = self.hs.name or settings.HOSPITAL_NAME
        loc = self.hs.location or "Nanded, Maharashtra, India"
        addr = self.hs.address or "Nanded, Maharashtra"
        contact = f"Tel: {self.hs.contact_number}"
        if self.hs.email:
            contact += f" | Email: {self.hs.email}"
        if self.hs.website:
            contact += f" | Web: {self.hs.website}"

        gst_info = f"State: {self.hs.state_name} (Code: {self.hs.state_code})"
        if self.hs.gstin:
            gst_info += f" | GSTIN: {self.hs.gstin}"
        if self.hs.pan_number:
            gst_info += f" | PAN: {self.hs.pan_number}"

        elements.append(Paragraph(f"<b>{name.upper()}</b>", self.style_hosp_name))
        elements.append(Paragraph(f"<b>{self.hs.tagline}</b>", self.style_hosp_sub))
        elements.append(Paragraph(f"{addr}", self.style_hosp_sub))
        elements.append(Paragraph(f"{contact}", self.style_hosp_sub))
        elements.append(Paragraph(f"<b>{gst_info}</b>", self.style_hosp_sub))
        elements.append(Spacer(1, 3 * mm))

        # Title Banner
        is_taxable = (self.inv.total_tax > 0)
        banner_title = "TAX INVOICE" if is_taxable else "BILL OF SUPPLY / INVOICE"
        if self.inv.status == "paid":
            banner_title += " & PAYMENT RECEIPT"

        banner_data = [[Paragraph(f"<b>{banner_title}</b>", self.style_title_banner)]]
        banner_table = Table(banner_data, colWidths=[184 * mm])
        banner_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), PRIMARY),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ]))
        elements.append(banner_table)
        elements.append(Spacer(1, 2.5 * mm))
        return elements

    def _build_meta_grid(self):
        inv = self.inv
        p = self.patient

        # Doctor & Department
        doctor_str = str(inv.doctor) if inv.doctor else "Hospital Medical Staff"
        dept_str = inv.department.name if inv.department else "General Medicine"

        # Patient Details
        age_gender = f"{p.age} Yrs / {p.get_gender_display()}" if p.date_of_birth else p.get_gender_display()
        phone_str = p.phone or "—"

        # Left Column: Invoice Details
        left_rows = [
            [Paragraph("Invoice Number:", self.style_meta_label), Paragraph(f"<b>{inv.invoice_number}</b>", self.style_meta_val)],
            [Paragraph("Invoice Date:", self.style_meta_label), Paragraph(inv.invoice_date.strftime("%d-%b-%Y"), self.style_meta_val)],
            [Paragraph("Invoice Category:", self.style_meta_label), Paragraph(inv.get_invoice_type_display(), self.style_meta_val)],
            [Paragraph("Place of Supply:", self.style_meta_label), Paragraph(inv.place_of_supply, self.style_meta_val)],
            [Paragraph("Payment Status:", self.style_meta_label), Paragraph(f"<b>{inv.get_status_display().upper()}</b>", self.style_meta_val)],
        ]
        if inv.admission_id:
            adm = inv.admission
            left_rows.append([Paragraph("Admission No:", self.style_meta_label), Paragraph(adm.admission_no, self.style_meta_val)])
            left_rows.append([Paragraph("Admitted Date:", self.style_meta_label), Paragraph(adm.admission_date.strftime("%d-%b-%Y %H:%M"), self.style_meta_val)])
            if adm.discharge_date:
                left_rows.append([Paragraph("Discharge Date:", self.style_meta_label), Paragraph(adm.discharge_date.strftime("%d-%b-%Y %H:%M"), self.style_meta_val)])

        # Right Column: Patient Details
        right_rows = [
            [Paragraph("Patient UHID / ID:", self.style_meta_label), Paragraph(f"<b>{p.patient_id}</b>", self.style_meta_val)],
            [Paragraph("Patient Name:", self.style_meta_label), Paragraph(f"<b>{p.full_name}</b>", self.style_meta_val)],
            [Paragraph("Age / Gender:", self.style_meta_label), Paragraph(age_gender, self.style_meta_val)],
            [Paragraph("Contact Number:", self.style_meta_label), Paragraph(phone_str, self.style_meta_val)],
            [Paragraph("Attending Doctor:", self.style_meta_label), Paragraph(doctor_str, self.style_meta_val)],
            [Paragraph("Department:", self.style_meta_label), Paragraph(dept_str, self.style_meta_val)],
        ]

        t_left = Table(left_rows, colWidths=[32 * mm, 58 * mm])
        t_left.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
            ("TOPPADDING", (0, 0), (-1, -1), 1.5),
        ]))

        t_right = Table(right_rows, colWidths=[32 * mm, 58 * mm])
        t_right.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
            ("TOPPADDING", (0, 0), (-1, -1), 1.5),
        ]))

        meta_wrapper = Table([[t_left, t_right]], colWidths=[92 * mm, 92 * mm])
        meta_wrapper.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
            ("BACKGROUND", (0, 0), (-1, -1), PRIMARY_LIGHT),
            ("PADDING", (0, 0), (-1, -1), 3),
        ]))

        return [meta_wrapper, Spacer(1, 3.5 * mm)]

    def _build_charges_table(self):
        # Column widths total = 184 mm
        # Sr(8), Desc(58), HSN(18), Qty(12), Rate(18), Taxable(20), CGST(16), SGST(16), IGST(18) -> total 184
        headers = [
            Paragraph("<b>#</b>", self.style_th),
            Paragraph("<b>Description of Service / Goods</b>", self.style_th),
            Paragraph("<b>HSN/SAC</b>", self.style_th),
            Paragraph("<b>Qty</b>", self.style_th),
            Paragraph("<b>Rate (₹)</b>", self.style_th),
            Paragraph("<b>Taxable (₹)</b>", self.style_th),
            Paragraph("<b>CGST (₹)</b>", self.style_th),
            Paragraph("<b>SGST (₹)</b>", self.style_th),
            Paragraph("<b>Total (₹)</b>", self.style_th),
        ]
        col_widths = [8 * mm, 58 * mm, 18 * mm, 12 * mm, 18 * mm, 20 * mm, 17 * mm, 17 * mm, 16 * mm]

        # Inter-state uses IGST instead of CGST/SGST
        if self.inv.is_inter_state:
            headers = [
                Paragraph("<b>#</b>", self.style_th),
                Paragraph("<b>Description of Service / Goods</b>", self.style_th),
                Paragraph("<b>HSN/SAC</b>", self.style_th),
                Paragraph("<b>Qty</b>", self.style_th),
                Paragraph("<b>Rate (₹)</b>", self.style_th),
                Paragraph("<b>Taxable (₹)</b>", self.style_th),
                Paragraph("<b>IGST (₹)</b>", self.style_th),
                Paragraph("<b>Total (₹)</b>", self.style_th),
            ]
            col_widths = [8 * mm, 68 * mm, 20 * mm, 14 * mm, 20 * mm, 24 * mm, 20 * mm, 20 * mm]

        table_data = [headers]
        items = list(self.inv.items.all())

        if not items:
            table_data.append([
                Paragraph("—", self.style_td_center),
                Paragraph("No billable items recorded.", self.style_td),
                Paragraph("—", self.style_td_center),
                Paragraph("—", self.style_td_center),
                Paragraph("—", self.style_td_right),
                Paragraph("—", self.style_td_right),
                Paragraph("—", self.style_td_right),
                Paragraph("—", self.style_td_right),
                Paragraph("—", self.style_td_right),
            ] if not self.inv.is_inter_state else [
                Paragraph("—", self.style_td_center),
                Paragraph("No billable items recorded.", self.style_td),
                Paragraph("—", self.style_td_center),
                Paragraph("—", self.style_td_center),
                Paragraph("—", self.style_td_right),
                Paragraph("—", self.style_td_right),
                Paragraph("—", self.style_td_right),
                Paragraph("—", self.style_td_right),
            ])

        for idx, item in enumerate(items, start=1):
            qty_fmt = f"{item.quantity:.2f}".rstrip("0").rstrip(".") if item.quantity % 1 != 0 else f"{int(item.quantity)}"
            rate_fmt = f"{item.unit_price:.2f}"
            taxable_fmt = f"{item.taxable_amount:.2f}"
            cgst_fmt = f"{item.cgst_amount:.2f}" if item.cgst_amount > 0 else "0.00 (Exempt)" if item.tax_type == "exempt" else "0.00"
            sgst_fmt = f"{item.sgst_amount:.2f}" if item.sgst_amount > 0 else "0.00 (Exempt)" if item.tax_type == "exempt" else "0.00"
            igst_fmt = f"{item.igst_amount:.2f}" if item.igst_amount > 0 else "0.00 (Exempt)" if item.tax_type == "exempt" else "0.00"
            tot_fmt = f"{item.amount:.2f}"

            if not self.inv.is_inter_state:
                row = [
                    Paragraph(str(idx), self.style_td_center),
                    Paragraph(item.description, self.style_td),
                    Paragraph(item.hsn_sac or "999312", self.style_td_center),
                    Paragraph(qty_fmt, self.style_td_center),
                    Paragraph(rate_fmt, self.style_td_right),
                    Paragraph(taxable_fmt, self.style_td_right),
                    Paragraph(cgst_fmt, self.style_td_right),
                    Paragraph(sgst_fmt, self.style_td_right),
                    Paragraph(tot_fmt, self.style_td_right),
                ]
            else:
                row = [
                    Paragraph(str(idx), self.style_td_center),
                    Paragraph(item.description, self.style_td),
                    Paragraph(item.hsn_sac or "999312", self.style_td_center),
                    Paragraph(qty_fmt, self.style_td_center),
                    Paragraph(rate_fmt, self.style_td_right),
                    Paragraph(taxable_fmt, self.style_td_right),
                    Paragraph(igst_fmt, self.style_td_right),
                    Paragraph(tot_fmt, self.style_td_right),
                ]
            table_data.append(row)

        table = Table(table_data, colWidths=col_widths, repeatRows=1)
        t_style = [
            ("BACKGROUND", (0, 0), (-1, 0), PRIMARY_DARK),
            ("GRID", (0, 0), (-1, -1), 0.35, BORDER_COLOR),
            ("TOPPADDING", (0, 0), (-1, -1), 2.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]
        # Alternating row background
        for r_idx in range(1, len(table_data)):
            bg = colors.white if r_idx % 2 != 0 else BG_ZEBRA
            t_style.append(("BACKGROUND", (0, r_idx), (-1, r_idx), bg))

        table.setStyle(TableStyle(t_style))
        return [table, Spacer(1, 3 * mm)]

    def _build_summary_and_tax_breakdown(self):
        inv = self.inv

        # Left block: Amount in Words, Bank details, Terms
        words = number_to_indian_words(inv.total_amount)
        notes_str = inv.notes or "Services rendered by hospital clinical specialists."

        left_content = [
            Paragraph("<b>Amount in Words:</b>", self.style_meta_label),
            Paragraph(f"<b>{words}</b>", self.style_footer_bold),
            Spacer(1, 2 * mm),
            Paragraph(f"<b>Terms & Conditions:</b>", self.style_small),
            Paragraph(f"{self.hs.terms_and_conditions.replace(chr(10), '<br/>')}", self.style_small),
            Spacer(1, 2 * mm),
            Paragraph(f"<b>Invoice Notes:</b> {notes_str}", self.style_small),
        ]

        # Right block: Financial Summary Table
        summary_rows = [
            [Paragraph("Subtotal Charges:", self.style_meta_label), Paragraph(f"₹{inv.subtotal:.2f}", self.style_meta_val)],
        ]
        if inv.discount_amount > 0:
            summary_rows.append([Paragraph("Total Discount:", self.style_meta_label), Paragraph(f"- ₹{inv.discount_amount:.2f}", self.style_meta_val)])
        if inv.total_exempt_amount > 0:
            summary_rows.append([Paragraph("GST Exempt Healthcare:", self.style_meta_label), Paragraph(f"₹{inv.total_exempt_amount:.2f}", self.style_meta_val)])
        if inv.total_taxable_amount > 0:
            summary_rows.append([Paragraph("GST Taxable Value:", self.style_meta_label), Paragraph(f"₹{inv.total_taxable_amount:.2f}", self.style_meta_val)])
        if inv.is_inter_state:
            if inv.total_igst > 0:
                summary_rows.append([Paragraph("Total IGST:", self.style_meta_label), Paragraph(f"₹{inv.total_igst:.2f}", self.style_meta_val)])
        else:
            if inv.total_cgst > 0:
                summary_rows.append([Paragraph("Total CGST:", self.style_meta_label), Paragraph(f"₹{inv.total_cgst:.2f}", self.style_meta_val)])
            if inv.total_sgst > 0:
                summary_rows.append([Paragraph("Total SGST:", self.style_meta_label), Paragraph(f"₹{inv.total_sgst:.2f}", self.style_meta_val)])

        if inv.round_off != Decimal("0.00"):
            summary_rows.append([Paragraph("Round Off:", self.style_meta_label), Paragraph(f"₹{inv.round_off:.2f}", self.style_meta_val)])

        summary_rows.append([Paragraph("<b>Grand Total:</b>", self.style_footer_bold), Paragraph(f"<b>₹{inv.total_amount:.2f}</b>", self.style_footer_bold)])
        summary_rows.append([Paragraph("<b>Total Paid:</b>", self.style_meta_label), Paragraph(f"<b>₹{inv.amount_paid:.2f}</b>", self.style_meta_val)])

        balance_color = DANGER_COLOR if inv.balance_due > 0 else SUCCESS_COLOR
        style_bal = ParagraphStyle("BalDue", parent=self.style_footer_bold, textColor=balance_color)
        summary_rows.append([Paragraph("<b>Balance Due:</b>", style_bal), Paragraph(f"<b>₹{inv.balance_due:.2f}</b>", style_bal)])

        t_summary = Table(summary_rows, colWidths=[40 * mm, 38 * mm])
        t_summary.setStyle(TableStyle([
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("LINEABOVE", (0, -3), (-1, -3), 0.5, PRIMARY),
            ("BACKGROUND", (0, -3), (-1, -3), PRIMARY_LIGHT),
        ]))

        t_left = Table([[c] for c in left_content], colWidths=[102 * mm])
        t_left.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))

        combined = Table([[t_left, t_summary]], colWidths=[104 * mm, 80 * mm])
        combined.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))

        return [combined, Spacer(1, 3.5 * mm)]

    def _build_payments_section(self):
        pays = list(self.inv.payments.all())
        if not pays:
            return []

        elements = [Paragraph("<b>Payment Receipts & Transactions</b>", self.style_meta_label), Spacer(1, 1.5 * mm)]
        headers = [
            Paragraph("<b>Receipt No</b>", self.style_th),
            Paragraph("<b>Date & Time</b>", self.style_th),
            Paragraph("<b>Type</b>", self.style_th),
            Paragraph("<b>Payment Method</b>", self.style_th),
            Paragraph("<b>Txn Reference / Details</b>", self.style_th),
            Paragraph("<b>Amount (₹)</b>", self.style_th),
        ]
        col_widths = [32 * mm, 32 * mm, 24 * mm, 32 * mm, 38 * mm, 26 * mm]

        table_data = [headers]
        for p in pays:
            p_date = p.paid_at.strftime("%d-%b-%Y %H:%M") if p.paid_at else "—"
            ref_str = p.reference or (p.bank_name or "—")
            table_data.append([
                Paragraph(p.receipt_number, self.style_td_center),
                Paragraph(p_date, self.style_td_center),
                Paragraph(p.get_payment_type_display(), self.style_td_center),
                Paragraph(p.get_method_display(), self.style_td_center),
                Paragraph(ref_str, self.style_td),
                Paragraph(f"₹{p.amount:.2f}", self.style_td_right),
            ])

        table = Table(table_data, colWidths=col_widths)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
            ("GRID", (0, 0), (-1, -1), 0.35, BORDER_COLOR),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 4 * mm))
        return elements

    def _build_signature_and_stamp(self):
        sig_data = [
            [
                Paragraph("<b>Patient / Relative Signature</b><br/><br/><br/>____________________________", self.style_small),
                Paragraph("<b>Hospital Seal / Stamp</b><br/><br/><br/>[ YASOSAI MULTISPECIALITY ]", self.style_small),
                Paragraph("<b>Authorized Signatory</b><br/><br/><br/>For YASOSAI MULTISPECIALITY HOSPITAL", self.style_small),
            ]
        ]
        sig_table = Table(sig_data, colWidths=[61 * mm, 61 * mm, 62 * mm])
        sig_table.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("BOX", (0, 0), (-1, -1), 0.35, BORDER_COLOR),
        ]))

        thank_you = Paragraph(
            "<i>Thank you for choosing YASOSAI MULTISPECIALITY HOSPITAL, Nanded. We wish you a speedy recovery and great health!</i>",
            self.style_hosp_sub
        )
        return [KeepTogether([sig_table, Spacer(1, 3 * mm), thank_you])]

    def render(self):
        story = []
        story.extend(self._build_header())
        story.extend(self._build_meta_grid())
        story.extend(self._build_charges_table())
        story.extend(self._build_summary_and_tax_breakdown())
        story.extend(self._build_payments_section())
        story.extend(self._build_signature_and_stamp())

        buf = BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=A4,
            leftMargin=13 * mm,
            rightMargin=13 * mm,
            topMargin=12 * mm,
            bottomMargin=12 * mm,
            title=f"Invoice_{self.inv.invoice_number}",
            author="YASOSAI MULTISPECIALITY HOSPITAL",
        )
        doc.build(story)
        resp = HttpResponse(buf.getvalue(), content_type="application/pdf")
        resp["Content-Disposition"] = f'inline; filename="{self.inv.invoice_number}.pdf"'
        return resp

