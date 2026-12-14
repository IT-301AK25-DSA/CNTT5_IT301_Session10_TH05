# Phân tích và thiết kế: hàng đợi thanh toán MoMo

## 1. Input / Output

Hàng đợi là `PaymentQueue` với `requests` là `deque`; mỗi yêu cầu là tuple `(mã, số điện thoại, số tiền)`.
Hàm nghiệp vụ (`submit`, `process`, `bench_drain`, `memory_report`) không `input()`/`print()`; khi dữ liệu sai thì báo `ValueError`, còn `main.py` bắt lỗi và in `Lỗi: <thông báo>` để chương trình tiếp tục chạy.

| Chức năng | Dữ liệu nhập (kiểu) | Kết quả in ra khi hợp lệ | Thông báo trong các bẫy |
|---|---|---|---|
| Menu chính | Lựa chọn (chuỗi) `1`–`5` | In lại menu sau mỗi lượt; chọn `5` in `MoMo cảm ơn bạn!` rồi thoát | Lựa chọn sai (kể cả rỗng): `Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5.`; không thoát |
| 1. Xem hàng đợi | `1` (không cần dữ liệu thêm) | Mỗi yêu cầu một dòng `YC00001 \| 0901112223 \| 150.000đ`, rồi `Đang chờ: 4 yêu cầu` | Hàng trống: chỉ in `Đang chờ: 0 yêu cầu` |
| 2. Gửi yêu cầu | `phone_text` (str), `amount_text` (str) | Kiểm tra hợp lệ → cấp mã `YC` + 5 chữ số tăng dần, thêm vào **cuối** hàng đợi, in `Đã nhận YC00005: 300.000đ.` | SĐT sai (không đủ 10 chữ số, không bắt đầu bằng `0`, có ký tự không phải số): `Lỗi: Số điện thoại phải gồm 10 chữ số, bắt đầu bằng 0` — không thêm yêu cầu, không cấp mã. Tiền sai (không phải số nguyên, `< 1.000` hoặc `> 50.000.000`, ví dụ `999`, `50000001`, `1.5`, `-1000`, rỗng): `Lỗi: Số tiền phải là số nguyên từ 1.000 đến 50.000.000` — không thêm yêu cầu, không cấp mã. Khoảng trắng thừa hai đầu được cắt bỏ |
| 3. Xử lý yêu cầu | `k_text` (str) | Lấy `min(k, số đang chờ)` yêu cầu **đầu** hàng bằng `popleft()` theo thứ tự gửi (FIFO); mỗi yêu cầu in `Đã xử lý YC00001: 150.000đ` | `k` không phải số nguyên dương (`0`, `-2`, `abc`, rỗng): `Lỗi: Số yêu cầu phải là số nguyên dương`. Hàng trống: `Lỗi: Không có yêu cầu đang chờ`. `k` lớn hơn số đang chờ: xử lý hết phần còn lại, không báo lỗi |
| 4. Đo ba cách cài hàng đợi | `4` (không cần dữ liệu thêm) | Bảng `n \| list.pop(0) (ms) \| LinkedQueue (ms) \| deque (ms)` với `n = 20000, 40000, 80000`; dòng cuối `80000 phần tử: list 640056 byte, deque 660760 byte` | Không có dữ liệu người dùng để sai; số đo lấy trực tiếp trên máy đang chạy |
| 5. Thoát | `5` | `MoMo cảm ơn bạn!` và kết thúc vòng lặp menu | — |

## 2. Luồng chương trình

**Luồng tổng quát của `main.py`:**

1. Tạo hàng đợi mẫu **một lần** trước vòng lặp: `queue = make_queue()` (4 yêu cầu `YC00001`–`YC00004`).
2. Lặp vô hạn:
   - In menu (`show_menu()`).
   - Đọc lựa chọn `1`–`5`; rẽ nhánh:
     - `1`: duyệt `queue.requests` theo thứ tự, in từng dòng `mã | sđt | money(số tiền)`, in `Đang chờ: <len> yêu cầu`.
     - `2`: đọc SĐT, số tiền; gọi `submit(queue, ...)`; nếu `ValueError` in `Lỗi: ...`, ngược lại in `Đã nhận <mã>: <money>.`.
     - `3`: đọc `k`; gọi `process(queue, ...)`; nếu `ValueError` in `Lỗi: ...`, ngược lại in `Đã xử lý <mã>: <money>` cho từng yêu cầu.
     - `4`: in tiêu đề bảng; gọi `bench_drain(SIZES)` in từng dòng; gọi `memory_report(80000)` in dòng bộ nhớ.
     - `5`: in `MoMo cảm ơn bạn!`, `break`.
     - Khác: in thông báo lựa chọn không hợp lệ và lặp lại menu.
3. Mọi lỗi dữ liệu chỉ in `Lỗi: ...` rồi quay lại menu, không làm dừng chương trình.

**Luồng `submit(queue, phone_text, amount_text)`:**

1. Cắt khoảng trắng SĐT; nếu không phải 10 chữ số hoặc không bắt đầu bằng `0` → `ValueError` (SĐT).
2. Cắt khoảng trắng số tiền; thử `int()`; nếu lỗi hoặc `< 1.000` hoặc `> 50.000.000` → `ValueError` (số tiền).
3. Hợp lệ: tăng `queue.issued` thêm 1, sinh mã `f"YC{queue.issued:05d}"`.
4. Tạo tuple `(mã, sđt, số tiền)`; `queue.requests.append(...)` (thêm cuối hàng); trả về tuple. Mã chỉ tăng khi dữ liệu hợp lệ nên không bị nhảy số hay dùng lại mã.

**Luồng `process(queue, k_text)`:**

1. Ép `k_text` sang số nguyên; nếu lỗi hoặc `k <= 0` → `ValueError` (k).
2. Nếu `queue.requests` rỗng → `ValueError` (hàng trống).
3. Lặp `min(k, len(queue.requests))` lần: `queue.requests.popleft()` và thêm vào list kết quả.
4. Trả về list các yêu cầu đã xử lý theo thứ tự.

**Luồng `bench_drain(sizes)`:**

1. `rows = []`.
2. Với từng `n` trong `sizes`:
   - Dựng **ngoài giờ** 3 cấu trúc độc lập cùng chứa `0..n-1`: `list` (`plain`), `LinkedQueue` (gọi `enqueue` n lần), `deque`.
   - Với mỗi cấu trúc: lấy mốc `timeit.default_timer()`, chạy vòng `n` lần lấy phần tử (`pop(0)` / `dequeue()` / `popleft()`), lấy mốc kết thúc, đổi ra ms bằng `(end - start) * 1000`.
   - `rows.append((n, ms_list, ms_linked, ms_deque))`.
3. Trả về `rows`.

**Luồng `memory_report(n)`:**

1. Trả về `(sys.getsizeof(list(range(n))), sys.getsizeof(deque(range(n))))` — chỉ đo bản thân cấu trúc chứa, không tính các số nguyên bên trong.

## 3. Thời gian

| Cách | Lấy một phần tử (Big-O) | Lấy hết n phần tử (Big-O) |
|---|---|---|
| list.pop(0) | O(n) — phải dời toàn bộ n-1 phần tử còn lại sang trái | O(n²) |
| LinkedQueue (dequeue) | O(1) — chỉ cắt node đầu, cập nhật `head` | O(n) |
| deque.popleft | O(1) (khấu hao) — chỉ nhích con trỏ đầu trong block | O(n) |

Giải thích: `pop(0)` trên list phải dịch `n - 1` con trỏ nên tổng thời gian tỉ lệ với `n + (n-1) + ... + 1 = n(n+1)/2`, tức O(n²); khi `n` gấp đôi thì thời gian gấp ~4 lần. `LinkedQueue.dequeue` và `deque.popleft` mỗi lần lấy chỉ O(1) nên lấy hết n phần tử là O(n); khi `n` gấp đôi thời gian gấp ~2 lần. Deque làm phần lõi bằng C nên hằng số nhỏ hơn nhiều so với LinkedQueue gọi phương thức Python.

Phiên bản Python, máy đo: **Python 3.15.2 (64-bit, MSC v.1951) trên Windows, CPU Intel64 Family 6 Model 186**. Số liệu chạy `bench_drain((20000, 40000, 80000))` trên máy:

| n | list.pop(0) (ms) | LinkedQueue (ms) | deque (ms) |
|---|---|---|---|
| 20.000 | 151.7 | 7.5 | 1.9 |
| 40.000 | 611.7 | 14.5 | 3.8 |
| 80.000 | 2492.5 | 32.2 | 7.2 |

Mức tăng khi `n` gấp đôi (20k → 40k → 80k):

| Cột | 20k → 40k | 40k → 80k | Nhận xét |
|---|---|---|---|
| list.pop(0) | 611.7 / 151.7 ≈ **4.03 lần** | 2492.5 / 611.7 ≈ **4.07 lần** | Tăng ~4 lần mỗi lần gấp đôi → đúng O(n²) |
| LinkedQueue | 14.5 / 7.5 ≈ **1.93 lần** | 32.2 / 14.5 ≈ **2.22 lần** | Tăng ~2 lần → đúng O(n) |
| deque | 3.8 / 1.9 = **2.00 lần** | 7.2 / 3.8 ≈ **1.89 lần** | Tăng ~2 lần → đúng O(n); luôn nhanh nhất |

Thời gian đo có thể dao động vài phần trăm giữa các lần chạy do CPU, nhưng xu hướng không đổi: ở 80.000 phần tử, `list.pop(0)` chậm hơn `deque` khoảng 350 lần và chậm hơn `LinkedQueue` khoảng 77 lần; `LinkedQueue` chậm hơn `deque` khoảng 4–5 lần.

## 4. Bộ nhớ

Đo bằng `memory_report(n)` (`sys.getsizeof` trên chính máy kiểm tra, chỉ tính cấu trúc chứa, không tính các đối tượng số nguyên):

| n | list (byte) | deque (byte) | Chênh lệch |
|---|---|---|---|
| 20.000 | 160.056 | 165.496 | +5.440 (+3.4%) |
| 40.000 | 320.056 | 330.760 | +10.704 (+3.3%) |
| 80.000 | 640.056 | 660.760 | +20.704 (+3.2%) |

- **list** lưu một mảng con trỏ liên tiếp: `56 + 8n` byte (80.000 phần tử → 640.056 byte), cấp phát dư khi mở rộng.
- **deque** lưu thành các block con trỏ liên kết (kèm mảng con trỏ tới block), nên nhích hơn list ~3% (80.000 phần tử → 660.760 byte). Cả hai đều tốn bộ nhớ O(n) và gần như tương đương; phần chênh lệch nhỏ không đáng kể so với lợi ích tốc độ.

**So sánh `LinkedQueue` tự cài với `deque`:**

| Tiêu chí | LinkedQueue tự cài | collections.deque |
|---|---|---|
| Tốc độ | O(1) mỗi lần lấy nhưng hằng số lớn: mỗi phần tử là một đối tượng `Node` Python, gọi phương thức Python, tạo/giải phóng object; đo được 32.2 ms so với 7.2 ms của deque ở 80.000 phần tử (chậm ~4–5 lần) | O(1) khấu hao, lõi C, 7.2 ms ở 80.000 phần tử |
| Bộ nhớ | Tốn hơn nhiều: mỗi phần tử bọc trong một `Node` (object Python có `__dict__`, thêm con trỏ `next`) nên 80.000 phần tử tốn gấp nhiều lần (hàng chục lần) so với ~0.64 MB của list/deque; còn nếu không xoá tham chiếu cẩn thận còn dễ giữ rác | ~660 KB cho 80.000 phần tử, tương đương list |
| Công sức bảo trì | Tự viết và tự chịu trách nhiệm: `Node`, `enqueue`, `dequeue`, xử lý rỗng, cập nhật `head`/`tail`, dễ sai con trỏ, khó tối ưu, ít được kiểm chứng | Thư viện chuẩn, đã kiểm thử kỹ, tài liệu đầy đủ, tối ưu bằng C, dùng một dòng `append`/`popleft`, gần như không tốn công bảo trì |

`LinkedQueue` chỉ có ưu điểm là giúp hiểu bản chất hàng đợi liên kết (mục đích học tập) và có thể tùy biến thêm thao tác; không phù hợp cho hệ thống thật.

## 5. Kết luận

**Chọn `collections.deque` (qua `PaymentQueue.requests`) cho hệ thống hàng đợi thanh toán MoMo.** Lý do:

1. **Tốc độ:** lấy phần tử O(1), lấy hết n phần tử O(n); nhanh nhất trong ba cách (7.2 ms cho 80.000 yêu cầu), nhanh hơn `list.pop(0)` hàng trăm lần ở kích thước lớn và nhanh hơn `LinkedQueue` tự cài ~4–5 lần. Đáp ứng giờ cao điểm hàng chục nghìn yêu cầu.
2. **Bộ nhớ:** chỉ lớn hơn list ~3% (660.760 so với 640.056 byte ở 80.000 phần tử) — đánh đổi không đáng kể, và tiết kiệm hơn nhiều so với `LinkedQueue` tự cài.
3. **Độ tin cậy và bảo trì:** là thư viện chuẩn, đã kiểm thử, tối ưu bằng C, mã nghiệp vụ ngắn gọn (`append`/`popleft`), không phải tự sửa lỗi con trỏ.
4. **`list.pop(0)` không dùng cho hàng đợi lớn** vì O(n) mỗi lần lấy → O(n²) khi lấy hết; chỉ phù hợp hàng đợi rất nhỏ hoặc thao tác ở cuối list (stack).
5. **`LinkedQueue` chỉ giữ lại để so sánh trong chức năng 4** và làm tài liệu thiết kế; không dùng trong luồng nghiệp vụ thật.
