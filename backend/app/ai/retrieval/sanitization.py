import re
import unicodedata

from app.ai.privacy.pii import mask_for_contribution

# Remove links before masking numbers inside URLs. Reserve citation labels for the server.
LINK = re.compile(r"(?i)(?:https?://|www\.)\S+|(?:[\w-]+\.)+[a-z]{2,}(?:[/?#]\S*)?")
NUMBER = re.compile(r"\+?\d(?:[\s()./-]*\d){5,}")
LABEL = re.compile(r"\[(?:[ECKW]\d+\s*,?\s*)+\]", re.I)


def clean(text: str, *, reply: bool = False) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Cf")
    text = re.sub(r"\S+@\S+", "[email]", text)
    text = re.sub(r"(?i)\b(otp|mật khẩu|password|pin)\s*[:=]\s*\S+", r"\1 [ẩn]", text)
    text = LINK.sub("[link]", text)
    text = NUMBER.sub("[số]", text)
    if not reply:
        text = LABEL.sub("", text)
    return mask_for_contribution(text.replace("<", "‹").replace(">", "›")).text.strip()
