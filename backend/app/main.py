
import json
import re
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import StreamingResponse

from app.forensic.report import generate_forensic_pdf
from fastapi.middleware.cors import CORSMiddleware
from app.forensic.evidence import detect_evidence_regions
from app.forensic.s3_storage import (
    upload_to_s3,
    upload_report_to_s3,
    generate_download_url,
)

from PIL import Image
from io import BytesIO
import numpy as np
import cv2
import base64

from app.forensic.ela import perform_ela
from app.forensic.noise import generate_noise_map
from app.forensic.copy_move import detect_copy_move

app = FastAPI(title="PixelForensics API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "https://YOUR-VERCEL-DOMAIN.vercel.app",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

def encode_image(image):
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()


def encode_cv_image(image):
    success, buffer = cv2.imencode(".png", image)
    if not success:
        raise ValueError("Image encoding failed")
    return base64.b64encode(buffer.tobytes()).decode()


def calculate_noise_statistics(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    smooth = cv2.GaussianBlur(gray, (5, 5), sigmaX=1.0)
    residual = cv2.absdiff(gray, smooth).astype(np.float32)

    return {
        "mean_residual": round(float(np.mean(residual)), 2),
        "std_residual": round(float(np.std(residual)), 2),
        "p95_residual": round(float(np.percentile(residual, 95)), 2),
        "pixels_above_20_pct": round(
            float(np.mean(residual > 20) * 100), 2
        )
    }


def generate_forensic_summary(ela_score, copy_move_matches, noise_stats):
    findings = []
    limitations = []

    if ela_score > 30:
        findings.append({
            "technique": "ELA",
            "level": "ELEVATED",
            "observation": (
                f"Maximum recompression difference is {ela_score}. "
                "This indicates a locally large pixel difference."
            )
        })
    else:
        findings.append({
            "technique": "ELA",
            "level": "LOW_TO_MODERATE",
            "observation": (
                f"Maximum recompression difference is {ela_score}. "
                "No large peak difference was observed under the "
                "current heuristic."
            )
        })

    if copy_move_matches > 0:
        findings.append({
            "technique": "COPY_MOVE",
            "level": "CANDIDATE_MATCHES",
            "observation": (
                f"{copy_move_matches} potential feature matches "
                "were reported. These require spatial verification."
            )
        })
    else:
        findings.append({
            "technique": "COPY_MOVE",
            "level": "NO_MATCHES_REPORTED",
            "observation": (
                "No qualifying duplicated feature matches were "
                "reported by the current ORB implementation."
            )
        })

    findings.append({
        "technique": "NOISE",
        "level": "STATISTICS_AVAILABLE",
        "observation": (
            "Noise residual statistics have been calculated. "
            "Spatial inconsistencies should be inspected visually; "
            "high residuals can also result from natural image texture."
        )
    })

    if ela_score > 30 or copy_move_matches > 0:
        status = "REQUIRES_REVIEW"
        assessment = (
            "One or more forensic indicators warrant closer inspection. "
            "The results do not establish that the image was manipulated."
        )
    else:
        status = "INCONCLUSIVE"
        assessment = (
            "The current checks did not report a strong indicator under "
            "their provisional rules. This does not establish that the "
            "image is authentic or unmodified."
        )

    limitations.extend([
        "ELA maximum difference is a peak value, not a manipulation percentage.",
        "ELA can be affected by JPEG compression, image editing and image content.",
        "Noise residuals vary naturally with texture, edges and image quality.",
        "ORB may miss duplicated regions with rotation, scaling, low texture or substantial editing.",
        "The current ORB implementation requires further validation because it matches descriptors within the same image.",
        "Thresholds are provisional and have not been calibrated against a validated forensic dataset.",
        "These techniques provide indicators, not proof of image manipulation."
    ])

    return {
        "status": status,
        "overall_assessment": assessment,
        "findings": findings,
        "noise_statistics": noise_stats,
        "limitations": limitations
    }


@app.get("/")
def home():
    return {"message": "PixelForensics API is running"}


@app.post("/analyze")
async def analyze_image(file: UploadFile = File(...)):

    if file.content_type not in [
        "image/jpeg",
        "image/png",
        "image/webp"
    ]:
        raise HTTPException(
            400,
            "Upload a JPEG, PNG or WebP image."
        )

    data = await file.read()

    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(413, "Maximum upload size is 10 MB.")

    try:
        original = Image.open(BytesIO(data)).convert("RGB")

        # Upload original image to S3
        s3_image = upload_to_s3(
            file_bytes=data,
            filename=file.filename or "uploaded_image.jpg",
            content_type=file.content_type or "image/jpeg",
            folder="uploads",
        )

        image_url = generate_download_url(s3_image["key"])

        ela, ela_score = perform_ela(original)

        cv_image = cv2.cvtColor(
            np.array(original),
            cv2.COLOR_RGB2BGR
        )

        noise = generate_noise_map(cv_image)
        copy_move, match_count = detect_copy_move(cv_image)

        evidence_overlay, evidence_regions, evidence_threshold = (
            detect_evidence_regions(cv_image, ela)
        )

        noise_stats = calculate_noise_statistics(cv_image)

        summary = generate_forensic_summary(
            ela_score,
            match_count,
            noise_stats
        )

        return {
            "filename": file.filename,
            "dimensions": list(original.size),

            "storage": {
                "bucket": s3_image["bucket"],
                "key": s3_image["key"],
                "download_url": image_url,
            },

            "ela": encode_image(ela),
            "noise": encode_cv_image(noise),
            "copy_move": encode_cv_image(copy_move),
            "evidence_overlay": encode_cv_image(evidence_overlay),
            "evidence_regions": evidence_regions,
            "evidence_threshold": round(float(evidence_threshold), 2),

            "metrics": {
                "ela_max_difference": ela_score,
                "copy_move_matches": match_count,
                "noise_mean_residual": noise_stats["mean_residual"],
                "noise_p95_residual": noise_stats["p95_residual"],
                "noise_pixels_above_20_pct": noise_stats["pixels_above_20_pct"]
            },

            "forensic_summary": summary
        }

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            400,
            f"Could not analyse image: {error}"
        )


@app.post("/report")
async def download_forensic_report(
    file: UploadFile = File(...),
    analysis_json: str = Form(...)
):

    allowed_types = {
        "image/jpeg",
        "image/png",
        "image/webp"
    }

    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, PNG and WebP images are supported."
        )

    original_bytes = await file.read()

    if len(original_bytes) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="Maximum image size is 10 MB."
        )

    try:
        analysis = json.loads(analysis_json)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Invalid analysis data."
        )

    original_name = analysis.get("filename", "image")
    safe_name = re.sub(
        r"[^a-zA-Z0-9_-]",
        "_",
        original_name.rsplit(".", 1)[0]
    )

    report_filename = f"{safe_name}_forensic_report.pdf"

    try:
        pdf_buffer = generate_forensic_pdf(
            original_bytes,
            analysis
        )

        pdf_bytes = pdf_buffer.getvalue()

        # Upload PDF to S3
        s3_report = upload_report_to_s3(
            pdf_bytes=pdf_bytes,
            filename=report_filename,
        )

        report_url = generate_download_url(s3_report["key"])

        print("PDF uploaded to S3:", s3_report["key"])

    except Exception as error:
        print("PDF/S3 generation error:", error)
        raise HTTPException(
            status_code=500,
            detail="Could not generate or store forensic report."
        )

    return StreamingResponse(
        BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={
            "Content-Disposition":
                f'attachment; filename="{report_filename}"',
            "X-S3-Object-Key": s3_report["key"],
            "X-S3-Download-URL": report_url,
        }
    )
