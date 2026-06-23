from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
MAX_IMAGE_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_IMAGE_UPLOAD_MB = MAX_IMAGE_UPLOAD_BYTES // (1024 * 1024)


def save_uploaded_image(file: UploadFile, upload_dir: Path, public_path: str):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(status_code=400, detail="只支持 jpg、jpeg、png、webp、gif 图片")

    content_type = (file.content_type or "").lower()
    if not content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="上传文件必须是图片")

    upload_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4().hex}{suffix}"
    target = upload_dir / filename
    total_size = 0

    try:
        with target.open("wb") as out:
            while chunk := file.file.read(1024 * 1024):
                total_size += len(chunk)
                if total_size > MAX_IMAGE_UPLOAD_BYTES:
                    raise HTTPException(
                        status_code=400,
                        detail=f"图片不能超过 {MAX_IMAGE_UPLOAD_MB}MB",
                    )
                out.write(chunk)
    except HTTPException:
        target.unlink(missing_ok=True)
        raise

    return f"{public_path.rstrip('/')}/{filename}"
