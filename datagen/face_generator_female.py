# ------------------------------------------------------------
# 📘 Aadhaar Card Generator Script (Female Dataset)
# ------------------------------------------------------------
# This script automatically creates Aadhaar card-like images
# using random names, photos, and details.
# ------------------------------------------------------------

from PIL import Image, ImageDraw, ImageFont   # For image creation and drawing text
import qrcode                                # For generating QR codes
import random                                # For generating random numbers (DOB, Aadhaar No, etc.)
import json                                  # For loading name data from JSON files
import os                                    # For file and directory operations
import glob                                  # For reading all files in a folder

# ------------------------------------------------------------
# 🔧 Path Configuration
# ------------------------------------------------------------
TEMPLATE_PATH = "Jagran Card Background.jfif"   # Background image template for Aadhaar card
OUTPUT_DIR = "dataset"                   # Output folder where generated cards will be saved
PHOTOS_DIR = "sorted/female"                    # Folder containing face images
HINDI_FONT_PATH = "fonts/NotoSansDevanagari-Regular.ttf"  # Hindi font path

# ------------------------------------------------------------
# 📂 Load English and Hindi name datasets
# ------------------------------------------------------------
with open("indian_female_names_english.json", "r", encoding="utf-8") as f:
    names_en = json.load(f)

with open("indian_female_names.json", "r", encoding="utf-8") as f:
    names_hi = json.load(f)

# Ensure both name files have equal entries
if len(names_en) != len(names_hi):
    raise Exception("English and Hindi name files must have the same number of entries.")

# Create output directory if it doesn't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ------------------------------------------------------------
# ✍️ Load Fonts
# ------------------------------------------------------------
try:
    font_big = ImageFont.truetype("arialbd.ttf", 26)           # For Aadhaar number
    font_med = ImageFont.truetype("arial.ttf", 18)             # For English text
    font_hindi = ImageFont.truetype(HINDI_FONT_PATH, 18)       # For Hindi text
except:
    # If fonts are missing, use system default fonts
    font_big = font_med = font_hindi = ImageFont.load_default()

# ------------------------------------------------------------
# ⚙️ Helper Functions
# ------------------------------------------------------------

# Function to generate random Aadhaar number like "1234 5678 9123"
def generate_aadhaar_no():
    return " ".join([str(random.randint(1000, 9999)) for _ in range(3)])

# Function to generate random date of birth
def generate_dob():
    return f"{random.randint(1,28):02d}/{random.randint(1,12):02d}/{random.randint(1965,2005)}"

# Function to ensure each output filename is unique
def get_unique_filename(directory, base_name, ext="png"):
    filename = f"{base_name}.{ext}"
    counter = 1
    # If file already exists, add a counter suffix
    while os.path.exists(os.path.join(directory, filename)):
        filename = f"{base_name}_{counter}.{ext}"
        counter += 1
    return filename

# ------------------------------------------------------------
# 🖼️ Collect all available face photos
# ------------------------------------------------------------
photos = glob.glob(os.path.join(PHOTOS_DIR, "*.*"))
if not photos:
    raise Exception("⚠️ No face photos found in folder 'face_photos'")

# ------------------------------------------------------------
# 🧩 Generate Aadhaar Cards
# ------------------------------------------------------------
for i, (name_en, name_hi) in enumerate(zip(names_en, names_hi), 1):

    # Select a random face photo (loop if fewer photos than names)
    photo_path = photos[i % len(photos)]
    face_img = Image.open(photo_path).convert("RGB").resize((160, 190))

    # Create fake person data
    person = {
        "name_en": name_en,
        "name_hi": name_hi,
        "dob": generate_dob(),
        "gender": "FEMALE",  # Fixed as Female
        "aadhaar_no": generate_aadhaar_no(),
        "address": f"{random.randint(10, 500)}, MG Road, Pune, Maharashtra - {random.randint(400000, 499999)}"
    }

    # Load background template
    template = Image.open(TEMPLATE_PATH).convert("RGB")
    draw = ImageDraw.Draw(template)  # Create drawing context

    # --------------------------------------------------------
    # 👤 Paste the face photo on Aadhaar card
    # --------------------------------------------------------
    template.paste(face_img, (40, 150))  # (x, y) position of face

    # --------------------------------------------------------
    # 🔳 Generate QR code with person’s info
    # --------------------------------------------------------
    qr_data = (
        f"Name (Hindi): {person['name_hi']}\n"
        f"Name (English): {person['name_en']}\n"
        f"DOB: {person['dob']}\n"
        f"Gender: {person['gender']}\n"
        f"Aadhaar: {person['aadhaar_no']}\n"
        f"Address: {person['address']}"
    )

    qr = qrcode.make(qr_data).resize((140, 140))  # Resize QR code
    qr_x = template.width - 180                   # X position near right edge
    template.paste(qr, (qr_x, 180))               # Paste QR code on card

    # --------------------------------------------------------
    # 📝 Draw middle section text (Name, DOB, Gender)
    # --------------------------------------------------------
    text_x = 220            # Starting X position for text
    text_start_y = 150      # Starting Y position for name text

    # Hindi name
    draw.text((text_x, text_start_y), person['name_hi'], fill="black", font=font_hindi)
    # English name
    draw.text((text_x, text_start_y + 30), person['name_en'], fill="black", font=font_med)

    # DOB in Hindi + English format
    dob_hindi_text = f"जन्मा दिनांक / Date of Birth : {person['dob']}"
    draw.text((text_x, text_start_y + 60), dob_hindi_text, fill="black", font=font_hindi)

    # Gender text (fixed as Female)
    gender_text = "महिला / Female"
    draw.text((text_x, text_start_y + 90), gender_text, fill="black", font=font_hindi)

    # --------------------------------------------------------
    # 🔢 Draw Aadhaar Number at Bottom Center
    # --------------------------------------------------------
    aadhaar_text = person['aadhaar_no']
    bbox = draw.textbbox((0, 0), aadhaar_text, font=font_big)  # Get text size
    text_width = bbox[2] - bbox[0]
    x_center = (template.width - text_width) // 2              # Center X position
    y_position = template.height - 100                         # Y position near bottom
    draw.text((x_center, y_position), aadhaar_text, fill="black", font=font_big)

    # --------------------------------------------------------
    # 💾 Save Aadhaar card image
    # --------------------------------------------------------
    file_name = get_unique_filename(OUTPUT_DIR, f"aadhaar_{i}")
    template.save(os.path.join(OUTPUT_DIR, file_name))

    # Print progress every 100 cards
    if i % 100 == 0:
        print(f"✅ Generated {i} cards...")

# ------------------------------------------------------------
# ✅ Completion Message
# ------------------------------------------------------------
print("🎉 All Aadhaar cards generated in:", OUTPUT_DIR)
