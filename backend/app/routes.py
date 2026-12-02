"""All /api endpoints."""
import socket

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from . import auth, config, storage
from .database import get_db
from .models import File, User

router = APIRouter(prefix="/api")


class RegisterIn(BaseModel):
    name: str
    email: str
    password: str


class LoginIn(BaseModel):
    email: str
    password: str


def file_to_dict(f: File) -> dict:
    token = "" if config.S3_BUCKET else auth.create_download_token(f.id)
    return {
        "id": f.id,
        "original_name": f.original_name,
        "content_type": f.content_type,
        "size_bytes": f.size_bytes,
        "uploaded_at": f.uploaded_at.replace(tzinfo=None).isoformat() + "Z",  # stored as UTC
        "download_url": storage.download_url(f.id, f.storage_key, f.original_name, token),
    }


# ---------- Auth ----------

@router.post("/auth/register", status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    name, email = body.name.strip(), body.email.strip().lower()
    if not name:
        raise HTTPException(400, "Name is required")
    if "@" not in email or "." not in email:
        raise HTTPException(400, "Please enter a valid email")
    if len(body.password) < 6:
        raise HTTPException(400, "Password must be at least 6 characters")
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email already registered")

    user = User(name=name[:100], email=email, password_hash=auth.hash_password(body.password))
    db.add(user)
    db.commit()
    return {"id": user.id, "name": user.name, "email": user.email}


@router.post("/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if user is None or not auth.check_password(body.password, user.password_hash):
        raise HTTPException(401, "Wrong email or password")
    return {"access_token": auth.create_token(user.id), "token_type": "bearer", "name": user.name}


@router.get("/me")
def me(user: User = Depends(auth.get_current_user)):
    return {"id": user.id, "name": user.name, "email": user.email}


# ---------- Files ----------

@router.post("/files", status_code=201)
async def upload_file(
    file: UploadFile,
    user: User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    if file.content_type not in config.ALLOWED_TYPES:
        raise HTTPException(400, "Only JPG, PNG or PDF files are allowed")
    data = await file.read(config.MAX_UPLOAD_BYTES + 1)  # read one byte extra to detect "too big"
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File too large (max 5 MB)")
    if not data:
        raise HTTPException(400, "The file is empty")

    name = (file.filename or "file")[:255]
    key = storage.make_key(user.id, name)
    storage.save_file(key, data, file.content_type)  # -> S3 or uploads/

    record = File(user_id=user.id, original_name=name, storage_key=key,
                  content_type=file.content_type, size_bytes=len(data))
    db.add(record)
    db.commit()
    return file_to_dict(record)


@router.get("/files")
def list_files(user: User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(File).where(File.user_id == user.id).order_by(File.uploaded_at.desc(), File.id.desc())
    )
    return [file_to_dict(f) for f in rows]


def get_own_file(db: Session, file_id: int, user_id: int) -> File:
    f = db.get(File, file_id)
    if f is None or f.user_id != user_id:  # someone else's file looks "not found"
        raise HTTPException(404, "File not found")
    return f


@router.delete("/files/{file_id}")
def delete_file(file_id: int, user: User = Depends(auth.get_current_user), db: Session = Depends(get_db)):
    f = get_own_file(db, file_id, user.id)
    storage.delete_file(f.storage_key)  # remove from S3 / uploads/ first
    db.delete(f)
    db.commit()
    return {"deleted": file_id}


@router.get("/files/{file_id}/download")
def download_local(file_id: int, token: str, db: Session = Depends(get_db)):
    """Local development only. In production the browser downloads from S3 directly."""
    if config.S3_BUCKET:
        raise HTTPException(404, "Downloads come from S3 in production")
    if not auth.check_download_token(token, file_id):
        raise HTTPException(403, "Download link expired, refresh the page")
    f = db.get(File, file_id)
    if f is None or not storage.local_path(f.storage_key).exists():
        raise HTTPException(404, "File not found")
    return FileResponse(storage.local_path(f.storage_key), media_type=f.content_type,
                        filename=f.original_name)


# ---------- Health (used live in the lecture) ----------

@router.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))  # proves EC2 -> RDS works (Security Groups!)
        database = "ok"
    except Exception as e:
        database = f"error: {type(e).__name__}: {str(e)[:120]}"

    store = storage.check_storage()  # proves EC2 -> S3 works (IAM role!)

    return {
        "status": "ok" if database == "ok" and "error" not in store else "degraded",
        "database": database,
        "storage": store,
        "server": socket.gethostname(),      # which EC2 instance answered
    }
