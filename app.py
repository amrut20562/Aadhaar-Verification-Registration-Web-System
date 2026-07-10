# ---------------------- IMPORTS ----------------------

from flask import Flask, request, jsonify, render_template
import os
import tempfile
import numpy as np
from PIL import Image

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

DATASET_DIR = "dataset"
UPLOAD_DIR = "uploads"

os.makedirs(DATASET_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ---------------------- HOME ----------------------

@app.route("/")
def home():
    return render_template("index.html")


# ---------------------- VERIFY AADHAAR ----------------------

@app.route("/verify", methods=["POST"])
def verify_aadhaar():
    global db, faces, ids

    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]

    with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
        file.save(tmp.name)
        temp_path = tmp.name

    try:
        aadhar_id = None
        qr_match = False
        face_match = False
        face_match_percent = -1
        ocr_match_percent = 0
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
        idx, similarity = compare_face(encoding, faces)

        if idx is not None:
            face_match = True
            face_match_percent = round(similarity * 100, 2)

            # If QR didn't match, fallback to face
            if not aadhar_id:
                aadhar_id = ids[idx]

        # ---------------- OCR MATCH ----------------
        ocr_text = extract_text_ocr(temp_path)
        db_ocr = db.get(aadhar_id, {}).get("ocr", "") if aadhar_id else ""

        if db_ocr and ocr_text:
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
                "face_match_percent": face_match_percent,
                "ocr_match_percent": ocr_match_percent,
                "mismatched_fields": mismatched_fields
            }), 400

        # ---------------- FINAL RESPONSE ----------------
        response = {
            "match_found": bool(aadhar_id and face_match),
            "aadhar_id": aadhar_id,
            "face_match_percent": face_match_percent,
            "ocr_match_percent": ocr_match_percent,
            "qr_match": qr_match,
            "mismatched_fields": mismatched_fields
        }

        return jsonify(response), 200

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

    temp_path = os.path.join(tempfile.gettempdir(), file.filename)
    file.save(temp_path)

    try:
        img = Image.open(temp_path).convert("RGB")

        text = extract_text_ocr(temp_path)
        qr = extract_qr_data(temp_path)
        face_vec = extract_face_encoding(temp_path)

        if face_vec is None:
            os.remove(temp_path)
            return jsonify({"error": "No face detected"}), 400

        # Prevent duplicate QR registrations
        for entry in db.values():
            if entry.get("qr") and qr and entry["qr"] == qr:
                os.remove(temp_path)
                return jsonify({"error": "Aadhaar already exists in dataset"}), 400

        dataset_path = os.path.join(os.path.dirname(__file__), "dataset", file.filename)
        os.makedirs(os.path.dirname(dataset_path), exist_ok=True)
        os.rename(temp_path, dataset_path)

        # Update DB
        db[file.filename] = {
            "ocr": text,
            "qr": qr
        }

        # Update face arrays safely
        if faces.size:
            faces = np.vstack([faces, face_vec])
            ids = np.append(ids, file.filename)
        else:
            faces = np.array([face_vec])
            ids = np.array([file.filename])

        save_database(db, faces, ids)

        return jsonify({
            "success": True,
            "message": "Aadhaar registered successfully!"
        }), 200

    except Exception as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)

        return jsonify({
            "error": f"Error uploading Aadhaar: {str(e)}"
        }), 500


# ---------------------- RUN APP ----------------------

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)