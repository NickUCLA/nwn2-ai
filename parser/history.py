from datetime import datetime
from rapidfuzz import fuzz


class ChatHistory:
    def __init__(self, duplicate_threshold=92, max_entries=500, recent_window=50):
        self.entries = []
        self.duplicate_threshold = duplicate_threshold
        self.max_entries = max_entries
        self.recent_window = recent_window

    def _clean(self, text):
        if not text:
            return ""
        return " ".join(text.split()).strip()

    def _similarity(self, a, b):
        return fuzz.ratio(a, b)

    def _quality_score(self, msg):
        text = self._clean(msg.get("raw") or msg.get("message") or "")
        conf = msg.get("confidence")
        score = len(text)

        if conf is not None:
            try:
                score += float(conf)
            except:
                pass

        score += min(len(text.split()), 12) * 2
        return score

    def _trim(self):
        if len(self.entries) > self.max_entries:
            self.entries = self.entries[-self.max_entries:]

    def add(self, message):
        msg = dict(message)
        raw = self._clean(msg.get("raw") or msg.get("message") or "")
        if not raw:
            return False

        msg["raw"] = raw
        msg["captured_at"] = msg.get("captured_at") or datetime.now().isoformat(timespec="seconds")
        self.entries.append(msg)
        self._trim()
        return True

    def filter_new(self, messages):
        new_messages = []

        for msg in messages:
            msg = dict(msg)
            raw = self._clean(msg.get("raw") or msg.get("message") or "")
            if not raw:
                continue
            msg["raw"] = raw

            recent = self.entries[-self.recent_window:]
            matched_index = None

            for idx in range(len(recent) - 1, -1, -1):
                old = recent[idx]
                old_raw = self._clean(old.get("raw") or old.get("message") or "")
                if not old_raw:
                    continue

                old_type = (old.get("type") or "").upper()
                new_type = (msg.get("type") or "").upper()

                if old_type != new_type:
                    continue

                if self._similarity(old_raw, raw) >= self.duplicate_threshold:
                    matched_index = len(self.entries) - len(recent) + idx
                    break

            if matched_index is None:
                msg["captured_at"] = datetime.now().isoformat(timespec="seconds")
                self.entries.append(msg)
                new_messages.append(msg)
                self._trim()
                continue

            old_msg = self.entries[matched_index]
            if self._quality_score(msg) > self._quality_score(old_msg):
                msg["captured_at"] = old_msg.get("captured_at") or datetime.now().isoformat(timespec="seconds")
                self.entries[matched_index] = msg
                new_messages.append(msg)

        self._trim()
        return new_messages