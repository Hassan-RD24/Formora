import io
import re

import numpy as np
import pypdfium2 as pdfium
from PIL import Image, ImageOps
from rapidocr_onnxruntime import RapidOCR

# الخانة: (العناوين، رقم عشري؟، أقل قيمة، أكبر قيمة)
FIELDS = {
    "ib_weight": (["weight", "weightkg"], True, 30, 300),
    "ib_muscle": (["skeletalmusclemass", "smm"], True, 10, 80),
    "ib_fat": (["percentbodyfat", "pbf"], True, 3, 70),
    "ib_visceral": (["visceralfatlevel"], False, 1, 30),
    "ib_bmr": (["basalmetabolicrate"], False, 500, 5000),
}


def read_report(data, filename):
    if filename.lower().endswith(".pdf"):
        image = pdfium.PdfDocument(data)[0].render(scale=3).to_pil()
    else:
        image = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
    result, _ = RapidOCR()(np.array(image.convert("RGB")))

    boxes = []
    for points, text, _score in result or []:
        ys = [p[1] for p in points]
        boxes.append((min(p[0] for p in points), sum(ys) / 4, max(ys) - min(ys), text))

    values = {}
    for key, (labels, decimal, low, high) in FIELDS.items():
        pattern = r"\d+\.\d+" if decimal else r"\d+"
        for x, y, h, text in boxes:
            name = re.sub(r"[^a-z]", "", text.lower())
            if not (name in labels or any(len(l) > 8 and l in name for l in labels)):
                continue
            row = sorted(b for b in boxes if b[0] >= x and abs(b[1] - y) < h)
            numbers = [float(n) for b in row for n in re.findall(pattern, b[3])]
            numbers = [n for n in numbers if low <= n <= high]
            if numbers:
                values[key] = numbers[0] if decimal else int(numbers[0])
                break

    return values, "\n".join(b[3] for b in boxes)