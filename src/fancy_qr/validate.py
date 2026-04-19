from __future__ import annotations

import cv2
import numpy as np
from PIL import Image


def decode_payload(image: Image.Image) -> str | None:
    detector = cv2.QRCodeDetector()
    data = np.array(image.convert("L"))
    decoded, _, _ = detector.detectAndDecode(data)
    return decoded or None
