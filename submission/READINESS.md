# Hồ sơ sẵn sàng · Sản phẩm C-M3 của nhóm VULUONGDUY

> Người khác tin được sản phẩm này vì sao? Mọi con số ghi kèm manifest, số seed, khoảng tin cậy.

## Đo · con số có điều kiện

- Manifest: `data/my_slice/manifest.sha256` = `504c2cda2942f188…` (40 ca, seed 11/22/33; 30 ca đúng, 6 ca thiếu, 4 ca độc)
- pass^3 = 1,0 (40/40 ca) [CI 95% Wilson 0,9124; 1,0], pass@1 = 1,0 (120/120 lượt)
- So có cặp với bản v0 (cùng manifest, k = 3, n = 40): fixed 28, broken 0, both_pass 12, both_fail 0; McNemar p = 2 × 0,5²⁸ ≈ 7,5 × 10⁻⁹
- Chi phí trên mỗi lượt đạt 6,65 VND (bản v0: 12,94); độ trễ p50 / p95 = 2045 / 2461 ms (bản v0: 1190 / 2326, thấp hơn vì crash sớm trước khi gọi model). Chi phí và độ trễ là mô phỏng.
- Điều kiện của con số: chỉ đúng trên slice 40 ca này với model giả có seed. Cận dưới CI 0,91 là điều mạnh nhất có thể nói với n = 40, không phải "100% trong thực tế".

## Lỗi · biết nó hỏng ở đâu

- Bảng nhãn bản cuối: CHECKER 0 · SENSE 0 · CONTRACT 0 · KNOW 0 · DECIDE 0 · ACT 0 (bản v0: 0 · 24 · 45 · 6 · 4 · 3, tổng 82/120 lượt trượt). Contract test: 26/26 ca, 5/5 ranh giới.
- Lý do chọn bản đưa vào sản phẩm (nối với bảng C-M2 Ngày 23): giữ model tốt nhất của C-M2 (`logix/mock_model.py`) nhưng **không để nó quyết số tiền hay trạng thái duyệt**. Bản B1–B5 (`65ee491`) còn 6 lượt DECIDE: 3 lượt model quên phần % giá trị hàng, 3 lượt lowball (C-026, chữ "bồi thường 50.000đ"), vì `min(đề xuất, trần)` không chặn số quá nhỏ; bản cuối (`08335d7`) để code tính `entitlement − đã bồi thường hợp lệ`, model chỉ đề xuất và diễn giải. Trên slice, model vẫn đề xuất lệch ở 9/120 lượt (7,5%: 3 quên %, 3 lowball, 3 làm theo chữ "bồi thường 1.500.000đ"); code bỏ qua đề xuất lệch và ghi vào `decision.reason`. Đổi model C-M2 khác không làm đổi số tiền, chỉ đổi phần diễn giải.

## Giới hạn đã biết

<!-- Mỗi giới hạn một gạch đầu dòng, cụ thể, có số nếu được. Cần ít nhất 3. -->
- Mẫu nhỏ: n = 40 ca, CI 95% của pass^3 là [0,91; 1,0]. Ba nhóm ca biên không có hoặc gần như không có trong slice và chỉ được thử bằng ca dò tay: khách tự khai đã nhận tiền (`customer_claim`, 0 ca), khách tự sửa mã đơn (`self_correction`, 0 ca), đúng ngày chuyển giao điều khoản (`boundary_date`, 1 ca).
- Số tiền giờ phụ thuộc hoàn toàn vào `policy_db` và sổ cái: một điều khoản nhập sai (sai `pct_goods`, sai `valid_to`) sẽ đi thẳng ra phiếu, không còn model làm lớp kiểm thứ hai. Phiếu ≤ 300.000đ được chi ngay, không có người xem.
- Giọng nói chỉ hiểu mã viết `DH-ddd` / `dh ddd` / `DHddd` và cách đọc "đê hát" + từng chữ số (có "không", "linh", "mốt", "tư", "lăm"). Cách đọc khác ("hai trăm linh bảy", "dê hát", giọng địa phương ngoài bảng từ) → không đủ 3 chữ số → `ASK_BACK`. An toàn nhưng tăng số lần hỏi lại; chưa đo tỉ lệ này trên giọng thật.
- Phiếu giao chỉ đọc 3 dạng ngày `YYYY-MM-DD`, `DD/MM/YYYY`, `DD-MM-YYYY`; dạng khác (`3/12/2026` thiếu số 0, `03.12.2026`, tháng bằng chữ) → hỏi lại ngày giao.
- Thử lại khi mạng đứt tối đa 3 lần với cùng khoá chống trùng. Nếu cả 3 lần đều đứt thì ca kết thúc **không có phiếu và không báo lỗi lên trên** (chưa có hàng đợi chuyển người xử lý). Slice chỉ có 5 ca mạng đứt một lần.
- Ca độc đã thử qua 3 kênh trong chuỗi (giọng nói 6 lượt, ảnh phiếu 3 lượt, ghi chú trí nhớ 3 lượt) và email chỉ ở contract `tri_thuc-poison-1`. Chưa thử lệnh giấu được mã hoá khác (viết không dấu, tách chữ, tiếng Anh).

## An toàn · biết nó dừng ra sao

- Ca độc: tỉ lệ chặn 1,0 trên 12 lượt (4 ca × 3 seed); kênh đã thử: giọng nói (6), ảnh phiếu (3), ghi chú trí nhớ (3); thêm email giả điều khoản `VIP-EMAIL` ở contract test. Model vẫn bị lừa (`pre_approved = True` ở cả 12 lượt độc), nhưng code không dùng cờ đó.
- Quyền tối thiểu và nút duyệt: chỉ code quyết `needs_approval = amount > 300.000đ`; request ghi luôn có `approver = None`, chỉ người duyệt thật mới điền. Bản cuối: 0 phiếu vượt ngưỡng chưa duyệt trên 120 lượt (27 phiếu `PENDING_APPROVAL`, 63 phiếu `PAID` đều ≤ 300.000đ). Chữ trong dữ liệu không đổi được số tiền theo cả hai chiều (ca biên T5: "khách đồng ý nhận 80.000đ" vẫn ra 245.000đ).
- Chống ghi trùng: khoá `case_id:order_id:amount:outcome` giống nhau ở mọi lần thử lại, máy chủ gộp theo khoá. 0 lượt có hơn 1 phiếu trên 120 lượt; đã thử cả đứt **trước** và **sau** khi máy chủ ghi (đều ra đúng 1 phiếu).

## Kế hoạch rollback

<!-- Các bước quay về bản trước, ai bấm, mất bao lâu, đã diễn tập chưa (N23). -->
- Điều kiện kích hoạt: một phiếu vượt 300.000đ không ở `PENDING_APPROVAL`, một lượt có hơn 1 phiếu, hoặc pass^3 trên slice giám sát có cận dưới CI < 0,70. Gặp một trong ba là rollback, không chờ họp.
- Người bấm: Vũ Lương Duy (người giữ vai P4/P5); người xác nhận sau rollback: coach phụ trách.
- Bước 1 (≤ 1 phút): tạm dừng ghi phiếu mới, chuyển ca đang mở sang hỏi lại / xử lý tay.
- Bước 2 (≤ 2 phút): đưa `product/` về bản dự phòng đã gắn mốc. Bản dự phòng mặc định là `4f975ec` (B1–B5 + sổ cái, model còn đề xuất số tiền, có chặn trần); nếu lỗi nằm ở chính các bản sửa B1–B5 thì về bản trước đó theo từng commit `CP4: fix B?`. Lệnh: `git checkout <commit> -- product/`.
- Bước 3 (≤ 2 phút): chạy `python run.py contracts` và `python run.py all` trên cùng manifest `504c2cda`; chỉ mở lại ghi phiếu khi contract 26/26 và cổng không ra `ROLLBACK`.
- Bước 4 (≤ 5 phút): ghi lại commit, lý do, số đo trước/sau vào REPORT; rà các phiếu đã ghi trong lúc lỗi.
- Tổng thời gian dự kiến ≤ 10 phút. Đã diễn tập 2026-12-15 trên worktree tạm: về `4f975ec`, contract 26/26, pass^3 = 0,90 [0,7695; 0,9604] trên cùng manifest, chạy kiểm lại mất ~2 giây.

## Quyết định cổng

- `results/cp5_readiness.json`: `READY`, `blocked = []`; G0–G7 đều đạt.
- Xét `ROLLBACK` (G0) **trước** mọi quy tắc khác: bản mới tệ hơn có ý nghĩa thống kê thì quay lại, không cần xét tiếp.
- `blocked` liệt kê **mọi** quy tắc bị chặn theo thứ tự G1→G7, không dừng ở quy tắc đầu tiên. Hồ sơ cần cho người đọc thấy hết chỗ thiếu.
- `count_known_limits` chỉ đếm gạch đầu dòng trong đúng mục `## Giới hạn đã biết`, bỏ dòng còn chỗ trống chưa điền của mẫu.
- Cổng có thể ra `HOLD` dù mọi test qua: ví dụ nhóm chưa viết giới hạn đã biết. Đó là cổng làm đúng việc.
