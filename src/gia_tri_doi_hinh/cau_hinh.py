"""Đọc cau_hinh.yaml và kiểm tra các khóa bắt buộc."""

from pathlib import Path
from typing import Any

import yaml

from .lop_co_so import CauHinhSaiError, ThieuTepError


class CauHinh:
    """Cấu hình của dự án, đọc từ cau_hinh.yaml.

    Đọc bằng cú pháp cau_hinh[khoa], giống một từ điển.
    """
    # Khóa bắt buộc ở cấp ngoài cùng và kiểu giá trị của khóa đó.
    KHOA_BAT_BUOC = {
        "nhom": str,
        "thanh_vien": list,
        "cau_hoi": str,
        "nguon_du_lieu": list,
        "seed": int,
        "duong_dan": dict,
        "mua": list,
        "giai": dict,
        "transfermarkt": dict,
        "lam_sach": dict,
        "phan_tich": dict,
        "kiem_tra_sha256": bool,
        "sha256": dict,
        "chuan_hoa_ten_doi": dict,
        "ten_doi": dict,
    }

    # chay.py đổi giá trị này khi nhận tham số --cau-hinh khác mặc định.
    duong_dan_mac_dinh = Path("cau_hinh.yaml")

    def __init__(self, du_lieu: dict[str, Any]) -> None:
        """Nhận nội dung cấu hình đã đọc và kiểm tra ngay.

        Tham số:
            du_lieu: từ điển đọc từ cau_hinh.yaml.

        Ngoại lệ:
            CauHinhSaiError: khi thiếu khóa bắt buộc hoặc khóa sai kiểu.
        """
        self._du_lieu = du_lieu
        self.kiem_tra()

    @classmethod
    def tu_tep(cls, duong_dan: str | Path | None = None) -> "CauHinh":
        """Đọc cấu hình từ cau_hinh.yaml.

        Tham số:
            duong_dan: đường dẫn tới cau_hinh.yaml; bỏ trống thì dùng duong_dan_mac_dinh.

        Trả về:
            Đối tượng CauHinh đã kiểm tra.

        Ngoại lệ:
            ThieuTepError: khi không có tệp.
            CauHinhSaiError: khi tệp sai cú pháp YAML, rỗng, thiếu khóa hoặc khóa sai kiểu.
        """
        duong_dan = Path(duong_dan or cls.duong_dan_mac_dinh)
        if not duong_dan.is_file():
            raise ThieuTepError(f"Khong tim thay tep cau hinh {duong_dan}")
        with open(duong_dan, encoding="utf-8") as tep:
            try:
                du_lieu = yaml.safe_load(tep)
            except yaml.YAMLError as loi:
                raise CauHinhSaiError(f"{duong_dan} sai cu phap YAML: {loi}") from loi
        if not isinstance(du_lieu, dict):
            raise CauHinhSaiError(f"{duong_dan} rong hoac khong phai dang khoa: gia tri")
        return cls(du_lieu)

    def kiem_tra(self) -> None:
        """Kiểm tra cấu hình có đủ các khóa trong KHOA_BAT_BUOC và mọi khóa đúng kiểu.

        Ngoại lệ:
            CauHinhSaiError: khi thiếu khóa hoặc khóa sai kiểu, thông báo ghi rõ khóa nào.
        """
        thieu = [khoa for khoa in self.KHOA_BAT_BUOC if khoa not in self._du_lieu]
        if thieu:
            raise CauHinhSaiError(f"cau_hinh.yaml thieu khoa: {', '.join(thieu)}")
        sai_kieu = [
            f"{khoa} phai la {kieu.__name__}"
            for khoa, kieu in self.KHOA_BAT_BUOC.items()
            if not isinstance(self._du_lieu[khoa], kieu)
        ]
        if sai_kieu:
            raise CauHinhSaiError(f"cau_hinh.yaml sai kieu: {'; '.join(sai_kieu)}")

    def __getitem__(self, khoa: str) -> Any:
        """Lấy giá trị của một khóa cấp ngoài cùng, ví dụ: cau_hinh["mua"].

        Tham số:
            khoa: tên khóa trong cau_hinh.yaml.

        Trả về:
            Giá trị của khóa đó.

        Ngoại lệ:
            CauHinhSaiError: khi không có khóa này.
        """
        try:
            return self._du_lieu[khoa]
        except KeyError as loi:
            raise CauHinhSaiError(f"cau_hinh.yaml khong co khoa '{khoa}'") from loi

    def lay_duong_dan(self, khoa: str) -> Path:
        """Lấy một đường dẫn trong mục duong_dan, ví dụ: cau_hinh.lay_duong_dan("interim").

        Tham số:
            khoa: tên khóa con trong mục duong_dan của cau_hinh.yaml.

        Trả về:
            Đường dẫn tương đối, tính từ thư mục gốc của kho.

        Ngoại lệ:
            CauHinhSaiError: khi mục duong_dan không có khóa này.
        """
        try:
            return Path(self["duong_dan"][khoa])
        except KeyError as loi:
            raise CauHinhSaiError(f"cau_hinh.yaml thieu khoa duong_dan.{khoa}") from loi
