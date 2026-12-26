"""Upload endpoint checks with an in-memory index and fictional card data."""

import io
import unittest
from unittest.mock import patch

import numpy as np
import qrcode
from werkzeug.test import Client

import app
import utils


class CardTests(unittest.TestCase):
    def setUp(self):
        self.client = Client(app.app)
        index = patch.multiple(
            app,
            db={"one.png": {"qr": "one", "ocr": "Example card"}, "two.png": {"qr": "two"}},
            ids=np.array(["one.png", "two.png"]),
            faces=np.array([np.zeros(128), np.ones(128)]),
        )
        index.start()
        self.addCleanup(index.stop)

    def verify(self, encoding, qr, text=""):
        with (
            patch.object(app, "extract_face_encoding", return_value=encoding),
            patch.object(app, "extract_qr_data", return_value=qr),
            patch.object(app, "extract_text_ocr", return_value=text),
        ):
            return self.client.post("/verify", data={"file": (io.BytesIO(b"sample"), "test.png")})

    def test_qr_and_face_must_belong_to_same_record(self):
        response = self.verify(np.ones(128), "one", "Example card")
        self.assertEqual(response.status_code, 400)
        self.assertTrue(response.json["qr_match"])
        self.assertEqual(response.json["error"], "Face does not match")

    def test_no_face_is_distinct_from_a_different_face(self):
        response = self.verify(None, "one")
        self.assertFalse(response.json["face_detected"])
        self.assertTrue(response.json["qr_match"])

    def test_face_fallback_and_unavailable_ocr(self):
        result = self.verify(np.zeros(128), None).json
        self.assertTrue(result["match_found"])
        self.assertEqual(result["aadhar_id"], "one.png")
        self.assertFalse(result["qr_match"])
        self.assertIsNone(result["ocr_match_percent"])

    def test_comparable_text_reports_missing_words(self):
        result = self.verify(np.zeros(128), "one", "Example").json
        self.assertEqual(result["mismatched_fields"], ["card"])
        self.assertGreater(result["ocr_match_percent"], 0)

    def test_duplicate_name_is_rejected_before_writing(self):
        response = self.client.post("/register", data={"file": (io.BytesIO(b"sample"), "one.png")})
        self.assertEqual(response.status_code, 409)
        self.assertIn("already in use", response.json["error"])

    def test_qr_reader_without_zbar(self):
        with patch.object(utils, "decode", None):
            self.assertEqual(utils.decode_qr(qrcode.make("example").convert("RGB")), "example")
