"""Làm sạch dữ liệu trận đấu, ra sân và định giá (Python 3.12)."""

from datetime import datetime
import logging
from pathlib import Path
import re

import numpy as np
import pandas as pd

from .lop_co_so import BangRongError, CotRongError, ThieuCotError

logger = logging.getLogger(__name__)

TEP_CAU_HINH = Path("cau_hinh.yaml")
THU_MUC_TRAN_DAU = Path("data") / "raw" / "openfootball"
TEP_RA_SAN = Path("data") / "raw" / "transfermarkt" / "appearances.csv"
TEP_DINH_GIA = Path("data") / "raw" / "transfermarkt" / "player_valuations.csv"

COT_TRAN_DAU = ("giai", "mua", "ngay_tho", "doi_nha", "doi_khach", "ty_so_tho")
COT_RA_SAN = ("player_id", "player_club_id", "date", "competition_id", "minutes_played")
COT_DINH_GIA = ("player_id", "date", "market_value_in_eur")
COT_13 = [
    "ma_tran", "giai", "mua", "ngay", "club_id", "doi_thu_id", "san_nha",
    "ban_thang", "ban_thua", "xu_thang", "player_id", "so_phut", "gia_tri",
]
THANG = {
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
    "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
}
THU = {"Mon": 0, "Tue": 1, "Wed": 2, "Thu": 3, "Fri": 4, "Sat": 5, "Sun": 6}


class CauHinh:
    """Đọc và lưu trữ cấu hình làm sạch từ cau_hinh.yaml."""

    def __init__(self, du_lieu: dict[str, object]) -> None:
        """Khởi tạo đối tượng cấu hình.

        Tham so:
            du_lieu: từ điển cấu hình đã phân tích.

        Tra ve:
            Không trả về giá trị.
        """
        self._du_lieu = dict(du_lieu)

    def __getitem__(self, khoa: str) -> object:
        """Lấy giá trị theo khóa.

        Tham so:
            khoa: tên khóa cấu hình.

        Tra ve:
            Giá trị tương ứng với khóa.

        Ngoai le:
            KeyError: khi không có khóa trong cấu hình.
        """
        return self._du_lieu[khoa]

    def get(self, khoa: str, mac_dinh: object = None) -> object:
        """Lấy giá trị theo khóa hoặc giá trị mặc định.

        Tham so:
            khoa: tên khóa cấu hình.
            mac_dinh: giá trị mặc định nếu thiếu khóa.

        Tra ve:
            Giá trị cấu hình hoặc mac_dinh.
        """
        return self._du_lieu.get(khoa, mac_dinh)

    @classmethod
    def tu_tep(cls, tep: Path | None = None) -> "CauHinh":
        """Đọc cau_hinh.yaml từ đường dẫn chỉ định hoặc tự tìm tệp.

        Tham so:
            tep: đường dẫn tới tệp cau_hinh.yaml (tùy chọn).

        Tra ve:
            Đối tượng CauHinh.

        Ngoai le:
            FileNotFoundError: khi không tìm thấy tệp cau_hinh.yaml.
        """
        ung_vien = [tep] if tep is not None else [
            Path.cwd() / TEP_CAU_HINH,
            TEP_CAU_HINH,
            Path(__file__).resolve().parents[2] / "cau_hinh.yaml",
        ]
        duong_dan = next((p for p in ung_vien if p is not None and p.is_file()), None)
        if duong_dan is None:
            raise FileNotFoundError(f"Không tìm thấy {TEP_CAU_HINH}.")
        van_ban = duong_dan.read_text(encoding="utf-8")
        try:
            import yaml

            raw = yaml.safe_load(van_ban) or {}
        except ImportError:
            raw = {}
            sec = re.search(r"\nchuan_hoa_ten_doi:\n(.*?)\nten_doi:", van_ban, re.S)
            bd: dict[str, dict[str, int]] = {}
            if sec:
                g_ht = None
                for dong in sec.group(1).splitlines():
                    mg = re.match(r"^  ([a-z0-9_]+):\s*$", dong)
                    if mg:
                        g_ht = mg.group(1)
                        bd[g_ht] = {}
                    elif g_ht:
                        md = re.match(r'^\s+"(.+?)"\s*:\s*(\d+)\s*$', dong)
                        if md:
                            bd[g_ht][md.group(1)] = int(md.group(2))
            raw = {
                "giai": {
                    "premier_league": {"ma_transfermarkt": "GB1"},
                    "la_liga": {"ma_transfermarkt": "ES1"},
                    "bundesliga": {"ma_transfermarkt": "L1"},
                    "serie_a": {"ma_transfermarkt": "IT1"},
                    "ligue_1": {"ma_transfermarkt": "FR1"},
                },
                "chuan_hoa_ten_doi": bd,
                "sua_ket_qua": [],
                "lam_sach": {"lech_ngay_toi_da": 1, "gia_tri_khi_thieu_dinh_gia": 0},
            }

        bang_doi = {
            g: {str(t).strip(): int(cid) for t, cid in (ds or {}).items()}
            for g, ds in (raw.get("chuan_hoa_ten_doi") or {}).items()
        }
        sua = {
            (str(x["giai"]).strip(), str(x["mua"]).strip(), str(x["doi_nha"]).strip(), str(x["doi_khach"]).strip()): (
                int(x["ban_nha"]), int(x["ban_khach"])
            )
            for x in (raw.get("sua_ket_qua") or [])
        }
        ls = raw.get("lam_sach") or {}
        return cls({
            "giai": raw.get("giai") or {},
            "mua_bat_dau": raw.get("mua_bat_dau", "07-01"),
            "bang_doi": bang_doi,
            "lech_ngay": int(ls.get("lech_ngay_toi_da", 1)),
            "gia_tri_thieu": int(ls.get("gia_tri_khi_thieu_dinh_gia", 0)),
            "sua": sua,
        })


def _kiem_tra(df: pd.DataFrame, cot_can: tuple[str, ...]) -> None:
    """Kiểm tra bảng không rỗng, đủ cột và không có cột toàn giá trị thiếu.

    Tham so:
        df: DataFrame đầu vào.
        cot_can: danh sách tên cột bắt buộc.

    Tra ve:
        Không trả về giá trị.

    Ngoai le:
        BangRongError: khi bảng rỗng.
        ThieuCotError: khi thiếu cột bắt buộc.
        CotRongError: khi cột bắt buộc toàn giá trị thiếu hoặc chuỗi rỗng.
    """
    if df is None or df.empty:
        raise BangRongError("Bảng rỗng.")
    thieu = [c for c in cot_can if c not in df.columns]
    if thieu:
        raise ThieuCotError(f"Thiếu cột: {thieu}")
    for c in cot_can:
        s = df[c]
        if s.isna().all():
            raise CotRongError(f"Cột '{c}' toàn giá trị thiếu.")
        if s.dtype == object:
            sach = s.dropna().astype(str).str.strip()
            if sach.empty or (sach == "").all():
                raise CotRongError(f"Cột '{c}' toàn chuỗi rỗng.")


def _ve_13_cot(df: pd.DataFrame) -> pd.DataFrame:
    """Trả về DataFrame gồm đúng 13 cột chuẩn.

    Tham so:
        df: DataFrame sau xử lý.

    Tra ve:
        DataFrame gồm đúng 13 cột theo COT_13.
    """
    out = pd.DataFrame(index=df.index)
    for c in COT_13:
        out[c] = df[c] if c in df.columns else pd.NA
    return out.reset_index(drop=True)


class ChuanHoaTenDoi:
    """Ánh xạ tên đội sang club_id."""

    def __init__(self, cau_hinh: CauHinh | None = None, bang_doi: dict[str, dict[str, int]] | None = None) -> None:
        """Khởi tạo bảng ánh xạ tên đội từ cấu hình.

        Tham so:
            cau_hinh: đối tượng CauHinh; nếu None sẽ gọi CauHinh.tu_tep().
            bang_doi: bảng ánh xạ tên đội tùy chọn.

        Tra ve:
            Không trả về giá trị.
        """
        cfg = CauHinh.tu_tep() if cau_hinh is None else cau_hinh
        nguon: dict[str, dict[str, int]] = cfg["bang_doi"] if bang_doi is None else bang_doi  # type: ignore[assignment]
        self._bang = {
            g: {str(k).strip(): int(v) for k, v in (d or {}).items()}
            for g, d in nguon.items()
        }

    def lay_id(self, giai: str, ten_doi: str) -> int | None:
        """Trả về club_id hoặc None.

        Tham so:
            giai: mã giải đấu.
            ten_doi: tên đội cần chuẩn hóa.

        Tra ve:
            club_id dạng int hoặc None.
        """
        if pd.isna(giai) or pd.isna(ten_doi):
            return None
        return self._bang.get(str(giai).strip(), {}).get(str(ten_doi).strip())


class LamSachTranDau:
    """Làm sạch bảng trận đấu thô."""

    def __init__(self, chuan_hoa_doi: ChuanHoaTenDoi | None = None, cau_hinh: CauHinh | None = None) -> None:
        """Khởi tạo bộ làm sạch trận đấu.

        Tham so:
            chuan_hoa_doi: bộ chuẩn hóa tên đội; nếu None sẽ tạo mới.
            cau_hinh: đối tượng CauHinh; nếu None sẽ gọi CauHinh.tu_tep().

        Tra ve:
            Không trả về giá trị.
        """
        cfg = CauHinh.tu_tep() if cau_hinh is None else cau_hinh
        self._chuan_hoa = ChuanHoaTenDoi(cfg) if chuan_hoa_doi is None else chuan_hoa_doi
        self._sua: dict[tuple[str, str, str, str], tuple[int, int]] = cfg["sua"]  # type: ignore[assignment]

    @staticmethod
    def _doi_ngay(ngay_tho: str, mua: str) -> str | None:
        """Chuyển ngày thô sang YYYY-MM-DD.

        Tham so:
            ngay_tho: chuỗi ngày thô.
            mua: mùa giải dạng YYYY-YY.

        Tra ve:
            Chuỗi ngày YYYY-MM-DD hoặc None.
        """
        if pd.isna(ngay_tho) or pd.isna(mua):
            return None
        s = str(ngay_tho).strip()
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
            return s
        p = s.split()
        if len(p) == 4 and p[1] in THANG:
            try:
                return datetime(int(p[3]), THANG[p[1]], int(p[2])).strftime("%Y-%m-%d")
            except ValueError:
                return None
        if len(p) == 3 and p[0] in THU and p[1] in THANG:
            try:
                ngay_so, nam_dau = int(p[2]), int(str(mua).split("-")[0])
            except (ValueError, IndexError):
                return None
            for nam in (nam_dau, nam_dau + 1):
                try:
                    dt = datetime(nam, THANG[p[1]], ngay_so)
                    if dt.weekday() == THU[p[0]]:
                        return dt.strftime("%Y-%m-%d")
                except ValueError:
                    continue
        return None

    @staticmethod
    def _doc_ty_so(ty_so: str) -> tuple[int, int, int] | None:
        """Tách (ban_nha, ban_khach, xu_thang); bỏ trận bị hủy.

        Tham so:
            ty_so: chuỗi tỷ số thô.

        Tra ve:
            Bộ (ban_nha, ban_khach, xu_thang) hoặc None.
        """
        if pd.isna(ty_so):
            return None
        s = str(ty_so).strip()
        if not s or "[cancelled]" in s.lower():
            return None
        m = re.search(r"(\d+)\s*-\s*(\d+)", s)
        if not m:
            return None
        xu = 1 if "[awarded]" in s.lower() else 0
        return int(m.group(1)), int(m.group(2)), xu

    def xu_ly(self, df: pd.DataFrame) -> pd.DataFrame:
        """Làm sạch dữ liệu trận đấu.

        Tham so:
            df: DataFrame trận đấu thô.

        Tra ve:
            DataFrame 13 cột đã làm sạch.

        Ngoai le:
            BangRongError: khi bảng rỗng.
            ThieuCotError: khi thiếu cột bắt buộc.
            CotRongError: khi cột bắt buộc toàn giá trị thiếu hoặc rỗng.
        """
        _kiem_tra(df, COT_TRAN_DAU)
        rows: list[dict[str, object]] = []
        bo_dem = {"thieu_ngay": 0, "tran_bi_huy": 0, "thieu_ten_doi": 0}
        for idx, r in df.copy().iterrows():
            giai, mua = str(r["giai"]).strip(), str(r["mua"]).strip()
            nha, khach = str(r["doi_nha"]).strip(), str(r["doi_khach"]).strip()
            ngay = self._doi_ngay(r["ngay_tho"], mua)
            if ngay is None:
                bo_dem["thieu_ngay"] += 1
                logger.warning("Bỏ dòng %s (%s %s): thiếu ngày ('%s').", idx, giai, mua, r["ngay_tho"])
                continue
            ty_so_raw = "" if pd.isna(r["ty_so_tho"]) else str(r["ty_so_tho"]).strip()
            ts = self._doc_ty_so(r["ty_so_tho"])
            if ts is None:
                if "[cancelled]" in ty_so_raw.lower():
                    bo_dem["tran_bi_huy"] += 1
                    logger.info("Bỏ dòng %s (%s vs %s): trận bị hủy.", idx, nha, khach)
                else:
                    logger.warning("Bỏ dòng %s (%s vs %s): tỷ số không hợp lệ ('%s').", idx, nha, khach, r["ty_so_tho"])
                continue
            bn, bt, xu = ts
            if (giai, mua, nha, khach) in self._sua:
                bn, bt = self._sua[(giai, mua, nha, khach)]
                xu = 1
            id_nha = self._chuan_hoa.lay_id(giai, nha)
            id_khach = self._chuan_hoa.lay_id(giai, khach)
            if id_nha is None or id_khach is None:
                bo_dem["thieu_ten_doi"] += 1
                logger.warning(
                    "Bỏ dòng %s (%s %s): tên đội không có trong bảng chuẩn hóa ('%s'=%s, '%s'=%s).",
                    idx, giai, mua, nha, id_nha, khach, id_khach,
                )
                continue
            ma = f"{giai}_{mua}_{idx}"
            rows.append({
                "ma_tran": ma, "giai": giai, "mua": mua, "ngay": ngay,
                "club_id": id_nha, "doi_thu_id": id_khach, "san_nha": 1,
                "ban_thang": bn, "ban_thua": bt, "xu_thang": xu,
            })
            rows.append({
                "ma_tran": ma, "giai": giai, "mua": mua, "ngay": ngay,
                "club_id": id_khach, "doi_thu_id": id_nha, "san_nha": 0,
                "ban_thang": bt, "ban_thua": bn, "xu_thang": xu,
            })
        if not rows:
            return _ve_13_cot(pd.DataFrame(columns=COT_13))
        return _ve_13_cot(pd.DataFrame(rows).drop_duplicates(subset=["giai", "mua", "ngay", "club_id", "doi_thu_id"]))


class LamSachRaSan:
    """Làm sạch bảng lượt ra sân thô."""

    def __init__(self, cau_hinh: CauHinh | None = None) -> None:
        """Khởi tạo bộ làm sạch ra sân và lấy bảng mã giải từ cấu hình.

        Tham so:
            cau_hinh: đối tượng CauHinh; nếu None sẽ gọi CauHinh.tu_tep().

        Tra ve:
            Không trả về giá trị.
        """
        cfg = CauHinh.tu_tep() if cau_hinh is None else cau_hinh
        # {"GB1": "premier_league", ...} lay tu muc giai cua cau_hinh.yaml
        self.ma_giai = {
            str(muc["ma_transfermarkt"]).strip(): str(giai).strip()
            for giai, muc in cfg["giai"].items()  # type: ignore[attr-defined]
            if isinstance(muc, dict) and muc.get("ma_transfermarkt")
        }

    @staticmethod
    def _lay_mua(ngay_dt: pd.Series) -> pd.Series:
        """Suy diễn mùa giải YYYY-YY từ ngày.

        Tham so:
            ngay_dt: Series ngày kiểu datetime.

        Tra ve:
            Series chuỗi mùa giải YYYY-YY.
        """
        nam_dau = np.where(ngay_dt.dt.month >= 7, ngay_dt.dt.year, ngay_dt.dt.year - 1)
        return pd.Series([f"{d}-{(d + 1) % 100:02d}" for d in nam_dau], index=ngay_dt.index)

    def xu_ly(self, df: pd.DataFrame) -> pd.DataFrame:
        """Làm sạch dữ liệu ra sân.

        Tham so:
            df: DataFrame lượt ra sân thô.

        Tra ve:
            DataFrame 13 cột đã làm sạch.

        Ngoai le:
            BangRongError: khi bảng rỗng.
            ThieuCotError: khi thiếu cột bắt buộc.
            CotRongError: khi cột bắt buộc toàn giá trị thiếu hoặc rỗng.
        """
        _kiem_tra(df, COT_RA_SAN)
        d = df.copy()
        d["player_id"] = pd.to_numeric(d["player_id"], errors="coerce")
        d["player_club_id"] = pd.to_numeric(d["player_club_id"], errors="coerce")
        d["minutes_played"] = pd.to_numeric(d["minutes_played"], errors="coerce")
        d["competition_id"] = d["competition_id"].astype(str).str.strip()
        d["ngay_dt"] = pd.to_datetime(d["date"].astype(str).str.strip(), format="%Y-%m-%d", errors="coerce")
        d = d.dropna(subset=["player_id", "player_club_id", "ngay_dt", "minutes_played"])
        d = d[(d["minutes_played"] > 0) & (d["competition_id"].isin(self.ma_giai))]
        if d.empty:
            return _ve_13_cot(pd.DataFrame(columns=COT_13))
        d["player_id"] = d["player_id"].astype("Int64")
        d["club_id"] = d["player_club_id"].astype("Int64")
        d["so_phut"] = d["minutes_played"].astype("Int64")
        d["giai"] = d["competition_id"].map(self.ma_giai)
        d["mua"] = self._lay_mua(d["ngay_dt"])
        d["ngay"] = d["ngay_dt"].dt.strftime("%Y-%m-%d")
        return _ve_13_cot(d.drop_duplicates(subset=["player_id", "club_id", "ngay", "giai"]))


class HopNhatNguon:
    """Làm sạch định giá và hợp nhất 3 nguồn dữ liệu."""

    def __init__(self, cau_hinh: CauHinh | None = None) -> None:
        """Khởi tạo bộ hợp nhất nguồn từ cấu hình.

        Tham so:
            cau_hinh: đối tượng CauHinh; nếu None sẽ gọi CauHinh.tu_tep().

        Tra ve:
            Không trả về giá trị.
        """
        cfg = CauHinh.tu_tep() if cau_hinh is None else cau_hinh
        self._lech_ngay: int = int(cfg["lech_ngay"])  # type: ignore[arg-type]
        self._gia_tri_thieu: int = int(cfg["gia_tri_thieu"])  # type: ignore[arg-type]
        self._mua_bat_dau: object = cfg.get("mua_bat_dau", "07-01")

    def _ngay_dau_mua(self, mua_col: pd.Series) -> pd.Series:
        """Tạo mốc ngày đầu mùa từ mua và mua_bat_dau trong cấu hình.

        Tham so:
            mua_col: Series mùa giải YYYY-YY.

        Tra ve:
            Series ngày đầu mùa kiểu datetime64[ns].
        """
        mm_dd = (
            self._mua_bat_dau.strip()
            if isinstance(self._mua_bat_dau, str) and re.fullmatch(r"\d{2}-\d{2}", self._mua_bat_dau.strip())
            else "07-01"
        )

        def _tinh(val: object) -> pd.Timestamp:
            if pd.isna(val):
                return pd.NaT
            s = str(val).strip()
            if isinstance(self._mua_bat_dau, dict) and s in self._mua_bat_dau:
                return pd.to_datetime(str(self._mua_bat_dau[s]).strip(), errors="coerce")
            m = re.match(r"^(\d{4})", s)
            return pd.to_datetime(f"{int(m.group(1)):04d}-{mm_dd}", errors="coerce") if m else pd.NaT

        return mua_col.map(_tinh)

    def lam_sach_dinh_gia(self, df: pd.DataFrame) -> pd.DataFrame:
        """Làm sạch bảng định giá thô.

        Tham so:
            df: DataFrame định giá thô.

        Tra ve:
            DataFrame 13 cột đã làm sạch.

        Ngoai le:
            BangRongError: khi bảng rỗng.
            ThieuCotError: khi thiếu cột bắt buộc.
            CotRongError: khi cột bắt buộc toàn giá trị thiếu hoặc rỗng.
        """
        _kiem_tra(df, COT_DINH_GIA)
        d = df.copy()
        d["player_id"] = pd.to_numeric(d["player_id"], errors="coerce")
        d["gia_tri"] = pd.to_numeric(d["market_value_in_eur"], errors="coerce")
        d["ngay_dt"] = pd.to_datetime(d["date"].astype(str).str.strip(), format="%Y-%m-%d", errors="coerce")
        d = d.dropna(subset=["player_id", "ngay_dt", "gia_tri"])
        d = d[d["gia_tri"] >= 0]
        if d.empty:
            return _ve_13_cot(pd.DataFrame(columns=COT_13))
        d["player_id"] = d["player_id"].astype("Int64")
        d["gia_tri"] = d["gia_tri"].astype("Int64")
        d["ngay"] = d["ngay_dt"].dt.strftime("%Y-%m-%d")
        return _ve_13_cot(d.sort_values(["player_id", "ngay"]).drop_duplicates(subset=["player_id", "ngay"], keep="last"))

    def hop_nhat(
        self, tran_dau: pd.DataFrame, ra_san: pd.DataFrame, dinh_gia: pd.DataFrame
    ) -> pd.DataFrame:
        """Ghep tran dau voi cau thu ra san theo (club_id, ngay), roi gan gia tri cau thu.

        Tham so:
            tran_dau: bang tran dau da lam sach.
            ra_san: bang ra san da lam sach.
            dinh_gia: bang dinh gia da lam sach.

        Tra ve:
            Bang 13 cot; luot doi-tran khong co cau thu van giu mot dong, cot cau thu de trong.
        """
        td = tran_dau.assign(ngay_td=pd.to_datetime(tran_dau["ngay"], errors="coerce"))
        rs = ra_san.assign(ngay_rs=pd.to_datetime(ra_san["ngay"], errors="coerce"))
        dg = dinh_gia.assign(ngay_dg=pd.to_datetime(dinh_gia["ngay"], errors="coerce"))
        td = td.dropna(subset=["ngay_td", "club_id"]).astype({"club_id": "int64"})
        td["ngay_dau_mua"] = self._ngay_dau_mua(td["mua"])
        rs = rs.dropna(subset=["ngay_rs", "club_id", "player_id"])
        rs = rs.astype({"club_id": "int64", "player_id": "int64"})
        dg = dg.dropna(subset=["ngay_dg", "player_id", "gia_tri"]).astype({"player_id": "int64"})
        cot_tran = ["ma_tran", "giai", "mua", "ngay", "ngay_td", "ngay_dau_mua", "club_id", "doi_thu_id",
                    "san_nha", "ban_thang", "ban_thua", "xu_thang"]

        # Moi dong ra san lay mot tran gan nhat cua cung doi, lech toi da _lech_ngay ngay
        ghep = pd.merge_asof(
            rs[["club_id", "ngay_rs", "player_id", "so_phut"]].sort_values("ngay_rs"),
            td[cot_tran].sort_values("ngay_td"),
            left_on="ngay_rs", right_on="ngay_td", by="club_id",
            direction="nearest", tolerance=pd.Timedelta(days=self._lech_ngay),
        ).dropna(subset=["ma_tran"]).drop_duplicates(["ma_tran", "club_id", "player_id"])

        # Gia tri cau thu: lan dinh gia gan nhat truoc ngay dau mua
        ghep["moc_dinh_gia"] = ghep["ngay_dau_mua"].fillna(ghep["ngay_td"])
        kq = pd.merge_asof(
            ghep.sort_values("moc_dinh_gia"),
            dg[["player_id", "ngay_dg", "gia_tri"]].sort_values("ngay_dg"),
            left_on="moc_dinh_gia", right_on="ngay_dg", by="player_id",
        )
        kq["gia_tri"] = kq["gia_tri"].fillna(self._gia_tri_thieu).astype("Int64")

        # Giu luot doi-tran khong co cau thu nao (vd Granada 13/12/2020)
        da_ghep = kq.set_index(["ma_tran", "club_id"]).index
        con_lai = td[~td.set_index(["ma_tran", "club_id"]).index.isin(da_ghep)]
        kq = pd.concat([kq, con_lai[cot_tran]], ignore_index=True)
        return _ve_13_cot(kq.sort_values(["ngay", "ma_tran", "club_id", "player_id"]))


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Nhận diện bảng qua tên cột, làm sạch và trả về DataFrame 13 cột.

    Tham so:
        df: DataFrame đầu vào.

    Tra ve:
        DataFrame đã làm sạch với 13 cột chuẩn.

    Ngoai le:
        BangRongError: khi bảng rỗng.
        ThieuCotError: khi bảng thiếu cột bắt buộc hoặc không nhận diện được bảng.
        CotRongError: khi cột bắt buộc toàn giá trị thiếu hoặc rỗng.
    """
    if df is None or df.empty:
        raise BangRongError("Bảng rỗng.")
    cfg = CauHinh.tu_tep()
    cot = set(df.columns)
    if set(COT_TRAN_DAU).issubset(cot):
        return LamSachTranDau(ChuanHoaTenDoi(cfg), cfg).xu_ly(df)
    if set(COT_RA_SAN).issubset(cot):
        return LamSachRaSan(cfg).xu_ly(df)
    if set(COT_DINH_GIA).issubset(cot):
        return HopNhatNguon(cfg).lam_sach_dinh_gia(df)
    raise ThieuCotError(f"Không nhận diện được bảng: {list(df.columns)}")


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Thống kê vấn đề làm sạch theo 4 khóa: gia_tri_thieu, ban_ghi_trung, kieu_sai, danh_muc_chuan_hoa.

    Tham so:
        truoc: DataFrame trước khi làm sạch.
        sau: DataFrame sau khi làm sạch.

    Tra ve:
        Dict gồm 4 khóa: gia_tri_thieu, ban_ghi_trung, kieu_sai, danh_muc_chuan_hoa.

    Ngoai le:
        BangRongError: khi bảng trước rỗng.
        ThieuCotError: khi bảng trước thiếu cột bắt buộc hoặc bảng sau thiếu cột chuẩn.
    """
    if truoc is None or truoc.empty:
        raise BangRongError("Bảng trước rỗng.")
    if not any(set(c).issubset(truoc.columns) for c in (COT_TRAN_DAU, COT_RA_SAN, COT_DINH_GIA)):
        raise ThieuCotError("Bảng trước thiếu cột bắt buộc.")
    if not set(COT_13).issubset(sau.columns):
        raise ThieuCotError("Bảng sau thiếu cột chuẩn.")

    if set(COT_TRAN_DAU).issubset(truoc.columns):
        gia_tri_thieu = ban_ghi_trung = kieu_sai = danh_muc_chuan_hoa = 0
        da_thay: set[tuple[str, str, str, str, str, str]] = set()
        for _, r in truoc.iterrows():
            giai = str(r["giai"]).strip()
            mua = str(r["mua"]).strip()
            nha = str(r["doi_nha"]).strip()
            khach = str(r["doi_khach"]).strip()
            ty_so = "" if pd.isna(r["ty_so_tho"]) else str(r["ty_so_tho"]).strip()
            if "[cancelled]" in ty_so.lower():
                gia_tri_thieu += 1
                continue
            khoa = (giai, mua, str(r["ngay_tho"]).strip(), nha, khach, ty_so)
            if khoa in da_thay:
                ban_ghi_trung += 1
                continue
            da_thay.add(khoa)
            if LamSachTranDau._doi_ngay(r["ngay_tho"], mua) is not None and re.search(r"(\d+)\s*-\s*(\d+)", ty_so):
                kieu_sai += 2
                danh_muc_chuan_hoa += 2
        return {
            "gia_tri_thieu": gia_tri_thieu,
            "ban_ghi_trung": ban_ghi_trung,
            "kieu_sai": kieu_sai,
            "danh_muc_chuan_hoa": danh_muc_chuan_hoa,
        }

    if set(COT_RA_SAN).issubset(truoc.columns):
        cfg = CauHinh.tu_tep()
        ma_giai = {
            str(muc["ma_transfermarkt"]).strip(): str(giai).strip()
            for giai, muc in (cfg["giai"] or {}).items()  # type: ignore[union-attr]
            if isinstance(muc, dict) and muc.get("ma_transfermarkt")
        }
        gia_tri_thieu = int(truoc[list(COT_RA_SAN)].isna().any(axis=1).sum())
        phut = pd.to_numeric(truoc["minutes_played"], errors="coerce")
        kieu_sai = int(((phut.notna()) & (phut <= 0)).sum())
        danh_muc_chuan_hoa = int((~truoc["competition_id"].astype(str).str.strip().isin(ma_giai)).sum())
        ban_ghi_trung = max(0, len(truoc) - gia_tri_thieu - kieu_sai - danh_muc_chuan_hoa - len(sau))
        return {
            "gia_tri_thieu": gia_tri_thieu,
            "ban_ghi_trung": ban_ghi_trung,
            "kieu_sai": kieu_sai,
            "danh_muc_chuan_hoa": danh_muc_chuan_hoa,
        }

    gia_tri_thieu = int(truoc[list(COT_DINH_GIA)].isna().any(axis=1).sum())
    gt = pd.to_numeric(truoc["market_value_in_eur"], errors="coerce")
    kieu_sai = int(((gt.notna()) & (gt < 0)).sum())
    ban_ghi_trung = max(0, len(truoc) - gia_tri_thieu - kieu_sai - len(sau))
    return {
        "gia_tri_thieu": gia_tri_thieu,
        "ban_ghi_trung": ban_ghi_trung,
        "kieu_sai": kieu_sai,
        "danh_muc_chuan_hoa": 0,
    }