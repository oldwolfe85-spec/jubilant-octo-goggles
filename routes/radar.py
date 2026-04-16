from fastapi import APIRouter, Form, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from models.database import get_db, RadarSubscription

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/radar", response_class=HTMLResponse)
async def radar_page(request: Request):
    return templates.TemplateResponse("radar.html", {"request": request})


@router.post("/radar", response_class=HTMLResponse)
async def register_radar(
    request: Request,
    booking_code: str = Form(...),
    national_id: str = Form(...),
    name: str = Form(...),
    phone: str = Form(...),
    email: str = Form(""),
    db: Session = Depends(get_db),
):
    # Sanitise inputs
    booking_code = booking_code.strip()
    national_id = national_id.strip()
    name = name.strip()
    phone = phone.strip()
    email = email.strip()

    # ── Basic validation ──────────────────────────────────────────────────── #
    if not booking_code.isdigit() or len(booking_code) < 8:
        return templates.TemplateResponse(
            "radar.html",
            {
                "request": request,
                "error": "كود الحجز يجب أن يتكون من أرقام فقط (8 خانات على الأقل)",
                "form": {"booking_code": booking_code, "national_id": national_id,
                         "name": name, "phone": phone, "email": email},
            },
        )

    if not national_id.isdigit() or len(national_id) < 10:
        return templates.TemplateResponse(
            "radar.html",
            {
                "request": request,
                "error": "الرقم القومي يجب أن يتكون من 14 رقماً",
                "form": {"booking_code": booking_code, "national_id": national_id,
                         "name": name, "phone": phone, "email": email},
            },
        )

    if not phone.startswith("+") or len(phone) < 10:
        return templates.TemplateResponse(
            "radar.html",
            {
                "request": request,
                "error": "أدخل رقم الهاتف مع كود الدولة (مثال: +491234567890)",
                "form": {"booking_code": booking_code, "national_id": national_id,
                         "name": name, "phone": phone, "email": email},
            },
        )

    # ── Duplicate check ────────────────────────────────────────────────────── #
    existing = (
        db.query(RadarSubscription)
        .filter_by(booking_code=booking_code, is_active=True)
        .first()
    )
    if existing:
        return templates.TemplateResponse(
            "radar.html",
            {
                "request": request,
                "error": f"كود الحجز {booking_code} مسجّل بالفعل في الرادار وسيصلك تنبيه تلقائياً",
                "form": {},
            },
        )

    # ── Create subscription ────────────────────────────────────────────────── #
    sub = RadarSubscription(
        booking_code=booking_code,
        national_id=national_id,
        name=name,
        phone=phone,
        email=email if email else None,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)

    return templates.TemplateResponse(
        "radar.html",
        {
            "request": request,
            "success": True,
            "name": name,
            "booking_code": booking_code,
            "sub_id": sub.id,
        },
    )
