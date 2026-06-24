import re
import numpy as np

EMOTE_WORDS = {
    "nods", "nod", "yawns", "yawn", "smiles", "smile", "grins", "grin",
    "laughs", "laugh", "sighs", "sigh", "shrugs", "shrug", "waves", "wave",
    "bows", "bow", "kneels", "kneel", "sits", "sit", "stands", "stand",
    "leans", "lean", "points", "point", "frowns", "frown", "chuckles", "chuckle"
}


def get_line_crop(img_bgr, bbox):
    if bbox is None or img_bgr is None:
        return None

    try:
        xs = [int(p[0]) for p in bbox]
        ys = [int(p[1]) for p in bbox]
    except Exception:
        return None

    x1 = max(0, min(xs) - 4)
    x2 = min(img_bgr.shape[1], max(xs) + 4)
    y1 = max(0, min(ys) - 4)
    y2 = min(img_bgr.shape[0], max(ys) + 4)

    if x2 <= x1 or y2 <= y1:
        return None

    return img_bgr[y1:y2, x1:x2]


def classify_line(line, img_or_crop, bbox=None):
    clean = (line or "").strip()
    lower = clean.lower()

    if not clean:
        return "CHAT"

    if "has joined as a player" in lower or "has left as a player" in lower:
        return "SYSTEM"

    if lower.startswith("[server]") or lower.startswith("[server]:"):
        return "SERVER"

    if lower.startswith("player joins:"):
        return "JOIN"

    if lower.startswith("player leaves:"):
        return "LEAVE"

    if "is already in the party" in lower:
        return "PARTY"

    if lower.startswith("nvidia minimap display workaround:"):
        return "SYSTEM"

    if lower.startswith("exited dialog."):
        return "SYSTEM"

    if lower.startswith("in this place,"):
        return "SYSTEM"

    if "[dialog]" in lower:
        return "DIALOG"

    if "<c=#" in lower:
        return "OOC"

    if ":" in clean:
        speaker, message = clean.split(":", 1)
        speaker = speaker.strip()
        message = message.strip()

        if len(speaker) >= 3 and message:
            bad_speakers = {"world", "gate", "location"}
            if speaker.lower() not in bad_speakers:
                return "CHAT"

    crop = get_line_crop(img_or_crop, bbox) if bbox is not None else img_or_crop
    if crop is None or getattr(crop, "size", 0) == 0:
        return "CHAT"

    if len(crop.shape) == 2:
        crop_rgb = np.stack([crop, crop, crop], axis=-1)
    else:
        crop_rgb = crop[:, :, :3]

    avg_color = np.mean(crop_rgb.reshape(-1, 3), axis=0)
    b, g, r = avg_color

    if b > r + 20 and b > g:
        return "EMOTE"

    if g > r + 25 and g > b + 10:
        return "GREEN"

    if r > 120 and g > 70 and b < 130:
        return "SERVER"

    return "CHAT"