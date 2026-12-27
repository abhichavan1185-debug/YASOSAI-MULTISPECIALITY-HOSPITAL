from html import escape
from io import BytesIO

from django.http import HttpResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from billing.models import HospitalSettings
from laboratory.models import LabOrder, LabResult
from pharmacy.models import Prescription
from radiology.models import RadiologyOrder

NAVY = colors.HexColor("#0f2942")
TEAL = colors.HexColor("#0f766e")
TEAL_LIGHT = colors.HexColor("#f0fdfa")
SLATE = colors.HexColor("#1e293b")
MUTED = colors.HexColor("#64748b")
BORDER = colors.HexColor("#cbd5e1")
ZEBRA = colors.HexColor("#f8fafc")
DANGER = colors.HexColor("#b91c1c")


def _esc(val, default="Not recorded"):
    if val in (None, ""):
        return default
    return escape(str(val), quote=False).replace("\n", "<br/>")


class HospitalDischargeSummaryPDF:
    """
    Generates an accurate, patient-isolated Discharge Summary PDF directly from database records.
    Handles missing optional clinical records safely without inventing medical data.
    """

    def __init__(self, discharge_request):
        self.req = discharge_request
        self.adm = discharge_request.admission
        self.patient = self.adm.patient
        self.summary = getattr(discharge_request, "summary", None)
        self.hospital = HospitalSettings.get_settings()

        base = getSampleStyleSheet()
        self.styles = {
            "brand": ParagraphStyle("DSBrand", parent=base["Title"], fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=colors.white, spaceAfter=2),
            "brand_sub": ParagraphStyle("DSBrandSub", parent=base["Normal"], fontName="Helvetica", fontSize=8.5, leading=12, textColor=colors.HexColor("#cbd5e1")),
            "doc_tag": ParagraphStyle("DSTag", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=9.5, leading=13, textColor=colors.HexColor("#5eead4"), alignment=2),
            "h3": ParagraphStyle("DSH3", parent=base["Heading3"], fontName="Helvetica-Bold", fontSize=10.5, leading=14, textColor=NAVY, spaceBefore=8, spaceAfter=4),
            "body": ParagraphStyle("DSBody", parent=base["Normal"], fontName="Helvetica", fontSize=9, leading=13, textColor=SLATE),
            "cell": ParagraphStyle("DSCell", parent=base["Normal"], fontName="Helvetica", fontSize=8.5, leading=11.5, textColor=SLATE),
            "cell_b": ParagraphStyle("DSCellB", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=8.5, leading=11.5, textColor=NAVY),
            "cell_w": ParagraphStyle("DSCellW", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=8.5, leading=11.5, textColor=colors.white),
            "muted": ParagraphStyle("DSMuted", parent=base["Normal"], fontName="Helvetica", fontSize=8, leading=11, textColor=MUTED),
        }

    def _p(self, text, style="body", default="Not recorded"):
        return Paragraph(_esc(text, default=default), self.styles[style])

    def _kv_table(self, rows):
        data = []
        for k1, v1, k2, v2 in rows:
            data.append([
                Paragraph(_esc(k1, ""), self.styles["cell_b"]),
                Paragraph(_esc(v1), self.styles["cell"]),
                Paragraph(_esc(k2, ""), self.styles["cell_b"]),
                Paragraph(_esc(v2), self.styles["cell"]),
            ])
        tbl = Table(data, colWidths=[32 * mm, 56 * mm, 32 * mm, 54 * mm])
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), ZEBRA),
            ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return tbl

    def _data_table(self, headers, rows, widths, flag_col=None):
        data = [[Paragraph(_esc(h, ""), self.styles["cell_w"]) for h in headers]]
        for r in rows:
            data.append([Paragraph(_esc(c, "—"), self.styles["cell"]) for c in r])
        tbl = Table(data, colWidths=[w * mm for w in widths], repeatRows=1)
        style = [
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ZEBRA]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]
        if flag_col is not None:
            for idx, r in enumerate(rows, start=1):
                if str(r[flag_col]).lower() in ("high", "low", "critical"):
                    style.append(("TEXTCOLOR", (0, idx), (-1, idx), DANGER))
        tbl.setStyle(TableStyle(style))
        return tbl

    def build_bytes(self):
        buf = BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=A4,
            leftMargin=18 * mm,
            rightMargin=18 * mm,
            topMargin=14 * mm,
            bottomMargin=16 * mm,
            title=f"Discharge Summary - {self.adm.admission_no}",
        )
        story = []

        # 1. Hospital Letterhead Header
        status_label = "FINAL DISCHARGE SUMMARY" if self.req.status == "completed" else f"DISCHARGE SUMMARY ({self.req.get_status_display().upper()})"
        header_tbl = Table(
            [[
                [
                    Paragraph(_esc(self.hospital.name, "YASOSAI MULTISPECIALITY HOSPITAL"), self.styles["brand"]),
                    Paragraph(
                        _esc(f"{self.hospital.location} · {self.hospital.address}\nTel: {self.hospital.contact_number} · Email: {self.hospital.email}", ""),
                        self.styles["brand_sub"],
                    ),
                ],
                [
                    Paragraph(status_label, self.styles["doc_tag"]),
                    Paragraph(_esc(f"Admission: {self.adm.admission_no}\nPatient ID: {self.patient.patient_id}", ""), self.styles["brand_sub"]),
                ],
            ]],
            colWidths=[116 * mm, 58 * mm],
        )
        header_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), NAVY),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ("LINEBELOW", (0, 0), (-1, -1), 2.5, TEAL),
        ]))
        story.append(header_tbl)
        story.append(Spacer(1, 5 * mm))

        # 2. Patient & Admission Metadata
        bed_label = str(self.adm.bed) if self.adm.bed else None
        if not bed_label:
            last_hist = self.adm.bed_history.select_related("bed__ward").first()
            if last_hist:
                bed_label = str(last_hist.bed)

        allergies = list(self.patient.allergies.values_list("allergen", "severity"))
        allergy_str = ", ".join(f"{a} ({sev})" for a, sev in allergies) if allergies else "None recorded"
        doc_name = str(self.adm.attending_doctor)
        doc_reg = getattr(self.adm.attending_doctor, "registration_number", "")
        doctor_display = f"{doc_name} (Reg: {doc_reg})" if doc_reg else doc_name

        admitted_str = self.adm.admitted_at.strftime("%d %b %Y %H:%M") if self.adm.admitted_at else None
        discharged_str = (
            self.adm.discharged_at.strftime("%d %b %Y %H:%M")
            if self.adm.discharged_at
            else (f"Expected: {self.adm.expected_discharge_date.strftime('%d %b %Y')}" if self.adm.expected_discharge_date else "Pending discharge completion")
        )
        condition_str = self.summary.get_condition_at_discharge_display() if self.summary else "Pending clinical assessment"

        story.append(Paragraph("Patient & Admission Information", self.styles["h3"]))
        story.append(self._kv_table([
            ("Patient Name", self.patient.full_name, "Patient ID", self.patient.patient_id),
            ("Age / Gender", f"{self.patient.age} yrs / {self.patient.get_gender_display()}", "Blood Group", self.patient.get_blood_group_display()),
            ("Contact Phone", self.patient.phone, "Known Allergies", allergy_str),
            ("Admission No", self.adm.admission_no, "Department", self.adm.department.name),
            ("Admitted On", admitted_str, "Discharged On", discharged_str),
            ("Treating Doctor", doctor_display, "Ward / Bed", bed_label),
            ("Discharge Status", self.req.get_status_display(), "Condition", condition_str),
        ]))

        # 3. Clinical Summary (Diagnosis & Treatment)
        story.append(Paragraph("Diagnosis & Clinical Course", self.styles["h3"]))
        diag_text = (
            self.summary.final_diagnosis
            if (self.summary and self.summary.final_diagnosis)
            else (self.adm.provisional_diagnosis or "No formal final diagnosis recorded yet.")
        )
        diag_label = "Final Diagnosis" if (self.summary and self.summary.final_diagnosis) else "Provisional Diagnosis"
        story.append(Paragraph(f"<b>{_esc(diag_label)}:</b> {_esc(diag_text)}", self.styles["body"]))
        story.append(Spacer(1, 2 * mm))

        treat_text = (
            self.summary.treatment_summary
            if (self.summary and self.summary.treatment_summary)
            else (self.adm.reason or self.req.remarks or "Detailed treatment summary has not yet been entered by the treating clinician.")
        )
        story.append(Paragraph(f"<b>Treatment Summary:</b> {_esc(treat_text)}", self.styles["body"]))

        # 4. Prescribed Medicines (Real patient/admission prescriptions + summary note)
        story.append(Paragraph("Prescribed Medications", self.styles["h3"]))
        rx_qs = Prescription.objects.filter(admission=self.adm).prefetch_related("items__medicine").order_by("-id")
        if not rx_qs.exists():
            # Include prescriptions issued during the admission window for this patient if not explicitly tagged with admission FK
            rx_qs = Prescription.objects.filter(
                patient=self.patient,
                created_at__gte=self.adm.admitted_at,
            ).prefetch_related("items__medicine").order_by("-id")[:5]

        rx_rows = []
        for rx in rx_qs:
            for item in rx.items.all():
                rx_rows.append([
                    rx.rx_number,
                    f"{item.medicine.brand_name} ({item.medicine.generic_name})",
                    item.dosage,
                    item.frequency,
                    f"{item.duration_days} d",
                    item.instructions or "As directed",
                ])
        if rx_rows:
            story.append(self._data_table(
                ["Rx #", "Medicine", "Dosage", "Frequency", "Duration", "Instructions"],
                rx_rows,
                [24, 52, 22, 26, 16, 34],
            ))
        elif self.summary and self.summary.medication_summary:
            story.append(self._p(self.summary.medication_summary))
        else:
            story.append(self._p("No inpatient prescriptions recorded for this admission."))

        if self.summary and self.summary.medication_summary and rx_rows:
            story.append(Spacer(1, 2 * mm))
            story.append(Paragraph(f"<b>Discharge Medication Notes:</b> {_esc(self.summary.medication_summary)}", self.styles["body"]))

        # 5. Investigation Reports (Lab & Radiology linked strictly to this admission)
        story.append(Paragraph("Investigation Reports", self.styles["h3"]))
        lab_orders = list(LabOrder.objects.filter(admission=self.adm).prefetch_related("items__test", "items__results__parameter"))
        lab_rows = []
        for lo in lab_orders:
            results = LabResult.objects.filter(order_item__order=lo).select_related("parameter", "order_item__test")
            if results.exists():
                for res in results:
                    ref = res.parameter.reference_text or f"{res.parameter.ref_low or ''} - {res.parameter.ref_high or ''}".strip(" -")
                    lab_rows.append([lo.order_number, res.order_item.test.name, res.parameter.name, f"{res.value} {res.parameter.unit}".strip(), ref or "—", res.flag.upper()])
            else:
                tests = ", ".join(it.test.name for it in lo.items.all())
                lab_rows.append([lo.order_number, tests or "Lab Panel", "Pending results", "—", "—", lo.get_status_display()])

        if lab_rows:
            story.append(self._data_table(["Order #", "Test", "Parameter", "Result", "Reference", "Flag"], lab_rows, [24, 34, 34, 28, 30, 24], flag_col=5))
            story.append(Spacer(1, 2.5 * mm))

        rad_orders = list(RadiologyOrder.objects.filter(admission=self.adm).select_related("study", "report"))
        rad_rows = []
        for ro in rad_orders:
            rep = getattr(ro, "report", None)
            finding = f"{rep.impression}" if rep else f"Status: {ro.get_status_display()}"
            rad_rows.append([ro.order_number, ro.study.name, ro.study.get_modality_display(), finding])
        if rad_rows:
            story.append(self._data_table(["Order #", "Radiology Study", "Modality", "Impression / Status"], rad_rows, [26, 48, 26, 74]))

        if not lab_rows and not rad_rows:
            story.append(self._p("No inpatient laboratory or radiology investigations recorded for this admission."))

        # 6. Discharge Instructions & Follow-Up
        story.append(Paragraph("Discharge Instructions & Follow-Up Recommendations", self.styles["h3"]))
        inst_text = (
            self.summary.discharge_instructions
            if (self.summary and self.summary.discharge_instructions)
            else "Follow-up and discharge care instructions to be completed by the treating physician prior to final sign-off."
        )
        story.append(Paragraph(f"<b>Instructions:</b> {_esc(inst_text)}", self.styles["body"]))
        fu_date = self.summary.follow_up_date.strftime("%d %b %Y") if (self.summary and self.summary.follow_up_date) else "As advised by treating doctor"
        fu_notes = self.summary.follow_up_notes if (self.summary and self.summary.follow_up_notes) else "Contact Emergency (112 / Hospital Helpline) immediately for fever, severe pain, or breathing difficulty."
        story.append(Paragraph(f"<b>Follow-Up Date:</b> {_esc(fu_date)} &nbsp;|&nbsp; <b>Notes:</b> {_esc(fu_notes)}", self.styles["body"]))

        # 7. Authorized Signature & Audit Section
        story.append(Spacer(1, 7 * mm))
        story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER))
        story.append(Spacer(1, 3 * mm))
        prepared_by = (
            self.summary.prepared_by.get_full_name() or self.summary.prepared_by.username
            if (self.summary and self.summary.prepared_by)
            else "Pending clinician sign-off"
        )
        approved_by = (
            f"{self.req.approved_by.get_full_name() or self.req.approved_by.username} ({self.req.approved_at.strftime('%d %b %Y %H:%M')})"
            if (self.req.approved_by and self.req.approved_at)
            else "Pending doctor approval"
        )
        sig_tbl = Table(
            [[
                [
                    Paragraph("<b>Summary Prepared By:</b>", self.styles["cell_b"]),
                    Paragraph(_esc(prepared_by), self.styles["cell"]),
                    Spacer(1, 6 * mm),
                    Paragraph("_______________________________", self.styles["muted"]),
                    Paragraph("Treating Physician Signature", self.styles["muted"]),
                ],
                [
                    Paragraph("<b>Clinical Approval & Authorization:</b>", self.styles["cell_b"]),
                    Paragraph(_esc(approved_by), self.styles["cell"]),
                    Spacer(1, 6 * mm),
                    Paragraph("_______________________________", self.styles["muted"]),
                    Paragraph("Authorized Hospital Signatory", self.styles["muted"]),
                ],
            ]],
            colWidths=[87 * mm, 87 * mm],
        )
        sig_tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
        story.append(sig_tbl)
        story.append(Spacer(1, 4 * mm))
        story.append(Paragraph(
            f"Generated securely from { _esc(self.hospital.name) } database for { _esc(self.patient.full_name) } ({ _esc(self.patient.patient_id) }). Confidential medical record.",
            self.styles["muted"],
        ))

        doc.build(story)
        return buf.getvalue()

    def render(self, download=False):
        content = self.build_bytes()
        resp = HttpResponse(content, content_type="application/pdf")
        disp = "attachment" if download else "inline"
        resp["Content-Disposition"] = f'{disp}; filename="discharge-{self.adm.admission_no}.pdf"'
        return resp
