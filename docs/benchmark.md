# Kết quả đo hiệu năng

> Đây là số đo trên máy phát triển. Chạy `python main.py bench` để thay bằng số đo trên máy của bạn (AC4).

Đo lúc 2026-12-28 02:19, tổng cộng 25,7 giây. Dữ liệu sinh ngẫu nhiên, hạt giống 2026; mỗi phép tìm lấy trung bình trên 100 từ hoặc mã chọn ngẫu nhiên.

## Cấu hình máy

| Mục | Giá trị |
| --- | --- |
| Hệ điều hành | Linux-6.18.44-fc-v5796-x86_64-with-glibc2.39 |
| Bộ xử lý | Intel(R) Xeon(R) Processor @ 2.10GHz |
| Số luồng | 2 |
| Bộ nhớ | 7,8 GB |
| Python | 3.13.18 |
| SQLite | 3.55.0 |

## Tìm một từ trong từ vựng: tuần tự và nhị phân

| Cỡ dữ liệu | Tuần tự (ms) | Nhị phân (ms) | Nhanh hơn | Tuần tự (bước) | Nhị phân (bước) | Cùng kết quả |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1.000 | 0,252 | 0,0124 | 20,3 lần | 956 | 10,6 | Có |
| 10.000 | 1,66 | 0,0201 | 82,8 lần | 5.610 | 13,2 | Có |
| 100.000 | 13,5 | 0,0254 | 531 lần | 48.242 | 16,4 | Có |

- 1.000: 2.591 từ, nhị phân tốn nhiều nhất 12 bước.
- 10.000: 20.541 từ, nhị phân tốn nhiều nhất 15 bước.
- 100.000: 194.583 từ, nhị phân tốn nhiều nhất 18 bước.

## Tra mã nhãn: quét items.dat và tệp băm

| Cỡ dữ liệu | Quét items.dat (ms) | Tệp băm (ms) | Nhanh hơn | Quét items.dat (bước) | Tệp băm (bước) | Cùng kết quả |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1.000 | 0,0441 | 0,0022 | 20,5 lần | 519 | 1,6 | Có |
| 10.000 | 0,459 | 0,0033 | 141 lần | 4.983 | 1,9 | Có |
| 100.000 | 4,68 | 0,0033 | 1.409 lần | 49.750 | 2,3 | Có |

## Tìm món theo từ khóa: quét mọi món và tệp đảo ngược

| Cỡ dữ liệu | Quét mọi món (ms) | Tệp đảo ngược (ms) | Nhanh hơn | Quét mọi món (bước) | Tệp đảo ngược (bước) | Cùng kết quả |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1.000 | 0,991 | 0,0162 | 61,0 lần | 1.000 | 16,5 | Có |
| 10.000 | 10,4 | 0,0258 | 403 lần | 10.000 | 28,0 | Có |
| 100.000 | 109,8 | 0,0318 | 3.457 lần | 100.000 | 17,5 | Có |

Ghi chú: số bước của tệp đảo ngược = bước tìm nhị phân + số món chứa từ.

## Sắp xếp kết quả: nổi bọt và trộn

| Cỡ dữ liệu | Nổi bọt (ms) | Trộn (ms) | Nhanh hơn | Nổi bọt (bước) | Trộn (bước) | Cùng kết quả |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1.000 | 43,7 | 1,39 | 31,5 lần | 499.422 | 8.705 | Có |
| 10.000 | 5.338 | 21,3 | 251 lần | 49.960.284 | 120.335 | Có |
| 100.000 | không đo | 345,9 | không đo | không đo | 1.536.380 | không đo |

- 100.000: nổi bọt không đo ở cỡ này vì sẽ lâu gấp khoảng 100 lần.

## Chọn món để bán: vét cạn có cắt nhánh và tham lam

| Cỡ dữ liệu | Vét cạn có cắt nhánh (ms) | Tham lam (ms) | Nhanh hơn | Vét cạn có cắt nhánh (bước) | Tham lam (bước) | Cùng kết quả |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 10 | 0,109 | 0,0099 | 11,1 lần | 249 | 32 | không so |
| 15 | 0,142 | 0,0138 | 10,3 lần | 503 | 56 | không so |
| 20 | 2,15 | 0,0196 | 110 lần | 10.478 | 84 | không so |

- 10: tham lam đạt 99,9% phương án tốt nhất; cây đầy đủ có 2.047 trạng thái.
- 15: tham lam đạt 100,0% phương án tốt nhất; cây đầy đủ có 65.535 trạng thái.
- 20: tham lam đạt 99,2% phương án tốt nhất; cây đầy đủ có 2.097.151 trạng thái.

## Lập chỉ mục và tìm trọn vẹn

Mức cần đạt theo đặc tả, với 10.000 món: tìm dưới 100 ms, lập lại chỉ mục dưới 5 giây.

| Số món | Số từ vựng | Lập chỉ mục (ms) | Tìm trung bình (ms) | Tìm lâu nhất (ms) | Dung lượng (KB) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1.000 | 2.591 | 23,4 | 0,630 | 1,01 | 350 |
| 10.000 | 20.541 | 274,2 | 0,747 | 2,62 | 3.079 |
| 100.000 | 194.583 | 3.194 | 0,644 | 1,06 | 29.932 |

## Hàm băm: số lần dò trung bình

| Số mã | FNV-1a | Nhân 31 |
| ---: | ---: | ---: |
| 1.000 | 1,7 | 16,3 |
| 10.000 | 2,0 | 11,7 |
| 100.000 | 2,3 | 135,0 |
