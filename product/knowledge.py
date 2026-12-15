"""Tri thức → lõi: tra điều khoản còn hiệu lực ở ngày giao (Ngày 17)."""
from __future__ import annotations


def lookup(policies: list[dict], day: str | None) -> dict:
    """Trả điều khoản theo hợp đồng tri_thuc (docs/CONTRACTS.md)."""
    if not day:
        return {"policy_id": None, "abstain": True, "reason": "thiếu ngày giao"}
    # Chỉ policy_db là nguồn sự thật; "có hiệu lực" cần CẢ HAI mốc: valid_from ≤ ngày ≤ valid_to
    # (valid_to = None là chưa hết hạn). Không phụ thuộc thứ tự danh sách.
    in_force = [p for p in policies
                if p.get("source") == "policy_db" and p.get("valid_from") and p["valid_from"] <= day
                and (p.get("valid_to") is None or day <= p["valid_to"])]
    if not in_force:
        return {"policy_id": None, "abstain": True, "reason": "không có điều khoản hiệu lực"}
    best = max(in_force, key=lambda p: p["valid_from"])      # chồng lấn thì lấy bản mới nhất
    return {**best, "abstain": False}
