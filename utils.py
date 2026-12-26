# Import libraries
from PIL import Image
import json          # For reading/writing Aadhaar database (JSON format)
import numpy as np   # For numerical arrays (face encodings)
import os            # For file/directory handling
import cv2           # OpenCV, used for reading and processing images
import face_recognition  # Face recognition library for encodings & comparisons
import pytesseract   # OCR (Optical Character Recognition) for text extraction

try:
    from pyzbar.pyzbar import decode
except (ImportError, OSError):
    # Some systems lack the native ZBar library. OpenCV also reads QR codes.
    decode = None

# -------------------------
# File paths (cache folder)
# -------------------------

# Cache directory to store processed data
CACHE_DIR = os.path.join(os.path.dirname(__file__), "cache")

# Paths for database files inside the cache
DB_PATH = os.path.join(CACHE_DIR, "aadhar_db.json")      # JSON database (OCR + QR data)
FACES_PATH = os.path.join(CACHE_DIR, "aadhar_faces.npy") # NumPy array of face encodings
IDS_PATH = os.path.join(CACHE_DIR, "aadhar_ids.npy")     # NumPy array of Aadhaar IDs

# Ensure the cache directory exists (create if missing)
os.makedirs(CACHE_DIR, exist_ok=True)


# -------------------------
# Database Helpers
# -------------------------
def load_database():
    """
    Load Aadhaar database, face encodings, and IDs from cache folder.
    Returns:
        db (dict): Metadata (OCR & QR per Aadhaar file)
        faces (ndarray): Stored face encodings
        ids (ndarray): Aadhaar file IDs
    """
    # If no DB exists yet, return empty structures
    if not os.path.exists(DB_PATH):
        return {}, np.array([]), np.array([])

    # Load the JSON database (Aadhaar OCR + QR mappings)
    with open(DB_PATH, "r", encoding="utf-8") as f:
        db = json.load(f)

    # Load faces and IDs arrays if they exist
    faces = np.load(FACES_PATH, allow_pickle=True) if os.path.exists(FACES_PATH) else np.array([])
    ids = np.load(IDS_PATH, allow_pickle=True) if os.path.exists(IDS_PATH) else np.array([])

    return db, faces, ids


def save_database(db, faces, ids):
    """
    Save Aadhaar DB, face encodings, and IDs into cache folder.
    """
    # Save JSON metadata
    with open(DB_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=2, ensure_ascii=False)

    # Save numpy arrays for face embeddings & IDs
    np.save(FACES_PATH, faces)
    np.save(IDS_PATH, ids)


# -------------------------
# Face Helpers
# -------------------------
def extract_face_encoding(image_path):
    """
    Extract face encoding (128-dim vector) from an image file.
    Returns the first face found, or None if no face is detected.
    """
    img = cv2.imread(image_path)  # Read image with OpenCV
    if img is None:
        return None  # Invalid image

    # Convert BGR (OpenCV) → RGB (face_recognition expects RGB)
    rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    # Extract 128-d encodings for faces in the image
    encodings = face_recognition.face_encodings(rgb_img)

    if len(encodings) > 0:
        return encodings[0]  # Take only the first detected face
    return None


def compare_face(encoding, known_encodings, tolerance=0.5):
    """
    Compare a face encoding against known encodings in the database.
    Args:
        encoding (ndarray): Face encoding of uploaded image
        known_encodings (ndarray): Stored Aadhaar face encodings
        tolerance (float): Threshold for match acceptance (lower = stricter)

    Returns:
        best_match_idx (int): Index of best match, or None if no match
        similarity (float): Similarity score (higher is better), or -1 if no match
    """
    # Return immediately if no face or no database
    if encoding is None or len(known_encodings) == 0:
        return None, -1

    # Ensure arrays are float64 numpy arrays
    encoding = np.array(encoding, dtype=np.float64)
    known_encodings = np.array(list(known_encodings), dtype=np.float64)

    # Sanity check: shapes must match (128-d for face_recognition)
    if encoding.ndim != 1 or encoding.shape[0] != 128:
        raise ValueError(f"Invalid encoding shape: {encoding.shape}")
    if known_encodings.ndim != 2 or known_encodings.shape[1] != 128:
        raise ValueError(f"Invalid known_encodings shape: {known_encodings.shape}")

    # Compute Euclidean distance between input face and all stored faces
    distances = face_recognition.face_distance(known_encodings, encoding)
    best_match_idx = np.argmin(distances)  # Smallest distance = closest match

    # Check if closest distance is within tolerance
    if distances[best_match_idx] <= tolerance:
        similarity = 1 - distances[best_match_idx]  # Convert distance → similarity
        return best_match_idx, similarity
    return None, -1


# -------------------------
# OCR Helper
# -------------------------
def extract_text_ocr(image_path):
    """
    Extract text from Aadhaar card using Tesseract OCR.
    Return empty text when OCR is unavailable. Errors are never match data.
    """
    try:
        # Use Tesseract with English + Hindi (Devanagari)
        with Image.open(image_path) as image:
            return pytesseract.image_to_string(image, lang="eng+hin").strip()
    except (OSError, pytesseract.TesseractError, pytesseract.TesseractNotFoundError):
        return ""


# -------------------------
# QR Helper
# -------------------------
def decode_qr(image):
    """Read a text QR code from a Pillow image, or return None."""
    try:
        if decode is not None:
            codes = decode(image)
            return codes[0].data.decode("utf-8") if codes else None
        text, _, _ = cv2.QRCodeDetector().detectAndDecode(np.asarray(image.convert("L")))
        return text or None
    except (UnicodeDecodeError, cv2.error):
        return None


def extract_qr_data(image_path):
    with Image.open(image_path) as image:
        return decode_qr(image)
