import cv2
import numpy as np


def to_bgr(img):
    if len(img.shape) == 3 and img.shape[-1] == 4:
        return cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    return img


def to_gray(img_bgr):
    return cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)


def frame_diff(a, b):
    return float(np.mean(cv2.absdiff(a, b)))


def crop_chat(img_bgr, crop=None):
    if crop is None:
        return img_bgr

    x = int(crop.get("left", 0))
    y = int(crop.get("top", 0))
    w = int(crop.get("width", img_bgr.shape[1] - x))
    h = int(crop.get("height", img_bgr.shape[0] - y))

    x2 = max(0, min(img_bgr.shape[1], x + w))
    y2 = max(0, min(img_bgr.shape[0], y + h))
    x = max(0, min(img_bgr.shape[1], x))
    y = max(0, min(img_bgr.shape[0], y))

    if x2 <= x or y2 <= y:
        return img_bgr

    return img_bgr[y:y2, x:x2]


def preprocess_variants(img_bgr, crop=None):
    img_bgr = crop_chat(img_bgr, crop)
    gray = to_gray(img_bgr)

    up2 = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    blur = cv2.GaussianBlur(up2, (3, 3), 0)

    sharp_kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
    sharp = cv2.filter2D(up2, -1, sharp_kernel)

    variants = {
        "gray": gray,
        "up2": up2,
        "blur_up2": blur,
        "sharp": sharp
    }

    for name, img in list(variants.items()):
        variants[f"{name}_otsu"] = cv2.threshold(
            img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )[1]
        variants[f"{name}_adapt"] = cv2.adaptiveThreshold(
            img, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11
        )
        variants[f"{name}_adapt_inv"] = cv2.adaptiveThreshold(
            img, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 11
        )

    return variants