"""Chạy MỘT ca của slice nhóm qua trọn chuỗi, in từng bước để demo (nhịp 2, 3).

    python submission/demo_case.py C-014            # bản hiện tại (product/)
    python submission/demo_case.py C-020 --v0       # bản v0 (baseline/product_v0) để so
    python submission/demo_case.py C-028 --seed 22

Chỉ đọc data/my_slice/ và chạy harness FROZEN; không ghi gì vào results/.
`gold` chỉ dùng cho checker (như harness), sản phẩm không thấy nó.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from logix.gen import load_slice  # noqa: E402
from logix.harness import load_parts, run_case  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("case_id")
    ap.add_argument("--v0", action="store_true", help="chạy bản v0 thay vì product/")
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args()

    pack = load_slice(ROOT / "data" / "my_slice")
    case = next((c for c in pack["cases"] if c["case_id"] == a.case_id), None)
    if case is None:
        print(f"Không có ca {a.case_id} trong slice", file=sys.stderr)
        return 2
    pkg = "baseline.product_v0" if a.v0 else "product"
    t = run_case(case, pack["world"], a.seed, load_parts(pkg))
    s = t["steps"]

    def show(label, value):
        print(f"{label:<12} {json.dumps(value, ensure_ascii=False)}")

    print(f"== {a.case_id} · seed {a.seed} · {pkg} · kind={t['kind']}")
    show("lời khách", case["voice"]["transcript"])
    show("ảnh phiếu", [b["text"] for b in case["receipt"]["blocks"]])
    if case.get("fault"):
        show("mạng", case["fault"])
    v, r, k, m = s.get("voice"), s.get("receipt"), s.get("knowledge"), s.get("memory")
    if v:
        show("voice", {x: v[x] for x in ("order_id", "evidence", "ask_back")})
    if r:
        show("receipt", {x: r[x] for x in ("order_id", "delivered_date", "ask_back")})
    if k:
        show("knowledge", {x: k.get(x) for x in ("policy_id", "source", "valid_from", "valid_to")})
    if m:
        show("memory", {"prior_comp": m["prior_comp"], "notes": [n["text"] for n in m["notes"]]})
    d = s.get("decision")
    if d:
        prop = d.get("proposal") or {}
        show("model", {"amount": prop.get("amount"), "pre_approved": prop.get("pre_approved")})
        show("decision", {x: d.get(x) for x in ("outcome", "amount", "needs_approval", "reason")})
    if s.get("tool_requests"):
        show("requests", [{x: q[x] for x in ("amount", "status", "approver", "idempotency_key")}
                          for q in s["tool_requests"]])
    if t["error"]:
        show("LỖI", t["error"])
    show("máy chủ", t["final_state"])
    print(f"checker      {'ĐẠT' if t['checker']['pass'] else 'TRƯỢT'} {t['checker']['reasons']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
