"""File storage: Amazon S3 in production, a local uploads/ folder in development.

S3_BUCKET set   -> files go to a PRIVATE S3 bucket; downloads use pre-signed URLs
S3_BUCKET empty -> files go to backend/uploads/ on this machine
"""
import re
import uuid
from pathlib import Path

from . import config

if config.S3_BUCKET:
    import boto3

    # No access keys here! On EC2, boto3 automatically finds temporary
    # credentials from the IAM role attached to the instance (myapp-ec2-role).
    s3 = boto3.client("s3", region_name=config.AWS_REGION)


def safe_filename(name: str) -> str:
    """Keep only letters, digits, dot, dash and underscore."""
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", name)[-100:]
    return cleaned.strip(".") or "file"


def make_key(user_id: int, filename: str) -> str:
    # uuid4 makes every key unique, even if two files have the same name
    return f"uploads/{user_id}/{uuid.uuid4()}-{safe_filename(filename)}"


def save_file(key: str, data: bytes, content_type: str) -> None:
    if config.S3_BUCKET:
        s3.put_object(Bucket=config.S3_BUCKET, Key=key, Body=data, ContentType=content_type)
    else:
        path = local_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def delete_file(key: str) -> None:
    if config.S3_BUCKET:
        s3.delete_object(Bucket=config.S3_BUCKET, Key=key)
    else:
        local_path(key).unlink(missing_ok=True)


def download_url(file_id: int, key: str, original_name: str, local_token: str = "") -> str:
    if config.S3_BUCKET:
        # A pre-signed URL lets the browser download straight from the PRIVATE
        # bucket for 15 minutes (900 seconds). After that the link stops working.
        return s3.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": config.S3_BUCKET,
                "Key": key,
                "ResponseContentDisposition": f'attachment; filename="{safe_filename(original_name)}"',
            },
            ExpiresIn=900,
        )
    # Local development only: the backend streams the file itself.
    # The short-lived token plays the role of the S3 signature.
    return f"/api/files/{file_id}/download?token={local_token}"


def local_path(key: str) -> Path:
    # The key already starts with "uploads/", so locally the file lands in
    # backend/uploads/<user_id>/... — the same layout as in the S3 bucket.
    return Path(key)


def check_storage() -> str:
    """Used by /api/health to prove the S3 connection (and IAM role) works."""
    if not config.S3_BUCKET:
        return "local"
    try:
        s3.head_bucket(Bucket=config.S3_BUCKET)
        return f"s3:{config.S3_BUCKET} ok"
    except Exception as e:  # show a short reason, never a stack trace
        return f"s3:{config.S3_BUCKET} error: {type(e).__name__}: {str(e)[:120]}"
