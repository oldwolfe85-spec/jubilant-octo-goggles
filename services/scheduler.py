import httpx
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from config import OFFICIAL_SITE_URL, RADAR_INTERVAL, ADMIN_PHONE
from models.database import SessionLocal, RadarSubscription
from services.notifier import notify_all, send_whatsapp

scheduler = BackgroundScheduler(timezone="Africa/Cairo")
_fail_count: int = 0


def check_status(booking_code: str) -> str:
    """
    Query the official site for this booking code.
    Returns: ACCEPTED | REJECTED | PENDING | UNREACHABLE
    """
    global _fail_count
    try:
        r = httpx.get(
            f"{OFFICIAL_SITE_URL}/check",
            params={"code": booking_code},
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                )
            },
            timeout=15,
            follow_redirects=True,
        )
        _fail_count = 0
        t = r.text.upper()

        if any(k in t for k in ["مقبول", "ACCEPTED", "SUCCESS", "تم القبول"]):
            return "ACCEPTED"
        if any(k in t for k in ["مرفوض", "REJECTED", "FAILED", "تم الرفض"]):
            return "REJECTED"
        return "PENDING"

    except Exception as e:
        _fail_count += 1
        print(f"[Radar] Connection failure #{_fail_count}: {e}")
        # Alert admin after 3 consecutive failures
        if _fail_count == 3 and ADMIN_PHONE:
            send_whatsapp(
                ADMIN_PHONE,
                f"⚠️ Admin Alert — بيت الوطن VIP Radar\n"
                f"فشل الاتصال بالموقع الرسمي {_fail_count} مرات متتالية.\n"
                f"الخطأ: {e}",
            )
        return "UNREACHABLE"


def _status_label(status: str) -> str:
    return {
        "ACCEPTED": "✅ تم القبول — تحويلك مُسمَّع بنجاح",
        "REJECTED": "❌ مرفوض — تواصل مع البنك فوراً",
        "PENDING":  "⏳ قيد المراجعة — لا تزال الحالة معلّقة",
    }.get(status, status)


def _build_msg(sub, status: str) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    return (
        f"🏠 بيت الوطن VIP Radar\n"
        f"──────────────────────\n"
        f"عزيزي {sub.name}،\n"
        f"تغيّرت حالة تحويلك:\n\n"
        f"📌 كود الحجز: {sub.booking_code}\n"
        f"📊 الحالة: {_status_label(status)}\n"
        f"🕒 الوقت: {now}\n"
        f"──────────────────────\n"
        f"فريق بيت الوطن VIP Radar"
    )


def radar_job() -> None:
    """Main scheduled task — runs every RADAR_INTERVAL minutes."""
    db = SessionLocal()
    try:
        subs = db.query(RadarSubscription).filter_by(is_active=True).all()
        print(f"[Radar] Checking {len(subs)} active subscription(s)")

        for sub in subs:
            new_status = check_status(sub.booking_code)
            sub.last_check = datetime.utcnow()

            if new_status == "UNREACHABLE":
                db.commit()
                continue  # Don't notify; site is down

            if new_status != sub.last_status:
                print(
                    f"[Radar] #{sub.id} {sub.booking_code}: "
                    f"{sub.last_status} → {new_status} — notifying"
                )
                sub.last_status = new_status
                sub.notify_count += 1

                # Deactivate after acceptance or rejection (terminal states)
                if new_status in ("ACCEPTED", "REJECTED"):
                    sub.is_active = False

                notify_all(sub, _build_msg(sub, new_status), db)
            else:
                db.commit()

    except Exception as e:
        print(f"[Radar] Job error: {e}")
    finally:
        db.close()


def start_scheduler() -> None:
    if scheduler.running:
        return
    scheduler.add_job(
        radar_job,
        "interval",
        minutes=RADAR_INTERVAL,
        id="radar_main",
        replace_existing=True,
        max_instances=1,
    )
    scheduler.start()
    print(f"[Scheduler] Started — checking every {RADAR_INTERVAL} min ✓")
