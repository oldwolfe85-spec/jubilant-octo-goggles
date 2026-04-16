import smtplib
from email.mime.text import MIMEText
from config import (
    TWILIO_SID, TWILIO_AUTH, TWILIO_WHATSAPP_FROM,
    TELEGRAM_BOT_TOKEN,
    SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS,
)


# ── WhatsApp via Twilio ───────────────────────────────────────────────────── #
def send_whatsapp(phone: str, msg: str) -> bool:
    if not TWILIO_SID or not TWILIO_AUTH:
        print("[WA] Twilio credentials not configured — skipped")
        return False
    try:
        from twilio.rest import Client
        client = Client(TWILIO_SID, TWILIO_AUTH)
        to_wa = phone if phone.startswith("whatsapp:") else f"whatsapp:{phone}"
        client.messages.create(body=msg, from_=TWILIO_WHATSAPP_FROM, to=to_wa)
        return True
    except Exception as e:
        print(f"[WA] Error: {e}")
        return False


# ── Telegram ─────────────────────────────────────────────────────────────── #
def send_telegram(chat_id: str, msg: str) -> bool:
    if not TELEGRAM_BOT_TOKEN:
        print("[TG] Telegram token not configured — skipped")
        return False
    try:
        import httpx
        r = httpx.post(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
            json={"chat_id": chat_id, "text": msg, "parse_mode": "HTML"},
            timeout=10,
        )
        if r.status_code == 200:
            return True
        print(f"[TG] HTTP {r.status_code}: {r.text}")
        return False
    except Exception as e:
        print(f"[TG] Error: {e}")
        return False


# ── Email (SMTP) ──────────────────────────────────────────────────────────── #
def send_email(to: str, subject: str, body: str) -> bool:
    if not SMTP_USER or not SMTP_PASS:
        print("[Email] SMTP credentials not configured — skipped")
        return False
    try:
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = SMTP_USER
        msg["To"] = to
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as s:
            s.ehlo()
            s.starttls()
            s.login(SMTP_USER, SMTP_PASS)
            s.sendmail(SMTP_USER, [to], msg.as_string())
        return True
    except Exception as e:
        print(f"[Email] Error: {e}")
        return False


# ── Cascade notifier: WA → Telegram → Email ──────────────────────────────── #
def notify_all(sub, message: str, db) -> None:
    """
    Try WhatsApp first; fall back to Telegram; fall back to Email.
    Logs every attempt to NotificationLog.
    """
    from models.database import NotificationLog
    from datetime import datetime

    def _log(channel: str, ok: bool):
        db.add(NotificationLog(
            subscription_id=sub.id,
            channel=channel,
            message=message,
            success=ok,
            sent_at=datetime.utcnow(),
        ))

    ok_wa = send_whatsapp(sub.phone, message)
    _log("whatsapp", ok_wa)

    if not ok_wa:
        # Try Telegram (uses same phone field as chat_id if user stored it)
        ok_tg = send_telegram(sub.phone, message)
        _log("telegram", ok_tg)

        if not ok_tg and sub.email:
            ok_em = send_email(sub.email, "تحديث بيت الوطن VIP Radar", message)
            _log("email", ok_em)

    db.commit()
