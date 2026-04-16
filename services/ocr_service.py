import io
import cv2
import numpy as np
from PIL import Image


def _preprocess_image(file_bytes: bytes) -> Image.Image:
    """
    Advanced preprocessing for Tesseract:
    Grayscale -> Noise reduction -> Thresholding -> Deskewing
    """
    # Convert bytes to numpy array
    nparr = np.frombuffer(file_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if img is None:
        return Image.open(io.BytesIO(file_bytes)).convert("RGB")

    # 1. Grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # 2. Rescaling (DPI check equivalent)
    height, width = gray.shape[:2]
    if width < 1000:
        gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)

    # 3. Denoising
    denoised = cv2.fastNlMeansDenoising(gray, h=10)

    # 4. Adaptive Thresholding (Handling shadows/lighting)
    thresh = cv2.adaptiveThreshold(
        denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
        cv2.THRESH_BINARY, 11, 2
    )

    # Convert back to PIL for pytesseract
    return Image.fromarray(thresh)


def extract_text(file_bytes: bytes, content_type: str) -> str:
    """
    Run OCR on an uploaded file with smart preprocessing.
    """
    try:
        import pytesseract

        if "pdf" in (content_type or "").lower():
            from pdf2image import convert_from_bytes
            pages = convert_from_bytes(file_bytes, dpi=300)
            texts = []
            for page in pages:
                # Basic OCR for PDF pages (usually cleaner)
                texts.append(pytesseract.image_to_string(page, lang="ara+eng"))
            return "\n".join(texts)

        # Preprocess and Run OCR
        processed_img = _preprocess_image(file_bytes)
        return pytesseract.image_to_string(processed_img, lang="ara+eng")

    except Exception as e:
        return f"OCR_ERROR:{e}"
