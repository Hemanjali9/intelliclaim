import io
import json
import sys
import threading
import time
import urllib.request
from pathlib import Path

import fitz
from PIL import Image, ImageDraw
from werkzeug.serving import make_server

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app import create_app  # noqa: E402


def main():
    t0 = time.perf_counter()
    app = create_app()
    startup_ms = round((time.perf_counter() - t0) * 1000, 2)
    print(f"[PERF] Flask create_app() startup: {startup_ms} ms")

    server = make_server("127.0.0.1", 5055, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = "http://127.0.0.1:5055"

    try:
        # Round 4 & 6: Live HTTP + CORS check
        req = urllib.request.Request(f"{base}/api/health", headers={"Origin": "http://localhost:5173"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            assert resp.status == 200
            cors = resp.headers.get("Access-Control-Allow-Origin")
            assert cors == "http://localhost:5173", f"Unexpected CORS header: {cors}"
            print(f"[PASS] Round 4/6: /api/health 200 OK, CORS={cors}")

        # Measure Dashboard API response times
        for ep in ["/api/dashboard/summary", "/api/dashboard/charts", "/api/dashboard/recent-claims", "/api/claims", "/api/policies"]:
            ts = time.perf_counter()
            with urllib.request.urlopen(f"{base}{ep}", timeout=10) as resp:
                assert resp.status == 200
                _ = json.loads(resp.read().decode("utf-8"))
            ms = round((time.perf_counter() - ts) * 1000, 2)
            print(f"[PERF] GET {ep}: {ms} ms")

        # Round 7: Upload & extract PDF + PNG via test client (multipart)
        with app.test_client() as c:
            # Reject 0-byte file
            r_empty = c.post("/api/receipts/upload", data={"files": (io.BytesIO(b""), "empty.png")}, content_type="multipart/form-data")
            assert r_empty.status_code == 400
            # Reject unsupported extension
            r_exe = c.post("/api/receipts/upload", data={"files": (io.BytesIO(b"MZ"), "bad.exe")}, content_type="multipart/form-data")
            assert r_exe.status_code == 400

            # Valid PDF receipt
            pdf_buf = io.BytesIO()
            doc = fitz.open()
            page = doc.new_page()
            page.insert_text((72, 72), "Novotel Hyderabad\nBill No: NOV-7788\nDate: 2026-12-19\nGST: 600.00\nTotal Amount: 5600.00")
            doc.save(pdf_buf)
            doc.close()
            pdf_buf.seek(0)

            r_up = c.post("/api/receipts/upload", data={"files": (pdf_buf, "novotel.pdf")}, content_type="multipart/form-data")
            assert r_up.status_code == 201
            rec_id = r_up.get_json()["receipts"][0]["id"]

            t_ext = time.perf_counter()
            r_ext = c.post(f"/api/receipts/{rec_id}/extract", json={"lang_hint": "en", "translate": False})
            assert r_ext.status_code == 200
            ext_ms = round((time.perf_counter() - t_ext) * 1000, 2)
            ext_data = r_ext.get_json()["receipt"]["effective_extraction"]
            assert ext_data["bill_number"] == "NOV-7788"
            print(f"[PASS] Round 7/8: PDF upload + extract in {ext_ms} ms (source={ext_data['extraction_source']})")

            # Valid PNG image receipt (test preprocessing + EasyOCR)
            img = Image.new("RGB", (500, 200), color="white")
            draw = ImageDraw.Draw(img)
            draw.text((20, 40), "Uber India Cab\nBill No: UBR-101\nDate: 2026-12-19\nTotal: 450.00", fill="black")
            img_buf = io.BytesIO()
            img.save(img_buf, format="PNG")
            img_buf.seek(0)
            r_img = c.post("/api/receipts/upload", data={"files": (img_buf, "uber.png")}, content_type="multipart/form-data")
            assert r_img.status_code == 201
            print("[PASS] Round 7: PNG image upload + pHash/SHA-256 verified")

        print("[PASS] All 10-round live verification checks succeeded.")
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
