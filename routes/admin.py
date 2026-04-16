import secrets
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from models.database import get_db, Validation, RadarSubscription, NotificationLog
from config import ADMIN_USER, ADMIN_PASS
from services.scheduler import scheduler

router = APIRouter()
templates = Jinja2Templates(directory="templates")
security = HTTPBasic()


def require_admin(creds: HTTPBasicCredentials = Depends(security)):
    ok_user = secrets.compare_digest(
        creds.username.encode("utf-8"), ADMIN_USER.encode("utf-8")
    )
    ok_pass = secrets.compare_digest(
        creds.password.encode("utf-8"), ADMIN_PASS.encode("utf-8")
    )
    if not (ok_user and ok_pass):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
            headers={"WWW-Authenticate": "Basic"},
        )


@router.get("/admin", response_class=HTMLResponse)
async def admin_dashboard(
    request: Request,
    db: Session = Depends(get_db),
    _=Depends(require_admin),
):
    total_validations = db.query(Validation).count()
    pass_count  = db.query(Validation).filter_by(status="PASS").count()
    fail_count  = db.query(Validation).filter_by(status="FAIL").count()
    warn_count  = db.query(Validation).filter_by(status="WARN").count()
    active_radars  = db.query(RadarSubscription).filter_by(is_active=True).count()
    total_radars   = db.query(RadarSubscription).count()
    total_notifs   = db.query(NotificationLog).count()

    recent_validations = (
        db.query(Validation)
        .order_by(Validation.created_at.desc())
        .limit(10)
        .all()
    )
    recent_subs = (
        db.query(RadarSubscription)
        .order_by(RadarSubscription.created_at.desc())
        .limit(10)
        .all()
    )
    recent_logs = (
        db.query(NotificationLog)
        .order_by(NotificationLog.sent_at.desc())
        .limit(20)
        .all()
    )

    return templates.TemplateResponse(
        "admin.html",
        {
            "request": request,
            "total_validations": total_validations,
            "pass_count": pass_count,
            "fail_count": fail_count,
            "warn_count": warn_count,
            "active_radars": active_radars,
            "total_radars": total_radars,
            "total_notifs": total_notifs,
            "recent_validations": recent_validations,
            "recent_subs": recent_subs,
            "recent_logs": recent_logs,
            "sched_running": scheduler.running,
        },
    )


@router.post("/admin/deactivate/{sub_id}", response_class=HTMLResponse)
async def deactivate_sub(
    sub_id: int,
    request: Request,
    db: Session = Depends(get_db),
    _=Depends(require_admin),
):
    """Manually deactivate a radar subscription from admin panel."""
    sub = db.query(RadarSubscription).filter_by(id=sub_id).first()
    if sub:
        sub.is_active = False
        db.commit()
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/admin", status_code=303)
