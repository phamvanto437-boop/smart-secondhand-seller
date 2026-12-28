# Hệ thống thanh lý đồ cũ thông minh

Smart Second-hand Seller · 智慧二手物品出清系統

Chương trình giúp người có nhiều đồ cũ biết món nào nên bán, bán giá bao nhiêu, món nào nên tặng hoặc tái chế, và nên xử lý món nào trước khi hết thời gian. Chạy trên máy cá nhân, không cần mạng, chỉ dùng thư viện chuẩn của Python.

Có hai cách dùng trên cùng một kho dữ liệu: **giao diện đồ họa** (繁體中文, English, Tiếng Việt) và **dòng lệnh** (tiếng Việt, đúng mẫu in của đặc tả).

![Trang nhập món](docs/images/giao-dien-nhap-mon.png)

## Chạy trên Windows

1. Cài Python 3.10 trở lên từ <https://www.python.org/downloads/windows/>. Khi cài, đánh dấu ô **Add python.exe to PATH**.
2. Giải nén thư mục này ra chỗ ghi được, ví dụ `Documents`. Đừng chạy thẳng trong tệp zip.
3. Bấm đúp `run_app.bat`. Giao diện mở thành cửa sổ riêng bằng Edge hoặc Chrome.
4. Lần đầu, bấm **載入規格書的 12 件範例** (nạp 12 món mẫu) hoặc **載入 127 件示範物品** (nạp kho demo 127 món) để xem thử.
5. Đổi tiếng ở góc dưới bên trái: **繁體中文**, **English**, **Tiếng Việt**. Lựa chọn được nhớ cho lần mở sau.

Để thoát, bấm **結束程式** (Thoát chương trình) ở góc dưới bên trái, hoặc đóng cửa sổ lệnh màu đen.

| Tệp | Dùng để |
| --- | --- |
| `run_app.bat` | Mở giao diện đồ họa |
| `run_cli.bat` | Mở cửa sổ dòng lệnh đã sẵn sàng để gõ lệnh |
| `run_demo.bat` | Chạy liền đủ 11 lệnh ở mục 9 trên một kho riêng, lưu vào `docs/demo_output.md` |
| `run_tests.bat` | Chạy toàn bộ kiểm thử, lưu vào `docs/test_results.md` (lần đầu cần mạng để cài pytest) |

Nếu Windows hiện cảnh báo SmartScreen với tệp `.bat` tải từ mạng, chọn **More info** rồi **Run anyway**. Các tệp này đều là chữ thường, mở bằng Notepad để đọc trước được.

Trên macOS hoặc Linux: `python3 main.py gui`.

## Đưa lên GitHub để mở link là vào thẳng ứng dụng

Ứng dụng chạy được ngay trong trình duyệt, người xem không phải cài Python. GitHub Pages chỉ phục vụ các tệp trong kho này; mã Python trong `src/` được chạy bằng Pyodide (Python biên dịch sang WebAssembly) trên máy người xem.

1. Trên github.com, bấm **+**, chọn **New repository**, đặt tên `smart-secondhand-seller`, chọn **Public**, bấm **Create repository**.
2. Trong trang kho vừa tạo, bấm **uploading an existing file**.
3. Mở thư mục này, nhấn **Ctrl+A** để chọn hết, kéo tất cả vào trang GitHub, chờ tải xong rồi bấm **Commit changes**.
4. Vào **Settings**, chọn **Pages**. Ở mục Branch chọn **main** và **/(root)**, bấm **Save**.
5. Chờ khoảng 1 đến 3 phút. Link là `https://TÊN-TÀI-KHOẢN.github.io/smart-secondhand-seller/`.

Trước khi tải lên, hãy xóa `data/app.db` và `data/index/` nếu đã dùng ứng dụng trong thư mục này, vì kho Public ai cũng xem được.

Khác với bản chạy trên máy: dữ liệu nằm trong trình duyệt của từng người xem, không ai thấy dữ liệu của ai; lần đầu mở tải khoảng 13 MB; đo tốc độ chậm hơn nên không dùng cho AC4.

## Dòng lệnh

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

Thêm `--help` sau mỗi lệnh để xem mọi tùy chọn. Nhóm hàng: `DT NT QA GD SA KH`. Tình trạng: `nhu_moi tot tam kem`. Món hỏng thì thêm `--broken`.

Muốn đúng ngày của bộ kiểm thử, nhập dữ liệu mẫu bằng `python main.py import data/seed/items.csv --date 2026-12-28`.

Bốn lệnh bổ sung ngoài 11 lệnh của đặc tả:

| Lệnh | Lý do có |
| --- | --- |
| `edit` | Mục 2 ghi phạm vi có "sửa" và "người bán có thể đặt giá khác" (mục 4), nhưng mục 9 chưa có lệnh. Ví dụ: `edit NT0001 --ask 1300`, `edit NT0001 --to tang` |
| `list` | Xem cả kho mà không cần từ khóa |
| `config` | Đặt hạn dọn nhà cho FR14: `config --move-out 2027-01-20` |
| `gui` | Mở giao diện đồ họa |

Dùng kho riêng để tập demo mà không đụng kho thật: `python main.py --data kho_demo import data/seed/demo_items.csv`.

## Năm chương nằm ở đâu

| Chương | Mở tệp | Hàm |
| --- | --- | --- |
| Ch.8 Thuật toán | `src/search.py`, `src/sorting.py` | `binary_search()`, `intersect()`, `bubble_sort()`, `merge_sort()` |
| Ch.9 Hiệu quả | `src/bench.py`, `docs/benchmark.md` | `bench_size()`, `scan_items()`, `linear_search()` |
| Ch.14 Cấu trúc tệp | `src/storage.py`, `src/indexer.py`, `data/index/` | `read_card()`, `update_card()`, `fnv1a()`, `build_hash()`, `lookup_code()`, `build_index()` |
| Ch.15 Cơ sở dữ liệu | `src/db.py`, `data/app.db` | `SCHEMA`, `transaction()`, `due_items()`, `report_rows()` |
| Ch.20 Trí tuệ nhân tạo | `src/pricing.py`, `src/agent.py`, `src/planner.py` | `perceive()`, `suggest_price()`, `decide()`, `act()`, `learn_factor()`, `greedy()`, `exhaustive()` |

Mỗi hàm có chú thích ghi chương và độ phức tạp, ví dụ `[Ch.8 · O(log V)]`. Có kiểm thử bắt buộc điều này.

## Cấu trúc thư mục

```
main.py            điểm vào, khai báo lệnh
index.html         trang mở đầu của GitHub Pages, chuyển vào src/web/
config.json        ngưỡng giá, chu kỳ hạ giá, hạn dọn nhà
src/
  normalize.py     tách từ ba thứ tiếng, bỏ dấu
  sorting.py       nổi bọt, trộn
  storage.py       items.dat, code_hash.dat
  indexer.py       vocab.idx, postings.dat, meta.json
  search.py        tìm nhị phân, độ khớp, lọc
  db.py            lược đồ, giao dịch, truy vấn
  pricing.py       định giá, hệ số thị trường
  agent.py         tác tử năm bước
  planner.py       tham lam, vét cạn
  bench.py         đo hiệu năng
  service.py       các ca sử dụng dùng chung cho dòng lệnh và giao diện
  api.py           các đường dẫn /api/... của giao diện
  webui.py         máy chủ trên máy này (run_app.bat)
  web/             giao diện; bản dịch ở web/i18n/zh-Hant.json và en.json
  web/js/worker.js chạy mã Python trong trình duyệt khi mở từ GitHub Pages
  web/pyodide/     Pyodide, chỉ dùng cho bản trên web
  config.py, fmt.py, errors.py   đường dẫn, định dạng số, loại lỗi
data/seed/         items.csv, demo_items.csv, categories.csv, conditions.csv, aliases.csv
data/index/        bốn tệp chỉ mục (tự sinh)
data/app.db        cơ sở dữ liệu (tự sinh)
tests/             kiểm thử TC1 đến TC13, từng mô đun, giao diện và bản dịch
docs/              SPEC.md, benchmark.md, test_results.md, demo_output.md
```

Bỏ phần giao diện thì xóa `index.html`, `src/api.py`, `src/webui.py`, `src/web/`, `tests/test_web.py`, `tests/test_i18n.py` và lệnh `gui` trong `main.py`; các phần khác không phụ thuộc vào nó.

## Kiểm thử và số đo

- `run_tests.bat` hoặc `python tools/run_tests.py`: chạy mọi ca và ghi `docs/test_results.md`.
- `python main.py bench`: đo ở 1.000, 10.000 và 100.000 món, ghi `docs/benchmark.md` kèm cấu hình máy. Thêm `--quick` để đo nhanh hai cỡ đầu (ghi riêng vào `docs/benchmark_quick.md`), `--chart` để vẽ biểu đồ (`python -m pip install matplotlib`).

**Trước khi nộp, hãy chạy lại lệnh `bench` trên máy của bạn.** Tệp `docs/benchmark.md` đi kèm là số đo trên máy phát triển, còn tiêu chí AC4 yêu cầu số đo trên máy của mình.

## Sao lưu, làm lại từ đầu, chỉnh tri thức

- **Sao lưu:** chép `data/app.db`. Tệp chỉ mục không cần chép vì tự lập lại được.
- **Làm lại từ đầu:** thoát chương trình rồi xóa hoặc đổi tên `data/app.db`.
- **Sửa mức khấu hao, hệ số, tên gọi:** sửa các tệp trong `data/seed/`, lưu bằng UTF-8. Thay đổi có tác dụng ở lần chạy kế tiếp, không đổi giá món đang bán.
- **Sửa câu dịch:** mở `src/web/i18n/zh-Hant.json` hoặc `en.json`. Bên trái là câu gốc tiếng Việt, chỉ sửa bên phải và giữ nguyên các phần trong ngoặc nhọn như `{n}`.
- **Nhập CSV từ Excel:** lưu dạng *CSV UTF-8 (Comma delimited)*. Cột bắt buộc: `name, category, buy_price, years_used, condition`; cột thêm: `description, usable`.

## Những chỗ đặc tả chưa nói rõ và cách đã chọn

- Các cột `expected_*` trong `items.csv` là đáp án để đối chiếu, chương trình bỏ qua khi nhập.
- Nhập CSV là một giao dịch: một dòng sai thì không nhập dòng nào và báo lỗi theo số dòng.
- `base_price` luôn là giá khi m = 1, kể cả khi giá gợi ý đã nhân hệ số, để hệ số thị trường không tự nhân chồng lên nhau.
- Khi vào giai đoạn dưới 14 ngày, món đã hẹn 7 ngày cũng đến hạn sau 3 ngày. Đã qua hạn dọn nhà thì chu kỳ trở lại 7 ngày.
- Khi rà soát mà giữ giá (luật L6), lịch sử giá vẫn có một dòng để biết ngày đã xem.
- Đổi nhóm hàng của một món thì mã nhãn cũng đổi, cần dán lại nhãn.
- Cơ sở dữ liệu luôn lưu lý do bằng tiếng Việt đúng mẫu của đặc tả; giao diện dịch lúc hiển thị, nên đổi tiếng không làm đổi dữ liệu. Tên món do người bán nhập thì không dịch.
- Trạng thái 4 (đã xong) dùng chung cho món đã tặng và đã tái chế; báo cáo phân biệt hai loại nhờ cột `reason`.

## Hạn chế

- Mức khấu hao và hệ số là giả định của đề tài, không phải số liệu thị trường.
- Công thức giá không biết thương hiệu, mùa hay đồ sưu tầm.
- Hệ số thị trường cần ít nhất 3 món đã bán trong cùng nhóm.
- Tìm chéo ngôn ngữ chỉ hoạt động với từ có trong `aliases.csv` (60 nhóm tên gọi). Tìm không dấu có thể ra món khác nghĩa.
- Một số món bị hạn chế mua bán (thuốc, rượu và tương tự). Chương trình không kiểm tra việc này, người bán tự xem quy định tại nơi mình ở.

Phông chữ Be Vietnam Pro và Barlow đi kèm theo giấy phép SIL Open Font License, xem `src/web/fonts/`. Pyodide theo giấy phép MPL-2.0, xem `src/web/pyodide/README.txt`.
