"""Điểm vào của chương trình: khai báo lệnh, gọi service và in kết quả (mục 9 của đặc tả)."""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("Can Python 3.10 tro len. Ban dang dung Python %d.%d." % sys.version_info[:2])

from src import db, planner  # noqa: E402
from src.errors import AppError  # noqa: E402
from src.fmt import STATUS_NAMES, decimal, money, pad, table, width  # noqa: E402
from src.service import Added, Store, parse_price  # noqa: E402

ACTION_NAMES = {db.SELLING: "BÁN", db.TO_DONATE: "TẶNG", db.TO_RECYCLE: "TÁI CHẾ"}
STATUS_CHOICES = {"ban": db.SELLING, "tang": db.TO_DONATE, "tai-che": db.TO_RECYCLE}
FILTER_CHOICES = {"dang-ban": db.SELLING, "cho-tang": db.TO_DONATE, "cho-tai-che": db.TO_RECYCLE,
                  "da-xong": db.FINISHED, "tat-ca": None}


def use_utf8() -> None:
    """Đặt đầu vào và đầu ra về UTF-8 để chữ Hán và dấu tiếng Việt không lỗi trên Windows. [Phụ trợ · O(1)]"""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


# ---------- in kết quả ----------

def print_added(result: Added, verb: str = "Đã thêm") -> None:
    """In giá gợi ý, cách xử lý và lý do của một món (FR2, FR3). [Phụ trợ · O(1)]"""
    s, item = result.suggestion, result.item
    print(f"{verb} {item['code']}: {item['name']}")
    print(f"Giá gợi ý : {money(s.price)} NT$ (khoảng {money(s.low)} đến {money(s.high)}, "
          f"giá sàn {money(s.floor)})")
    if result.factor.value != 1:
        print(f"Thị trường: hệ số {decimal(result.factor.value, 2)}, học từ "
              f"{result.factor.sales} món đã bán gần nhất cùng nhóm")
    print(f"Xử lý     : {ACTION_NAMES[item['status']] if item['status'] in ACTION_NAMES else 'ĐÃ XONG'}")
    if item["current_price"] != s.price:
        print(f"Đang bán  : {money(item['current_price'])} NT$")
    print(f"Lý do     : {item['reason']}")
    if s.formula not in item["reason"]:
        print(f"Cách tính : {s.formula}")


def cmd_import(store: Store, args: argparse.Namespace) -> None:
    """Lệnh import: nhập hàng loạt từ CSV (FR1). [Ch.15 · O(số dòng × log N)]"""
    try:
        content = Path(args.file).read_bytes()
    except OSError as exc:
        raise AppError(f"Không đọc được tệp {args.file}: {exc.strerror}") from None
    added = store.import_csv(content, args.date)
    print(table(["Mã", "Tên", "Giá gợi ý", "Khoảng giá", "Giá sàn", "Xử lý"], [
        [a.item["code"], a.item["name"], money(a.suggestion.price),
         f"{money(a.suggestion.low)} đến {money(a.suggestion.high)}", money(a.suggestion.floor),
         ACTION_NAMES[a.item["status"]]] for a in added], right={2, 3, 4}))
    print("\nLý do:")
    for a in added:
        print(f"  {a.item['code']}  {a.item['reason']}")
    counts = {name: sum(a.item["status"] == s for a in added) for s, name in ACTION_NAMES.items()}
    print(f"\nĐã nhập {len(added)} món: " + ", ".join(f"{n} {name.lower()}" for name, n in counts.items() if n))


def cmd_add(store: Store, args: argparse.Namespace) -> None:
    """Lệnh add: nhập một món (FR1, FR2, FR3). [Ch.15 · O(log N)]"""
    print_added(store.add(args.name, args.cat, args.price, args.years, args.cond, args.desc,
                          args.broken, args.ask, args.date))


def cmd_edit(store: Store, args: argparse.Namespace) -> None:
    """Lệnh edit: sửa thông tin, giá tự đặt hoặc cách xử lý. [Ch.15 · O(log N)]"""
    values = dict(name=args.name, description=args.desc, category=args.cat, condition=args.cond,
                  price=args.price, years=args.years, ask=args.ask,
                  broken=True if args.broken else False if args.usable else None,
                  status=STATUS_CHOICES[args.to] if args.to else None)
    if all(v is None for v in values.values()):
        raise AppError("Chưa có gì để sửa. Gõ: python main.py edit --help")
    result = store.edit(args.code, day=args.date, **values)
    print_added(result, "Đã sửa")
    old = args.code.strip().upper()
    if result.item["code"] != old:
        print(f"Mã nhãn   : đổi từ {old} thành {result.item['code']}, hãy dán lại nhãn")


def cmd_find(store: Store, args: argparse.Namespace) -> None:
    """Lệnh find: tìm theo từ khóa ba thứ tiếng (FR5, FR6). [Ch.8 · O(log V + df + k log k)]"""
    status = FILTER_CHOICES[args.status]
    result = store.find(args.keyword, min_price=args.min, max_price=args.max, category=args.cat,
                        status=status, sort=args.sort)
    head = f'Từ khóa: "{result.keyword}"'
    if result.expansions:
        head += f" (mở rộng: {', '.join(result.expansions)})"
    if args.min:
        head += f", giá tối thiểu {money(parse_price(args.min, minimum=0))} NT$"
    if args.max:
        head += f", giá tối đa {money(parse_price(args.max, minimum=0))} NT$"
    if result.rebuilt:
        print(f"Đã lập lại chỉ mục: {result.rebuilt}")
    print(head)
    if result.folded:
        print("Không có món khớp đúng dấu, đang hiện kết quả tìm không dấu")
    names = {r["id"]: r["name"].lower() for r in db.conditions(store.conn)}
    shown = result.hits[:args.limit] if args.limit else result.hits
    if shown:
        code_w = max(len(h.card.code) for h in shown)
        name_w = max(width(h.card.name) for h in shown)
        price_w = max(len(money(h.card.price)) for h in shown)
        for i, hit in enumerate(shown, 1):
            c = hit.card
            extra = f"   {STATUS_NAMES[c.status]}" if status != db.SELLING else ""
            score = f"   độ khớp {decimal(hit.score, 2, 2)}" if args.score else ""
            print(f"{i:>{len(str(len(shown)))}}. {c.code:<{code_w}}  {pad(c.name, name_w)}  "
                  f"{money(c.price):>{price_w}} NT$   {names.get(c.condition_id, '')}{extra}{score}")
    if not result.hits:
        print("Không tìm thấy món nào")
    elif len(shown) < len(result.hits):
        print(f"Tìm thấy {len(result.hits)} món, đang hiện {len(shown)} món đầu")
    else:
        print(f"Tìm thấy {len(result.hits)} món")


def cmd_show(store: Store, args: argparse.Namespace) -> None:
    """Lệnh show: tra mã nhãn bằng tệp băm (FR7). [Ch.14 · trung bình O(1)]"""
    item, history, probes = store.show(args.code)
    rows = [("Tên", item["name"]), ("Mô tả", item["description"] or "(trống)"),
            ("Nhóm hàng", f"{item['category']} ({item['prefix']})"),
            ("Tình trạng", item["condition"] + ("" if item["usable"] else ", không còn dùng được")),
            ("Giá mua", f"{money(item['buy_price'])} NT$, đã dùng {decimal(item['years_used'])} năm"),
            ("Trạng thái", STATUS_NAMES[item["status"]]),
            ("Giá hiện tại", f"{money(item['current_price'])} NT$ (giá ban đầu khi hệ số bằng 1: "
                             f"{money(item['base_price'])}, giá sàn {money(item['floor_price'])})"),
            ("Ngày nhập", item["created_at"])]
    if item["next_review"]:
        rows.append(("Rà soát kế tiếp", item["next_review"]))
    if item["sold_at"]:
        rows.append(("Đã bán", f"{money(item['sold_price'])} NT$ ngày {item['sold_at']}"))
    rows.append(("Lý do", item["reason"]))
    print(f"{item['code']}  (tệp băm: {probes} lần dò)")
    for label, value in rows:
        print(f"  {pad(label, 16)}{value}")
    print("  Lịch sử giá")
    for h in history:
        change = money(h["new_price"]) if h["old_price"] is None else \
            f"{money(h['old_price'])} -> {money(h['new_price'])}"
        print(f"    {h['changed_at']}  {pad(change, 18)}{h['reason']}")


def cmd_list(store: Store, args: argparse.Namespace) -> None:
    """Lệnh list: xem danh sách món. [Ch.15 · O(N)]"""
    cat = db.find_category(store.conn, args.cat)["id"] if args.cat else None
    items = db.list_items(store.conn, FILTER_CHOICES[args.status], cat)
    if items:
        print(table(["Mã", "Tên", "Nhóm", "Tình trạng", "Giá", "Trạng thái", "Rà soát"], [
            [r["code"], r["name"], r["category"], r["condition"], money(r["current_price"]),
             STATUS_NAMES[r["status"]], r["next_review"] or ""] for r in items], right={4}))
    print(f"Có {len(items)} món")


def cmd_review(store: Store, args: argparse.Namespace) -> None:
    """Lệnh review: rà soát và hạ giá (FR8, FR12, FR14). [Ch.20 · O(d log N)]"""
    result = store.review(args.date, args.preview)
    p = result.percept
    print(f"Rà soát ngày {p.today}, chu kỳ {p.cycle} ngày" + (" (chỉ xem trước)" if args.preview else ""))
    if p.days_left is not None:
        note = "đã qua hạn dọn nhà" if p.days_left < 0 else f"còn {p.days_left} ngày tới hạn dọn nhà"
        print(f"Hạn dọn nhà {store.cfg.move_out_date}: {note}" + (", rút ngắn chu kỳ" if p.rush else ""))
    lowered = 0
    for item, d in result.changes:
        lowered += d.rule == "L4"
        print(f"  {item['code']}  {item['name']}")
        print(f"      {d.reason}")
    if not result.changes:
        print("Không có món nào đến hạn, giá giữ nguyên")
    else:
        given = sum(d.rule == "L5" for _, d in result.changes)
        kept = sum(d.rule == "L6" for _, d in result.changes)
        print(f"Đến hạn {len(result.changes)} món: hạ giá {lowered}, chuyển sang tặng {given}, giữ giá {kept}")
    learned = [f"{c['name']} {decimal(f.value, 2)} ({f.sales} món)" for c, f in result.factors
               if f.sales >= store.cfg.factor_min_sales]
    print("Hệ số thị trường: " + (", ".join(learned) if learned else
                                  f"chưa nhóm nào đủ {store.cfg.factor_min_sales} món đã bán, giữ 1,00"))


def print_plan(label: str, plan: planner.Plan, limit: int) -> None:
    """In một phương án bán. [Phụ trợ · O(số món chọn)]"""
    print(f"{pad(label, 8)}: {money(plan.money)} NT$, {plan.minutes}/{limit} phút")
    print("  " + (", ".join(j.code for j in plan.jobs) or "không có món nào vừa thời gian"))


def cmd_plan(store: Store, args: argparse.Namespace) -> None:
    """Lệnh plan: chọn món bán trong số giờ có hạn (FR9, FR13). [Ch.20 · O(n log n) hoặc O(2^n)]"""
    r = store.plan(args.hours, args.exact)
    if not r.candidates:
        print("Không có món nào đang bán")
        return
    print_plan("Tham lam", r.greedy, r.limit)
    if r.exact:
        print_plan("Vét cạn", r.exact, r.limit)
        print(f"Chênh lệch {money(r.exact.money - r.greedy.money)} NT$")
        print(f"Vét cạn đã xét {money(r.exact.steps)} trạng thái, cây đầy đủ có "
              f"{money(planner.full_tree(r.candidates))}")
    if r.exact_skipped:
        print(f"Không chạy vét cạn: {r.exact_skipped}")
    if args.why:
        print("\nLý do chọn theo tham lam: tiền trên mỗi phút, từ cao xuống thấp")
        print(table(["Mã", "Tên", "Tiền", "Phút", "Tiền/phút"], [
            [j.code, j.name, money(j.money), str(j.minutes), decimal(j.money / j.minutes, 1, 1)]
            for j in r.greedy.jobs], right={2, 3, 4}))


def cmd_sold(store: Store, args: argparse.Namespace) -> None:
    """Lệnh sold: ghi món đã bán và học lại hệ số thị trường (FR11, FR12). [Ch.15 · O(log N)]"""
    item, old, new = store.sell(args.code, args.price, args.date)
    ratio = item["sold_price"] / item["base_price"]
    print(f"Đã bán {item['code']}: {item['name']}, thu {money(item['sold_price'])} NT$ "
          f"(bằng {decimal(ratio * 100, 0, 0)}% giá ban đầu {money(item['base_price'])})")
    need = store.cfg.factor_min_sales - new.sales
    if need > 0:
        print(f"Hệ số thị trường nhóm {item['category']}: giữ 1,00, cần bán thêm {need} món nữa mới học được")
    else:
        print(f"Hệ số thị trường nhóm {item['category']}: {decimal(old.value, 2, 2)} -> "
              f"{decimal(new.value, 2, 2)}, học từ {new.sales} món bán gần nhất")


def cmd_done(store: Store, args: argparse.Namespace) -> None:
    """Lệnh done: ghi món đã tặng hoặc đã tái chế (FR11). [Ch.15 · O(log N)]"""
    item = store.finish(args.code, args.date)
    print(f"{item['code']}: {item['name']}. {item['reason']}")


def cmd_report(store: Store, _args: argparse.Namespace) -> None:
    """Lệnh report: tiền thu theo nhóm hàng (FR11, FR12). [Ch.15 · O(N)]"""
    r = store.report()
    if not r.rows:
        print("Kho chưa có món nào. Bắt đầu bằng: python main.py import data/seed/items.csv")
        return
    print(table(["Nhóm hàng", "Tổng món", "Đã bán", "Tiền thu (NT$)", "Tỉ lệ giá bán"], [
        [row["category"], str(row["total_items"]), str(row["sold_items"]), money(row["income"]),
         decimal(row["sold_ratio"], 2, 2) if row["sold_ratio"] is not None else "chưa bán"]
        for row in r.rows], right={1, 2, 3, 4}))
    c = r.counts
    print(f"\nTổng thu {money(r.income)} NT$ từ {r.sold} món đã bán, {r.given} món đã tặng, "
          f"{r.recycled} món đã tái chế")
    print(f"Còn lại: {c[1]} đang bán, {c[2]} chờ tặng, {c[3]} chờ tái chế")
    print("\nHệ số thị trường, áp dụng cho món nhập sau này:")
    for cat, f in r.factors:
        why = f"trung bình {f.sales} món bán gần nhất" if f.sales >= store.cfg.factor_min_sales else \
            f"mới bán {f.sales} món, cần {store.cfg.factor_min_sales}"
        print(f"  {pad(cat['name'], 10)} {decimal(f.value, 2, 2)}  ({why})")


def cmd_index(store: Store, _args: argparse.Namespace) -> None:
    """Lệnh index: lập lại bốn tệp chỉ mục (FR4). [Ch.14 · O(L + V log V)]"""
    m = store.rebuild_index()
    print(f"Đã lập chỉ mục trong {decimal(m['build_ms'], 1, 1)} ms")
    print(table(["Tệp", "Bản ghi", "Byte mỗi bản ghi", "Tổng byte"], [
        ["items.dat", money(m["items"]), "64", money(m["sizes"]["items.dat"])],
        ["vocab.idx", money(m["terms"]), "80", money(m["sizes"]["vocab.idx"])],
        ["postings.dat", money(m["postings"]), "6", money(m["sizes"]["postings.dat"])],
        ["code_hash.dat", money(m["slots"]), "16", money(m["sizes"]["code_hash.dat"])],
    ], right={1, 2, 3}))


def cmd_bench(_store: Store, args: argparse.Namespace) -> None:
    """Lệnh bench: đo hiệu năng và ghi docs/benchmark.md (FR10). [Ch.9 · phụ thuộc cỡ dữ liệu]"""
    from src import bench
    sizes = [1000, 10000] if args.quick else bench.DEFAULT_SIZES
    report = bench.run(sizes, progress=lambda text: print(f"  {text}", flush=True))
    text = bench.to_markdown(report)
    print("\n" + text)
    target = Path(args.output) if args.output else bench.QUICK_OUTPUT if args.quick else bench.DEFAULT_OUTPUT
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    print(f"Đã ghi {target}")
    if args.chart:
        print(bench.draw_chart(report, target.with_suffix(".png")))


def cmd_config(store: Store, args: argparse.Namespace) -> None:
    """Lệnh config: xem ngưỡng, đặt hạn dọn nhà (FR14). [Phụ trợ · O(1)]"""
    if args.move_out and args.no_move_out:
        raise AppError("Chỉ chọn một trong hai: --move-out hoặc --no-move-out")
    if args.move_out or args.no_move_out:
        store.set_move_out(args.move_out)
    if store.cfg.move_out_date:
        print(f"Hạn dọn nhà: {store.cfg.move_out_date}. Khi còn dưới {store.cfg.rush_window_days} ngày, "
              f"chu kỳ rà soát rút từ {store.cfg.review_days} xuống {store.cfg.rush_review_days} ngày.")
    else:
        print(f"Chưa đặt hạn dọn nhà. Chu kỳ rà soát là {store.cfg.review_days} ngày.")
    print(f"Các ngưỡng khác nằm trong {store.paths.config}")


def cmd_gui(store: Store, args: argparse.Namespace) -> None:
    """Lệnh gui: mở giao diện đồ họa trên máy này. [Giao diện · O(1)]"""
    from src import webui
    webui.serve(args.data, port=args.port, open_window=not args.no_window)


# ---------- khai báo lệnh ----------

def build_parser() -> argparse.ArgumentParser:
    """Khai báo mọi lệnh và trợ giúp --help. [Phụ trợ · O(1)]"""
    parser = argparse.ArgumentParser(
        prog="python main.py", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Hệ thống thanh lý đồ cũ thông minh: định giá, tìm ba thứ tiếng, tự hạ giá, lập kế hoạch bán.",
        epilog="Xem trợ giúp của một lệnh: python main.py add --help")
    parser.add_argument("--data", metavar="THƯ_MỤC", help="dùng một kho riêng, ví dụ --data kho_demo")
    sub = parser.add_subparsers(dest="command", metavar="LỆNH")

    def command(name: str, handler, help_text: str) -> argparse.ArgumentParser:
        """Tạo một lệnh con gắn với hàm xử lý. [Phụ trợ · O(1)]"""
        p = sub.add_parser(name, help=help_text, description=help_text)
        p.set_defaults(handler=handler)
        return p

    def with_date(p: argparse.ArgumentParser, help_text: str) -> None:
        """Thêm tùy chọn --date để giả lập ngày. [Phụ trợ · O(1)]"""
        p.add_argument("--date", metavar="YYYY-MM-DD", help=help_text + ", mặc định là hôm nay")

    p = command("import", cmd_import, "Nhập hàng loạt từ tệp CSV")
    p.add_argument("file", help="tệp CSV (UTF-8), mẫu ở data/seed/items.csv")
    with_date(p, "ngày nhập")

    p = command("add", cmd_add, "Nhập một món, trả về giá gợi ý và cách xử lý")
    p.add_argument("name", help="tên món, tiếng Trung, Anh hoặc Việt")
    p.add_argument("--cat", required=True, help="nhóm hàng: DT, NT, QA, GD, SA, KH")
    p.add_argument("--price", required=True, help="giá lúc mua (NT$)")
    p.add_argument("--years", required=True, help="số năm đã dùng, cho phép 0,5")
    p.add_argument("--cond", required=True, help="tình trạng: nhu_moi, tot, tam, kem")
    p.add_argument("--desc", default="", help="mô tả thêm")
    p.add_argument("--broken", action="store_true", help="món đã hỏng, không dùng được")
    p.add_argument("--ask", help="giá người bán tự đặt, thay cho giá gợi ý")
    with_date(p, "ngày nhập")

    p = command("edit", cmd_edit, "Sửa thông tin, giá tự đặt hoặc cách xử lý của một món")
    p.add_argument("code", help="mã nhãn, ví dụ NT0001")
    p.add_argument("--name", help="tên mới")
    p.add_argument("--desc", help="mô tả mới")
    p.add_argument("--cat", help="nhóm hàng mới (sẽ cấp mã nhãn mới)")
    p.add_argument("--price", help="giá lúc mua")
    p.add_argument("--years", help="số năm đã dùng")
    p.add_argument("--cond", help="tình trạng: nhu_moi, tot, tam, kem")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--broken", action="store_true", help="đánh dấu đã hỏng")
    group.add_argument("--usable", action="store_true", help="đánh dấu còn dùng được")
    p.add_argument("--ask", help="giá người bán tự đặt")
    p.add_argument("--to", choices=STATUS_CHOICES, help="người bán tự chọn cách xử lý")
    with_date(p, "ngày sửa")

    p = command("find", cmd_find, "Tìm món theo từ khóa tiếng Trung, Anh hoặc Việt")
    p.add_argument("keyword", help='từ khóa, ví dụ "bàn học", "ban hoc", desk, 書桌')
    p.add_argument("--min", help="giá tối thiểu")
    p.add_argument("--max", help="giá tối đa")
    p.add_argument("--cat", help="chỉ tìm trong một nhóm hàng")
    p.add_argument("--sort", choices=["score", "price"], default="score", help="sắp theo độ khớp hoặc giá")
    p.add_argument("--status", choices=FILTER_CHOICES, default="dang-ban", help="trạng thái cần tìm")
    p.add_argument("--limit", type=int, help="chỉ in số món đầu tiên")
    p.add_argument("--score", action="store_true", help="in thêm độ khớp")

    p = command("show", cmd_show, "Tra mã nhãn: chi tiết và lịch sử giá")
    p.add_argument("code", help="mã nhãn, ví dụ NT0001")

    p = command("list", cmd_list, "Xem danh sách món trong kho")
    p.add_argument("--status", choices=FILTER_CHOICES, default="tat-ca", help="lọc theo trạng thái")
    p.add_argument("--cat", help="lọc theo nhóm hàng")

    p = command("review", cmd_review, "Rà soát các món đến hạn và tự hạ giá")
    with_date(p, "ngày rà soát, có thể giả lập")
    p.add_argument("--preview", action="store_true", help="chỉ xem trước, không ghi")

    p = command("plan", cmd_plan, "Chọn món nên bán trong số giờ có hạn")
    p.add_argument("--hours", required=True, help="số giờ rảnh, ví dụ 4 hoặc 1,5")
    p.add_argument("--exact", action="store_true", help="so thêm với vét cạn (tối đa 20 món)")
    p.add_argument("--why", action="store_true", help="in bảng tiền trên mỗi phút")

    p = command("sold", cmd_sold, "Ghi một món đã bán")
    p.add_argument("code", help="mã nhãn")
    p.add_argument("--price", required=True, help="giá bán thật (NT$)")
    with_date(p, "ngày bán")

    p = command("done", cmd_done, "Ghi một món đã tặng hoặc đã tái chế")
    p.add_argument("code", help="mã nhãn")
    with_date(p, "ngày tặng hoặc tái chế")

    command("report", cmd_report, "Báo cáo tiền thu theo nhóm hàng")
    command("index", cmd_index, "Lập lại bốn tệp chỉ mục")

    p = command("bench", cmd_bench, "Đo và so sánh hiệu năng, ghi docs/benchmark.md")
    p.add_argument("--quick", action="store_true", help="chỉ đo 1.000 và 10.000 món, ghi docs/benchmark_quick.md")
    p.add_argument("--output", metavar="TỆP", help="nơi ghi kết quả, mặc định docs/benchmark.md")
    p.add_argument("--chart", action="store_true", help="vẽ thêm biểu đồ (cần cài matplotlib)")

    p = command("config", cmd_config, "Xem cấu hình, đặt hạn dọn nhà")
    p.add_argument("--move-out", metavar="YYYY-MM-DD", help="đặt hạn dọn nhà")
    p.add_argument("--no-move-out", action="store_true", help="bỏ hạn dọn nhà")

    p = command("gui", cmd_gui, "Mở giao diện đồ họa trên máy này")
    p.add_argument("--port", type=int, default=8765, help="cổng ưu tiên, bận thì tự chọn cổng khác")
    p.add_argument("--no-window", action="store_true", help="không tự mở cửa sổ")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Chạy một lệnh, trả về 0 khi thành công và 1 khi có lỗi. [Phụ trợ · tùy lệnh]"""
    use_utf8()
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    try:
        with Store(args.data) as store:
            args.handler(store, args)
        return 0
    except AppError as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
    except sqlite3.OperationalError as exc:
        print(f"Lỗi cơ sở dữ liệu: {exc}. Hãy đóng chương trình khác đang mở app.db rồi thử lại.", file=sys.stderr)
    except PermissionError as exc:
        print(f"Không có quyền ghi {exc.filename}. Hãy chuyển thư mục sang nơi ghi được, "
              "ví dụ Documents.", file=sys.stderr)
    except KeyboardInterrupt:
        print("\nĐã dừng", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
