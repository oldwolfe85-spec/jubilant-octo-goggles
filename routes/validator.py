from fastapi import APIRouter, File, UploadFile, Form, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from models.database import get_db, Validation
from services.ocr_service import extract_text
from services.rules_engine import validate_mt103

router = APIRouter()
templates = Jinja2Templates(directory="templates")

# Maximum upload size: 10 MB
MAX_BYTES = 10 * 1024 * 1024
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp", "application/pdf"}


@router.get("/validate", response_class=HTMLResponse)
async def validator_page(request: Request):
    return templates.TemplateResponse("validator.html", {"request": request})


@router.post("/validate", response_class=HTMLResponse)
async def run_validation(
    request: Request,
    file: UploadFile = File(...),
    booking_code: str = Form(""),
    db: Session = Depends(get_db),
):
    # ── Basic file checks ─────────────────────────────────────────────────── #
    content_type = file.content_type or ""
    if content_type not in ALLOWED_TYPES:
        return templates.TemplateResponse(
            "validator.html",
            {
                "request": request,
                "upload_error": "نوع الملف غير مدعوم — أرفع صورة JPEG / PNG أو ملف PDF فقط",
                "booking_code": booking_code,
            },
        )

    raw_bytes = await file.read()
    if len(raw_bytes) > MAX_BYTES:
        return templates.TemplateResponse(
            "validator.html",
            {
                "request": request,
                "upload_error": "حجم الملف كبير جداً — الحد الأقصى 10 ميجابايت",
                "booking_code": booking_code,
            },
        )

    # ── OCR + Rules engine ────────────────────────────────────────────────── #
    ocr_text = extract_text(raw_bytes, content_type)
    result = validate_mt103(ocr_text, booking_code.strip())

    # ── Persist to DB ─────────────────────────────────────────────────────── #
    db.add(
        Validation(
            booking_code=booking_code.strip() or None,
            status=result["status"],
            errors_json=result["errors_json"],
            ip_address=request.client.host if request.client else "unknown",
        )
    )
    db.commit()

    return templates.TemplateResponse(
        "validator.html",
        {
            "request": request,
            "result": result,
            "booking_code": booking_code.strip(),
            "filename": file.filename,
        },
    )
