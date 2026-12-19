
import os
import uuid
from io import BytesIO

import boto3
from dotenv import load_dotenv

load_dotenv()

AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME")

if not S3_BUCKET_NAME:
    raise ValueError("S3_BUCKET_NAME is missing from .env")

s3 = boto3.client(
    "s3",
    region_name=AWS_REGION,
)


def upload_to_s3(
    file_bytes: bytes,
    filename: str,
    content_type: str,
    folder: str = "uploads",
):
    extension = os.path.splitext(filename)[1].lower()
    unique_name = f"{uuid.uuid4().hex}{extension}"
    object_key = f"{folder}/{unique_name}"

    s3.upload_fileobj(
        BytesIO(file_bytes),
        S3_BUCKET_NAME,
        object_key,
        ExtraArgs={"ContentType": content_type},
    )

    return {
        "bucket": S3_BUCKET_NAME,
        "key": object_key,
    }


def generate_download_url(object_key: str, expires_in: int = 3600):
    return s3.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": S3_BUCKET_NAME,
            "Key": object_key,
        },
        ExpiresIn=expires_in,
    )

def upload_report_to_s3(pdf_bytes: bytes, filename: str):
    return upload_to_s3(
        file_bytes=pdf_bytes,
        filename=filename,
        content_type="application/pdf",
        folder="reports",
    )
