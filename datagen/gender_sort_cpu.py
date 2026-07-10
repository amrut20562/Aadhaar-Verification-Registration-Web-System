# ------------------------------------------------------------
# 🧑‍🤝‍🧑 Gender-Based Face Sorting Script
# ------------------------------------------------------------
# This script detects faces in images from a folder, predicts
# gender using a pre-trained Keras model, and sorts images
# into male/ and female/ folders.
# ------------------------------------------------------------

import os                                   # For file and folder operations
import cv2                                  # OpenCV for image reading & face detection
import numpy as np                          # For array operations
from tensorflow.keras.preprocessing.image import img_to_array   # Convert image to array
from tensorflow.keras.applications.xception import preprocess_input  # Preprocess input for model
from tensorflow.keras.models import load_model                # Load pre-trained Keras model
from tqdm import tqdm                        # Progress bar for loops

# ------------------------------------------------------------
# 🔧 CONFIGURATION
# ------------------------------------------------------------
INPUT_DIR = "face"               # Folder containing images to sort
OUTPUT_DIR = "sorted"            # Output folder that will contain male/ and female/
MODEL_PATH = "gender_model.h5"   # Path to pre-trained gender classification model

# ------------------------------------------------------------
# 📂 Prepare directories
# ------------------------------------------------------------
# Create male/ and female/ folders inside OUTPUT_DIR if they don't exist
os.makedirs(os.path.join(OUTPUT_DIR, "male"), exist_ok=True)
os.makedirs(os.path.join(OUTPUT_DIR, "female"), exist_ok=True)

# ------------------------------------------------------------
# 🕵️ Load face detector
# ------------------------------------------------------------
# Using OpenCV's Haar Cascade for frontal face detection
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

# ------------------------------------------------------------
# 🧠 Load pre-trained gender model
# ------------------------------------------------------------
print("[INFO] Loading gender model...")
model = load_model(MODEL_PATH)  # Load Keras .h5 model

# ------------------------------------------------------------
# 📄 Collect image files to process
# ------------------------------------------------------------
# Only include files with .jpg, .jpeg, or .png extensions
files = [
    f for f in os.listdir(INPUT_DIR)
    if f.lower().endswith((".jpg", ".jpeg", ".png"))
]

# ------------------------------------------------------------
# 🔄 Process images
# ------------------------------------------------------------
for fname in tqdm(files, desc="Sorting images"):
    
    src = os.path.join(INPUT_DIR, fname)  # Full path to source image

    # Skip files that have already been processed
    if any(os.path.exists(os.path.join(OUTPUT_DIR, g, fname)) for g in ("male", "female")):
        continue

    # Read image using OpenCV
    img = cv2.imread(src)
    if img is None:  # Skip if image cannot be read
        continue

    # Convert image to grayscale for face detection
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, 1.1, 4)  # Detect faces
    if len(faces) == 0:  # Skip images with no faces
        continue

    # Take the first detected face
    x, y, w, h = faces[0]
    face = img[y:y+h, x:x+w]  # Crop the face region

    # Resize face to model input size (249x249)
    face = cv2.resize(face, (249, 249))

    # Convert face to array and preprocess for the model
    face = img_to_array(face)
    face = preprocess_input(face)
    face = np.expand_dims(face, axis=0)  # Add batch dimension

    # --------------------------------------------------------
    # 🧮 Predict gender
    # --------------------------------------------------------
    pred = model.predict(face)[0]  # Model returns probability vector

    # Assuming output is [female_prob, male_prob] or vice versa
    gender = "male" if pred[0] > 0.5 else "female"

    # --------------------------------------------------------
    # 💾 Save image to corresponding folder
    # --------------------------------------------------------
    dst = os.path.join(OUTPUT_DIR, gender, fname)
    cv2.imwrite(dst, img)  # Save original image in sorted folder

# ------------------------------------------------------------
# ✅ Completion message
# ------------------------------------------------------------
print("✅ Sorting complete! Check 'sorted/male' and 'sorted/female'.")
