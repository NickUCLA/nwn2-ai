import json
import time
from statistics import mean

import cv2
import pytesseract

from ocr.capture import ScreenCapture
from ocr.preprocess import to_gray
from parser.parser import parse_messages
from parser.history import ChatHistory
from ai.local_ai import CharacterResponder


def load_settings(path="config/settings.json"):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def strip_ocr_lines(img_bgr, crop, strip_height, gap, threshold_value):
    x = int(crop["left"])
    y = int(crop["top"])
    w = int(crop["width"])
    h = int(crop["height"])

    cropped = img_bgr[y:y + h, x:x + w]
    gray = to_gray(cropped)

    results = []
    y_pos = 0
    strip_index = 0

    while y_pos < gray.shape[0]:
        y2 = min(gray.shape[0], y_pos + strip_height)
        strip = gray[y_pos:y2, :]

        up2 = cv2.resize(strip, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        up2 = cv2.convertScaleAbs(up2, alpha=2.0, beta=0)
        _, thresh = cv2.threshold(up2, threshold_value, 255, cv2.THRESH_BINARY)

        data = pytesseract.image_to_data(
            thresh,
            output_type=pytesseract.Output.DICT,
            config="--psm 7"
        )

        words = []
        confs = []

        for text, conf in zip(data.get("text", []), data.get("conf", [])):
            text = (text or "").strip()

            try:
                conf = float(conf)
            except:
                continue

            if text and conf >= 0:
                words.append(text)
                confs.append(conf)

        line_text = " ".join(words).strip()
        avg_conf = mean(confs) if confs else -1

        if line_text:
            results.append({
                "text": line_text,
                "avg_conf": avg_conf,
                "strip_index": strip_index,
                "y1": y_pos,
                "y2": y2
            })

        y_pos = y2 + gap
        strip_index += 1

    return results


def main():
    settings = load_settings()

    pytesseract.pytesseract.tesseract_cmd = settings["tesseract_path"]

    capture = ScreenCapture()
    history = ChatHistory()
    responder = CharacterResponder(
        enabled=settings.get("ai", {}).get("enabled", False),
        character_name=settings.get("ai", {}).get("character_name", "Character"),
        model_path=settings.get("ai", {}).get("model_path")
    )

    last_frame = None
    last_change_time = time.time()

    print("NWN2 bottom-strip OCR listener running...")
    print("Press Ctrl+C to stop.\n")

    try:
        while True:
            raw_img, img_bgr = capture.grab_bgr()
            gray = to_gray(img_bgr)

            if last_frame is None:
                last_frame = gray
                time.sleep(settings["loop_sleep"])
                continue

            diff = cv2.absdiff(gray, last_frame).mean()
            last_frame = gray

            if settings.get("debug_print_change", False):
                print("DIFF:", diff)

            if diff > settings["diff_threshold"]:
                last_change_time = time.time()

            stable_for = time.time() - last_change_time

            if stable_for >= settings["stable_seconds"]:
                strips = strip_ocr_lines(
                    img_bgr=img_bgr,
                    crop=settings["chat_crop"],
                    strip_height=settings["strip_height"],
                    gap=settings["strip_gap"],
                    threshold_value=settings["threshold_value"]
                )

                lines = [s["text"] for s in strips if s["text"]]

                if settings.get("debug_print_lines", False) and lines:
                    print("LINES:", lines)

                if lines:
                    raw_text = "\n".join(lines)

                    messages = parse_messages(
                        raw_text,
                        img_bgr,
                        capture.monitor["height"]
                    )

                    new_messages = history.filter_new(messages)

                    if new_messages:
                        print("\n--- NEW CHAT EVENTS ---")
                        print(json.dumps(new_messages, indent=2, ensure_ascii=False))

                        for msg in new_messages:
                            if msg.get("type") == "CHAT" and msg.get("speaker") and responder.enabled:
                                reply = responder.generate_reply(msg.get("speaker"), msg.get("message"))
                                msg["ai_reply"] = reply
                                print(f"[AI] {reply}")

                last_change_time = time.time()

            time.sleep(settings["loop_sleep"])

    except KeyboardInterrupt:
        print("Stopped by user.")


if __name__ == "__main__":
    main()