import re
import json
from config import MT103_RULES

# ── Arabic error messages shown to end-user ──────────────────────────────── #
ERRORS_AR = {
    "iban":    "رقم الـ IBAN غير صحيح — يجب أن يبدأ بـ EG ويتكون من 29 خانة",
    "swift":   f"كود SWIFT خاطئ — يجب أن يكون {MT103_RULES['bank_swift']}",
    "currency": "العملة يجب أن تكون USD",
    "details": "حقل Details يجب أن يحتوي على 'BAYT AL WATAN'",
    "amount":  f"المبلغ المُكتشَف أقل من {MT103_RULES['amount_min']:,} USD — راجع الرقم",
    "booking_code": "كود الحجز غير موجود في نص التحويل",
    "ocr_fail": "فشل قراءة المستند — تأكد من وضوح الصورة",
}


def _parse_first_amount(text: str) -> float:
    """
    Try to extract the largest numeric value that looks like a transfer amount.
    Handles formats: 25000, 25,000, 25000.00, 25,000.00
    """
    candidates = re.findall(r'\b(\d{1,3}(?:[,\s]\d{3})*(?:\.\d{1,3})?|\d{4,10}(?:\.\d{1,3})?)\b', text)
    parsed = []
    for c in candidates:
        clean = c.replace(",", "").replace(" ", "")
        try:
            parsed.append(float(clean))
        except ValueError:
            pass
    return max(parsed) if parsed else 0.0


def validate_mt103(text: str, booking_code: str = "") -> dict:
    """
    Apply rule-based checks against the OCR-extracted MT103 text.
    Returns a dict with: status, errors, warnings, errors_json, message_ar.
    """
    # Fail-fast: OCR completely failed
    if text.startswith("OCR_ERROR:"):
        return {
            "status": "FAIL",
            "errors": [{"field": "ocr_fail", "message": ERRORS_AR["ocr_fail"],
                        "detail": text}],
            "warnings": [],
            "errors_json": json.dumps(
                [{"field": "ocr_fail", "message": ERRORS_AR["ocr_fail"]}],
                ensure_ascii=False,
            ),
            "message_ar": "❌ فشل قراءة المستند — تأكد من وضوح الصورة ثم أعد المحاولة",
        }

    t_upper = text.upper()
    errors: list[dict] = []
    warnings: list[dict] = []

    # 1. IBAN check — must match EG + exactly 27 uppercase alphanum chars (total 29)
    if not re.search(r'\bEG[0-9A-Z]{27}\b', t_upper):
        errors.append({"field": "iban", "message": ERRORS_AR["iban"]})

    # 2. SWIFT / BIC check
    if MT103_RULES["bank_swift"] not in t_upper:
        errors.append({"field": "swift", "message": ERRORS_AR["swift"]})

    # 3. Currency must be USD
    if MT103_RULES["currency"] not in t_upper:
        errors.append({"field": "currency", "message": ERRORS_AR["currency"]})

    # 4. Details / Purpose of Payment field
    if MT103_RULES["details_keyword"] not in t_upper:
        errors.append({"field": "details", "message": ERRORS_AR["details"]})

    # 5. Booking code presence (optional — only checked if supplied)
    if booking_code and booking_code.strip():
        if booking_code.upper() not in t_upper:
            errors.append({"field": "booking_code", "message": ERRORS_AR["booking_code"]})

    # 6. Amount plausibility (warning only — not a hard rejection)
    max_amount = _parse_first_amount(text)
    if max_amount < MT103_RULES["amount_min"]:
        warnings.append({
            "field": "amount",
            "message": ERRORS_AR["amount"],
            "detected": f"{max_amount:,.2f} USD",
        })

    # ── Determine overall status ──────────────────────────────────────────── #
    status = "FAIL" if errors else ("WARN" if warnings else "PASS")
    msgs = {
        "PASS": "✅ تحويلك مطابق 100% للشروط — يمكنك اعتماده الآن والمغادرة",
        "WARN": "⚠️ التحويل مقبول مبدئياً مع تحذيرات — راجع التفاصيل أدناه",
        "FAIL": f"❌ يوجد {len(errors)} خطأ يجب تصحيحه الآن قبل إرسال التحويل",
    }

    return {
        "status": status,
        "errors": errors,
        "warnings": warnings,
        "errors_json": json.dumps(errors + warnings, ensure_ascii=False),
        "message_ar": msgs[status],
        "detected_amount": max_amount,
    }
