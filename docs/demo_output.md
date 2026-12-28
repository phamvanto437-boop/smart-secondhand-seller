# Kết quả chạy các lệnh ở mục 9

Tạo bằng `python tools/demo.py`, trên kho riêng `data/demo_run`.

```
> python main.py import data/seed/items.csv --date 2026-12-28
Mã      Tên                  Giá gợi ý        Khoảng giá  Giá sàn  Xử lý
------  -------------------  ---------  ----------------  -------  -------
DT0001  Laptop Acer 14 inch      9.600  8.640 đến 10.560    5.760  BÁN
DT0002  Tai nghe hỏng              270       240 đến 300      160  TÁI CHẾ
DT0003  Màn hình 24 inch         1.540   1.390 đến 1.690      920  BÁN
NT0001  書桌 IKEA                1.370   1.230 đến 1.510      820  BÁN
NT0002  Bàn học gấp gọn            450       410 đến 500      270  BÁN
NT0003  Desk 100 cm                730       660 đến 800      440  BÁN
GD0001  電鍋 大同                  940     850 đến 1.030      560  BÁN
GD0002  Quạt đứng                  400       360 đến 440      240  BÁN
QA0001  Áo khoác mùa đông          950     860 đến 1.050      570  BÁN
QA0002  Áo thun cũ                  40         40 đến 40       20  TẶNG
SA0001  Sách 計算機概論            450       410 đến 500      270  BÁN
KH0001  Xe đạp                   1.680   1.510 đến 1.850    1.010  BÁN

Lý do:
  DT0001  còn dùng được; 20.000 x 0,8^2 x 0,75 x 1,00 = 9.600, làm tròn 9.600
  DT0002  không còn dùng được (L1); giá tham khảo 1.200 x 0,8^2 x 0,35 x 1,00 = 269, làm tròn 270
  DT0003  còn dùng được; 4.000 x 0,8^3 x 0,75 x 1,00 = 1.536, làm tròn 1.540
  NT0001  còn dùng được; 2.500 x 0,9^3 x 0,75 x 1,00 = 1.367, làm tròn 1.370
  NT0002  còn dùng được; 900 x 0,9^1 x 0,55 x 1,00 = 446, làm tròn 450
  NT0003  còn dùng được; 1.200 x 0,9^2 x 0,75 x 1,00 = 729, làm tròn 730
  GD0001  còn dùng được; 2.400 x 0,85^4 x 0,75 x 1,00 = 940, làm tròn 940
  GD0002  còn dùng được; 1.000 x 0,85^2 x 0,55 x 1,00 = 397, làm tròn 400
  QA0001  còn dùng được; 1.500 x 0,7^1 x 0,90 x 1,00 = 945, làm tròn 950
  QA0002  giá gợi ý dưới 100 và tình trạng kém (L2); 300 x 0,7^3 x 0,35 x 1,00 = 36, làm tròn 40
  SA0001  còn dùng được; 800 x 0,75^1 x 0,75 x 1,00 = 450, làm tròn 450
  KH0001  còn dùng được; 3.500 x 0,8^2 x 0,75 x 1,00 = 1.680, làm tròn 1.680

Đã nhập 12 món: 10 bán, 1 tặng, 1 tái chế
```

```
> python main.py add "書桌 IKEA" --cat NT --price 2500 --years 3 --cond tot --desc "bàn trắng 120 cm" --date 2026-12-28
Đã thêm NT0004: 書桌 IKEA
Giá gợi ý : 1.370 NT$ (khoảng 1.230 đến 1.510, giá sàn 820)
Xử lý     : BÁN
Lý do     : còn dùng được; 2.500 x 0,9^3 x 0,75 x 1,00 = 1.367, làm tròn 1.370
```

```
> python main.py find 書桌
Đã lập lại chỉ mục: chưa có chỉ mục
Từ khóa: "書桌" (mở rộng: desk, bàn học)
1. NT0002  Bàn học gấp gọn    450 NT$   tạm được
2. NT0003  Desk 100 cm        730 NT$   tốt
3. NT0001  書桌 IKEA        1.370 NT$   tốt
4. NT0004  書桌 IKEA        1.370 NT$   tốt
Tìm thấy 4 món
```

```
> python main.py find "ban hoc"
Từ khóa: "ban hoc" (mở rộng: 書桌, desk, bàn học)
1. NT0002  Bàn học gấp gọn    450 NT$   tạm được
2. NT0003  Desk 100 cm        730 NT$   tốt
3. NT0001  書桌 IKEA        1.370 NT$   tốt
4. NT0004  書桌 IKEA        1.370 NT$   tốt
Tìm thấy 4 món
```

```
> python main.py find "bàn học" --max 1000 --sort price
Từ khóa: "bàn học" (mở rộng: 書桌, desk), giá tối đa 1.000 NT$
1. NT0002  Bàn học gấp gọn  450 NT$   tạm được
2. NT0003  Desk 100 cm      730 NT$   tốt
Tìm thấy 2 món
```

```
> python main.py show NT0001
NT0001  (tệp băm: 1 lần dò)
  Tên             書桌 IKEA
  Mô tả           bàn trắng 120 cm
  Nhóm hàng       Nội thất (NT)
  Tình trạng      Tốt
  Giá mua         2.500 NT$, đã dùng 3 năm
  Trạng thái      đang bán
  Giá hiện tại    1.370 NT$ (giá ban đầu khi hệ số bằng 1: 1.370, giá sàn 820)
  Ngày nhập       2026-12-28
  Rà soát kế tiếp 2027-01-04
  Lý do           còn dùng được; 2.500 x 0,9^3 x 0,75 x 1,00 = 1.367, làm tròn 1.370
  Lịch sử giá
    2026-12-28  1.370             còn dùng được; 2.500 x 0,9^3 x 0,75 x 1,00 = 1.367, làm tròn 1.370
```

```
> python main.py plan --hours 4 --exact
Tham lam: 15.560 NT$, 215/240 phút
  DT0001, KH0001, QA0001, DT0003, GD0001, SA0001, GD0002
Vét cạn : 16.080 NT$, 230/240 phút
  DT0001, KH0001, QA0001, DT0003, GD0001, NT0001
Chênh lệch 520 NT$
Vét cạn đã xét 215 trạng thái, cây đầy đủ có 4.095
```

```
> python main.py review --date 2026-12-31
Rà soát ngày 2026-12-31, chu kỳ 7 ngày
Không có món nào đến hạn, giá giữ nguyên
Hệ số thị trường: chưa nhóm nào đủ 3 món đã bán, giữ 1,00
```

```
> python main.py review --date 2027-01-04
Rà soát ngày 2027-01-04, chu kỳ 7 ngày
  DT0001  Laptop Acer 14 inch
      chưa bán được, giảm 10% (L4): 9.600 xuống 8.640, giá sàn 5.760
  DT0003  Màn hình 24 inch
      chưa bán được, giảm 10% (L4): 1.540 xuống 1.390, giá sàn 920
  NT0001  書桌 IKEA
      chưa bán được, giảm 10% (L4): 1.370 xuống 1.230, giá sàn 820
  NT0002  Bàn học gấp gọn
      chưa bán được, giảm 10% (L4): 450 xuống 410, giá sàn 270
  NT0003  Desk 100 cm
      chưa bán được, giảm 10% (L4): 730 xuống 660, giá sàn 440
  GD0001  電鍋 大同
      chưa bán được, giảm 10% (L4): 940 xuống 850, giá sàn 560
  GD0002  Quạt đứng
      chưa bán được, giảm 10% (L4): 400 xuống 360, giá sàn 240
  QA0001  Áo khoác mùa đông
      chưa bán được, giảm 10% (L4): 950 xuống 860, giá sàn 570
  SA0001  Sách 計算機概論
      chưa bán được, giảm 10% (L4): 450 xuống 410, giá sàn 270
  KH0001  Xe đạp
      chưa bán được, giảm 10% (L4): 1.680 xuống 1.510, giá sàn 1.010
  NT0004  書桌 IKEA
      chưa bán được, giảm 10% (L4): 1.370 xuống 1.230, giá sàn 820
Đến hạn 11 món: hạ giá 11, chuyển sang tặng 0, giữ giá 0
Hệ số thị trường: chưa nhóm nào đủ 3 món đã bán, giữ 1,00
```

```
> python main.py sold NT0001 --price 1200 --date 2027-01-05
Đã bán NT0001: 書桌 IKEA, thu 1.200 NT$ (bằng 88% giá ban đầu 1.370)
Hệ số thị trường nhóm Nội thất: giữ 1,00, cần bán thêm 2 món nữa mới học được
```

```
> python main.py sold NT0002 --price 400 --date 2027-01-05
Đã bán NT0002: Bàn học gấp gọn, thu 400 NT$ (bằng 89% giá ban đầu 450)
Hệ số thị trường nhóm Nội thất: giữ 1,00, cần bán thêm 1 món nữa mới học được
```

```
> python main.py sold NT0003 --price 600 --date 2027-01-05
Đã bán NT0003: Desk 100 cm, thu 600 NT$ (bằng 82% giá ban đầu 730)
Hệ số thị trường nhóm Nội thất: 1,00 -> 0,86, học từ 3 món bán gần nhất
```

```
> python main.py done QA0002 --date 2027-01-05
QA0002: Áo thun cũ. Đã tặng ngày 2027-01-05
```

```
> python main.py report
Nhóm hàng  Tổng món  Đã bán  Tiền thu (NT$)  Tỉ lệ giá bán
---------  --------  ------  --------------  -------------
Điện tử           3       0               0       chưa bán
Nội thất          4       3           2.200           0,86
Quần áo           2       0               0       chưa bán
Gia dụng          2       0               0       chưa bán
Sách              1       0               0       chưa bán
Khác              1       0               0       chưa bán

Tổng thu 2.200 NT$ từ 3 món đã bán, 1 món đã tặng, 0 món đã tái chế
Còn lại: 8 đang bán, 0 chờ tặng, 1 chờ tái chế

Hệ số thị trường, áp dụng cho món nhập sau này:
  Điện tử    1,00  (mới bán 0 món, cần 3)
  Nội thất   0,86  (trung bình 3 món bán gần nhất)
  Quần áo    1,00  (mới bán 0 món, cần 3)
  Gia dụng   1,00  (mới bán 0 món, cần 3)
  Sách       1,00  (mới bán 0 món, cần 3)
  Khác       1,00  (mới bán 0 món, cần 3)
```

```
> python main.py config --move-out 2027-01-20
Hạn dọn nhà: 2027-01-20. Khi còn dưới 14 ngày, chu kỳ rà soát rút từ 7 xuống 3 ngày.
Các ngưỡng khác nằm trong ./data/demo_run/config.json
```

```
> python main.py review --date 2027-01-08
Rà soát ngày 2027-01-08, chu kỳ 3 ngày
Hạn dọn nhà 2027-01-20: còn 12 ngày tới hạn dọn nhà, rút ngắn chu kỳ
  DT0001  Laptop Acer 14 inch
      chưa bán được, giảm 10% (L4): 8.640 xuống 7.780, giá sàn 5.760
  DT0003  Màn hình 24 inch
      chưa bán được, giảm 10% (L4): 1.390 xuống 1.250, giá sàn 920
  GD0001  電鍋 大同
      chưa bán được, giảm 10% (L4): 850 xuống 770, giá sàn 560
  GD0002  Quạt đứng
      chưa bán được, giảm 10% (L4): 360 xuống 320, giá sàn 240
  QA0001  Áo khoác mùa đông
      chưa bán được, giảm 10% (L4): 860 xuống 770, giá sàn 570
  SA0001  Sách 計算機概論
      chưa bán được, giảm 10% (L4): 410 xuống 370, giá sàn 270
  KH0001  Xe đạp
      chưa bán được, giảm 10% (L4): 1.510 xuống 1.360, giá sàn 1.010
  NT0004  書桌 IKEA
      chưa bán được, giảm 10% (L4): 1.230 xuống 1.110, giá sàn 820
Đến hạn 8 món: hạ giá 8, chuyển sang tặng 0, giữ giá 0
Hệ số thị trường: Nội thất 0,8622 (3 món)
```

```
> python main.py index
Đã lập chỉ mục trong 1,8 ms
Tệp            Bản ghi  Byte mỗi bản ghi  Tổng byte
-------------  -------  ----------------  ---------
items.dat           13                64        832
vocab.idx          107                80      8.560
postings.dat       129                 6        774
code_hash.dat       19                16        304
```

```
> python main.py bench --quick --output data/demo_run/benchmark.md
  1.000 món: sinh dữ liệu và lập chỉ mục
  1.000 món: tìm từ trong 2.591 từ vựng
  1.000 món: tra mã nhãn
  1.000 món: tìm món theo từ khóa
  1.000 món: tìm trọn vẹn như lệnh find
  1.000 phần tử: sắp xếp
  10.000 món: sinh dữ liệu và lập chỉ mục
  10.000 món: tìm từ trong 20.541 từ vựng
  10.000 món: tra mã nhãn
  10.000 món: tìm món theo từ khóa
  10.000 món: tìm trọn vẹn như lệnh find
  10.000 phần tử: sắp xếp
  Kế hoạch với 10 món
  Kế hoạch với 15 món
  Kế hoạch với 20 món

# Kết quả đo hiệu năng

Đo lúc 2026-12-28 02:20, tổng cộng 7,7 giây. Dữ liệu sinh ngẫu nhiên, hạt giống 2026; mỗi phép tìm lấy trung bình trên 100 từ hoặc mã chọn ngẫu nhiên.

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
| 1.000 | 0,290 | 0,0140 | 20,7 lần | 956 | 10,6 | Có |
| 10.000 | 1,64 | 0,0201 | 81,4 lần | 5.610 | 13,2 | Có |

- 1.000: 2.591 từ, nhị phân tốn nhiều nhất 12 bước.
- 10.000: 20.541 từ, nhị phân tốn nhiều nhất 15 bước.

## Tra mã nhãn: quét items.dat và tệp băm

| Cỡ dữ liệu | Quét items.dat (ms) | Tệp băm (ms) | Nhanh hơn | Quét items.dat (bước) | Tệp băm (bước) | Cùng kết quả |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1.000 | 0,0478 | 0,0028 | 17,3 lần | 519 | 1,6 | Có |
| 10.000 | 0,455 | 0,0028 | 164 lần | 4.983 | 1,9 | Có |

## Tìm món theo từ khóa: quét mọi món và tệp đảo ngược

| Cỡ dữ liệu | Quét mọi món (ms) | Tệp đảo ngược (ms) | Nhanh hơn | Quét mọi món (bước) | Tệp đảo ngược (bước) | Cùng kết quả |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1.000 | 1,12 | 0,0179 | 62,6 lần | 1.000 | 16,5 | Có |
| 10.000 | 10,5 | 0,0249 | 420 lần | 10.000 | 28,0 | Có |

Ghi chú: số bước của tệp đảo ngược = bước tìm nhị phân + số món chứa từ.

## Sắp xếp kết quả: nổi bọt và trộn

| Cỡ dữ liệu | Nổi bọt (ms) | Trộn (ms) | Nhanh hơn | Nổi bọt (bước) | Trộn (bước) | Cùng kết quả |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1.000 | 45,3 | 1,48 | 30,6 lần | 499.422 | 8.705 | Có |
| 10.000 | 5.614 | 21,6 | 259 lần | 49.960.284 | 120.335 | Có |

## Chọn món để bán: vét cạn có cắt nhánh và tham lam

| Cỡ dữ liệu | Vét cạn có cắt nhánh (ms) | Tham lam (ms) | Nhanh hơn | Vét cạn có cắt nhánh (bước) | Tham lam (bước) | Cùng kết quả |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 10 | 0,109 | 0,0107 | 10,2 lần | 249 | 32 | không so |
| 15 | 0,160 | 0,0146 | 10,9 lần | 503 | 56 | không so |
| 20 | 2,18 | 0,0209 | 104 lần | 10.478 | 84 | không so |

- 10: tham lam đạt 99,9% phương án tốt nhất; cây đầy đủ có 2.047 trạng thái.
- 15: tham lam đạt 100,0% phương án tốt nhất; cây đầy đủ có 65.535 trạng thái.
- 20: tham lam đạt 99,2% phương án tốt nhất; cây đầy đủ có 2.097.151 trạng thái.

## Lập chỉ mục và tìm trọn vẹn

Mức cần đạt theo đặc tả, với 10.000 món: tìm dưới 100 ms, lập lại chỉ mục dưới 5 giây.

| Số món | Số từ vựng | Lập chỉ mục (ms) | Tìm trung bình (ms) | Tìm lâu nhất (ms) | Dung lượng (KB) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1.000 | 2.591 | 27,3 | 0,682 | 0,943 | 350 |
| 10.000 | 20.541 | 261,4 | 0,774 | 2,72 | 3.079 |

## Hàm băm: số lần dò trung bình

| Số mã | FNV-1a | Nhân 31 |
| ---: | ---: | ---: |
| 1.000 | 1,7 | 16,3 |
| 10.000 | 2,0 | 11,7 |

Đã ghi data/demo_run/benchmark.md
```
