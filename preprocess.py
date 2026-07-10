# Import required libraries
import os               # For file and directory operations
import json             # To store database as JSON
import re               # For cleaning OCR text (regex)
import numpy as np      # For handling numerical arrays (face encodings, IDs)
import pytesseract      # OCR (Optical Character Recognition) to extract text
import face_recognition # For face detection and encoding
from pyzbar.pyzbar import decode  # To read QR codes
from PIL import Image   # To load and process images

# ---------------- CONFIG ----------------
# Define dataset and cache file paths
DATASET_DIR = "datagen/dataset"         # Folder containing Aadhaar images
CACHE_DIR = os.path.join(os.path.dirname(__file__), "cache")
DB_PATH = os.path.join(CACHE_DIR, "aadhar_db.json")      # JSON database file (OCR + QR)
FACES_PATH = os.path.join(CACHE_DIR, "aadhar_faces.npy") # Numpy array of face encodings
IDS_PATH = os.path.join(CACHE_DIR, "aadhar_ids.npy")     # Numpy array of Aadhaar IDs

# Ensure dataset and cache directories exist
os.makedirs(DATASET_DIR, exist_ok=True)
os.makedirs(CACHE_DIR, exist_ok=True)


# ---------------- HELPERS ----------------
def extract_text_and_qr(image):
    """
    Extract OCR text and QR code data from an Aadhaar image.
    Args:
        image (PIL.Image): Aadhaar card image
    Returns:
        text (str): OCR-extracted text (raw)
        qr_data (str|None): Decoded QR data (if found)
    """
    # Run OCR with English + Hindi
    text = pytesseract.image_to_string(image, lang="eng+hin")

    # Try to detect QR codes
    qr_data = None
    qr_codes = decode(image)
    if qr_codes:  # If QR found, take the first one
        qr_data = qr_codes[0].data.decode("utf-8")

    return text, qr_data


def extract_face_encoding(image):
    """
    Extract face encoding (128-dimensional vector) from Aadhaar image.
    Args:
        image (PIL.Image): Aadhaar card image
    Returns:
        encoding (np.ndarray|None): 128D face encoding, or None if no face found
    """
    img_array = np.array(image)  # Convert PIL image → NumPy array
    face_locations = face_recognition.face_locations(img_array)  # Detect face positions
    if not face_locations:  # If no face detected
        return None
    encodings = face_recognition.face_encodings(img_array, face_locations)
    return encodings[0] if encodings else None


def clean_ocr_text(text: str) -> str:
    """
    Clean OCR text by removing noise and normalizing.
    Args:
        text (str): Raw OCR text
    Returns:
        str: Cleaned text with only alphanumerics + spaces
    """
    if not text:
        return ""
    # Replace multiple spaces/newlines with a single space
    text = re.sub(r"\s+", " ", text)
    # Remove non-alphanumeric characters (keep only letters, numbers, spaces)
    text = re.sub(r"[^a-zA-Z0-9 ]+", "", text)
    return text.strip()


# ---------------- MAIN ----------------
def preprocess():
    """
    Preprocess Aadhaar dataset:
      - Scan all images in dataset/
      - Extract OCR text, QR code, and face encodings
      - Store results in JSON + NumPy cache files
    """
    db = {}    # Dictionary to store {filename: {ocr, qr}}
    faces = [] # List of face encodings
    ids = []   # List of Aadhaar IDs (filenames)

    print(f"🔍 Scanning dataset: {DATASET_DIR}")

    # Loop over all files in dataset folder
    for file in os.listdir(DATASET_DIR):
        if not file.lower().endswith((".png", ".jpg", ".jpeg")):
            continue  # Skip non-image files

        path = os.path.join(DATASET_DIR, file)
        try:
            img = Image.open(path).convert("RGB")  # Open image in RGB mode

            # Extract OCR text and QR data
            text, qr = extract_text_and_qr(img)

            # Clean the OCR text
            text = clean_ocr_text(text)

            # Extract face encoding (128D vector)
            face_vec = extract_face_encoding(img)
            if face_vec is None or face_vec.shape != (128,):
                print(f"[WARN] Invalid face encoding in {file}, skipping...")
                continue  # Skip if no valid face found

            # Save results to DB
            db[file] = {"ocr": text, "qr": qr}
            faces.append(face_vec)
            ids.append(file)

            print(f"✅ Processed {file}")

        except Exception as e:
            print(f"❌ Error processing {file}: {e}")

    # Save results to cache files
    with open(DB_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=2, ensure_ascii=False)  # Save metadata as JSON
    np.save(FACES_PATH, np.array(faces, dtype=object))  # Save face encodings
    np.save(IDS_PATH, np.array(ids, dtype=object))      # Save Aadhaar IDs

    # Final report
    print(f"\n🎉 Preprocessing done!")
    print(f" Total Aadhaar stored: {len(db)}")
    print(f" Files: {DB_PATH}, {FACES_PATH}, {IDS_PATH}")


# Run preprocessing if script is executed directly
if __name__ == "__main__":
    preprocess()
