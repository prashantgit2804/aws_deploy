"""All settings are read here, in ONE place, from environment variables.

Locally they come from backend/.env (loaded by python-dotenv).
On EC2 the systemd service loads the same .env file with EnvironmentFile=.
"""
import os

from dotenv import load_dotenv

load_dotenv()  # reads backend/.env if it exists; real env vars win

# --- App ---
# "development" on your laptop, "production" on EC2. Missing = production (the safe choice).
APP_ENV = os.getenv("APP_ENV", "production").strip().lower()
IS_PRODUCTION = APP_ENV != "development"

JWT_SECRET = os.getenv("JWT_SECRET", "")
JWT_EXPIRE_HOURS = 24
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]

# --- Database: empty DB_HOST means "use a local SQLite file" ---
DB_HOST = os.getenv("DB_HOST", "")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "myappdb")
DB_USER = os.getenv("DB_USER", "admin")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")

# --- Storage: empty S3_BUCKET means "use the local uploads/ folder" ---
S3_BUCKET = os.getenv("S3_BUCKET", "")
AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
# Note: there are NO AWS access keys here, on purpose.
# On EC2, boto3 gets temporary credentials from the attached IAM role.

# --- Upload rules ---
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_TYPES = {"image/jpeg", "image/png", "application/pdf"}

# In production a real, random JWT_SECRET is required. On a laptop we allow a fallback.
if not JWT_SECRET or JWT_SECRET == "change-me-to-a-long-random-string":
    if IS_PRODUCTION:
        raise RuntimeError(
            "JWT_SECRET is missing. Set a long random value in backend/.env, e.g. "
            "python3 -c \"import secrets; print(secrets.token_hex(32))\""
        )
    JWT_SECRET = JWT_SECRET or "local-dev-only-secret"  # fine for a laptop, never for EC2
