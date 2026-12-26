# AadhaarCheck

**Aadhaar verification and registration with generated cards**

AadhaarCheck is a Flask web app for comparing a card image with a local dataset. It detects the portrait, reads the QR code, and compares printed text in English and Hindi. You can register one card in the browser or index a generated collection in bulk.

> **Use fictional cards only.** This project is an educational demo. It has no connection to UIDAI, performs no digital signature validation, and cannot establish a person's identity or a card's authenticity.

![Four desktop monitors showing AadhaarCheck upload, card preview, registration confirmation and verification results](images/AadhaarCheck_UI_Showcase.png)

[Desktop preview](images/AadhaarCheck_Desktop.png) · [Run locally](#run-locally) · [Prepare a dataset](#prepare-a-dataset) · [Troubleshooting](#troubleshooting)

## Try the workflow

1. Choose **Register** and drop a generated JPG, PNG or WebP image into the upload area, or select **Browse files**. Check the preview before submitting.
2. Select **Register Aadhaar**. The server saves the image and indexes the first face it finds, along with readable text and QR data.
3. Choose **Verify this card**, then **Verify Aadhaar**. You can also switch between the two tabs without selecting the file again.
4. Review the matched filename, face score, text similarity and QR result. Expand the missing words list when available. Choose **Verify another card** to clear the selection.

The **Image tips** dialog explains how to improve an upload. **How it works** describes what the server stores. The count at the bottom reflects indexed records, so copying files alone does not change it.

## Run locally

### Prerequisites

- **Python 3.10** is the version used to test this project. Install a C++ toolchain and CMake if `dlib` needs to compile locally. On Windows, use the Visual Studio Build Tools workload **Desktop development with C++**.
- Install [Tesseract OCR](https://github.com/tesseract-ocr/tesseract/releases) and add it to your `PATH`. Include the [English and Hindi language files](https://github.com/tesseract-ocr/tessdata_fast). Check that `tesseract --list-langs` shows both `eng` and `hin`. Bulk preprocessing requires Tesseract. The web app can still compare faces and QR codes without OCR.
- The QR reader uses `pyzbar` when its native ZBar library loads. Otherwise it uses OpenCV, which is included in the Python dependencies.

### Installation

```sh
git clone https://github.com/amrut20562/Aadhaar-Verification-Registration-Web-System.git
cd Aadhaar-Verification-Registration-Web-System
```

Create and activate a virtual environment in the project root.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS or Linux**

```sh
python3 -m venv .venv
source .venv/bin/activate
```

Install the dependencies and start the local server.

```sh
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m flask --app app run --host 127.0.0.1 --port 8000
```

Open [Verify](http://127.0.0.1:8000/?tab=verify) or [Register](http://127.0.0.1:8000/?tab=register). An empty cache is fine for the first registration. The existing `python app.py` entry point runs Flask in debug mode on all network interfaces. Keep the demo local.

## How matching works

| Check | What the app does | How to read the result |
| --- | --- | --- |
| QR code | Looks for the decoded text in the local index. | A match selects the record whose face must match. Unreadable or unfamiliar codes leave the full face index available. |
| Face | Compares a 128-value face encoding using Euclidean distance. The maximum accepted distance is 0.5. | A face match is required. The displayed similarity score is `(1 − distance) × 100`. |
| Text | Uses Tesseract with `eng+hin` and Python's `SequenceMatcher` to compare extracted text. | The score is informational. **Unavailable** means there was no text comparison. Missing words are stored tokens absent from the upload. |

A matching QR code with a different face fails verification. When there is no QR match, a close enough face can still return a record. The result identifies the stored file by name. The screenshots show the same fictional image registered and verified in an isolated test.

## Prepare a dataset

The web interface can register cards individually. Use the following workflow when generating a batch.

1. Put fictional portraits in `datagen/sorted/male/` or `datagen/sorted/female/`. Alternatively, place source portraits in `datagen/face/` and run `python gender_sort_cpu.py` inside `datagen/` with your own `gender_model.h5`. The optional sorter uses TensorFlow. The model and portraits are excluded from Git.
2. Run the generator for each populated folder. Both generators write PNG files to `datagen/dataset/`. They use the bundled name lists, card background and Devanagari font. The English text uses Arial.
3. Run `preprocess.py` from the project root **before moving the images**. It currently scans `datagen/dataset/`. Once indexing finishes, move the generated cards into the root `dataset/` folder and keep the filenames unchanged.
4. Restart Flask so it loads the updated index.

```sh
cd datagen
python face_generator_male.py
python face_generator_female.py
cd ..
python preprocess.py
```

> **Preprocessing replaces the index.** Back up an existing `cache/` first. Include every card you want to keep indexed in the input batch, including previous web registrations. If the generated files have already moved, check the input directory before running the script. An empty input can replace the cache with an empty index.

## Project layout and storage

| Path | Purpose |
| --- | --- |
| `app.py` | Flask routes for the interface, registration and verification |
| `templates/`, `static/` | Responsive HTML, local CSS, JavaScript, icons, illustration and [DM Sans](static/DM-Sans-LICENSE.txt). No frontend build step is needed. |
| [`images/`](images/README.md) | Desktop screenshot, four-screen showcase, illustration credits and capture notes |
| `utils.py` | Face comparison, OCR, QR decoding and cache access |
| `datagen/`, `preprocess.py` | Optional synthetic card generation and batch indexing |
| `dataset/` | Generated cards after the move and original images saved during registration |
| `cache/aadhar_db.json` | OCR and QR text keyed by filename |
| `cache/aadhar_faces.npy`, `cache/aadhar_ids.npy` | Face vectors and their corresponding filenames |

Verification uses a temporary file that the server removes after processing. Registration keeps the original image and extracted data on disk. The app has no user accounts or access controls. Keep the dataset and cache private and out of version control.

## HTTP interface

Both upload endpoints accept a multipart form with one image under the field `file`.

| Request | Response |
| --- | --- |
| `GET /` | Web interface with an optional `?tab=verify` or `?tab=register` query |
| `POST /register` | On success, returns `success`, `filename` and `record_count`. Duplicate QR codes, missing faces and filename conflicts are rejected. |
| `POST /verify` | Returns `match_found`, `aadhar_id` (the stored filename), `face_detected`, face and text scores, `qr_match` and `mismatched_fields`. A QR match with a failed face check returns HTTP 400 with the comparison details. |

## Tests

Run `python -m unittest -v test_app` from the project root. The tests use fictional records to cover face and QR disagreements, missing portraits, face-only matching, OCR results, duplicate filenames and OpenCV QR decoding. They do not register cards in your dataset.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| No match found | Confirm the card is indexed and restart Flask after rebuilding the cache. |
| No face detected | Try an upright, uncropped image with a clear portrait and no glare. |
| Text similarity is unavailable | Confirm Tesseract can read both languages and that the indexed record contains OCR text. |
| File name already in use | Verify an existing card, or give a different card a unique filename. |

Developed by the Aadhaar Verification team.
