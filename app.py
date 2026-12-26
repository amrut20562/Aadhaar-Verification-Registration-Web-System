# ---------------------- IMPORTS ----------------------

from flask import Flask, request, jsonify, render_template
from werkzeug.utils import secure_filename
import os
import tempfile
import numpy as np
from PIL import Image, UnidentifiedImageError

# Import utility functions
from utils import (
    load_database,
    extract_face_encoding,
    compare_face,
    extract_text_ocr,
    extract_qr_data,
    save_database
)

# ---------------------- APP INIT ----------------------

app = Flask(__name__)

# Load database into memory
db, faces, ids = load_database()

DATASET_DIR = os.path.join(os.path.dirname(__file__), "dataset")

os.makedirs(DATASET_DIR, exist_ok=True)


# ---------------------- HOME ----------------------

@app.route("/")
def home():
    return render_template("index.html", record_count=len(db))


# ---------------------- VERIFY AADHAAR ----------------------

@app.route("/verify", methods=["POST"])
def verify_aadhaar():
    global db, faces, ids

    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]

    with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
        file.save(tmp)
        temp_path = tmp.name

    try:
        aadhar_id = None
        qr_match = False
        face_match = False
        face_match_percent = -1
        ocr_match_percent = None
        mismatched_fields = []

        # ---------------- QR MATCH (Highest Priority) ----------------
        qr_text = extract_qr_data(temp_path)

        if qr_text:
            for id_key, entry in db.items():
                db_qr = entry.get("qr", "")
                if db_qr and qr_text.strip() == db_qr.strip():
                    aadhar_id = id_key
                    qr_match = True
                    break

        # ---------------- FACE MATCH ----------------
        encoding = extract_face_encoding(temp_path)
        # A face from a different record cannot confirm the QR candidate.
        candidates = faces[ids == aadhar_id] if qr_match else faces
        idx, similarity = compare_face(encoding, candidates)

        if idx is not None:
            face_match = True
            face_match_percent = round(similarity * 100, 2)

            # If QR didn't match, fallback to face
            if not aadhar_id:
                aadhar_id = ids[idx]

        # ---------------- OCR MATCH ----------------
        ocr_text = extract_text_ocr(temp_path)
        db_ocr = db.get(aadhar_id, {}).get("ocr", "") if aadhar_id else ""

        if db_ocr and not db_ocr.startswith("OCR Error:") and ocr_text:
            from difflib import SequenceMatcher

            ocr_match_percent = round(
                SequenceMatcher(None, ocr_text, db_ocr).ratio() * 100,
                2
            )

            uploaded_words = set(ocr_text.lower().split())
            db_words = set(db_ocr.lower().split())

            mismatched_fields = list(db_words - uploaded_words)

        # ---------------- STRICT FACE VALIDATION ----------------
        # If QR/OCR matched but face didn't → reject
        if aadhar_id and not face_match:
            return jsonify({
                "error": "Face does not match",
                "face_detected": encoding is not None,
                "qr_match": qr_match,
                "face_match_percent": face_match_percent,
                "ocr_match_percent": ocr_match_percent,
                "mismatched_fields": mismatched_fields
            }), 400

        # ---------------- FINAL RESPONSE ----------------
        response = {
            "match_found": bool(aadhar_id and face_match),
            "face_detected": encoding is not None,
            "aadhar_id": aadhar_id,
            "face_match_percent": face_match_percent,
            "ocr_match_percent": ocr_match_percent,
            "qr_match": qr_match,
            "mismatched_fields": mismatched_fields
        }

        return jsonify(response), 200

    except UnidentifiedImageError:
        return jsonify({"error": "Could not read this image. Choose another file."}), 400
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


# ---------------------- REGISTER AADHAAR ----------------------

@app.route("/register", methods=["POST"])
def register_aadhar():
    global db, faces, ids

    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400

    filename = secure_filename(file.filename)
    if not filename or not filename.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
        return jsonify({"error": "Choose a JPG, PNG or WebP image with a file name."}), 400

    dataset_path = os.path.join(DATASET_DIR, filename)
    if filename in db or os.path.exists(dataset_path):
        return jsonify({"error": "That file name is already in use. Verify this card or rename the image."}), 409

    with tempfile.NamedTemporaryFile(dir=DATASET_DIR, delete=False, suffix=".tmp") as tmp:
        temp_path = tmp.name
        file.save(tmp)

    try:
        with Image.open(temp_path) as image:
            image.verify()

        text = extract_text_ocr(temp_path)
        qr = extract_qr_data(temp_path)
        face_vec = extract_face_encoding(temp_path)

        if face_vec is None:
            return jsonify({"error": "No face detected"}), 400

        # Prevent duplicate QR registrations
        for entry in db.values():
            if entry.get("qr") and qr and entry["qr"] == qr:
                return jsonify({"error": "Aadhaar already exists in dataset"}), 400

        os.rename(temp_path, dataset_path)

        # Update DB
        db[filename] = {
            "ocr": text,
            "qr": qr
        }

        # Update face arrays safely
        if faces.size:
            faces = np.vstack([faces, face_vec])
            ids = np.append(ids, filename)
        else:
            faces = np.array([face_vec])
            ids = np.array([filename])

        save_database(db, faces, ids)

        return jsonify({
            "success": True,
            "filename": filename,
            "record_count": len(db),
            "message": "Aadhaar registered successfully!"
        }), 200

    except UnidentifiedImageError:
        return jsonify({"error": "Could not read this image. Choose another file."}), 400
    except Exception:
        app.logger.exception("Card registration failed")
        return jsonify({"error": "Registration failed. Check the image and try again."}), 500
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


# ---------------------- RUN APP ----------------------

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
