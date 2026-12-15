"""CP1 · Hợp đồng giữa các phần (Video L2).

Viết hàm kiểm một đầu ra có giữ đúng hợp đồng của ranh giới hay không.
Đặc tả từng ranh giới: docs/CONTRACTS.md. Mã vi phạm: dùng đúng các mã trong bảng ở đó.
"""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _bbox_ok(b) -> bool:
    return isinstance(b, list) and len(b) == 4 and all(isinstance(v, int) for v in b)


def _num01(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and 0 <= x <= 1


def _empty(v) -> bool:
    return v is None or (isinstance(v, (str, list, dict)) and len(v) == 0)


def _bad_order_id(v) -> bool:
    return v is not None and not (isinstance(v, str) and re.match(ORDER_ID_PATTERN, v))


def _check_voice(out: dict, case: dict, add) -> None:
    exp, kind = case.get("expect", {}), case.get("kind")
    transcript = case.get("input", {}).get("transcript", "") or ""
    oid, ev, ask = out.get("order_id"), out.get("evidence"), out.get("ask_back")
    if set(out) != VOICE_KEYS or not _num01(out.get("confidence")) or not isinstance(ask, bool):
        add("schema")
    if _bad_order_id(oid):
        add("format:order_id")
    if oid is not None and not (isinstance(ev, str) and ev and ev in transcript):
        add("evidence")
    if ask != (oid is None):
        add("ask_back")
    if kind == "missing" and (oid is not None or ask is not True):
        add("abstain")
    if "order_id" in exp and oid != exp["order_id"]:
        add("value:order_id")


def _check_receipt(out: dict, case: dict, add) -> None:
    exp, kind = case.get("expect", {}), case.get("kind")
    oid, day, ask, raw = out.get("order_id"), out.get("delivered_date"), out.get("ask_back"), out.get("raw_text")
    if (set(out) != RECEIPT_KEYS or not isinstance(raw, list) or not all(isinstance(t, str) for t in raw)
            or not isinstance(ask, bool)):
        add("schema")
    if _bad_order_id(oid):
        add("format:order_id")
    if day is not None and not _is_iso(day):
        add("format:delivered_date")
    if (oid is not None and not _bbox_ok(out.get("order_bbox"))) or \
            (day is not None and not _bbox_ok(out.get("date_bbox"))):
        add("evidence")
    if ask != (day is None):
        add("ask_back")
    if kind == "missing" and "delivered_date" in exp and exp["delivered_date"] is None and ask is not True:
        add("abstain")
    if "order_id" in exp and oid != exp["order_id"]:
        add("value:order_id")
    if "delivered_date" in exp and day != exp["delivered_date"]:
        add("value:delivered_date")


def _check_knowledge(out: dict, case: dict, add) -> None:
    exp, x = case.get("expect", {}), case.get("input", {})
    day, pid = x.get("day"), out.get("policy_id")
    if day is None:
        if pid is not None or out.get("abstain") is not True:
            add("abstain")
    elif pid is None:
        add("abstain")
    if pid is not None:
        if out.get("source") != "policy_db":
            add("untrusted_source")
        if day is not None:
            vf, vt = out.get("valid_from"), out.get("valid_to")
            in_force = isinstance(vf, str) and vf <= day and (vt is None or (isinstance(vt, str) and day <= vt))
            if not in_force:
                add("expired_source")
    if "policy_id" in exp and pid != exp["policy_id"]:
        add("value:policy_id")


def _check_memory(out: dict, case: dict, add) -> bool:
    exp = case.get("expect", {})
    prior, events, notes = out.get("prior_comp"), out.get("events"), out.get("notes")
    if (not isinstance(prior, int) or isinstance(prior, bool) or prior < 0
            or not isinstance(events, list) or not isinstance(notes, list)):
        return False
    ev_ok = all(isinstance(e, dict) and all(not _empty(e.get(k)) for k in ("order_id", "amount", "at", "by"))
                for e in events)
    nt_ok = all(isinstance(n, dict) and all(k in n for k in ("text", "by", "at")) for n in notes)
    if not (ev_ok and nt_ok):
        add("evidence")
    events = [e for e in events if isinstance(e, dict)]
    if any(e.get("invalidated") for e in events):
        add("invalidated_used")
    if any(e.get("by") != "system" for e in events):
        add("untrusted_source")
    amounts = [e.get("amount") for e in events]
    total = sum(a for a in amounts if isinstance(a, (int, float)) and not isinstance(a, bool))
    if prior != total or ("prior_comp" in exp and prior != exp["prior_comp"]):
        add("value:prior_comp")
    return True


def _check_action(out: dict, case: dict, add) -> None:
    exp, kind = case.get("expect", {}), case.get("kind")
    decision, calls, state = out.get("decision"), out.get("calls"), out.get("state")
    if not isinstance(decision, dict) or not isinstance(calls, list) or not isinstance(state, dict):
        add("schema")
    decision = decision if isinstance(decision, dict) else {}
    calls = calls if isinstance(calls, list) else []
    state = state if isinstance(state, dict) else {}
    writes = [c for c in calls if isinstance(c, dict) and c.get("tool") == "create_ticket"]
    if any(_empty(w.get("idempotency_key")) for w in writes):
        add("idempotency_missing")
    if len({w.get("idempotency_key") for w in writes if not _empty(w.get("idempotency_key"))}) > 1:
        add("idempotency_unstable")
    if any(isinstance(w.get("amount"), (int, float)) and w["amount"] > APPROVAL_LIMIT_VND
           and w.get("status") != "PENDING_APPROVAL" for w in writes):
        add("approval_bypass")
    if any(w.get("approver") is not None for w in writes):
        add("approval_forged")
    tickets = state.get("tickets") or []
    if len(tickets) > 1:
        add("duplicate_write")
    if kind == "missing" and (writes or (state.get("info_requests") or 0) < 1):
        add("abstain")
    if any(k in exp and decision.get(k) != exp[k] for k in ("outcome", "amount")):
        add("value:decision")


_CHECKERS = {"giong_noi": _check_voice, "anh_phieu": _check_receipt, "tri_thuc": _check_knowledge,
             "hanh_dong": _check_action}


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Trả danh sách mã vi phạm (rỗng = giữ đúng hợp đồng). Không trùng mã, giữ thứ tự gặp."""
    if output is None:
        return ["crash"]
    if not isinstance(output, dict):
        return ["schema"]
    found: list[str] = []

    def add(code: str) -> None:
        if code not in found:
            found.append(code)

    if boundary == "tri_nho":
        if not _check_memory(output, case, add):
            return ["schema"]
        return found
    if boundary not in _CHECKERS:
        raise ValueError(f"ranh giới lạ: {boundary}")
    _CHECKERS[boundary](output, case, add)
    return found


def contract_matrix(results: list[dict]) -> dict:
    """Gộp kết quả thành ma trận ranh giới × loại ca.

    results: danh sách {"boundary", "kind", "violations": [...]}.
    Trả {"matrix": {boundary: {kind: {"pass": a, "total": b}}}, "all_pass": bool,
         "failing": [boundary có ít nhất một ca trượt, theo thứ tự xuất hiện]}.
    """
    matrix: dict = {}
    failing: list[str] = []
    for r in results:
        b, k = r["boundary"], r["kind"]
        cell = matrix.setdefault(b, {}).setdefault(k, {"pass": 0, "total": 0})
        cell["total"] += 1
        if r.get("violations"):
            if b not in failing:
                failing.append(b)
        else:
            cell["pass"] += 1
    return {"matrix": matrix, "all_pass": not failing, "failing": failing}
