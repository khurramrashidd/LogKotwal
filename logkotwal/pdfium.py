"""PDF pages to PNG, and PDF text, with pypdfium2 (Apache-2.0 / BSD-3-Clause), which allows commercial use.
PDFium is not thread-safe, so every call takes one lock."""

from __future__ import annotations

import io
import threading

_lock = threading.Lock()


def first_page_png(data: bytes, width_px: int = 1200) -> bytes:
    import pypdfium2

    with _lock:
        doc = pypdfium2.PdfDocument(data)
        try:
            page = doc[0]
            image = page.render(scale=width_px / page.get_width()).to_pil().convert("RGB")
            page.close()
        finally:
            doc.close()
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()
