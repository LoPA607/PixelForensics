
import hashlib

_original_md5 = hashlib.md5

def compatible_md5(data=b"", **kwargs):
    kwargs.pop("usedforsecurity", None)
    return _original_md5(data)

hashlib.md5 = compatible_md5

import base64
import io
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from PIL import Image as PILImage

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Image,
    Table,
    TableStyle,
    PageBreak,
    KeepTogether,
)


def decode_image(image_data):
    """Decode a base64 PNG returned by the analysis API."""
    if not image_data:
        return None

    if "," in image_data:
        image_data = image_data.split(",", 1)[1]

    return base64.b64decode(image_data)


def convert_original_to_png(original_bytes):
    """Convert uploaded JPG/PNG/WebP bytes to a PDF-friendly PNG."""
    image = PILImage.open(io.BytesIO(original_bytes)).convert("RGB")

    output = io.BytesIO()
    image.save(output, format="PNG")
    output.seek(0)

    return output, image.size


def add_image(story, image_bytes, caption, max_width=165 * mm,
              max_height=95 * mm):
    """Add a proportionally scaled image and caption."""
    if not image_bytes:
        return

    image_buffer = io.BytesIO(image_bytes)
    image_buffer.seek(0)

    img = Image(
        image_buffer,
        width=max_width,
        height=max_height,
        kind="proportional",
    )

    story.append(img)
    story.append(Spacer(1, 3 * mm))
    story.append(Paragraph(caption, styles["CaptionCustom"]))
    story.append(Spacer(1, 7 * mm))


styles = getSampleStyleSheet()

styles.add(ParagraphStyle(
    name="ReportTitleCustom",
    parent=styles["Title"],
    fontSize=23,
    leading=29,
    alignment=TA_CENTER,
    textColor=colors.HexColor("#172554"),
    spaceAfter=8,
))

styles.add(ParagraphStyle(
    name="SectionCustom",
    parent=styles["Heading2"],
    fontSize=14,
    leading=18,
    textColor=colors.HexColor("#1E3A8A"),
    spaceBefore=10,
    spaceAfter=8,
))

styles.add(ParagraphStyle(
    name="BodyCustom",
    parent=styles["BodyText"],
    fontSize=9,
    leading=14,
    spaceAfter=6,
))

styles.add(ParagraphStyle(
    name="CaptionCustom",
    parent=styles["BodyText"],
    fontSize=8,
    leading=11,
    alignment=TA_CENTER,
    textColor=colors.HexColor("#64748B"),
))

styles.add(ParagraphStyle(
    name="SmallCustom",
    parent=styles["BodyText"],
    fontSize=8,
    leading=11,
))


def generate_forensic_pdf(original_bytes, analysis):
    """
    Generate a PDF report from the original uploaded image
    and the JSON analysis response.
    """

    output = io.BytesIO()

    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="PixelForensics Investigation Report",
        author="PixelForensics",
    )

    story = []

    filename = escape(str(analysis.get("filename", "Unknown image")))
    dimensions = analysis.get("dimensions", ["?", "?"])
    metrics = analysis.get("metrics", {})
    summary = analysis.get("forensic_summary", {})
    findings = summary.get("findings", [])
    limitations = summary.get("limitations", [])
    regions = analysis.get("evidence_regions", [])

    # -------------------------------------------------
    # COVER / INVESTIGATION DETAILS
    # -------------------------------------------------

    story.append(Spacer(1, 18 * mm))

    story.append(Paragraph(
        "PIXELFORENSICS",
        styles["ReportTitleCustom"]
    ))

    story.append(Paragraph(
        "DIGITAL IMAGE INVESTIGATION REPORT",
        ParagraphStyle(
            "SubtitleCustom",
            parent=styles["BodyCustom"],
            alignment=TA_CENTER,
            textColor=colors.HexColor("#64748B"),
            fontSize=10,
        )
    ))

    story.append(Spacer(1, 12 * mm))

    report_date = datetime.now(timezone.utc).strftime(
        "%d %B %Y, %H:%M UTC"
    )

    metadata = [
        ["Investigation field", "Value"],
        ["Image filename", filename],
        ["Image dimensions", f"{dimensions[0]} × {dimensions[1]} pixels"],
        ["Report generated", report_date],
        ["Analysis status", str(summary.get("status", "NOT AVAILABLE"))],
        ["ELA threshold", str(analysis.get("evidence_threshold", "N/A"))],
        ["Candidate regions", str(len(regions))],
    ]

    metadata_table = Table(
        metadata,
        colWidths=[55 * mm, 105 * mm],
        repeatRows=1,
    )

    metadata_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F8FAFC")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))

    story.append(metadata_table)
    story.append(Spacer(1, 10 * mm))

    story.append(Paragraph(
        "Overall assessment",
        styles["SectionCustom"]
    ))

    assessment = escape(str(
        summary.get(
            "overall_assessment",
            "No automated assessment was provided."
        )
    ))

    story.append(Paragraph(assessment, styles["BodyCustom"]))

    # -------------------------------------------------
    # ORIGINAL IMAGE
    # -------------------------------------------------

    story.append(PageBreak())

    story.append(Paragraph(
        "1. Original Image",
        styles["SectionCustom"]
    ))

    original_buffer, original_dimensions = convert_original_to_png(
        original_bytes
    )

    add_image(
        story,
        original_buffer.getvalue(),
        f"Original uploaded image — {original_dimensions[0]} × "
        f"{original_dimensions[1]} pixels."
    )

    # -------------------------------------------------
    # FORENSIC VISUALIZATIONS
    # -------------------------------------------------

    story.append(Paragraph(
        "2. Forensic Visualizations",
        styles["SectionCustom"]
    ))

    visualizations = [
        ("ela", "Error Level Analysis (ELA)"),
        ("noise", "Noise Residual Map"),
        ("copy_move", "Copy-Move Feature Analysis"),
        ("evidence_overlay", "Evidence Region Overlay"),
    ]

    for key, caption in visualizations:
        image_bytes = decode_image(analysis.get(key))

        if image_bytes:
            add_image(story, image_bytes, caption)

    # -------------------------------------------------
    # METRICS
    # -------------------------------------------------

    story.append(PageBreak())

    story.append(Paragraph(
        "3. Forensic Metrics",
        styles["SectionCustom"]
    ))

    metric_rows = [
        ["Metric", "Result"],
        ["ELA maximum difference",
         str(metrics.get("ela_max_difference", "N/A"))],
        ["Copy-move feature matches",
         str(metrics.get("copy_move_matches", "N/A"))],
        ["Noise mean residual",
         str(metrics.get("noise_mean_residual", "N/A"))],
        ["Noise 95th percentile",
         str(metrics.get("noise_p95_residual", "N/A"))],
        ["Pixels above noise residual 20",
         f'{metrics.get("noise_pixels_above_20_pct", "N/A")}%'],
    ]

    metric_table = Table(metric_rows, colWidths=[90 * mm, 70 * mm])

    metric_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F8FAFC")),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))

    story.append(metric_table)

    # -------------------------------------------------
    # FINDINGS
    # -------------------------------------------------

    story.append(Paragraph(
        "4. Technique Findings",
        styles["SectionCustom"]
    ))

    if findings:
        for finding in findings:
            technique = escape(str(finding.get("technique", "Unknown")))
            level = escape(str(finding.get("level", "N/A")))
            observation = escape(str(
                finding.get("observation", "")
            ))

            story.append(KeepTogether([
                Paragraph(
                    f"<b>{technique}</b> — {level}",
                    styles["BodyCustom"]
                ),
                Paragraph(observation, styles["SmallCustom"]),
                Spacer(1, 3 * mm),
            ]))
    else:
        story.append(Paragraph(
            "No technique findings were supplied.",
            styles["BodyCustom"]
        ))

    # -------------------------------------------------
    # EVIDENCE REGIONS
    # -------------------------------------------------

    story.append(PageBreak())

    story.append(Paragraph(
        "5. Candidate Evidence Regions",
        styles["SectionCustom"]
    ))

    story.append(Paragraph(
        "The following regions were ranked by detected candidate-pixel "
        "area. They are areas for closer inspection, not confirmed "
        "manipulations.",
        styles["BodyCustom"]
    ))

    region_rows = [[
        "Rank", "Position (x, y)", "Size (w × h)",
        "Candidate pixels", "Image area"
    ]]

    for index, region in enumerate(
        sorted(regions, key=lambda item: item.get("area", 0),
               reverse=True)[:10],
        start=1
    ):
        region_rows.append([
            str(index),
            f'{region.get("x", 0)}, {region.get("y", 0)}',
            f'{region.get("width", 0)} × {region.get("height", 0)}',
            str(region.get("area", 0)),
            f'{region.get("area_percentage", 0)}%',
        ])

    region_table = Table(
        region_rows,
        colWidths=[15 * mm, 32 * mm, 32 * mm, 38 * mm, 38 * mm],
        repeatRows=1,
    )

    region_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F8FAFC")),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))

    story.append(region_table)

    story.append(Spacer(1, 8 * mm))

    story.append(Paragraph(
        f"Total candidate regions detected: {len(regions)}",
        styles["BodyCustom"]
    ))

    # -------------------------------------------------
    # LIMITATIONS AND DISCLAIMER
    # -------------------------------------------------

    story.append(Paragraph(
        "6. Limitations and Interpretation",
        styles["SectionCustom"]
    ))

    if limitations:
        for limitation in limitations:
            story.append(Paragraph(
                f"• {escape(str(limitation))}",
                styles["SmallCustom"]
            ))
    else:
        story.append(Paragraph(
            "No limitations were supplied.",
            styles["BodyCustom"]
        ))

    story.append(Spacer(1, 8 * mm))

    story.append(Paragraph(
        "<b>Important disclaimer:</b> This report contains automated "
        "image-forensic indicators. ELA, noise residuals and feature "
        "matching can be affected by compression, image content and "
        "editing. The findings do not independently prove that an "
        "image is authentic or manipulated. Further expert examination "
        "may be necessary.",
        styles["BodyCustom"]
    ))

    # -------------------------------------------------
    # PAGE NUMBERS
    # -------------------------------------------------

    def add_page_number(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(
            20 * mm,
            10 * mm,
            "PixelForensics | Automated Investigation Report"
        )
        canvas.drawRightString(
            A4[0] - 20 * mm,
            10 * mm,
            f"Page {doc.page}"
        )
        canvas.restoreState()

    document.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number,
    )

    output.seek(0)
    return output
