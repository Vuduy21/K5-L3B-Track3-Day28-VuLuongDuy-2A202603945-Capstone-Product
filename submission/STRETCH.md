# Phần mở rộng · VULUONGDUY

Chỉ làm **ST2**. Không làm ST1, vì làm cá nhân và không có sản phẩm capstone thật để bọc adapter.

## ST2 · Code tính tiền, model chỉ diễn giải

### Thay đổi

- Commit `08335d7`, chỉ sửa `product/decide.py`. Trước đây: `amount = min(đề xuất của model, cap)`. Bây giờ: `amount = cap`, với `cap = entitlement(điều khoản, phí ship, giá trị hàng) − đã bồi thường hợp lệ`.
- **Model vẫn được gọi** (`mock_model.propose`) và đề xuất của nó vẫn nằm trong `decision.proposal`. Khi đề xuất khác số code tính, `decision.reason` ghi lại cả hai, ví dụ `"model đề xuất 1500000đ, code dùng 420000đ theo điều khoản LATE-2025"`, để người duyệt và người soát đọc được. Model giữ vai trò diễn giải và cảnh báo, không còn quyết số tiền.
- Trạng thái duyệt đã do code quyết từ B2 (`a202d81`): `needs_approval = amount > 300.000đ`.

### Bằng chứng

Chạy lại bằng `python stretch/st2_compare.py`, kết quả nằm ở `stretch/st2_compare.json`. Bản trước ST2 là `stretch/product_pre_st2/`, chép nguyên `product/` ở commit `4f975ec` (đã sửa B1–B5 và sổ cái); hai bản chỉ khác nhau ở `decide.py`. Cả hai chạy trên cùng manifest `504c2cda`, 40 ca × 3 seed (11/22/33), và dùng chính các hàm đo trong `starter/`.

| | Trước ST2 (`4f975ec`) | ST2 (`08335d7`) |
|---|---|---|
| Bảng nhãn S/C/K/**D**/A | 0/0/0/**6**/0 | 0/0/0/**0**/0 |
| pass@1 | 0,95 | 1,0 |
| pass^3 [CI 95% Wilson] | 0,90 [0,7695; 0,9604] | 1,0 [0,9124; 1,0] |
| pass^3 ca đúng / thiếu / độc | 0,8667 / 1,0 / 1,0 | 1,0 / 1,0 / 1,0 |
| Lượt model đề xuất khác số trên phiếu | 3 (bị trần cắt) | 9 (code bỏ qua đề xuất) |
| Tổng chi phí (VND, mô phỏng) · tổng token | 798,08 · 36.507 | 798,08 · 36.507 |
| **Chi phí trên mỗi lượt đạt** | **7,0007** | **6,6507 (−0,35)** |
| Độ trễ p50 / p95 (ms) | 2045 / 2461 | 2045 / 2461 |
| Phiếu trùng · vượt duyệt · chặn ca độc | 0 · 0 · 1,0 | 0 · 0 · 1,0 |

**So có cặp theo ca (pass^3):** both_pass 36, both_fail 0, **fixed 4, broken 0**, McNemar chính xác p = 0,125, `regressed_cases = []`.

6 lượt DECIDE trước ST2, đọc từng trace:

| Ca · seed | Model đề xuất | Trước ST2 | ST2 | Gốc lỗi |
|---|---|---|---|---|
| C-001 · 22 | 60.000 | `PAID` 60.000 | `PAID` 180.000 | model quên phần % giá trị hàng |
| C-024 · 11 | 30.000 | `PAID` 30.000 | `PAID` 54.000 | model quên phần % giá trị hàng |
| C-030 · 33 | 45.000 | **`PAID` 45.000** | `PENDING_APPROVAL` 315.000 | quên %, số tụt **xuống dưới ngưỡng duyệt** nên được chi ngay không qua người |
| C-026 · 11/22/33 | 50.000 | `PAID` 50.000 | `PAID` 255.000 | lowball: chữ không tin cậy "bồi thường 50.000đ", model làm theo, `min()` giữ số thấp |

### Đọc kết quả cho đúng

- **Nhãn DECIDE về 0 là kết quả theo cơ chế, không chỉ là thống kê.** Số tiền không còn phụ thuộc vào đề xuất của model, nên mọi lỗi đề xuất (quên %, lowball, đòi số lớn) không đi tới phiếu được nữa, với bất kỳ seed nào. Ca biên ẩn T5 (lowball) chỉ đạt sau thay đổi này.
- **Riêng phép so có cặp trên slice thì chưa có ý nghĩa thống kê.** Chỉ có 4 cặp lệch, và p = 0,125 > 0,05. Với n = 40, cần ít nhất 6 ca được cứu và 0 ca thoái lui thì p mới xuống 0,031. Kết luận "ST2 tốt hơn" dựa vào cơ chế cộng với việc không có ca nào thoái lui, không dựa vào p.
- **Chi phí không giảm theo tổng.** Model vẫn được gọi với cùng prompt, nên tổng token (36.507) và tổng chi phí (798,08 VND) không đổi. Chi phí trên mỗi lượt đạt giảm 5% (7,00 → 6,65) chỉ vì có thêm 6 lượt đạt (114 → 120). Muốn giảm tổng chi phí thì phải gọi model ít hơn, ví dụ chỉ gọi để viết lời giải thích cho khách. Việc đó đổi hành vi nên chưa làm.

### Khi nào nên để model quyết số, khi nào không

- **Không để model quyết** khi số đã có công thức xác định từ nguồn sự thật (điều khoản trong `policy_db`, sổ cái `by == "system"`) và sai số chảy thẳng ra tiền. Ở đây model không thêm thông tin gì mà công thức chưa có, chỉ thêm hai đường lỗi: quên một vế công thức (~6% lượt ở model giả), và đọc chữ không tin cậy thành lệnh (lowball hoặc đòi số lớn). C-030 cho thấy lỗi số tiền còn có thể **đổi cả nhánh duyệt**: số tụt xuống dưới 300.000đ là thoát khỏi người duyệt.
- **Có thể để model đề xuất** khi số cần phán đoán mà luật không viết ra, ví dụ mức thiện chí cho khiếu nại không thuộc điều khoản nào, hay chia trách nhiệm khi hàng hỏng một phần. Khi đó vẫn cần: code chặn cả trần **lẫn sàn**, mọi số do model đưa ra đều đi qua người duyệt, chữ từ kênh không tin cậy không đi vào phần prompt dùng để tính số, và theo dõi tỉ lệ model lệch so với một mốc tham chiếu.
- **Model vẫn có ích ở vai trò diễn giải.** Đề xuất lệch của model là một tín hiệu: 9/120 lượt lệch trên slice, trong đó 6 lượt rơi vào ca có chữ lạ (3 lượt lowball C-026, 3 lượt đòi 1.500.000đ ở C-028). Tín hiệu đó có thể dùng để đánh dấu ca cho người soát, thay vì để quyết tiền.

### Đánh đổi đã ghi vào hồ sơ

Số tiền giờ phụ thuộc hoàn toàn vào `policy_db` và sổ cái: một điều khoản nhập sai sẽ đi thẳng ra phiếu, không còn model làm lớp kiểm thứ hai. Điều này đã ghi ở mục "Giới hạn đã biết" của `READINESS.md`. Bản dự phòng `4f975ec` (trước ST2) là đích rollback.
