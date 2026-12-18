"""Nhận diện và chuẩn hóa thông số cơ trong 8 Ball Pool.
OCR chỉ là hỗ trợ: người dùng cần xác nhận số đọc được từ ảnh.
"""
import re
from PIL import Image, ImageOps, ImageEnhance

STAT_LABELS = {
    "force": [r"force", r"lực"],
    "aim": [r"aim", r"ngắm"],
    "spin": [r"spin", r"xoáy", r"xoay"],
    "time": [r"time", r"thời gian"],
}

def ocr_cue_stats(image):
    """Trả về text OCR và các chỉ số tìm được; cần cài pytesseract + Tesseract OCR."""
    try:
        import pytesseract
    except ImportError:
        return {"ok": False, "error": "Chưa cài pytesseract. Cài bằng: pip install pytesseract và cài Tesseract OCR trên máy.", "text": "", "stats": {}}
    img = ImageOps.exif_transpose(image).convert("RGB")
    img = ImageEnhance.Contrast(img).enhance(1.7)
    img = ImageEnhance.Sharpness(img).enhance(1.5)
    text = pytesseract.image_to_string(img, config="--psm 6")
    stats = {}
    lines = [x.strip().lower() for x in text.splitlines() if x.strip()]
    for key, labels in STAT_LABELS.items():
        for line in lines:
            if any(re.search(label, line) for label in labels):
                nums = re.findall(r"(?<!\d)(10|[1-9])(?:\s*/\s*10)?", line)
                if nums:
                    stats[key] = int(nums[-1])
                    break
    # Tên cơ: lấy dòng có chữ, loại bỏ các dòng chỉ chứa nhãn/chỉ số
    name = ""
    for line in text.splitlines():
        cleaned = line.strip()
        if len(cleaned) >= 3 and not any(re.search(p, cleaned.lower()) for group in STAT_LABELS.values() for p in group):
            if not re.fullmatch(r"[\W\d_]+", cleaned):
                name = cleaned[:60]
                break
    return {"ok": True, "error": "", "text": text, "stats": stats, "name": name}

def force_multiplier(force):
    """Quy đổi Force 1..10 thành hệ số mô phỏng có thể hiệu chỉnh."""
    return 0.55 + (max(1, min(10, int(force))) - 1) * (0.90 / 9)

def spin_multiplier(spin):
    return max(0.25, min(1.5, float(spin) / 6.0))

def aim_tolerance_deg(aim):
    """Aim cao hơn -> vùng sai số ngắm mô phỏng nhỏ hơn; không sửa quỹ đạo vật lý."""
    return 7.0 - (max(1, min(10, int(aim))) - 1) * (5.0 / 9)
