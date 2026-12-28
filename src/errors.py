"""Các loại lỗi dùng chung cho dòng lệnh và giao diện."""


class AppError(Exception):
    """Lỗi do dữ liệu nhập hoặc thao tác sai; nội dung viết cho người dùng đọc."""


class IndexCorrupt(Exception):
    """Tệp chỉ mục hỏng hoặc thiếu; nơi gọi sẽ lập lại chỉ mục từ cơ sở dữ liệu."""
