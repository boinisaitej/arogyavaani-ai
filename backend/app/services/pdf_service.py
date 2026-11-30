"""
ArogyaVaani AI - PDF Summary Generator
Generates a structured patient & healthcare professional summary PDF using fpdf2.
Handles non-ASCII regional text safely and explicitly resets cursor X before multi_cell.
"""
from datetime import datetime, timezone
from fpdf import FPDF


def _ascii_safe(text: str) -> str:
    """Ensure built-in Helvetica font never fails on non-Latin Unicode characters."""
    if not text:
        return ""
    replacements = {
        "⚠️": "[WARNING]",
        "⚕️": "[MEDICAL NOTICE]",
        "📋": "",
        "•": "-",
        "—": "-",
        "–": "-",
        "’": "'",
        "“": '"',
        "”": '"',
    }
    cleaned = text
    for k, v in replacements.items():
        cleaned = cleaned.replace(k, v)
    return cleaned.encode("latin-1", errors="ignore").decode("latin-1").strip()


def _write_wrapped(pdf: FPDF, text: str, h: float = 6.0, fill: bool = False):
    """Safely render a wrapped line starting from left margin with full effective page width."""
    safe = _ascii_safe(text)
    if not safe:
        return
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(pdf.epw, h, safe, fill=fill, new_x="LMARGIN", new_y="NEXT")


def generate_consultation_pdf(consultation, symptoms: list) -> bytes:
    """Generate a clean, printable PDF consultation summary."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header
    pdf.set_fill_color(13, 148, 136)
    pdf.rect(0, 0, 210, 26, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_xy(12, 7)
    pdf.cell(0, 8, "ArogyaVaani AI - Consultation Summary", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_x(12)
    pdf.cell(0, 5, "Your Voice. Your Health. Your Language. | Healthcare Navigation Report", new_x="LMARGIN", new_y="NEXT")

    pdf.set_text_color(30, 41, 59)
    pdf.set_xy(pdf.l_margin, 34)

    # Metadata
    pdf.set_font("Helvetica", "B", 11)
    _write_wrapped(pdf, "Session Details", h=7)
    pdf.set_font("Helvetica", "", 10)
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    meta_lines = [
        f"Consultation ID: {consultation.id}",
        f"Generated At: {generated_at}",
        f"Preferred Language: {consultation.language.upper()}",
        f"Patient Relationship: {consultation.patient_relationship or 'Not specified'}",
        f"Age Group: {consultation.patient_age_group or 'Not specified'}",
        f"Consent Recorded: {'Yes' if consultation.consent_given else 'No'}",
        f"Summary Confirmed by Patient: {'Yes' if consultation.summary_confirmed else 'Pending'}",
    ]
    for line in meta_lines:
        _write_wrapped(pdf, line, h=6)

    pdf.ln(4)

    # Emergency notice if applicable
    if consultation.is_emergency:
        pdf.set_fill_color(254, 226, 226)
        pdf.set_text_color(185, 28, 28)
        pdf.set_font("Helvetica", "B", 11)
        _write_wrapped(
            pdf,
            "EMERGENCY ALERT: Warning signs were detected. Call 112 / 108 or visit the nearest emergency hospital immediately.",
            h=7,
            fill=True,
        )
        pdf.set_text_color(30, 41, 59)
        pdf.ln(4)

    # Symptoms
    pdf.set_font("Helvetica", "B", 11)
    _write_wrapped(pdf, "Patient-Reported Symptoms", h=7)
    pdf.set_font("Helvetica", "", 10)
    if symptoms:
        for idx, s in enumerate(symptoms, start=1):
            parts = [f"{idx}. {s.name.title()}"]
            if s.onset:
                parts.append(f"Onset: {s.onset}")
            if s.severity:
                parts.append(f"Severity: {s.severity}")
            if s.duration:
                parts.append(f"Duration: {s.duration}")
            parts.append(f"Confirmed: {'Yes' if s.confirmed else 'Unconfirmed'}")
            _write_wrapped(pdf, " | ".join(parts), h=6)
    else:
        _write_wrapped(pdf, "No specific symptoms recorded yet.", h=6)

    pdf.ln(4)

    # Care Navigation
    pdf.set_font("Helvetica", "B", 11)
    _write_wrapped(pdf, "Healthcare Navigation Recommendation", h=7)
    pdf.set_font("Helvetica", "", 10)
    care_label = (consultation.care_level or "primary_healthcare").replace("_", " ").title()
    urgency_label = (consultation.care_urgency or "within_1_2_days").replace("_", " ").title()
    _write_wrapped(pdf, f"Recommended Care Level: {care_label}", h=6)
    _write_wrapped(pdf, f"Suggested Urgency: {urgency_label}", h=6)
    if consultation.care_reason:
        _write_wrapped(pdf, f"Guidance Reason: {consultation.care_reason}", h=6)

    pdf.ln(6)

    # Safety Disclaimer
    pdf.set_fill_color(254, 243, 199)
    pdf.set_text_color(146, 64, 14)
    pdf.set_font("Helvetica", "B", 9)
    _write_wrapped(
        pdf,
        "DISCLAIMER: ArogyaVaani AI is a healthcare navigation assistant, NOT a medical device. "
        "It does not diagnose diseases or prescribe medicines. Share this symptom summary with a qualified doctor or ASHA worker.",
        h=5,
        fill=True,
    )

    return bytes(pdf.output())
