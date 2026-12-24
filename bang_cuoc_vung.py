"""Tính cước theo vùng và khối lượng cho GHN: mỗi vùng một bảng ngưỡng, tra mức bằng bisect."""
from bisect import bisect_left

TABLES = {
    "nội thành": ([500, 1000, 2000, 5000], [22000, 27000, 33000, 45000, 60000]),
    "ngoại thành": ([500, 1000, 3000], [30000, 35000, 42000, 65000]),
    "liên tỉnh": ([500, 1000, 2000, 3000, 5000], [32000, 37000, 45000, 52000, 68000, 90000]),
}


def normalize(text):
    """Có sẵn. Bỏ khoảng trắng hai đầu, đổi sang chữ thường."""
    return text.strip().lower()


def table_error(limits, fees):
    """None nếu bảng hợp lệ (ngưỡng dương, tăng ngặt; số mức cước = số ngưỡng + 1), ngược lại chuỗi lý do."""
    # Số mức cước bắt buộc phải nhiều hơn số mốc ngưỡng đúng 1 mức
    if len(fees) != len(limits) + 1:
        return "số mức cước phải nhiều hơn số ngưỡng một"

    # Các ngưỡng phải là số dương và tăng ngặt (ngưỡng sau lớn hơn ngưỡng trước)
    for vi_tri, nguong in enumerate(limits):
        if nguong <= 0:
            return "ngưỡng phải dương và tăng dần"
        if vi_tri > 0 and nguong <= limits[vi_tri - 1]:
            return "ngưỡng phải dương và tăng dần"

    return None


def quote(zone, weight, tables):
    """Cước (đồng) của một kiện theo vùng và khối lượng (gam); dữ liệu sai trả chuỗi thông báo."""
    # Chuẩn hóa tên vùng trước khi tra cứu
    vung_chuan_hoa = normalize(zone) if isinstance(zone, str) else str(zone)

    # Kiểm tra vùng có tồn tại trong bảng cước không
    if vung_chuan_hoa not in tables:
        return f"Vùng không hợp lệ: {vung_chuan_hoa}"

    # Kiểm tra khối lượng hợp lệ (phải là số và lớn hơn 0)
    if not isinstance(weight, (int, float)) or isinstance(weight, bool) or weight <= 0:
        return f"Khối lượng không hợp lệ: {weight}"

    cac_nguong, cac_muc_cuoc = tables[vung_chuan_hoa]

    # Kiểm tra tính hợp lệ của bảng cước
    loi_bang = table_error(cac_nguong, cac_muc_cuoc)
    if loi_bang is not None:
        return f"Bảng cước lỗi ({vung_chuan_hoa}): {loi_bang}"

    # Tra cứu mức cước bằng bisect_left: khoảng (ngưỡng_trước, ngưỡng_hiện_tại]
    vi_tri = bisect_left(cac_nguong, weight)
    return cac_muc_cuoc[vi_tri]


def quote_many(orders, tables):
    """Dòng cước của từng đơn (mã, vùng, gam) và dòng tổng; đơn lỗi in lý do, không cộng vào tổng."""
    danh_sach_dong = []
    tong_cuoc = 0

    # Tiền kiểm tra tính hợp lệ của các bảng cước để tối ưu tốc độ khi xử lý nhiều đơn
    bang_loi_theo_vung = {}
    for ten_vung, (cac_nguong, cac_muc_cuoc) in tables.items():
        bang_loi_theo_vung[ten_vung] = table_error(cac_nguong, cac_muc_cuoc)

    for ma_don, vung, khoi_luong in orders:
        vung_chuan_hoa = normalize(vung) if isinstance(vung, str) else str(vung)

        # 1. Kiểm tra vùng hợp lệ
        if vung_chuan_hoa not in tables:
            danh_sach_dong.append(f"{ma_don} | lỗi: Vùng không hợp lệ: {vung_chuan_hoa}")
            continue

        # 2. Kiểm tra khối lượng hợp lệ
        if not isinstance(khoi_luong, (int, float)) or isinstance(khoi_luong, bool) or khoi_luong <= 0:
            danh_sach_dong.append(f"{ma_don} | lỗi: Khối lượng không hợp lệ: {khoi_luong}")
            continue

        # 3. Kiểm tra bảng cước của vùng
        loi_bang = bang_loi_theo_vung[vung_chuan_hoa]
        if loi_bang is not None:
            danh_sach_dong.append(f"{ma_don} | lỗi: Bảng cước lỗi ({vung_chuan_hoa}): {loi_bang}")
            continue

        # 4. Tra cứu mức cước và cộng dồn vào tổng
        cac_nguong, cac_muc_cuoc = tables[vung_chuan_hoa]
        vi_tri = bisect_left(cac_nguong, khoi_luong)
        cuoc_don = cac_muc_cuoc[vi_tri]
        tong_cuoc += cuoc_don
        danh_sach_dong.append(f"{ma_don} | {vung_chuan_hoa} | {khoi_luong} g | {cuoc_don}")

    # Thêm dòng tổng cước ở cuối danh sách kết quả
    danh_sach_dong.append(f"Tổng cước: {tong_cuoc}")
    return danh_sach_dong


if __name__ == "__main__":
    orders = [("GH101", "Nội thành", 500), ("GH102", " ngoại thành ", 3000), ("GH103", "liên tỉnh", 3001),
              ("GH104", "LIÊN TỈNH", 120), ("GH105", "hải đảo", 800), ("GH106", "nội thành", 0)]
    for line in quote_many(orders, TABLES):
        print(line)
    broken = {"nội thành": ([500, 500, 2000], [22000, 27000, 33000, 45000])}
    print(quote("nội thành", 700, broken))
    print(quote("nội thành", 700, {"nội thành": ([500, 1000], [22000, 27000])}))
