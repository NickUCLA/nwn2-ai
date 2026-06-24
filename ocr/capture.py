import json
import mss
import numpy as np
import cv2


def load_monitor(path="config/monitor.json"):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_chat_crop(path="config/chat_crop.json"):
    try:
        with open(path, "r", encoding="utf-8") as f:
            crop = json.load(f)
        if all(k in crop for k in ("left", "top", "width", "height")):
            return crop
    except:
        pass
    return None


class ScreenCapture:
    def __init__(self):
        self.sct = mss.mss()
        self.monitor = load_monitor()
        self.chat_crop = load_chat_crop()

    def grab(self):
        region = self.chat_crop if self.chat_crop else self.monitor
        return np.array(self.sct.grab(region))

    def grab_full(self):
        return np.array(self.sct.grab(self.monitor))

    def grab_bgr(self):
        raw = self.grab()
        bgr = cv2.cvtColor(raw, cv2.COLOR_BGRA2BGR)
        return raw, bgr

    def grab_full_bgr(self):
        raw = self.grab_full()
        bgr = cv2.cvtColor(raw, cv2.COLOR_BGRA2BGR)
        return raw, bgr