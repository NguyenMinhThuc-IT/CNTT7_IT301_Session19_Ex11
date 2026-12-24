# Phân tích và thiết kế: cước theo vùng và khối lượng

## 1. Input / Output

| Hàm | Đầu vào (kiểu dữ liệu) | Trả về khi hợp lệ | Trả về trong các bẫy |
|---|---|---|---|
| `table_error(limits, fees)` | `limits`: `list[int \| float]`; `fees`: `list[int \| float]`. | `None` nếu ngưỡng dương, tăng ngặt và `len(fees) == len(limits) + 1`. | `"số mức cước phải nhiều hơn số ngưỡng một"` (lệch số lượng) hoặc `"ngưỡng phải dương và tăng dần"` (có ngưỡng $\le 0$ hoặc trùng/giảm). |
| `quote(zone, weight, tables)` | `zone`: `str`; `weight`: `int \| float`; `tables`: `dict`. | `int`: mức cước (đồng) tra được theo vùng và khối lượng. | `"Vùng không hợp lệ: <vùng>"`, `"Khối lượng không hợp lệ: <weight>"` (âm, `0`, `bool`, không phải số), hoặc `"Bảng cước lỗi (<vùng>): <lý do>"`. |
| `quote_many(orders, tables)` | `orders`: `list[tuple[str, str, int \| float]]`; `tables`: `dict`. | `list[str]`: từng dòng `"<mã> \| <vùng> \| <gam> g \| <cước>"` và dòng cuối `"Tổng cước: <tổng>"`. | Đơn lỗi ghi `"<mã> \| lỗi: <thông báo>"` và **không cộng vào tổng**; danh sách rỗng chỉ trả `["Tổng cước: 0"]`. |

## 2. Chọn `bisect_left` hay `bisect_right`

Với bảng vùng `"liên tỉnh"`:
- `limits = [500, 1000, 2000, 3000, 5000]`
- `fees   = [32000, 37000, 45000, 52000, 68000, 90000]`

| Gam (`liên tỉnh`) | `bisect_left` | `bisect_right` | Cước đúng |
|---|---|---|---|
| `120` | `0` (`32000`) | `0` (`32000`) | `32000` |
| `500` *(đúng ngưỡng)* | `0` (`32000`) | `1` (`37000` — **sai**) | `32000` |
| `1000` *(đúng ngưỡng)* | `1` (`37000`) | `2` (`45000` — **sai**) | `37000` |
| `3000` *(đúng ngưỡng)* | `3` (`52000`) | `4` (`68000` — **sai**) | `52000` |
| `3001` *(vượt ngưỡng)* | `4` (`68000`) | `4` (`68000`) | `68000` |
| `5000` *(đúng ngưỡng cuối)* | `4` (`68000`) | `5` (`90000` — **sai**) | `68000` |
| `5001` *(vượt ngưỡng cuối)* | `5` (`90000`) | `5` (`90000`) | `90000` |

**Kết luận:** Phải chọn **`bisect_left`** vì quy tắc tính cước là nửa khoảng trái mở, phải đóng `(ngưỡng_trước, ngưỡng_hiện_tại]` (khối lượng bằng đúng ngưỡng thì vẫn giữ mức cước của bậc đó, không bị nhảy lên bậc cao hơn).

## 3. Bảng lỗi `[500, 500, 2000]`

Nếu `limits = [500, 500, 2000]` và `fees = [22000, 27000, 33000, 45000]`:
- Có 2 mốc `500` bị trùng nhau, nên tồn tại một mức cước `27000` ở giữa (khoảng `(500, 500]`) **không bao giờ truy cập được** vì:
  - `weight = 500` $\rightarrow$ `bisect_left` trả `0` (`22000`).
  - `weight = 501` $\rightarrow$ `bisect_left` trả `2` (`33000`).
- Hàm `table_error` phát hiện `limits[1] <= limits[0]` (`500 <= 500`) và trả về `"ngưỡng phải dương và tăng dần"`, giúp chặn bảng cước sai trước khi tính tiền.

## 4. Thiết kế `quote` và lưu đồ

```text
[Bắt đầu quote(zone, weight, tables)]
                  |
                  v
    [Chuẩn hóa zone bằng normalize()]
                  |
                  v
       <zone có trong tables?> --Sai--> [Trả "Vùng không hợp lệ: ..."]
                  | Đúng
                  v
    <weight là số (không phải bool) & > 0?> --Sai--> [Trả "Khối lượng không hợp lệ: ..."]
                  | Đúng
                  v
      <table_error(limits, fees) is None?> --Sai--> [Trả "Bảng cước lỗi (...): ..."]
                  | Đúng
                  v
       [vi_tri = bisect_left(limits, weight)]
                  |
                  v
          [Trả fees[vi_tri]]
```

## 5. Bộ dữ liệu thử

| Đầu vào | Kết quả mong đợi | Kết quả chạy thật |
|---|---|---|
| `quote("Nội thành", 500, TABLES)` | `22000` | `22000` |
| `quote(" ngoại thành ", 3000, TABLES)` | `42000` | `42000` |
| `quote("liên tỉnh", 3001, TABLES)` | `68000` | `68000` |
| `quote("LIÊN TỈNH", 120, TABLES)` | `32000` | `32000` |
| `quote("hải đảo", 800, TABLES)` | `"Vùng không hợp lệ: hải đảo"` | `"Vùng không hợp lệ: hải đảo"` |
| `quote("nội thành", 0, TABLES)` | `"Khối lượng không hợp lệ: 0"` | `"Khối lượng không hợp lệ: 0"` |
| `quote("nội thành", 700, {"nội thành": ([500, 500, 2000], [22000, 27000, 33000, 45000])})` | `"Bảng cước lỗi (nội thành): ngưỡng phải dương và tăng dần"` | Khớp hoàn toàn |
| `quote("nội thành", 700, {"nội thành": ([500, 1000], [22000, 27000])})` | `"Bảng cước lỗi (nội thành): số mức cước phải nhiều hơn số ngưỡng một"` | Khớp hoàn toàn |

## 6. Độ phức tạp và kiểm tra bảng một lần

- **Gọi `quote` một lần:** với $k$ là số mốc ngưỡng của vùng:
  - Kiểm tra `table_error`: **$O(k)$**.
  - Tra cứu `bisect_left`: **$O(\log k)$**.
  - Tổng cộng: **$O(k)$** thời gian, **$O(1)$** bộ nhớ phụ.
- **Tối ưu trong `quote_many` với $n$ đơn hàng và $z$ vùng:**
  - Nếu gọi `quote` lặp lại cho từng đơn thì kiểm tra `table_error` bị lặp thừa $n$ lần $\rightarrow$ **$O(n \cdot k)$**.
  - Bằng cách **tiền kiểm tra `table_error` đúng 1 lần cho mỗi vùng** lưu vào dict `bang_loi_theo_vung`, chi phí kiểm tra chỉ còn **$O(z \cdot k)$** (rất nhỏ). Sau đó mỗi đơn chỉ tốn **$O(\log k)$** để tra `bisect_left`.
  - Tổng độ phức tạp của `quote_many`: **$O(z \cdot k + n \log k)$** thời gian, **$O(z + n)$** bộ nhớ phụ — dễ dàng xử lý `100.000` đơn hàng dưới `2 giây`.