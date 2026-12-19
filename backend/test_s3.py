
from app.forensic.s3_storage import upload_to_s3

result = upload_to_s3(
    file_bytes=b"PixelForensics AWS connection test",
    filename="test.txt",
    content_type="text/plain",
    folder="tests",
)

print("S3 upload successful!")
print(result)
