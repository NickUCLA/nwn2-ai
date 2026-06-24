import re
import time
from parser.classifier import classify_line
from parser.fuzzy import normalize_text


BAD_SPEAKERS = {
    "world",
    "gate",
    "location",
    "server",
    "player",
    "gond",
    "enter world",
}

JOIN_RE = re.compile(r"^(?P<name>.+?)\s+has joined as a player\.?$", re.IGNORECASE)
LEAVE_RE = re.compile(r"^(?P<name>.+?)\s+has left as a player\.?$", re.IGNORECASE)
SPEAKER_RE = re.compile(r"^(?P<speaker>[A-Za-z][A-Za-z0-9_' .-]{1,60}):\s*(?P<message>.+)$")
SERVER_RE = re.compile(r"^\[Server\]:?\s*(?P<message>.+)$", re.IGNORECASE)


def clean_ocr_line(line):
    line = (line or "").strip()
    line = line.replace("/'", "//")
    line = line.replace("|/", "//")
    line = line.replace(" l/", "//")
    line = line.replace("—", "-")
    line = re.sub(r"\s+", " ", line).strip()
    return line


def _is_fragment(line):
    lower = line.lower().strip()

    if not line:
        return True

    if len(line) < 6:
        return True

    if line in {"[Server]", "[Server]:", "World:", "Gate:", "location:", "Clark: |", "Clark: //", "Clark:"}:
        return True

    if lower in {"[server]", "[server]:", "world:", "gate:", "location:"}:
        return True

    if line.strip() in {"|", "//", "/"}:
        return True

    if len(line.split()) == 1 and ":" not in line:
        return True

    return False


def looks_like_chat_line(line):
    lower = line.lower().strip()

    if _is_fragment(line):
        return False

    if "welcome back to baldur" in lower:
        return False

    if lower.startswith("[server]") or lower.startswith("[server]:"):
        return True

    if lower.startswith("player joins:") or lower.startswith("player leaves:"):
        return True

    if JOIN_RE.match(line):
        return True

    if LEAVE_RE.match(line):
        return True

    if "is already in the party" in lower:
        return True

    if lower.startswith("nvidia minimap display workaround:"):
        return True

    if lower.startswith("exited dialog."):
        return True

    if lower.startswith("in this place,"):
        return True

    if "[dialog]" in lower:
        return True

    if "<c=#" in lower:
        return True

    if ":" in line:
        m = SPEAKER_RE.match(line)
        if not m:
            return False

        speaker = m.group("speaker").strip()
        message = m.group("message").strip()

        if speaker.lower() in BAD_SPEAKERS:
            return False

        if len(speaker) < 3:
            return False

        if len(message) < 2:
            return False

        if message in {"|", "//", "/"}:
            return False

        if speaker.count(" ") > 4:
            return False

        return True

    return False


def classify_message(raw):
    lower = raw.lower().strip()

    if lower.startswith("[server]:") or lower.startswith("[server]"):
        return "SERVER"

    if lower.startswith("player joins:") or JOIN_RE.match(raw):
        return "JOIN"

    if lower.startswith("player leaves:") or LEAVE_RE.match(raw):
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

    if ":" in raw:
        m = SPEAKER_RE.match(raw)
        if m:
            speaker = m.group("speaker").strip()
            message = m.group("message").strip()
            if speaker.lower() not in BAD_SPEAKERS and len(message) >= 2 and message not in {"|", "//", "/"}:
                return "CHAT"

    return "CHAT"


def split_speaker_message(line):
    raw = clean_ocr_line(line)
    lower = raw.lower().strip()

    server_match = SERVER_RE.match(raw)
    if server_match:
        msg = server_match.group("message").strip()
        if not msg:
            return None, raw.strip()
        return None, f"[Server]: {msg}"

    if lower.startswith("[server]"):
        return None, raw.strip()

    if lower.startswith("player joins:"):
        msg = raw[len("player joins:"):].strip()
        return None, msg if msg else raw.strip()

    if lower.startswith("player leaves:"):
        msg = raw[len("player leaves:"):].strip()
        return None, msg if msg else raw.strip()

    join_match = JOIN_RE.match(raw)
    if join_match:
        return None, f"{join_match.group('name').strip()} has joined as a player."

    leave_match = LEAVE_RE.match(raw)
    if leave_match:
        return None, f"{leave_match.group('name').strip()} has left as a player."

    if " is already in the party" in lower:
        return None, raw.strip()

    if lower.startswith("nvidia minimap display workaround:"):
        msg = raw[len("nvidia minimap display workaround:"):].strip()
        return None, msg if msg else raw.strip()

    if lower.startswith("exited dialog."):
        return None, raw.strip()

    if lower.startswith("in this place,"):
        return None, raw.strip()

    m = SPEAKER_RE.match(raw)
    if m:
        speaker = m.group("speaker").strip()
        message = m.group("message").strip()

        if speaker.lower() in BAD_SPEAKERS:
            return None, raw.strip()

        if len(speaker) < 3:
            return None, raw.strip()

        if len(message) < 2:
            return None, raw.strip()

        if message in {"|", "//", "/"}:
            return None, raw.strip()

        if speaker.count(" ") > 4:
            return None, raw.strip()

        return speaker, message

    return None, raw.strip()


def split_ocr_blob(raw_text):
    text = clean_ocr_line(raw_text)
    if not text:
        return []

    text = text.replace("\r", " ")
    text = re.sub(r"\s+", " ", text).strip()

    patterns = [
        r"(?=\[Server\]:)",
        r"(?=\[Server\]\s)",
        r"(?=Player joins:)",
        r"(?=Player leaves:)",
        r"(?=\b[\w' .-]{3,}\s+has joined as a player\.?)",
        r"(?=\b[\w' .-]{3,}\s+has left as a player\.?)",
        r"(?=\b[\w' .-]{3,}\s+is already in the party\b)",
        r"(?=\bNVIDIA minimap display workaround:)",
        r"(?=\bExited dialog\.)",
        r"(?=\bIn this place,)",
        r"(?=\b[\w' .-]{3,}:\s+)",
    ]

    parts = [text]
    for pat in patterns:
        new_parts = []
        for chunk in parts:
            new_parts.extend(re.split(pat, chunk))
        parts = new_parts

    return [p.strip() for p in parts if p and p.strip()]


def parse_messages(raw_text, img_bgr=None, monitor_height=None):
    segments = split_ocr_blob(raw_text)
    messages = []

    for seg in segments:
        raw = clean_ocr_line(seg)

        if not looks_like_chat_line(raw):
            continue

        msg_type = classify_message(raw)
        speaker, message = split_speaker_message(raw)

        messages.append({
            "type": msg_type,
            "speaker": speaker,
            "message": message,
            "raw": raw,
            "timestamp": time.time()
        })

    return messages


def parse_ocr_lines(ocr_lines, img_bgr):
    messages = []

    for item in ocr_lines:
        raw = clean_ocr_line(item.get("text", ""))

        if not looks_like_chat_line(raw):
            continue

        msg_type = classify_message(raw)
        speaker, message = split_speaker_message(raw)

        messages.append({
            "type": msg_type,
            "speaker": speaker,
            "message": message,
            "raw": raw,
            "confidence": round(float(item.get("confidence", 0.0)), 3),
            "timestamp": time.time()
        })

    return messages