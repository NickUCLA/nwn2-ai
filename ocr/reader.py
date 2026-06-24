import json
import pytesseract
from pytesseract import Output

def load_settings(path="config/settings.json"):
    with open(path, "r") as f:
        return json.load(f)

class OCRReader:
    def __init__(self):
        self.settings = load_settings()
        pytesseract.pytesseract.tesseract_cmd = self.settings["tesseract_path"]

    def read(self, image, psm=6):
        return pytesseract.image_to_string(image, config=f"--psm {psm}")

    def read_data(self, image, psm=6):
        return pytesseract.image_to_data(
            image,
            output_type=Output.DICT,
            config=f"--psm {psm}"
        )