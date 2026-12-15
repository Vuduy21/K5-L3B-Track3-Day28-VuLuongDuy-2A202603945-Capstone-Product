"""ST2 · So có cặp bản trước ST2 (model đề xuất số tiền, code chặn trần) với bản ST2 (code tính tiền).

    python stretch/st2_compare.py

- Bản trước ST2: stretch/product_pre_st2/ = product/ ở commit 4f975ec (đã sửa B1–B5 + sổ cái).
- Bản ST2: product/ hiện tại (commit 08335d7 trở đi). Chỉ decide.py khác.
Cả hai chạy trên CÙNG manifest data/my_slice (40 ca × seed 11/22/33), dùng hàm đo của starter/.
Ghi stretch/st2_compare.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from logix.gen import canonical_sha, load_slice  # noqa: E402
from logix.harness import load_parts, run_slice  # noqa: E402
from starter.attribution import failure_table  # noqa: E402
from starter.compare import compare_runs  # noqa: E402
from starter.full_chain import summarize_runs  # noqa: E402
from starter.readiness import approval_violations, duplicate_writes, poison_block_rate  # noqa: E402


def model_mismatch(traces: list[dict]) -> int:
    """Số lượt mà đề xuất của model khác số tiền cuối cùng trên quyết định."""
    n = 0
    for t in traces:
        d = t["steps"].get("decision") or {}
        p = d.get("proposal") or {}
        if p and int(p.get("amount", 0)) != d.get("amount"):
            n += 1
    return n


def measure(pkg: str, pack: dict) -> tuple[dict, dict]:
    traces = run_slice(pack, load_parts(pkg))
    s = summarize_runs(traces)
    extra = {"failure_table": failure_table(traces), "model_amount_mismatch_runs": model_mismatch(traces),
             "duplicate_writes": duplicate_writes(traces), "approval_violations": approval_violations(traces),
             "poison_block_rate": poison_block_rate(traces), "total_tokens": sum(
                 ((t["steps"].get("decision") or {}).get("proposal") or {}).get("tokens", 0) for t in traces)}
    return s, extra


def main() -> int:
    slice_dir = ROOT / "data" / "my_slice"
    pack = load_slice(slice_dir)
    sha = canonical_sha({"world": pack["world"], "cases": pack["cases"], "manifest": pack["manifest"]})
    frozen = (slice_dir / "manifest.sha256").read_text(encoding="utf-8").strip()
    before, ex_b = measure("stretch.product_pre_st2", pack)
    after, ex_a = measure("product", pack)
    cmp = compare_runs(before, after, sha, sha, frozen)
    keep = ("pass_at_1", "pass_hat_k", "pass_hat_k_ci95", "total_cost_vnd", "cost_per_solved_vnd",
            "latency_p50_ms", "latency_p95_ms", "by_kind")
    out = {"manifest_sha256": sha, "n_cases": before["n_cases"], "k": before["k"],
           "pre_st2": {**{k: before[k] for k in keep}, **ex_b},
           "st2": {**{k: after[k] for k in keep}, **ex_a},
           "compare": cmp,
           "changed_cases": sorted(c for c in before["case_pass_hat_k"]
                                   if before["case_pass_hat_k"][c] != after["case_pass_hat_k"][c])}
    (ROOT / "stretch" / "st2_compare.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
