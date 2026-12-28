# Đặc tả: Hệ thống thanh lý đồ cũ thông minh

Smart Second-hand Seller · 智慧二手物品出清系統 · Phiên bản 1.0 · 27 thg 12, 2026

## 1. Tổng quan

Hệ thống giúp một người có nhiều đồ cũ trong nhà biết món nào nên bán, bán giá bao nhiêu, món nào nên tặng hoặc tái chế, và nên xử lý món nào trước khi hết thời gian. Chương trình chạy bằng dòng lệnh trên máy cá nhân, không cần mạng.

**Vấn đề cần giải quyết**

- Đồ cũ để lâu trong nhà vì chủ không biết còn đáng giá bao nhiêu.
- Đặt giá quá cao thì không ai mua, đặt quá thấp thì thiệt.
- Đăng bán xong rồi quên, không hạ giá khi món đồ ế.
- Khi sắp chuyển nhà, thời gian ít mà đồ nhiều, không biết ưu tiên món nào.
- Người mua hỏi bằng tiếng Trung, Anh hoặc Việt, còn danh sách chỉ ghi một thứ tiếng.

**Người dùng mục tiêu:** hộ gia đình và sinh viên thuê nhà, đặc biệt là sinh viên quốc tế ở Đài Loan sắp chuyển phòng hoặc về nước, có khoảng 20 đến 300 món cần thanh lý.

**Kịch bản sử dụng tiêu biểu**

1. Người bán nhập món đồ: tên, nhóm hàng, giá mua, số năm đã dùng, tình trạng. Hệ thống trả về giá gợi ý, khoảng giá và cách xử lý kèm lý do.
2. Có người hỏi mua, người bán gõ `書桌`, `desk` hoặc `bàn học` và thấy ngay các món còn hàng.
3. Mỗi tuần người bán chạy lệnh rà soát, hệ thống tự hạ giá các món ế. Khi sắp chuyển nhà, hệ thống chọn những món đáng bán nhất trong số giờ còn lại.

**Khác gì so với đăng bài lên mạng xã hội:** trang đăng tin chỉ hiển thị giá do người bán tự nghĩ ra. Hệ thống này tính giá có căn cứ, tự quyết định cách xử lý, tự điều chỉnh theo thời gian và học từ những món đã bán.

## 2. Phạm vi

Bản nộp là một chương trình dòng lệnh cho một người bán, dữ liệu lưu trên máy.

**Trong phạm vi**

- Nhập, sửa, xem và đánh dấu trạng thái món đồ, mỗi món có mã nhãn để dán lên đồ vật (ví dụ `NT0001`).
- Gợi ý giá, khoảng giá và cách xử lý (bán, tặng, tái chế) kèm lý do.
- Tìm món bằng tiếng Trung phồn thể, tiếng Anh hoặc tiếng Việt, có thể gõ không dấu.
- Tự hạ giá món ế theo chu kỳ, không xuống dưới giá sàn.
- Chọn danh sách món nên bán trong quỹ thời gian có hạn.
- Ghi nhận món đã bán, báo cáo tiền thu về, điều chỉnh giá theo dữ liệu bán thật.
- Đo và so sánh hiệu năng của các thuật toán.

**Ngoài phạm vi (có thể mở rộng sau)**

- Tài khoản, đăng nhập, nhiều người bán, chat, thanh toán, giao hàng.
- Tự đăng bài hoặc tự lấy giá từ các trang bán hàng.
- Nhận diện món đồ hoặc đánh giá tình trạng từ ảnh.
- Giao diện web và ứng dụng điện thoại.

**“AI” trong project này là gì:** theo Ch.20, AI gồm biểu diễn tri thức (bảng khấu hao, bảng tên gọi ba thứ tiếng, luật), tìm kiếm trong không gian trạng thái (chọn món để bán) và tác tử phần mềm (tự rà soát và điều chỉnh giá). Hệ thống không dùng mô hình ngôn ngữ lớn và không gọi dịch vụ trả phí.

## 3. Yêu cầu chức năng

Có 14 chức năng, trong đó 11 chức năng bắt buộc đã đủ để phủ cả 5 chương.

| Mã | Chức năng | Mô tả | Ưu tiên |
| --- | --- | --- | --- |
| FR1 | Nhập món đồ | Nhập từng món bằng lệnh hoặc nhập hàng loạt từ tệp CSV; tự cấp mã nhãn theo nhóm hàng. | Bắt buộc |
| FR2 | Gợi ý giá | Tính giá gợi ý, khoảng giá và giá sàn theo mục 8.1. | Bắt buộc |
| FR3 | Gợi ý cách xử lý | Chọn bán, tặng hoặc tái chế theo luật ở mục 8.2, luôn in lý do. | Bắt buộc |
| FR4 | Lập chỉ mục | Ghi bốn tệp chỉ mục xuống đĩa; tự lập lại khi dữ liệu thay đổi. | Bắt buộc |
| FR5 | Tìm theo từ khóa | Tìm trong tên và mô tả; lọc theo giá và nhóm hàng; sắp theo độ khớp hoặc giá. | Bắt buộc |
| FR6 | Tìm ba thứ tiếng | Tiếng Trung phồn thể, Anh, Việt; gõ một thứ tiếng ra được món ghi bằng thứ tiếng khác nhờ bảng tên gọi. | Bắt buộc |
| FR7 | Tra theo mã nhãn | Gõ mã dán trên món đồ để xem chi tiết và lịch sử giá, tra bằng tệp băm. | Bắt buộc |
| FR8 | Rà soát và hạ giá | Hạ giá món đến hạn, dừng ở giá sàn, ghi lịch sử giá. | Bắt buộc |
| FR9 | Kế hoạch thanh lý | Chọn các món nên bán trong số giờ cho trước bằng cách tham lam. | Bắt buộc |
| FR10 | Đo hiệu năng | So sánh các cặp thuật toán ở mục 8.7, in bảng thời gian. | Bắt buộc |
| FR11 | Ghi nhận và báo cáo | Ghi món đã bán, đã tặng, đã tái chế; báo cáo tiền thu theo nhóm hàng. | Bắt buộc |
| FR12 | Học từ giá bán thật | Điều chỉnh giá gợi ý theo hệ số thị trường của từng nhóm (mục 8.4). | Nên có |
| FR13 | So sánh với vét cạn | Tìm phương án tốt nhất cho FR9 bằng vét cạn, so với tham lam. | Nên có |
| FR14 | Hạn dọn nhà | Khi còn dưới 14 ngày tới hạn, rút chu kỳ hạ giá từ 7 xuống 3 ngày. | Nên có |

## 4. Yêu cầu phi chức năng

Chương trình phải chạy được trên laptop bình thường, không cần mạng, và mọi gợi ý đều giải thích được.

- **Chạy offline:** không cần tài khoản, không dùng dịch vụ trả phí, dữ liệu nằm trong thư mục project.
- **Tốc độ:** với 10.000 món, tìm một từ khóa dưới 100 ms và lập lại chỉ mục dưới 5 giây.
- **Giải thích được:** mỗi giá và mỗi cách xử lý đều in kèm lý do; không có kết quả nào chỉ là một con số trơ trọi.
- **Người bán quyết định cuối cùng:** hệ thống chỉ gợi ý; người bán có thể đặt giá khác.
- **Hiển thị đúng ba thứ tiếng:** mọi tệp ghi bằng UTF-8; đầu ra màn hình đặt về UTF-8 để chữ Hán và dấu tiếng Việt không bị lỗi trên Windows.
- **An toàn dữ liệu:** ghi nhiều bảng cùng lúc phải nằm trong một giao dịch; tệp chỉ mục hỏng thì lập lại được từ cơ sở dữ liệu.
- **Dễ trình bày:** mỗi chương nằm trong mô đun riêng, mỗi hàm có chú thích ghi chương và độ phức tạp.

## 5. Ánh xạ 5 chương vào project

Mỗi chương có kỹ thuật, chỗ dùng và hàm cụ thể để mở ra khi bảo vệ. Đây là bảng quan trọng nhất của tài liệu.

| Chương | Kỹ thuật | Dùng để làm gì trong project | Nơi cài đặt |
| --- | --- | --- | --- |
| Ch.8 Thuật toán | Tìm nhị phân, sắp xếp nổi bọt, sắp xếp trộn | Tìm từ khóa trong tệp từ vựng đã sắp xếp; sắp kết quả theo độ khớp hoặc giá | `search.binary_search()`, `sorting.bubble_sort()`, `sorting.merge_sort()` |
| Ch.9 Hiệu quả | Big-O và đo thời gian thật | So sánh tuần tự với nhị phân, nổi bọt với trộn, quét cả kho với dùng chỉ mục, tham lam với vét cạn | `bench.py`, `docs/benchmark.md` |
| Ch.14 Cấu trúc tệp | Bản ghi cố định, tệp chỉ mục, tệp đảo ngược, tệp băm và xử lý đụng độ | Tìm món theo từ khóa bằng tệp đảo ngược; tra mã nhãn bằng tệp băm; sửa giá tại chỗ trong bản ghi cố định | `storage.py`, `indexer.py`, `data/index/` |
| Ch.15 Cơ sở dữ liệu | Mô hình quan hệ, khóa ngoại, JOIN, view, giao dịch | Lưu món đồ, giá đang bán, lịch sử giá, món đã bán; lọc món đến hạn rà soát; báo cáo tiền thu | `db.py`, `data/app.db` |
| Ch.20 Trí tuệ nhân tạo | Biểu diễn tri thức, không gian trạng thái, tác tử phần mềm | Định giá và chọn cách xử lý bằng luật; chọn tập món để bán trong thời gian có hạn; tự hạ giá và học từ giá bán thật | `pricing.py`, `agent.py`, `planner.py` |

**Vì sao cần cả bốn thành phần**

- Thiếu cấu trúc tệp: mỗi lần tìm phải đọc hết cả kho.
- Thiếu cơ sở dữ liệu: không nối được món đồ với lịch sử giá và tiền bán, không làm được báo cáo.
- Thiếu thuật toán: có dữ liệu nhưng không tìm nhanh, không xếp hạng được và không chứng minh được hiệu quả.
- Thiếu AI: chỉ còn là danh sách đồ cũ; người bán vẫn phải tự nghĩ giá, tự nhớ hạ giá và tự chọn món nào bán trước.

## 6. Kiến trúc và luồng xử lý

Chương trình có hai lớp xử lý nằm trên hai nơi lưu trữ. Cơ sở dữ liệu giữ bản gốc; tệp chỉ mục là bản dẫn xuất để tìm nhanh và luôn lập lại được.

![Diagram: Tìm kiếm đọc tệp chỉ mục, tác tử AI làm việc với cơ sở dữ liệu (kiến trúc hệ thống · 2 lớp xử lý, 2 nơi lưu trữ)](images/chart-e14c0131995fef13.png)

+ main.py · nhận lệnh: add, find, show, review, plan, sold, report, bench
+ Tìm kiếm · Ch.8, Ch.9
  + normalize.py: tách từ Trung, Anh, Việt
  + search.py: tìm nhị phân, tính độ khớp, lọc
  + sorting.py: sắp xếp nổi bọt và trộn
+ Tác tử AI · Ch.20 (highlighted)
  + pricing.py: định giá, học từ giá bán thật
  + agent.py: chọn cách xử lý, tự hạ giá
  + planner.py: chọn món bán trong số giờ có hạn
+ Tệp chỉ mục · Ch.14
  + vocab.idx: từ vựng đã sắp xếp
  + postings.dat: từ khóa dẫn tới các món
  + items.dat: thẻ tóm tắt của từng món
  + code\_hash.dat: mã nhãn dẫn tới thẻ
+ Cơ sở dữ liệu · Ch.15
  + app.db (SQLite): 7 bảng, 1 view
  + món đồ, giá đang bán, lịch sử giá, đã bán
  + tri thức: khấu hao, tình trạng, tên gọi
  + đây là nguồn dữ liệu gốc
+ lập lại chỉ mục
+ main.py → Tìm kiếm · Ch.8, Ch.9
+ main.py → Tác tử AI · Ch.20
+ Tìm kiếm · Ch.8, Ch.9 → Tệp chỉ mục · Ch.14
+ Tác tử AI · Ch.20 ↔ Cơ sở dữ liệu · Ch.15
+ Cơ sở dữ liệu · Ch.15 → Tệp chỉ mục · Ch.14

Phần tìm kiếm chỉ chạm tới cơ sở dữ liệu một lần, để lấy bảng tên gọi ba thứ tiếng.

**Luồng A: nhập một món đồ**

1. Kiểm tra dữ liệu: giá mua lớn hơn 0, nhóm hàng và tình trạng có trong bảng.
2. Tính giá gợi ý, khoảng giá và giá sàn (mục 8.1).
3. Chọn cách xử lý theo luật và soạn câu lý do (mục 8.2).
4. Ghi `items`, `listings`, `price_history` trong một giao dịch, rồi đánh dấu chỉ mục đã cũ.

**Luồng B: tìm món theo từ khóa**

1. Nếu chỉ mục đã cũ thì lập lại.
2. Mở rộng từ khóa bằng bảng tên gọi: `書桌` thành `書桌`, `desk`, `bàn học`.
3. Tách từ, tìm từng từ trong `vocab.idx` bằng tìm nhị phân, đọc danh sách món từ `postings.dat`.
4. Lấy giao các danh sách trong cùng một tên gọi, rồi gộp kết quả của các tên gọi.
5. Đọc thẻ món trong `items.dat`, lọc theo giá, nhóm hàng và trạng thái đang bán.
6. Tính độ khớp, sắp xếp bằng sắp xếp trộn và in kết quả.

**Luồng C: rà soát định kỳ**

1. Dùng SQL lấy các món đang bán đã đến hạn rà soát.
2. Hạ giá, giữ giá sàn hoặc chuyển sang tặng (mục 8.3).
3. Ghi giá mới và lịch sử giá vào cơ sở dữ liệu, sửa giá tại chỗ trong `items.dat`.
4. Tính lại hệ số thị trường của từng nhóm từ các món đã bán (mục 8.4).

**Tác tử năm bước, dùng để trả lời câu hỏi “AI nằm ở đâu?”**

| Bước | Tác tử làm gì | Hàm |
| --- | --- | --- |
| Nhận thức | Đọc món đồ, giá đang bán, ngày rà soát, các món đã bán | `agent.perceive()` |
| Suy luận | Tính giá từ khấu hao, tình trạng và hệ số thị trường | `pricing.suggest_price()` |
| Quyết định | Áp dụng luật để chọn bán, tặng, tái chế, hạ giá hoặc giữ giá | `agent.decide()` |
| Hành động | Ghi quyết định và lý do, cập nhật giá | `agent.act()` |
| Điều chỉnh | Học hệ số thị trường từ giá bán thật | `pricing.learn_factor()` |

## 7. Thiết kế dữ liệu

Dữ liệu gốc nằm trong SQLite; bốn tệp nhị phân trong `data/index/` phục vụ tìm kiếm và thể hiện kỹ thuật của Ch.14.

### 7.1. Cấu trúc thư mục

```
project/
  main.py               # điểm vào, khai báo lệnh
  config.json           # ngưỡng giá, chu kỳ hạ giá, hạn dọn nhà
  src/
    normalize.py        # tách từ ba thứ tiếng, bỏ dấu
    storage.py          # items.dat, code_hash.dat
    indexer.py          # lập vocab.idx, postings.dat
    search.py           # tìm nhị phân, tính độ khớp, lọc
    sorting.py          # sắp xếp nổi bọt, sắp xếp trộn
    db.py               # kết nối SQLite, truy vấn
    pricing.py          # định giá, hệ số thị trường
    agent.py            # tác tử năm bước
    planner.py          # tham lam, vét cạn
    bench.py            # đo hiệu năng
  data/
    seed/               # items.csv, categories.csv, conditions.csv, aliases.csv
    index/              # vocab.idx, postings.dat, items.dat, code_hash.dat, meta.json
    app.db
  tests/
  docs/                 # SPEC.md, benchmark.md
  README.md
```

### 7.2. Tệp chỉ mục

Bản ghi có độ dài cố định nên nhảy thẳng tới bản ghi thứ k bằng `seek(k * kích_thước)`.

| Tệp | Kích thước bản ghi | Các trường (byte) | Định dạng `struct` |
| --- | --- | --- | --- |
| `items.dat` | 64 byte | mã nhãn (8), giá đang bán (4), giá sàn (4), nhóm hàng (2), tình trạng (1), trạng thái (1), tên (44) | `<8sIIHBB44s` |
| `vocab.idx` | 80 byte | từ (64), số món chứa từ (4), vị trí khối trong `postings.dat` (8), độ dài khối (4) | `<64sIQI` |
| `postings.dat` | 6 byte mỗi mục | số thứ tự thẻ trong `items.dat` (4), số lần trong tên (1), số lần trong mô tả (1) | `<IBB` |
| `code_hash.dat` | 16 byte | mã nhãn (8), số thứ tự thẻ (4), cờ: 0 trống, 1 có dữ liệu (4) | `<8sII` |

- **Cắt tên đúng ranh giới chữ:** một chữ Hán chiếm 3 byte UTF-8, nên 44 byte chứa tối đa 14 chữ Hán. Khi tên dài hơn, phải cắt ở cuối một chữ, không cắt giữa chữ. Tên đầy đủ vẫn nằm trong cơ sở dữ liệu.
- **Hàm băm:** FNV-1a 32 bit, lấy dư cho số ô M. M là số nguyên tố nhỏ nhất lớn hơn số món / 0,7, nhời tệp đầy khoảng 70%.
- **Đụng độ:** dò tuyến tính sang ô kế tiếp cho tới khi gặp đúng mã hoặc gặp ô trống.
- **Vì sao không dùng hàm băm nhân 31 quen thuộc:** mã nhãn liên tiếp nhau nên bị dồn cụm. Đo thử với 1.000 mã, hàm nhân 31 cần trung bình 16,3 lần dò, FNV-1a chỉ cần 1,7.

### 7.3. Lược đồ cơ sở dữ liệu

Bảy bảng và một view. `items` giữ thông tin không đổi của món đồ, `listings` giữ tình trạng rao bán thay đổi theo thời gian.

```sql
CREATE TABLE categories(
  id INTEGER PRIMARY KEY, prefix TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
  yearly_dep REAL NOT NULL CHECK(yearly_dep BETWEEN 0 AND 1),
  sell_minutes INTEGER NOT NULL);
CREATE TABLE conditions(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, factor REAL NOT NULL);
CREATE TABLE items(
  id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL, description TEXT DEFAULT '',
  category_id INTEGER NOT NULL REFERENCES categories(id),
  condition_id INTEGER NOT NULL REFERENCES conditions(id),
  buy_price INTEGER NOT NULL CHECK(buy_price > 0),
  years_used REAL NOT NULL CHECK(years_used >= 0),
  usable INTEGER NOT NULL DEFAULT 1 CHECK(usable IN (0, 1)),
  created_at TEXT NOT NULL);
CREATE TABLE listings(
  item_id INTEGER PRIMARY KEY REFERENCES items(id),
  status INTEGER NOT NULL CHECK(status BETWEEN 1 AND 4),
  base_price INTEGER NOT NULL, current_price INTEGER NOT NULL,
  floor_price INTEGER NOT NULL, next_review TEXT, reason TEXT NOT NULL);
CREATE TABLE price_history(
  id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL REFERENCES items(id),
  changed_at TEXT NOT NULL, old_price INTEGER, new_price INTEGER NOT NULL,
  reason TEXT NOT NULL);
CREATE TABLE sales(
  item_id INTEGER PRIMARY KEY REFERENCES items(id),
  sold_price INTEGER NOT NULL CHECK(sold_price >= 0), sold_at TEXT NOT NULL);
CREATE TABLE aliases(
  group_id INTEGER NOT NULL, term TEXT NOT NULL UNIQUE,
  lang TEXT NOT NULL CHECK(lang IN ('zh', 'en', 'vi')));
CREATE INDEX idx_items_category ON items(category_id);
CREATE INDEX idx_listings_review ON listings(status, next_review);
CREATE VIEW v_report AS
  SELECT c.name AS category, COUNT(i.id) AS total_items,
         COUNT(s.item_id) AS sold_items,
         COALESCE(SUM(s.sold_price), 0) AS income,
         ROUND(AVG(1.0 * s.sold_price / l.base_price), 2) AS sold_ratio
  FROM categories c
  JOIN items i ON i.category_id = c.id
  JOIN listings l ON l.item_id = i.id
  LEFT JOIN sales s ON s.item_id = i.id
  GROUP BY c.id;
```

- **Trạng thái:** 1 đang bán, 2 chờ tặng, 3 chờ tái chế, 4 đã xong.
- **Khóa ngoại:** SQLite mặc định không kiểm tra, nên mỗi lần kết nối phải chạy `PRAGMA foreign_keys = ON`.
- **Ngày tháng:** lưu dạng `YYYY-MM-DD` để so sánh và sắp xếp được bằng chuỗi.

### 7.4. Tri thức ban đầu

Các con số dưới đây là **giả định của đề tài**, không phải số liệu thị trường. Chúng nằm trong tệp CSV để sửa được mà không đổi code.

| Mã | Nhóm hàng | Khấu hao mỗi năm | Phút cần để bán một món |
| --- | --- | --- | --- |
| DT | Điện tử | 20% | 45 |
| NT | Nội thất | 10% | 60 |
| QA | Quần áo | 30% | 20 |
| GD | Gia dụng | 15% | 30 |
| SA | Sách | 25% | 15 |
| KH | Khác | 20% | 30 |

Phút cần để bán gồm chụp ảnh, trả lời người mua và giao hàng.

| Tình trạng | Giá trị nhập | Hệ số |
| --- | --- | --- |
| Như mới | `nhu_moi` | 0,90 |
| Tốt | `tot` | 0,75 |
| Tạm được | `tam` | 0,55 |
| Kém | `kem` | 0,35 |

Bảng `aliases` cần khoảng 40 đến 60 nhóm tên gọi, mỗi nhóm đủ ba thứ tiếng:

| Tiếng Trung | Tiếng Anh | Tiếng Việt |
| --- | --- | --- |
| 書桌 | desk | bàn học |
| 筆電, 筆記型電腦 | laptop | máy tính xách tay |
| 腳踏車 | bicycle | xe đạp |
| 電鍋 | rice cooker | nồi cơm điện |
| 螢幕 | monitor | màn hình |

## 8. Thuật toán và công thức

Mọi ví dụ bằng số trong mục này tính từ bộ dữ liệu mẫu 12 món ở mục 10, nên dùng được làm đáp án khi kiểm thử. Đơn vị tiền là Đài tệ (NT$).

### 8.1. Định giá

Giá gợi ý là giá mua trừ khấu hao, nhân với tình trạng và hệ số thị trường:

```latex
P = B \times (1 - d)^{n} \times c \times m
```

- B: giá mua; d: khấu hao mỗi năm của nhóm hàng; n: số năm đã dùng, cho phép số lẻ như 0,5.
- c: hệ số tình trạng; m: hệ số thị trường ở mục 8.4, bằng 1 khi chưa đủ dữ liệu bán.
- Làm tròn tới 10 đồng gần nhất, tối thiểu 10 đồng.
- Khoảng giá: từ 90% đến 110% của P. Giá sàn: 60% của P.

Ví dụ laptop mua 20.000, dùng 2 năm, tình trạng tốt: 20.000 × 0,8² × 0,75 = **9.600**, khoảng giá 8.640 đến 10.560, giá sàn 5.760.

### 8.2. Luật chọn cách xử lý

Xét lần lượt từ L1, gặp luật đúng đầu tiên thì dừng.

| Luật | Điều kiện | Quyết định |
| --- | --- | --- |
| L1 | Món đồ không còn dùng được | Tái chế |
| L2 | Giá gợi ý dưới 100 và tình trạng kém | Tặng |
| L3 | Các trường hợp còn lại | Bán |

### 8.3. Rà soát và hạ giá

Mỗi món đang bán được xem lại sau 7 ngày, hoặc sau 3 ngày khi còn dưới 14 ngày tới hạn dọn nhà.

| Luật | Điều kiện khi đến hạn | Quyết định |
| --- | --- | --- |
| L4 | Giá đang bán cao hơn giá sàn | Giảm 10%, ít nhất 10 đồng, không xuống dưới giá sàn |
| L5 | Đã ở giá sàn và giá dưới 100 | Chuyển sang tặng |
| L6 | Đã ở giá sàn và giá từ 100 trở lên | Giữ giá, báo người bán tự quyết định |

- Laptop ế qua từng tuần: 9.600, 8.640, 7.780, 7.000, 6.300, rồi dừng ở 5.760.
- Mỗi lần chạy chỉ giảm một bậc, kể cả khi quên rà soát nhiều tuần, vì người mua chưa kịp thấy mức giá ở giữa.
- Điều kiện “ít nhất 10 đồng” là bắt buộc: món giá 40 giảm 10% còn 36, làm tròn lại thành 40 và sẽ không bao giờ giảm.

### 8.4. Học hệ số thị trường

Hệ số m của mỗi nhóm hàng là trung bình tỉ lệ giá bán thật so với giá ban đầu, tính trên k món bán gần nhất:

```latex
m = \min\left(1.2,\ \max\left(0.7,\ \frac{1}{k}\sum_{i=1}^{k}\frac{S_i}{P_i}\right)\right), \quad 3 \le k \le 10
```

- S: giá bán thật; P: giá ban đầu khi m = 1, lưu ở cột `base_price`.
- Dưới 3 món đã bán thì giữ m = 1. Giới hạn 0,7 đến 1,2 tránh việc vài món bán quá rẻ làm lệch toàn bộ giá.
- Chỉ áp dụng cho món nhập sau đó, không đổi giá món đang bán.

Ví dụ ba món nội thất giá 1.370, 450, 730 bán được 1.200, 400, 600: m = 0,86. Một bàn giống hệt `NT0001` nhập sau đó được gợi ý 1.180 thay vì 1.370.

### 8.5. Tách từ và tìm kiếm

**Tách từ.** Đưa về chữ thường, chuẩn hóa Unicode NFC, rồi xử lý theo loại ký tự:

| Loại chữ | Khi lập chỉ mục | Ví dụ |
| --- | --- | --- |
| Chữ Hán (U+4E00 đến U+9FFF) | Từng chữ và từng cặp hai chữ liền nhau | 書桌椅 thành 書, 桌, 椅, 書桌, 桌椅 |
| Chữ Latin (Anh, Việt) | Tách theo khoảng trắng và dấu câu, thêm dạng bỏ dấu có ký hiệu `~` | bàn học thành bàn, học, `~ban`, `~hoc` |

- Khi tìm, chuỗi từ hai chữ Hán trở lên chỉ dùng các cặp; một chữ Hán thì dùng chữ đơn.
- Từ khóa được so với bảng tên gọi sau khi bỏ dấu, nên gõ `ban hoc` vẫn mở rộng được như `bàn học`.
- Dạng bỏ dấu trong chỉ mục chỉ dùng khi tìm đúng dấu không ra kết quả.
- Chữ đ phải đổi thành d bằng tay, vì phép tách dấu của Unicode không xử lý chữ này.

**Độ khớp** của món u với các từ t trong truy vấn Q:

```latex
score(u) = \frac{\sum_{t \in Q} idf(t)\,\bigl(1 + \ln tf(t,u)\bigr)}{\sum_{t \in Q} idf(t)}, \qquad idf(t) = \ln\left(1 + \frac{N}{df(t)}\right)
```

- tf(t, u) = 2 × số lần trong tên + số lần trong mô tả, nên khớp ở tên được xếp cao hơn.
- N: số món; df(t): số món chứa từ t.
- Chia cho tổng idf để tên gọi nhiều từ (bàn học) không lấn át tên gọi một từ (desk).
- Món khớp nhiều tên gọi thì lấy điểm cao nhất. Bằng điểm thì món rẻ hơn đứng trước.

**Tìm nhị phân trên tệp.** Mỗi bước nhảy tới bản ghi giữa của `vocab.idx`, đọc 80 byte và so sánh theo byte UTF-8. Không nạp cả tệp vào bộ nhớ.

### 8.6. Kế hoạch thanh lý trong thời gian có hạn

Bài toán: có T phút, mỗi món tốn một số phút và mang về một số tiền; chọn các món để tổng tiền lớn nhất. Số tiền lấy theo giá đang bán, số phút lấy theo nhóm hàng ở mục 7.4. Đây là bài toán cái túi 0/1.

**Mô hình không gian trạng thái (Ch.20)**

- Trạng thái: đang xét món thứ i, số phút đã dùng, tổng tiền, các món đã chọn.
- Thao tác: chọn hoặc bỏ món thứ i.
- Đích: xét hết các món, không vượt T phút, tổng tiền lớn nhất.

**Hai cách giải**

1. **Tham lam:** sắp các món theo tiền trên mỗi phút giảm dần, lấy lần lượt món nào còn vừa thời gian.
2. **Vét cạn có cắt nhánh:** thử cả hai khả năng cho từng món. Bỏ nhánh khi vượt thời gian, hoặc khi lấy hết các món còn lại cũng không hơn phương án tốt nhất đang có. Chỉ chạy khi có tối đa 20 món.

| Quỹ thời gian | Tham lam | Vét cạn (tốt nhất) |
| --- | --- | --- |
| 2 giờ | 12.680, gồm 4 món, 110 phút | 12.820, gồm 3 món, 120 phút |
| 4 giờ | 15.560, gồm 7 món, 215 phút | 16.080, gồm 6 món, 230 phút |

Ở mức 4 giờ, tham lam nhận sách và quạt vì chúng tốn ít phút, nên không còn chỗ cho bàn IKEA. Vét cạn thu thêm 520 đồng. Với 10 món, cắt nhánh chỉ phải xét 89 trạng thái thay vì 2.047.

### 8.7. Độ phức tạp và phép đo

| Việc | Cách đối chứng | Cách dùng trong project |
| --- | --- | --- |
| Tìm một từ trong V từ vựng | Tuần tự, O(V) | Nhị phân, O(log V) |
| Tra mã nhãn trong N món | Quét `items.dat`, O(N) | Tệp băm, trung bình O(1) |
| Tìm món theo từ khóa | Quét tên mọi món, O(N) | Tệp đảo ngược, O(log V + df) |
| Sắp xếp k kết quả | Nổi bọt, O(k²) | Trộn, O(k log k) |
| Chọn món trong n món | Vét cạn, O(2^n) khi xấu nhất | Tham lam, O(n log n) |

**Quy tắc đo**

- Đo ở 1.000, 10.000 và 100.000 món sinh ngẫu nhiên, cố định hạt giống để chạy lại ra cùng dữ liệu.
- Mỗi phép tìm lấy trung bình trên 100 từ chọn ngẫu nhiên. Chỉ đo một từ dễ sai: từ nằm đúng điểm giữa được tìm thấy ngay bước đầu.
- Đếm cả số bước, vì số bước không phụ thuộc máy. Với 12.667 từ, tìm nhị phân tốn tối đa 14 bước, tuần tự trung bình khoảng 6.300 bước.
- Sắp xếp nổi bọt chỉ đo tới 10.000 phần tử. Ở 100.000 phần tử sẽ lâu gấp khoảng 100 lần.

## 9. Giao diện dòng lệnh

Mười một lệnh, mỗi lệnh có trợ giúp khi thêm `--help`.

```
python main.py import data/seed/items.csv
python main.py add "書桌 IKEA" --cat NT --price 2500 --years 3 --cond tot --desc "bàn trắng 120 cm"
python main.py find "bàn học" --max 1000 --sort price
python main.py show NT0001
python main.py review --date 2027-01-04
python main.py plan --hours 4 --exact
python main.py sold NT0001 --price 1200
python main.py done QA0002
python main.py report
python main.py index
python main.py bench
```

- Món hỏng thì thêm `--broken` khi nhập.
- `review --date` cho phép giả lập ngày, nhờ vậy demo được việc hạ giá mà không phải chờ một tuần.
- `done` dùng cho món đã tặng hoặc đã tái chế.

**Kết quả mẫu khi nhập món**

```
Đã thêm NT0001: 書桌 IKEA
Giá gợi ý : 1.370 NT$ (khoảng 1.230 đến 1.510, giá sàn 820)
Xử lý     : BÁN
Lý do     : còn dùng được; 2.500 x 0,9^3 x 0,75 x 1,00 = 1.367, làm tròn 1.370
```

**Kết quả mẫu khi tìm**

```
Từ khóa: "bàn học" (mở rộng: 書桌, desk), giá tối đa 1.000 NT$
1. NT0002  Bàn học gấp gọn    450 NT$   tạm được
2. NT0003  Desk 100 cm        730 NT$   tốt
Tìm thấy 2 món
```

**Kết quả mẫu khi lập kế hoạch 4 giờ**

```
Tham lam: 15.560 NT$, 215/240 phút
  DT0001, KH0001, QA0001, DT0003, GD0001, SA0001, GD0002
Vét cạn : 16.080 NT$, 230/240 phút
  DT0001, KH0001, QA0001, DT0003, GD0001, NT0001
Chênh lệch 520 NT$
```

## 10. Kiểm thử và tiêu chí nghiệm thu

### 10.1. Bộ dữ liệu mẫu

Mười hai món dưới đây là tệp `data/seed/items.csv`. Hai cột cuối là đáp án để đối chiếu, chương trình phải tự tính ra đúng như vậy.

| Mã | Tên | Mô tả | Giá mua | Số năm | Tình trạng | Giá gợi ý | Xử lý |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DT0001 | Laptop Acer 14 inch | 筆電, còn sạc | 20.000 | 2 | Tốt | 9.600 | Bán |
| DT0002 | Tai nghe hỏng |  | 1.200 | 2 | Kém, hỏng | 270 | Tái chế |
| DT0003 | Màn hình 24 inch | monitor | 4.000 | 3 | Tốt | 1.540 | Bán |
| NT0001 | 書桌 IKEA | bàn trắng 120 cm | 2.500 | 3 | Tốt | 1.370 | Bán |
| NT0002 | Bàn học gấp gọn |  | 900 | 1 | Tạm được | 450 | Bán |
| NT0003 | Desk 100 cm | wooden, small | 1.200 | 2 | Tốt | 730 | Bán |
| GD0001 | 電鍋 大同 | nồi cơm điện 6 người | 2.400 | 4 | Tốt | 940 | Bán |
| GD0002 | Quạt đứng |  | 1.000 | 2 | Tạm được | 400 | Bán |
| QA0001 | Áo khoác mùa đông |  | 1.500 | 1 | Như mới | 950 | Bán |
| QA0002 | Áo thun cũ |  | 300 | 3 | Kém | 40 | Tặng |
| SA0001 | Sách 計算機概論 |  | 800 | 1 | Tốt | 450 | Bán |
| KH0001 | Xe đạp | 腳踏車 | 3.500 | 2 | Tốt | 1.680 | Bán |

### 10.2. Trường hợp kiểm thử

Ngày nhập dữ liệu mẫu là 2026-12-28. TC9 và TC12 chạy trên bản dữ liệu mới nhập, không nối tiếp kết quả của nhau.

| Mã | Tình huống | Kỳ vọng |
| --- | --- | --- |
| TC1 | Nhập 12 món mẫu | Giá gợi ý và cách xử lý khớp bảng 10.1; laptop có khoảng giá 8.640 đến 10.560, giá sàn 5.760 |
| TC2 | Nhập giá mua bằng 0, hoặc nhóm hàng `XX` | Báo lỗi rõ ràng, không bảng nào có thêm dòng |
| TC3 | Tìm `書桌`, `desk`, `bàn học`, `ban hoc` | Cả bốn lần ra cùng ba món, theo thứ tự NT0002, NT0003, NT0001 |
| TC4 | Tìm `桌` (một chữ Hán) và `quat dung` (không dấu) | Lần lượt ra NT0001 và GD0002 |
| TC5 | Tìm `tủ lạnh` | Báo không tìm thấy, không lỗi |
| TC6 | Tìm `bàn học --max 1000` | Chỉ còn NT0002 và NT0003 |
| TC7 | Tra lần lượt 12 mã nhãn, rồi tra `ZZ9999` | 12 mã cho kết quả trùng với SQL; `ZZ9999` báo không có |
| TC8 | Xóa thư mục `data/index/` rồi tìm `laptop` | Tự lập lại chỉ mục và ra DT0001 |
| TC9 | Rà soát ngày 2026-12-31, 2027-01-04, rồi 2027-01-04 lần nữa | Lần 1 không đổi; lần 2 hạ giá 10 món, laptop còn 8.640; lần 3 không đổi |
| TC10 | Món đang bán giá 40, giá sàn 20, rà soát đúng hạn ba lần | 40, 30, 20, sau đó chuyển sang tặng |
| TC11 | Lập kế hoạch 4 giờ, có `--exact` | Tham lam 15.560 với 215 phút; vét cạn 16.080 với 230 phút |
| TC12 | Bán NT0001, NT0002, NT0003 với giá 1.200, 400, 600 | Báo cáo nội thất thu 2.200, tỉ lệ 0,86; món mới giống NT0001 được gợi ý 1.180 |
| TC13 | Đo hiệu năng ở ba mức dữ liệu | Có bảng thời gian và số bước; hai cách trong mỗi cặp cho cùng kết quả, trừ cặp tham lam và vét cạn |

### 10.3. Tiêu chí nghiệm thu

- **AC1:** các lệnh ở mục 9 chạy từ đầu đến cuối không lỗi.
- **AC2:** chỉ ra được đúng tệp và hàm cho từng chương trong mục 5.
- **AC3:** toàn bộ TC1 đến TC13 đạt, có lưu kết quả chạy.
- **AC4:** `docs/benchmark.md` chứa số đo thật trên máy của mình, ghi rõ cấu hình máy.
- **AC5:** kho demo có ít nhất 100 món, đủ ba thứ tiếng và sáu nhóm hàng.
- **AC6:** mọi gợi ý giá và cách xử lý đều kèm lý do.

## 11. Kế hoạch thực hiện

Mười buổi, mỗi buổi 3 đến 4 giờ, tổng khoảng 30 đến 40 giờ. Mỗi buổi kết thúc bằng kiểm thử đạt và một lần commit.

| Buổi | Nội dung | Mô đun | Kiểm thử | Loại |
| --- | --- | --- | --- | --- |
| 1 | Tạo cơ sở dữ liệu, nạp bảng tri thức | `db.py` | TC2 | Bắt buộc |
| 2 | Định giá, luật xử lý, lệnh nhập món | `pricing.py`, `agent.py` | TC1 | Bắt buộc |
| 3 | Tách từ ba thứ tiếng, sắp xếp | `normalize.py`, `sorting.py` |  | Bắt buộc |
| 4 | Thẻ món đồ và tệp băm | `storage.py` | TC7 | Bắt buộc |
| 5 | Tệp từ vựng và tệp đảo ngược | `indexer.py` | TC8 | Bắt buộc |
| 6 | Tìm nhị phân, độ khớp, tìm ba thứ tiếng | `search.py` | TC3 đến TC6 | Bắt buộc |
| 7 | Rà soát hạ giá, ghi món đã bán, báo cáo | `agent.py`, `db.py` | TC9, TC10 | Bắt buộc |
| 8 | Kế hoạch tham lam và đo hiệu năng | `planner.py`, `bench.py` | TC13 | Bắt buộc |
| 9 | Vét cạn, hệ số thị trường, hạn dọn nhà | `planner.py`, `pricing.py` | TC11, TC12 | Nên có |
| 10 | Chạy toàn bộ kiểm thử, README, báo cáo, tập demo |  | Tất cả | Bắt buộc |

**Khi thiếu thời gian:** bỏ buổi 9 trước. Khi đó vẫn đủ năm chương, vì Ch.9 đã có phần đo ở buổi 8 và Ch.20 đã có tác tử ở buổi 2 và 7. Không bỏ buổi 4, 5 và 8, vì mất phần tự cài đặt của Ch.14 và số đo của Ch.9.

## 12. Rủi ro, hạn chế và hướng mở rộng

Rủi ro lớn nhất là bị hỏi căn cứ của giá, vì mức khấu hao là giả định.

| Rủi ro | Cách xử lý |
| --- | --- |
| Bị hỏi “mức khấu hao lấy ở đâu?” | Nói rõ là giả định, chỉ ra tệp CSV sửa được và hệ số thị trường học từ giá bán thật |
| Bị hỏi “sao gọi là AI?” | Mở bảng tác tử năm bước ở mục 6, chỉ ra không gian trạng thái và phần học hệ số |
| Bị hỏi “có SQL rồi, cần gì tệp chỉ mục?” | SQL với `LIKE '%...%'` phải quét cả bảng; tệp đảo ngược nhảy thẳng tới món có từ đó |
| Tệp chỉ mục lệch với cơ sở dữ liệu | Đánh dấu chỉ mục cũ trong `meta.json` và tự lập lại trước khi tìm |
| Màn hình Windows hiển thị sai chữ Hán | Đặt đầu ra UTF-8 ngay khi chương trình khởi động; thử máy chiếu trước buổi bảo vệ |
| Món thuộc loại bị hạn chế mua bán (thuốc, rượu) | Ngoài phạm vi; README nhắc người bán tự kiểm tra quy định |
| Phạm vi phình to | Chốt các FR bắt buộc; cắt FR13, FR14, rồi FR12 khi trễ |

**Hạn chế đã biết**

- Công thức giá không biết thương hiệu, mùa hay đồ sưu tầm.
- Hệ số thị trường cần ít nhất 3 món đã bán trong cùng nhóm mới có tác dụng.
- Tìm không dấu có thể ra món khác nghĩa: `ban` khớp cả bàn, bán và bạn.
- Tìm chéo ngôn ngữ chỉ hoạt động với từ có trong bảng tên gọi.

**Hướng mở rộng**

- Giao diện web bằng Streamlit, có ảnh món đồ.
- Giải bài toán cái túi bằng quy hoạch động, O(n × T), để luôn có phương án tốt nhất khi nhiều món.
- Dự đoán giá bằng hồi quy tuyến tính khi đã có vài chục món bán thật.
- Soạn sẵn nội dung đăng bán bằng ba thứ tiếng.

## 13. Công nghệ và công cụ

Chương trình chính chỉ dùng thư viện chuẩn của Python.

| Phần việc | Công nghệ | Ghi chú |
| --- | --- | --- |
| Ngôn ngữ | Python 3.10 trở lên |  |
| Cơ sở dữ liệu | SQLite qua `sqlite3` | Không cần cài máy chủ |
| Tệp nhị phân | `struct`, `os`, `pathlib` | Đọc ghi bản ghi cố định |
| Xử lý chữ | `unicodedata`, `re` | Không cần thư viện tách từ tiếng Trung |
| Dòng lệnh | `argparse` | Tự có trợ giúp `--help` |
| Đo thời gian | `time.perf_counter` |  |
| Kiểm thử | `pytest` | Cài thêm |
| Biểu đồ trong báo cáo | `matplotlib` | Cài thêm, không bắt buộc |
| Soạn mã | VS Code, Git, GitHub Copilot |  |

**Không dùng hàm có sẵn cho phần cần chứng minh:** `bisect` thay cho tìm nhị phân, `sorted()` thay cho sắp xếp kết quả, `dict` thay cho tệp băm, và `LIKE` của SQL thay cho tệp đảo ngược. Các hàm này chỉ được dùng trong kiểm thử để đối chiếu kết quả.
