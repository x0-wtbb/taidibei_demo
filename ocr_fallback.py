from typing import Dict, List

import fitz


def _cluster_lines(items: List[Dict], y_tol: float = 10.0) -> List[List[Dict]]:
    rows: List[List[Dict]] = []
    for item in sorted(items, key=lambda x: (x["y"], x["x"])):
        if not rows or abs(rows[-1][0]["y"] - item["y"]) > y_tol:
            rows.append([item])
        else:
            rows[-1].append(item)
    return rows


def extract_rows_with_ocr(pdf_path: str, page_no: int) -> List[List[str]]:
    try:
        from paddleocr import PaddleOCR
    except Exception:
        return []

    try:
        doc = fitz.open(pdf_path)
        page = doc.load_page(page_no - 1)
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
        img_bytes = pix.tobytes("png")
        doc.close()

        ocr = PaddleOCR(use_angle_cls=True, lang="ch", show_log=False)
        result = ocr.ocr(img_bytes, cls=True)
        if not result or not result[0]:
            return []

        tokens: List[Dict] = []
        for line in result[0]:
            box, rec = line
            text = (rec[0] or "").strip()
            if not text:
                continue
            xs = [p[0] for p in box]
            ys = [p[1] for p in box]
            tokens.append({
                "text": text.replace("\n", "").strip(),
                "x": min(xs),
                "y": min(ys),
            })

        rows = []
        for row in _cluster_lines(tokens):
            ordered = [x["text"] for x in sorted(row, key=lambda z: z["x"])]
            if ordered:
                rows.append(ordered)
        return rows
    except Exception:
        return []
