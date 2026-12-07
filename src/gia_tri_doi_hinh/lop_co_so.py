"""Lop truu tuong va cac lop dung chung cho du an"""

import hashlib
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class LoiDuAn(Exception):
    """chay.py bat LoiDuAn la bat duoc moi loi cua du an, roi in 
    thong bao gon."""


class ThieuTepError(LoiDuAn):
    """Tep can doc khong ton tai."""


class SaiMaBamError(LoiDuAn):
    """Tep du lieu tho co ma SHA-256 khac voi ma ghi 
    trong cau_hinh.yaml."""


class DinhDangTepError(LoiDuAn):
    """Tep co duoi tep hoac ten tep sai dinh dang."""


class BangRongError(LoiDuAn):
    """Bang khong co dong du lieu nao."""


class ThieuCotError(LoiDuAn):
    """Bang thieu mot hoac nhieu cot bat buoc."""


class CotRongError(LoiDuAn):
    """Bang co du cot nhung mot cot bat buoc toan gia tri thieu."""


class CauHinhSaiError(LoiDuAn):
    """cau_hinh.yaml sai dinh dang hoac thieu khoa bat buoc."""


class NguonDuLieu(ABC):
    """Mot nguon du lieu tho doc tu tep.
    Moi loai tep (van ban, CSV...) la mot lop con va tu cai dat 
    phuong thuc doc().
    Noi goi chi can goi nguon.doc() ma khong can biet tep thuoc loai nao.
    """

    def __init__(self, duong_dan: str | Path) -> None:
        """Ghi nho duong dan toi tep, chua doc tep
        
        Tham so:
            duong_dan: duong_dan toi tep du lieu tho.
        """
        self.duong_dan = Path(duong_dan)

    @property
    def ten_tep(self) -> str:
        """Ten tep khong kem thu muc, dung trong thong bao loi va nhat ky
        
        Tra ve:
            Ten tep, vi du: "appearances.csv".
        """
        return self.duong_dan.name

    def kiem_tra_ton_tai(self) -> None:
        """Kiem tra tep co ton tai truoc khi doc.
        
        Ngoai le:
            ThieuTepError: khi khong co tep o duong dan da cho.
        """
        if not self.duong_dan.is_file():
            raise ThieuTepError(f"Khong tim thay tep {self.duong_dan}")

    @abstractmethod
    def doc(self) -> pd.DataFrame:
        """Doc tep thanh bang tho, chua lam sach.
        
        Tra ve:
            Bang du lieu tho.
            
        Ngoai le:
            ThieuTepError, DinhDangTepError, BangRongError, 
            ThieuCotError: tuy lop con.
        """

    def __repr__(self) -> str:
        """Chuoi mo ta nguon, dung khi ghi nhat ky, vi du: 
        NguonCsv('data/raw/a.csv')."""
        return f"{type(self).__name__}('{self.duong_dan}')"


class KiemTraMaBam:
    """Kiem tra cac tep du lieu tho con nguyen ven truoc khi nap.
    Ma SHA-256 dung cua tung tep ghi trong muc sha256 cua cau_hinh.yaml.
    Neu tep loi hoac mo bang Excel roi luu lai, se ra ma khac va bi phat hien tu dau.
    """

    def __init__(self, thu_muc_goc: str | Path, ma_bam: dict[str, str]) -> None:
        """Ghi nho thu muc du lieu tho va ma dung cua tung tep.
        
        Tham so:
            thu_muc_goc: thu muc chua du lieu tho, vi du: data/raw.
            ma_bam: tu dien {duong dan tep tinh tu thu_muc_goc: ma SHA-256 dung}.
        """
        self.thu_muc_goc = Path(thu_muc_goc)
        self.ma_bam = dict(ma_bam)

    def __len__(self) -> int:
        """So tep can kiem tra, dung khi ghi nhat ky."""
        return len(self.ma_bam)

    @staticmethod
    def tinh_sha256(duong_dan: str | Path) -> str:
        """Tinh ma SHA-256 cua mot tep.
        
        Tham so:
            duong_dan: duong dan toi tep.
        Tra ve:
            Chuoi 64 ky tu thap luc phan, chu thuong.
        """
        with open(duong_dan, "rb") as tep:
            return hashlib.file_digest(tep, "sha256").hexdigest()

    def kiem_tra(self) -> None:
        """Kiem tra moi tep deu co mat va dung ma SHA-256 da ghi.
        
        Ngoai le:
            ThieuTepError: khi thieu tep, thong bao liet ke du cac tep thieu.
            SaiMaBamError: khi co tep sai ma, thong bao liet ke du cac tep sai.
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