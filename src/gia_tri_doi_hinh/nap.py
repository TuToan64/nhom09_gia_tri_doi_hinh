"""Nạp dữ liệu thô từ hai nguồn vào DataFrame, dùng như nguồn ghi, chưa làm sạch.

- Tệp .txt cua openfootball  -> NguonVanBanTranDau -> bảng trận đấu thô
- Tệp .csv cua Transfermarkt -> NguonCsv           -> bảng ra sân thô hoac bảng định giá thô

nap_du_lieu chọn lớp theo đuôi tệp và chỉ trả về DataFrame, không ghi tệp.
Việc ghi 3 bảng ra data/interim/ do chay.py đảm nhiệm.
"""

import logging
import re
from pathlib import Path
from typing import Any

import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import (
    BangRongError,
    CauHinhSaiError,
    DinhDangTepError,
    NguonDuLieu,
    ThieuCotError,
    ThieuTepError,
)

# Canh bao dong .txt sai khuon di vao day; chay.py gan handler ghi ra nhat_ky.log
nhat_ky = logging.getLogger(__name__)


class NguonVanBanTranDau(NguonDuLieu):
    """Đọc một tệp .txt kết quả trận đấu của openfootball thành bảng trận đấu thô.

    Hai kiểu dòng trận đấu trong nguồn:
        Kiểu 1 (Premier League, một phần La Liga và Bundesliga 2020/21):
            12:30  Hull City                2-1 (1-0)  Leicester City
        Kiểu 2 (các tệp còn lại):
            20:00  SC Bastia               v Paris Saint-Germain      0-1 (0-0)
    Dòng ngày (vd "Sat Aug 13" hoặc "Fri Aug 12 2016") áp dụng cho các dòng trận
    ngày sau đó cho đến dòng ngày kế tiếp.
    """

    COT = ["giai", "mua", "ngay_tho", "doi_nha", "doi_khach", "ty_so_tho"]

    # <giai>_<mua>.txt, vd premier_league_2016-17.txt -> premier_league, 2016-17
    MAU_TEN_TEP = re.compile(r"^(?P<giai>.+)_(?P<mua>\d{4}-\d{2})\.txt$", re.IGNORECASE)

    # Dong khong mang du lieu tran dau: tieu de "=", chu thich "#", ten vong "▪"
    TIEN_TO_BO_QUA = ("=", "#", "▪")

    # Ty so tho: "2-1", "2-1 (1-0)", "0-0 [awarded]", "[cancelled]"
    _TY_SO = (
        r"(?:\d+-\d+(?:\s*\(\d+-\d+\))?(?:\s+\[[a-z]+\])?"
        r"|\[[a-z]+\])"
    )
    _GIO = r"(?:\d{1,2}:\d{2}\s+)?"

    DONG_NGAY = re.compile(
        r"^\s*((?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+[A-Z][a-z]{2}\s+\d{1,2}(?:\s+\d{4})?)\s*$"
    )
    DONG_TRAN_CO_V = re.compile(
        r"^\s*" + _GIO + r"(?P<nha>.+?)\s+v\s+(?P<khach>.+?)\s{2,}(?P<ty_so>" + _TY_SO + r")\s*$"
    )
    DONG_TRAN_TY_SO_GIUA = re.compile(
        r"^\s*" + _GIO + r"(?P<nha>.+?)\s{2,}(?P<ty_so>" + _TY_SO + r")\s +(?P<khach>.+?)"
        r"(?:\s+(?P<ghi_chu>\[[a-z]+\]))?\s*$"
    )

    def doc(self) -> pd.DataFrame:
        """Đọc tệp .txt thành bảng trận đấu thô.

        Dòng sai khuôn không làm dừng chương trình: chỉ ghi cảnh báo vào nhật ký
        và bỏ qua dòng đó. Ngày và tỷ số giữ như nguồn ghi (chỉ góp khoảng trắng
        liên tiếp thành một dấu cách), việc đổi kiểu để buộc làm sạch lỗi.

        Trả về:
            Bảng gồm các cột giai, mua, ngay_tho, doi_nha, doi_khach, ty_so_tho,
            giai và mùa "mua" lấy từ tên tệp.
        Ngoại lệ:
            ThieuTepError: khi không có tệp.
            DinhDangTepError: khi tên tệp không đúng khuôn <giai>_<mua>.txt
                hoặc tệp không đọc được bằng UTF-8.
            BangRongError: khi tệp không có dòng trận đấu hợp lệ nào.
        """
        self.kiem_tra_ton_tai()
        khop_ten = self.MAU_TEN_TEP.match(self.ten_tep)
        if khop_ten is None:
            raise DinhDangTepError(f"Tên tệp {self.ten_tep} sai khuôn <giai>_<mua>.txt")
        giai, mua = khop_ten.group("giai"), khop_ten.group("mua")
        nhat_ky.info("Bắt đầu đọc %s", self.ten_tep)

        cac_dong_tran: list[tuple[str, ...]] = []
        ngay_hien_tai: str | None = None
        so_dong_vao = 0
        so_dong_loai = 0
        try:
            with open(self.duong_dan, encoding="utf-8-sig") as tep:
                for so_dong, dong in enumerate(tep, start=1):
                    so_dong_vao += 1
                    dong = dong.rstrip("\r\n")
                    if not dong.strip() or dong.lstrip().startswith(self.TIEN_TO_BO_QUA):
                        continue

                    khop_ngay = self.DONG_NGAY.match(dong)
                    if khop_ngay:
                        ngay_hien_tai = " ".join(khop_ngay.group(1).split())
                        continue

                    khop_tran = (
                        self.DONG_TRAN_CO_V.match(dong)
                        or self.DONG_TRAN_TY_SO_GIUA.match(dong)
                    )
                    if khop_tran is None:
                        so_dong_loai += 1
                        nhat_ky.warning(
                            "%s dòng %d sai khuôn, bỏ qua: %r",
                            self.ten_tep, so_dong, dong.strip(),
                        )
                        continue
                    if ngay_hien_tai is None:
                        so_dong_loai += 1
                        nhat_ky.warning(
                            "%s dòng %d là dòng trận đấu nhưng chưa có dòng ngày "
                            "trước đó, bỏ qua: %r",
                            self.ten_tep, so_dong, dong.strip(),
                        )
                        continue

                    cac_dong_tran.append((
                        giai,
                        mua,
                        ngay_hien_tai,
                        khop_tran.group("nha").strip(),
                        khop_tran.group("khach").strip(),
                        " ".join(khop_tran.group("ty_so").split()),
                    ))
        except UnicodeDecodeError as loi:
            raise DinhDangTepError(f"Tệp {self.ten_tep} không đọc được bằng UTF-8") from loi

        if not cac_dong_tran:
            raise BangRongError(f"Tệp {self.ten_tep} không có dòng trận đấu nào")
        nhat_ky.info(
            "Đọc %s: vào %d dòng, ra %d dòng trận đấu, loại %d dòng (lý do: sai khuôn)",
            self.ten_tep, so_dong_vao, len(cac_dong_tran), so_dong_loai,
        )
        return pd.DataFrame(cac_dong_tran, columns=self.COT)


class NguonCsv(NguonDuLieu):
    """Đọc một tệp CSV của Transfermarkt, chỉ giữ các cột cần dùng.

    Tên tệp, cột cần giữ, có lọc phạm vi và khoảng ngày mỗi mùa đều lấy từ mục
    transfermarkt trong cau_hinh.yaml. Loại bảng nhận ra từ tên tệp: tên trùng
    khóa tệp (vd appearances.csv) hoặc có chứa tên loại (vd mau_ra_san.csv).
    Mỗi ô đọc về dạng chuỗi đúng như nguồn ghi; ô trong giữ là chuỗi rỗng.
    """

    def __init__(self, duong_dan: str | Path, cau_hinh: CauHinh | None = None) -> None:
        """Ghi nhớ đường dẫn, chưa đọc tệp.

        Tham số:
            duong_dan: đường dẫn tới tệp CSV.
            cau_hinh: đối tượng CauHinh; bỏ trống thì đọc cau_hinh.yaml mặc định lúc cần.
        """
        super().__init__(duong_dan)
        self._cau_hinh = cau_hinh

    @property
    def loai(self) -> str:
        """Loại bảng của tệp, tên một mục con của transfermarkt trong cấu hình.

        Ngoại lệ:
            DinhDangTepError: khi tên tệp không thuộc loại nào trong cấu hình.
        """
        muc_transfermarkt = self._lay_cau_hinh()["transfermarkt"]
        ten_day_du, ten_khong_duoi = self.ten_tep.lower(), self.duong_dan.stem.lower()
        for loai, muc in muc_transfermarkt.items():
            if not isinstance(muc, dict):
                continue  # so_dong_moi_khoi la mot so, khong phai mot loai bang
            if ten_day_du == str(muc.get("tep", "")).lower() or loai in ten_khong_duoi:
                return loai
        raise DinhDangTepError(
            f"Không nhận ra loại CSV của tệp {self.ten_tep}: tên tệp không trùng "
            "khóa 'tep' và không chứa tên loại nào trong mục transfermarkt của cau_hinh.yaml"
        )

    def doc(self) -> pd.DataFrame:
        """Đọc tệp CSV theo khối, giữ cột cần dùng và (với bảng ra sân) lọc phạm vi.

        ảng ra sân chỉ giữ dòng thuộc các giải trong mục giải (mã_transfermarkt) và
        các mùa trong mục mùa; mỗi mùa chạy từ mùa_bắt_đầu đến mùa_kết_thúc, gồm cả
        hai ngày ranh giới. Bảng định giá giữ mọi dòng.

        Trả về:
            Bảng có đúng các cột trong transfermarkt.<loai>.cot, theo thứ tự đó.
        Ngoại lệ:
            ThieuTepError: khi không có tệp.
            DinhDangTepError: khi đuôi tệp không phải .csv, tên tệp không nhận ra
                được loại, hoặc nội dung không đọc được thành CSV.
            ThieuCotError: khi tệp thiếu một hoặc nhiều cột cần dùng.
            BangRongError: khi tệp không có dòng dữ liệu nào, hoặc không còn dòng
                nào sau khi lọc phạm vi.
            CauHinhSaiError: khi cau_hinh.yaml thiếu khoá cần cho việc đọc tệp.
        """
        self.kiem_tra_ton_tai()
        if self.duong_dan.suffix.lower() != ".csv":
            raise DinhDangTepError(f"Tệp {self.ten_tep} không có đuôi .csv")
        cau_hinh = self._lay_cau_hinh()
        loai = self.loai
        muc_transfermarkt = cau_hinh["transfermarkt"]
        muc = muc_transfermarkt[loai]
        cot = list(self._khoa_bat_buoc(muc, "cot", f"transfermarkt.{loai}"))
        so_dong_moi_khoi = self._khoa_bat_buoc(
            muc_transfermarkt, "so_dong_moi_khoi", "transfermarkt"
        )
        co_loc_pham_vi = bool(muc.get("loc_pham_vi", False))
        nhat_ky.info("Bắt đầu đọc %s (loại %s)", self.ten_tep, loai)

        self._kiem_tra_cot(cot)

        cac_khoi: list[pd.DataFrame] = []
        so_dong_vao = 0
        try:
            doc_khoi = pd.read_csv(
                self.duong_dan,
                usecols=cot,
                dtype=str,
                keep_default_na=False,
                chunksize=so_dong_moi_khoi,
                encoding="utf-8-sig",
            )
            for khoi in doc_khoi:
                so_dong_vao += len(khoi)
                khoi = khoi[cot]
                if co_loc_pham_vi:
                    khoi = khoi[self._trong_pham_vi(khoi, cau_hinh, muc, loai)]
                cac_khoi.append(khoi)
        except (pd.errors.ParserError, UnicodeDecodeError) as loi:
            raise DinhDangTepError(f"Tệp {self.ten_tep} không đọc được thành CSV: {loi}") from loi

        if so_dong_vao == 0:
            raise BangRongError(f"Tệp {self.ten_tep} không có dòng dữ liệu nào")
        bang = pd.concat(cac_khoi, ignore_index=True)
        if bang.empty:
            raise BangRongError(
                f"Tệp {self.ten_tep} có {so_dong_vao} dòng nhưng không còn dòng nào "
                "trong phạm vi giải và mùa đã cấu hình"
            )
        nhat_ky.info(
            "Đọc %s: vào %d dòng, ra %d dòng, loại %d dòng (lý do: ngoài phạm vi giải và mùa)",
            self.ten_tep, so_dong_vao, len(bang), so_dong_vao - len(bang),
        )
        return bang

    def _lay_cau_hinh(self) -> CauHinh:
        """Trả về cấu hình đã nhận lúc khởi tạo, hoặc đọc cau_hinh.yaml mặc định một lần.

        Ngoại lệ:
            ThieuTepError: khi cần đọc cau_hinh.yaml nhưng không có tệp.
            CauHinhSaiError: khi cau_hinh.yaml sai định dạng hoặc thiếu khóa bắt buộc.
        """
        if self._cau_hinh is None:
            self._cau_hinh = CauHinh.tu_tep()
        return self._cau_hinh

    @staticmethod
    def _khoa_bat_buoc(muc: dict[str, Any], khoa: str, ten_muc: str) -> Any:
        """Lấy giá trị một khóa trong mục cấu hình, báo lỗi rõ ràng nếu thiếu.

        Tham số:
            muc: từ điển của một mục trong cau_hinh.yaml.
            khoa: tên khóa cần lấy.
            ten_muc: tên mục để ghi vào thông báo lỗi, vd "transfermarkt.ra_san".
        Trả về:
            Giá trị của khóa.
        Ngoại lệ:
            CauHinhSaiError: khi mục không có khóa này.
        """
        if khoa not in muc:
            raise CauHinhSaiError(f"cau_hinh.yaml thiếu khóa '{khoa}' trong mục {ten_muc}")
        return muc[khoa]

    @staticmethod
    def _doc_thang_ngay(gia_tri: str, ten_khoa: str) -> tuple[int, int]:
        """Đổi chuỗi "MM-DD" trong cấu hình thành cặp (tháng, ngày).

        Tham số:
            gia_tri: chuỗi dạng "07-01".
            ten_khoa: tên khóa để ghi vào thông báo lỗi.
        Trả về:
            Cặp (tháng, ngày).
        Ngoại lệ:
            CauHinhSaiError: khi chuỗi không phải là một ngày tháng hợp lệ.
        """
        try:
            thang, ngay = (int(phan) for phan in str(gia_tri).split("-"))
            pd.Timestamp(2000, thang, ngay)
        except ValueError as loi:
            raise CauHinhSaiError(
                f"cau_hinh.yaml: {ten_khoa}='{gia_tri}' không phải dạng MM-DD hợp lệ"
            ) from loi
        return thang, ngay

    def _kiem_tra_cot(self, cot: list[str]) -> None:
        """Đọc dòng tiêu đề và kiểm tra có đủ các cột cần dùng.

        Tham số:
            cot: danh sách cột bắt buộc.
        Ngoại lệ:
            BangRongError: khi tệp trống, không có cả dòng tiêu đề.
            DinhDangTepError: khi dòng tiêu đề không đọc được.
            ThieuCotError: khi thiếu cột, thông báo ghi rõ cột nào.
        """
        try:
            tieu_de = pd.read_csv(
                self.duong_dan, nrows=0, dtype=str, encoding="utf-8-sig"
            ).columns
        except pd.errors.EmptyDataError as loi:
            raise BangRongError(f"Tệp {self.ten_tep} rỗng, không có cả dòng tiêu đề") from loi
        except (pd.errors.ParserError, UnicodeDecodeError) as loi:
            raise DinhDangTepError(f"Tệp {self.ten_tep} không đọc được thành CSV: {loi}") from loi
        thieu = [ten_cot for ten_cot in cot if ten_cot not in tieu_de]
        if thieu:
            raise ThieuCotError(f"Tệp {self.ten_tep} thiếu cột: {', '.join(thieu)}")

    def _trong_pham_vi(
        self, khoi: pd.DataFrame, cau_hinh: CauHinh, muc: dict[str, Any], loai: str
    ) -> pd.Series:
        """Đánh dấu dòng thuộc các giải và các mùa trong cấu hình.

        Tham số:
            khoi: một khối dòng của bảng ra sân (cột dạng chuỗi).
            cau_hinh: cấu hình có mục giải và mục mua.
            muc: mục transfermarkt.<loai> có mua_bat_dau và mua_ket_thuc.
            loai: tên loại bảng, dùng trong thông báo lỗi.
        Trả về:
            Chuỗi True/False cùng chỉ số với khoi.
        Ngoại lệ:
            CauHinhSaiError: khi cấu hình thiếu khóa hoặc ngày tháng sai dạng.
        """
        ten_muc = f"transfermarkt.{loai}"
        thang_dau, ngay_dau = self._doc_thang_ngay(
            self._khoa_bat_buoc(muc, "mua_bat_dau", ten_muc), f"{ten_muc}.mua_bat_dau"
        )
        thang_cuoi, ngay_cuoi = self._doc_thang_ngay(
            self._khoa_bat_buoc(muc, "mua_ket_thuc", ten_muc), f"{ten_muc}.mua_ket_thuc"
        )
        ma_giai = [
            self._khoa_bat_buoc(giai, "ma_transfermarkt", "giai")
            for giai in cau_hinh["giai"].values()
        ]
        # date khong doc duoc thanh ngay -> NaT -> khong thuoc mua nao -> bi loai
        ngay = pd.to_datetime(khoi["date"], format="ISO8601", errors="coerce")
        trong_mua = pd.Series(False, index=khoi.index)
        for mua in cau_hinh["mua"]:
            nam_dau = int(mua[:4])
            tu_ngay = pd.Timestamp(nam_dau, thang_dau, ngay_dau)
            den_ngay = pd.Timestamp(nam_dau + 1, thang_cuoi, ngay_cuoi)
            trong_mua |= ngay.between(tu_ngay, den_ngay)  # gom ca hai ngay ranh gioi
        return khoi["competition_id"].isin(ma_giai) & trong_mua


# Duoi tep -> lop nguon doc tep do
_LOP_THEO_DUOI = {".txt": NguonVanBanTranDau, ".csv": NguonCsv}


def _chon_nguon(duong_dan: str | Path) -> NguonDuLieu:
    """Tạo đối tượng nguồn phù hợp với đuôi của tệp.

    Tham số:
        duong_dan: đường dẫn tới tệp dữ liệu thô.
    Trả về:
        Đối tượng NguonVanBanTranDau (.txt) hoặc NguonCsv (.csv), chưa đọc tệp.
    Ngoại lệ:
        ThieuTepError: khi không có tệp.
        DinhDangTepError: khi đuôi tệp không phải .txt hay .csv.
    """
    duong_dan = Path(duong_dan)
    if not duong_dan.is_file():
        raise ThieuTepError(f"Không tìm thấy tệp {duong_dan}")
    lop_nguon = _LOP_THEO_DUOI.get(duong_dan.suffix.lower())
    if lop_nguon is None:
        raise DinhDangTepError(
            f"Tệp {duong_dan.name} có đuôi '{duong_dan.suffix}' lạ, chỉ đọc .txt và .csv"
        )
    return lop_nguon(duong_dan)


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nạp một tệp dữ liệu thô thành DataFrame, không ghi tệp nào.

    Tham số:
        duong_dan: đường dẫn tới tệp dữ liệu thô (.txt của openfootball hoặc .csv
            của Transfermarkt).
    Trả về:
        Bang tran dau tho (.txt), bang ra san tho hoac bang dinh gia tho (.csv).
    Ngoại lệ:
        ThieuTepError: khi không có tệp.
        DinhDangTepError: khi đuôi tệp lạ, hoặc tên tệp sai khuôn.
        BangRongError: khi tệp không có dòng dữ liệu nào..
        ThieuCotError: khi tệp CSV thiếu cột cần dùng.
        CauHinhSaiError: khi cau_hinh.yaml thiếu khóa cần cho việc đọc tệp.
    """
    return _chon_nguon(duong_dan).doc()