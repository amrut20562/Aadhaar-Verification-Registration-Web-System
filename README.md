# 🪪 Aadhaar Verification & Registration Web System

A comprehensive, Flask-based web application for Aadhaar card registration and identity verification. The system processes generated Aadhaar card images to extract metadata via **Tesseract OCR**, decodes secure **QR codes**, and uses **dlib-based Face Recognition** to verify the cardholder's identity.

---

## 🚀 Features
- **Aadhaar Registration:** Automatically registers new Aadhaar cards, processes OCR text, extracts QR information, and detects/indexes faces.
- **Aadhaar Verification:** Verifies uploaded Aadhaar cards using multi-factor matching:
  - **Face Recognition:** 128-dimensional face embedding comparison (Euclidean distance matching).
  - **OCR Text Analysis:** Fuzzy comparison of textual details to identify mismatching fields.
  - **QR Code Matching:** Verifies QR signature matches the registered card.
- **Automated Aadhaar Generator:** Scripts to procedurally generate mock Aadhaar card datasets with realistic details, gender classification, and image overlays.

---

## 🛠️ Tech Stack & Languages

- **Programming Language:** Python 3.10+
- **Frontend Styling:** HTML5, CSS3, Tailwind CSS (via CDN)
- **Web Framework:** Flask
- **Computer Vision & AI:** 
  - `face_recognition` / `dlib` (Face detection & comparison)
  - `opencv-python` (Image processing)
  - `pytesseract` (Optical Character Recognition)
  - `pyzbar` (QR code decoding)
  - `tensorflow` (Xception-based gender classification)
  - `pillow` (PIL - Image generation & manipulation)

---

## 📋 Prerequisites & System Dependencies

Before installing Python dependencies, make sure the following system tools are installed on your machine:

### 1. Tesseract OCR (Required for OCR text extraction)
- **Windows:** Download the installer from [UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki) and install it. Add `C:\Program Files\Tesseract-OCR` to your System's `PATH` environment variable.
- **macOS:** Install via homebrew: `brew install tesseract`
- **Linux:** Install via apt: `sudo apt install tesseract-ocr`

### 2. C++ Compiler (Required for compiling `dlib`)
- **Windows:** Install **Visual Studio Build Tools** with the **Desktop development with C++** workload checked.
- **macOS/Linux:** Ensure `cmake`, `make`, and `g++` are installed.

### 3. pyzbar DLL Dependencies (Required for QR decoding on Windows)
- Install the [Visual C++ Redistributable 2013 Package](https://www.microsoft.com/en-us/download/details.aspx?id=40784) if you encounter DLL loading errors for `libiconv.dll` or `libzbar-64.dll`.

---

## ⚙️ Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-username/aadhar-verification-web.git
   cd aadhar-verification-web
   ```

2. **Create and Activate a Virtual Environment:**
   - **Windows:**
     ```powershell
     python -m venv .venv
     .venv\Scripts\activate
     ```
   - **macOS/Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install Dependencies:**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

---

## 📂 Dataset Setup (CRITICAL STEP)

Before generating cards or starting the application, you must set up the input face images:

> [!IMPORTANT]  
> You must download a dataset containing multiple **male** & **female** face images only, and place those raw images inside the following directory (create it if it doesn't exist):
> ```
> datagen/face/
> ```

---

## 🏃 Workflow & Execution Order

To generate the mock data, preprocess the database, and start the web application, run the scripts in the following order:

```mermaid
graph TD
    A[Download Face Images to datagen/face/] --> B[1. gender_sort_cpu.py]
    B --> C[2. face_generator_male.py]
    B --> D[3. face_generator_female.py]
    C --> E[4. preprocess.py]
    D --> E
    E --> F[5. app.py Flask Web App]
```

### 1. Classify Faces by Gender
Navigate to the `datagen/` directory, ensure the pre-trained `gender_model.h5` is in this folder (note: it is excluded from git due to size limits), and run the sorting script:
```bash
cd datagen
python gender_sort_cpu.py
```

### 2. Generate Male Aadhaar Cards
Generates mock male Aadhaar cards using the sorted male face images:
```bash
python face_generator_male.py
```

### 3. Generate Female Aadhaar Cards
Generates mock female Aadhaar cards using the sorted female face images:
```bash
python face_generator_female.py
```

### 4. Preprocess the Dataset
Go back to the root directory and scan the generated Aadhaar cards to build the database, extract features, and index face encodings:
```bash
cd ..
python preprocess.py
```

### 5. Run the Flask Web Application
Launches the local verification and registration portal:
```bash
python app.py
```
Open your browser and navigate to `http://localhost:8000`.

---

## 👤 Author
Developed with ❤️ by the Aadhaar Verification team.
