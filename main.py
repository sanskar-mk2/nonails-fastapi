import io
import os

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, UnidentifiedImageError

from lead_test_avg import get_mean

MAX_UPLOAD_SIZE_BYTES = int(os.getenv("MAX_UPLOAD_SIZE_BYTES", str(10 * 1024 * 1024)))
ALLOWED_CONTENT_TYPES = {
    "image/png",
    "image/jpeg",
    "image/jpg",
    "image/webp",
    "image/gif",
    "image/bmp",
    "image/tiff",
}


def _get_cors_config() -> tuple[list[str], bool]:
    raw_origins = os.getenv("ALLOWED_ORIGINS", "")
    parsed_origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]
    if not parsed_origins or "*" in parsed_origins:
        return ["*"], False
    return parsed_origins, True


app = FastAPI()

origins, allow_credentials = _get_cors_config()

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=allow_credentials,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/")
def status() -> dict:
    return {"status": "operational"}


@app.post("/")
async def get_mean_from_file(image: UploadFile) -> dict:
    try:
        if image.content_type:
            media_type = image.content_type.split(";", 1)[0].strip().lower()
            if media_type not in ALLOWED_CONTENT_TYPES:
                raise HTTPException(
                    status_code=400,
                    detail="Unsupported file type. Please upload a valid raster image.",
                )

        contents = await image.read(MAX_UPLOAD_SIZE_BYTES + 1)
        if not contents:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")
        if len(contents) > MAX_UPLOAD_SIZE_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"Uploaded file exceeds maximum allowed size of {MAX_UPLOAD_SIZE_BYTES} bytes.",
            )

        try:
            mean = get_mean(io.BytesIO(contents))
        except (Image.DecompressionBombError, Image.DecompressionBombWarning):
            raise HTTPException(
                status_code=413,
                detail="Image dimensions exceed safe processing limits.",
            )
        except (UnidentifiedImageError, ValueError, OSError):
            raise HTTPException(
                status_code=400,
                detail="Invalid or unsupported image file.",
            )

        return {"mean": mean}
    finally:
        await image.close()
