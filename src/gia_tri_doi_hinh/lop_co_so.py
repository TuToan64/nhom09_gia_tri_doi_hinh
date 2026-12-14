"""Lớp trừu tượng và các lớp dùng chung cho dự án."""

import hashlib
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class LoiDuAn(Exception):
    """Lớp cha của mọi lỗi do chương trình chủ động phát ra.

    chay.py bắt LoiDuAn là bắt được mọi lỗi của dự án, rồi in thông báo gọn.
    """


class ThieuTepError(LoiDuAn):
    """Tệp cần đọc không tồn tại."""


class SaiMaBamError(LoiDuAn):
    """Tệp dữ liệu thô có mã SHA-256 khác với mã ghi trong cau_hinh.yaml."""


class DinhDangTepError(LoiDuAn):
    """Tệp có đuôi tệp hoặc tên tệp sai định dạng."""


class BangRongError(LoiDuAn):
    """Bảng không có dòng dữ liệu nào."""


class ThieuCotError(LoiDuAn):
    """Bảng thiếu một hoặc nhiều cột bắt buộc."""


class CotRongError(LoiDuAn):
    """Bảng có đủ cột nhưng một cột bắt buộc toàn giá trị thiếu."""


class CauHinhSaiError(LoiDuAn):
    """cau_hinh.yaml sai định dạng hoặc thiếu khóa bắt buộc."""


class NguonDuLieu(ABC):
    """Một nguồn dữ liệu thô đọc từ tệp.

    Mỗi loại tệp (văn bản, CSV...) là một lớp con và tự cài đặt phương thức doc().
    Nơi gọi chỉ cần gọi nguon.doc() mà không cần biết tệp thuộc loại nào.
    """

    def __init__(self, duong_dan: str | Path) -> None:
        """Ghi nhớ đường dẫn tới tệp, chưa đọc tệp.

        Tham số:
            duong_dan: đường dẫn tới tệp dữ liệu thô.
        """
        self.duong_dan = Path(duong_dan)

    @property
    def ten_tep(self) -> str:
        """Tên tệp không kèm thư mục, dùng trong thông báo lỗi và nhật ký.

        Trả về:
            Tên tệp, ví dụ: "appearances.csv".
        """
        return self.duong_dan.name

    def kiem_tra_ton_tai(self) -> None:
        """Kiểm tra tệp có tồn tại trước khi đọc.

        Ngoại lệ:
            ThieuTepError: khi không có tệp ở đường dẫn đã cho.
        """
        if not self.duong_dan.is_file():
            raise ThieuTepError(f"Khong tim thay tep {self.duong_dan}")

    @abstractmethod
    def doc(self) -> pd.DataFrame:
        """Đọc tệp thành bảng thô, chưa làm sạch.

        Trả về:
            Bảng dữ liệu thô.

        Ngoại lệ:
            ThieuTepError, DinhDangTepError, BangRongError, ThieuCotError: tùy lớp con.
        """

    def __repr__(self) -> str:
        """Chuỗi mô tả nguồn dùng khi ghi nhật ký, ví dụ: NguonCsv('data/raw/a.csv')."""
        return f"{type(self).__name__}('{self.duong_dan}')"


class KiemTraMaBam:
    """Kiểm tra các tệp dữ liệu thô còn nguyên vẹn trước khi nạp.

    Mã SHA-256 đúng của từng tệp ghi trong mục sha256 của cau_hinh.yaml.
    Nếu tệp lỗi hoặc mở bằng Excel rồi lưu lại, sẽ ra mã khác và bị phát hiện từ đầu.
    """

    def __init__(self, thu_muc_goc: str | Path, ma_bam: dict[str, str]) -> None:
        """Ghi nhớ thư mục dữ liệu thô và mã đúng của từng tệp.

        Tham số:
            thu_muc_goc: thư mục chứa dữ liệu thô, ví dụ: data/raw.
            ma_bam: từ điển {đường dẫn tệp tính từ thu_muc_goc: mã SHA-256 đúng}.
        """
        self.thu_muc_goc = Path(thu_muc_goc)
        self.ma_bam = dict(ma_bam)

    def __len__(self) -> int:
        """Số tệp cần kiểm tra, dùng khi ghi nhật ký."""
        return len(self.ma_bam)

    @staticmethod
    def tinh_sha256(duong_dan: str | Path) -> str:
        """Tính mã SHA-256 của một tệp.

        Tham số:
            duong_dan: đường dẫn tới tệp.

        Trả về:
            Chuỗi 64 ký tự thập lục phân, chữ thường.
        """
        with open(duong_dan, "rb") as tep:
            return hashlib.file_digest(tep, "sha256").hexdigest()

    def kiem_tra(self) -> None:
        """Kiểm tra mỗi tệp đều có mặt và đúng mã SHA-256 đã ghi.

        Ngoại lệ:
            ThieuTepError: khi thiếu tệp, thông báo liệt kê đủ các tệp thiếu.
            SaiMaBamError: khi có tệp sai mã, thông báo liệt kê đủ các tệp sai.
        """
        thieu, sai = [], []
        for ten_tep, ma_dung in self.ma_bam.items():
            duong_dan = self.thu_muc_goc / ten_tep
            if not duong_dan.is_file():
                thieu.append(ten_tep)
            elif self.tinh_sha256(duong_dan) != str(ma_dung).lower():
                sai.append(ten_tep)

        if thieu:
            raise ThieuTepError(
                f"Thieu {len(thieu)} tep trong {self.thu_muc_goc}: {', '.join(thieu)}. "
                "Lay du lieu theo muc Cach chay trong README.md"
            )
        if sai:
            raise SaiMaBamError(
                f"{len(sai)} tep khac phien ban nhom da dung (sai SHA-256): {', '.join(sai)}. "
                "Tai lai theo README.md, hoac dat kiem_tra_sha256: false trong "
                "cau_hinh.yaml neu co y chay voi du lieu khac"
            )
