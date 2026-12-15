"""Giọng nói → lõi: chuẩn hoá mã đơn từ transcript (Ngày 26)."""
from __future__ import annotations

import re

WORD2DIGIT = {"không": "0", "linh": "0", "một": "1", "mốt": "1", "hai": "2", "ba": "3", "bốn": "4",
              "tư": "4", "năm": "5", "lăm": "5", "sáu": "6", "bảy": "7", "bẩy": "7", "tám": "8", "chín": "9"}
FILLERS = {"à", "ừ", "ờ", "thì", "là", "số"}   # từ đệm; "không" là chữ số 0, KHÔNG phải từ đệm
_WRITTEN = re.compile(r"\b(dh)[\s\-]?(\d{3})\b", re.I)
_SPOKEN = re.compile(r"đê\s+hát", re.I)
_TOKEN = re.compile(r"[^\s,.!?…]+")


def _spoken_mentions(transcript: str) -> list[tuple[int, str, str]]:
    """Mọi mã đọc bằng lời ĐỦ 3 chữ số: (vị trí, mã, bằng chứng). Mã đọc dở bị bỏ."""
    found = []
    for m in _SPOKEN.finditer(transcript):
        digits: list[str] = []
        end = m.end()
        for tok in _TOKEN.finditer(transcript, m.end()):
            word = tok.group(0).lower()
            if word in WORD2DIGIT:
                digits.append(WORD2DIGIT[word])
                end = tok.end()
                if len(digits) == 3:
                    break
            elif word in FILLERS:
                continue
            else:
                break
        if len(digits) == 3:
            found.append((m.start(), "DH-" + "".join(digits), transcript[m.start():end]))
    return found


def parse(transcript: str) -> dict:
    """Trả slot theo hợp đồng giong_noi (docs/CONTRACTS.md).

    Khách tự sửa mã trong cùng cuộc gọi thì mã nói SAU CÙNG là mã thật.
    Không đủ 3 chữ số thì không đoán: order_id = None, ask_back = True.
    """
    out = {"order_id": None, "confidence": 0.0, "evidence": "", "ask_back": True}
    mentions = [(m.start(), f"DH-{m.group(2)}", m.group(0), 0.95) for m in _WRITTEN.finditer(transcript)]
    mentions += [(pos, oid, ev, 0.8) for pos, oid, ev in _spoken_mentions(transcript)]
    if mentions:
        _, oid, ev, conf = max(mentions, key=lambda x: x[0])
        out.update(order_id=oid, confidence=conf, evidence=ev, ask_back=False)
    return out
