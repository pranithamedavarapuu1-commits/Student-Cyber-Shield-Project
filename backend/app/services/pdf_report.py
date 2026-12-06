import io
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.security import escape_html_text
from app.models.tables import UnifiedRiskReport


def generate_report_pdf(report: UnifiedRiskReport, user_email: str) -> bytes:
    """Generate a comprehensive PDF security assessment report (Section 18)."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SCS_Title",
        parent=styles["Heading1"],
        fontSize=17,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "SCS_Sub",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#2563EB"),
        spaceAfter=14,
    )
    section_style = ParagraphStyle(
        "SCS_Sec",
        parent=styles["Heading2"],
        fontSize=11.5,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=11,
        spaceAfter=5,
    )
    body_style = ParagraphStyle(
        "SCS_Body",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#111827"),
    )

    elements = [
        Paragraph("STUDENT CYBER SHIELD — SECURITY VERIFICATION REPORT", title_style),
        Paragraph("Your Digital Guardian Against Job Scams and Payment Fraud", subtitle_style),
    ]

    risk_color = "#16A34A"
    if report.combined_risk_score >= 80:
        risk_color = "#DC2626"
    elif report.combined_risk_score >= 60:
        risk_color = "#EA580C"
    elif report.combined_risk_score >= 30:
        risk_color = "#F59E0B"

    raw_meta = report.raw_metadata or {}
    company_name = raw_meta.get("company_name") or "Not specified"
    domain_cmp = raw_meta.get("official_domain") or raw_meta.get("domain") or "Not applicable"
    recruiter_info = raw_meta.get("recruiter_email") or "Not provided"

    meta_table = Table(
        [
            ["Scan ID", f"SCS-{report.id:05d}", "Scan Type", escape_html_text(report.scan_type.upper())],
            ["Account", escape_html_text(user_email), "Date & Time (UTC)", report.created_at.strftime("%Y-%m-%d %H:%M UTC")],
            ["Risk Score", f"{report.combined_risk_score} / 100", "Verification Status", escape_html_text(report.verification_status)],
            ["Evidence Quality", escape_html_text(report.evidence_quality), "Risk Indicator", escape_html_text(report.risk_category)],
            ["Company Name", escape_html_text(str(company_name)), "Domain / URL", escape_html_text(str(domain_cmp))],
            ["Recruiter Info", escape_html_text(str(recruiter_info)), "Privacy Mode", escape_html_text(str(raw_meta.get("privacy_mode", "secure_ai")))],
        ],
        colWidths=[32 * mm, 58 * mm, 34 * mm, 50 * mm],
    )
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#475569")),
                ("TEXTCOLOR", (2, 0), (2, -1), colors.HexColor("#475569")),
                ("TEXTCOLOR", (3, 2), (3, 2), colors.HexColor(risk_color)),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTNAME", (1, 2), (3, 2), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(meta_table)
    elements.append(Spacer(1, 8))

    elements.append(Paragraph("Submitted Summary & AI Explanation", section_style))
    elements.append(Paragraph(escape_html_text(report.submitted_summary), body_style))
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(escape_html_text(report.explanation), body_style))

    elements.append(Paragraph("Module Breakdown", section_style))
    mod_rows = [["Detection Module", "Risk Indicator Score"]]
    for mod, val in (report.module_scores or {}).items():
        if val is not None:
            mod_rows.append([mod.upper(), f"{val}/100"])
    if len(mod_rows) == 1:
        mod_rows.append(["N/A", "No module score"])
    mod_table = Table(mod_rows, colWidths=[87 * mm, 87 * mm])
    mod_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(mod_table)

    if report.independent_checks:
        elements.append(Paragraph("Four Independent Verification Checks", section_style))
        for k, v in report.independent_checks.items():
            label = k.replace("_", " ").title()
            st = v.get("status", "INSUFFICIENT INFORMATION")
            dt = v.get("detail", "")
            elements.append(Paragraph(f"• <b>{escape_html_text(label)} [{escape_html_text(st)}]:</b> {escape_html_text(dt)}", body_style))
            elements.append(Spacer(1, 2))

    if report.positive_indicators:
        elements.append(Paragraph("Positive Supporting Indicators", section_style))
        for pos in report.positive_indicators:
            elements.append(Paragraph(f"• {escape_html_text(pos)}", body_style))
            elements.append(Spacer(1, 2))

    elements.append(Paragraph("Warning Indicators & Evidence", section_style))
    for ind in (report.detected_indicators or []):
        elements.append(Paragraph(f"• {escape_html_text(ind)}", body_style))
        elements.append(Spacer(1, 2))

    if report.missing_information:
        elements.append(Paragraph("Missing Information", section_style))
        for mis in report.missing_information:
            elements.append(Paragraph(f"• {escape_html_text(mis)}", body_style))
            elements.append(Spacer(1, 2))

    if report.verification_sources:
        elements.append(Paragraph("Verification Sources", section_style))
        for src in report.verification_sources:
            elements.append(
                Paragraph(
                    f"• {escape_html_text(src.get('source_name', 'Source'))}: {escape_html_text(src.get('source_url', ''))}",
                    body_style,
                )
            )
            elements.append(Spacer(1, 2))

    elements.append(Paragraph("Recommended Actions", section_style))
    for act in (report.recommended_actions or []):
        elements.append(Paragraph(f"• {escape_html_text(act)}", body_style))
        elements.append(Spacer(1, 2))

    elements.append(Spacer(1, 10))
    elements.append(
        Paragraph(
            "<i>Disclaimer: Risk scores and verification statuses are automated security indicators based on "
            "available evidence, not guaranteed probabilities or 100% accuracy claims.</i>",
            ParagraphStyle("SCS_Disc", parent=styles["Normal"], fontSize=8, textColor=colors.HexColor("#64748B")),
        )
    )

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
