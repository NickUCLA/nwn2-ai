import json
import time
from pathlib import Path
from datetime import datetime

import cv2


def ensure_dir(path="output/debug"):
    Path(path).mkdir(parents=True, exist_ok=True)
    return Path(path)


def timestamp():
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def save_image(path, image):
    return cv2.imwrite(str(path), image)


def save_debug_images(
    raw_img,
    img_bgr,
    ocr_img=None,
    meta=None,
    prefix="nwn2_chat",
    out_dir="output/debug",
    every_n=1,
):
    if every_n and every_n > 1:
        save_debug_images.counter = getattr(save_debug_images, "counter", 0) + 1
        if save_debug_images.counter % every_n != 0:
            return {}

    out_path = ensure_dir(out_dir)
    stamp = timestamp()

    files = {
        "raw": out_path / f"{prefix}_{stamp}_raw.png",
        "bgr": out_path / f"{prefix}_{stamp}_bgr.png",
    }

    save_image(files["raw"], raw_img)
    save_image(files["bgr"], img_bgr)

    if ocr_img is not None:
        files["ocr"] = out_path / f"{prefix}_{stamp}_ocr.png"
        save_image(files["ocr"], ocr_img)

    if meta is not None:
        files["meta"] = out_path / f"{prefix}_{stamp}.json"
        with open(files["meta"], "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2, ensure_ascii=False)

    return {k: str(v) for k, v in files.items()}