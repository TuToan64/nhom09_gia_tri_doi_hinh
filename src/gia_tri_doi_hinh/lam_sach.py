"""Làm sạch dữ liệu trận đấu, ra sân và định giá (Python 3.12)."""

from datetime import datetime
from pathlib import Path
import re

import numpy as np
import pandas as pd

from lop_co_so import BangRongError, CotRongError, ThieuCotError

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
MA_GIAI = {
    "GB1": "premier_league",
    "ES1": "la_liga",
    "L1": "bundesliga",
    "IT1": "serie_a",
    "FR1": "ligue_1",
}
THANG = {
    "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
    "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
}
THU = {"Mon": 0, "Tue": 1, "Wed": 2, "Thu": 3, "Fri": 4, "Sat": 5, "Sun": 6}


def _doc_cau_hinh(tep: Path = TEP_CAU_HINH) -> dict[str, object]:
    """Đọc cấu hình và bảng chuẩn hóa tên đội từ cau_hinh.yaml."""
    van_ban = tep.read_text(encoding="utf-8")
    try:
        import yaml

        cfg = yaml.safe_load(van_ban) or {}
        bang_doi = {
            g: {str(t).strip(): int(cid) for t, cid in (ds or {}).items()}
            for g, ds in (cfg.get("chuan_hoa_ten_doi") or {}).items()
        }
        ls = cfg.get("lam_sach") or {}
        sua = {
            (x["giai"], x["mua"], x["doi_nha"], x["doi_khach"]): (
                int(x["ban_nha"]), int(x["ban_khach"])
            )
            for x in (cfg.get("sua_ket_qua") or [])
        }
        return {
            "bang_doi": bang_doi,
            "lech_ngay": int(ls.get("lech_ngay_toi_da", 1)),
            "gia_tri_thieu": int(ls.get("gia_tri_khi_thieu_dinh_gia", 0)),
            "sua": sua,
        }
    except ImportError:
        bang_doi: dict[str, dict[str, int]] = {}
        sec = re.search(r"\nchuan_hoa_ten_doi:\n(.*?)\nten_doi:", van_ban, re.S)
        if sec:
            giai_ht = None
            for dong in sec.group(1).splitlines():
                m_g = re.match(r"^  ([a-z0-9_]+):\s*$", dong)
                if m_g:
                    giai_ht = m_g.group(1)
                    bang_doi[giai_ht] = {}
                elif giai_ht:
                    m_d = re.match(r'^\s+"(.+?)"\s*:\s*(\d+)\s*$', dong)
                    if m_d:
                        bang_doi[giai_ht][m_d.group(1)] = int(m_d.group(2))
        return {
            "bang_doi": bang_doi,
            "lech_ngay": 1,
            "gia_tri_thieu": 0,
            "sua": {("ligue_1", "2016-17", "SC Bastia", "Olympique Lyonnais"): (0, 3)},
        }


CAU_HINH = _doc_cau_hinh()


def _kiem_tra(df: pd.DataFrame, cot_can: tuple[str, ...]) -> None:
    """Kiểm tra bảng không rỗng, đủ cột và không có cột toàn giá trị thiếu."""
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
    """Trả về DataFrame gồm đúng 13 cột chuẩn."""
    out = pd.DataFrame(index=df.index)
    for c in COT_13:
        out[c] = df[c] if c in df.columns else pd.NA
    return out.reset_index(drop=True)


class ChuanHoaTenDoi:
    """Ánh xạ tên đội sang club_id."""

    def __init__(self, bang_doi: dict[str, dict[str, int]] | None = None) -> None:
        nguon = CAU_HINH["bang_doi"] if bang_doi is None else bang_doi
        self._bang = {
            g: {str(k).strip(): int(v) for k, v in (d or {}).items()}
            for g, d in nguon.items()
        }

    def lay_id(self, giai: str, ten_doi: str) -> int | None:
        """Trả về club_id hoặc None."""
        if pd.isna(giai) or pd.isna(ten_doi):
            return None
        return self._bang.get(str(giai).strip(), {}).get(str(ten_doi).strip())


class LamSachTranDau:
    """Làm sạch bảng trận đấu thô."""

    def __init__(self, chuan_hoa_doi: ChuanHoaTenDoi) -> None:
        self._chuan_hoa = chuan_hoa_doi
        self._sua: dict[tuple[str, str, str, str], tuple[int, int]] = CAU_HINH["sua"]

    @staticmethod
    def _doi_ngay(ngay_tho: str, mua: str) -> str | None:
        """Chuyển ngày thô sang YYYY-MM-DD."""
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
        """Tách (ban_nha, ban_khach, xu_thang); bỏ trận bị hủy."""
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
        """Làm sạch dữ liệu trận đấu."""
        _kiem_tra(df, COT_TRAN_DAU)
        rows: list[dict[str, object]] = []
        for idx, r in df.copy().iterrows():
            giai, mua = str(r["giai"]).strip(), str(r["mua"]).strip()
            nha, khach = str(r["doi_nha"]).strip(), str(r["doi_khach"]).strip()
            ngay = self._doi_ngay(r["ngay_tho"], mua)
            ts = self._doc_ty_so(r["ty_so_tho"])
            if ngay is None or ts is None:
                continue
            bn, bt, xu = ts
            if (giai, mua, nha, khach) in self._sua:
                bn, bt = self._sua[(giai, mua, nha, khach)]
                xu = 1
            id_nha = self._chuan_hoa.lay_id(giai, nha)
            id_khach = self._chuan_hoa.lay_id(giai, khach)
            if id_nha is None or id_khach is None:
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

    @staticmethod
    def _lay_mua(ngay_dt: pd.Series) -> pd.Series:
        """Suy diễn mùa giải YYYY-YY từ ngày."""
        nam_dau = np.where(ngay_dt.dt.month >= 7, ngay_dt.dt.year, ngay_dt.dt.year - 1)
        return pd.Series([f"{d}-{(d + 1) % 100:02d}" for d in nam_dau], index=ngay_dt.index)

    def xu_ly(self, df: pd.DataFrame) -> pd.DataFrame:
        """Làm sạch dữ liệu ra sân."""
        _kiem_tra(df, COT_RA_SAN)
        d = df.copy()
        d["player_id"] = pd.to_numeric(d["player_id"], errors="coerce")
        d["player_club_id"] = pd.to_numeric(d["player_club_id"], errors="coerce")
        d["minutes_played"] = pd.to_numeric(d["minutes_played"], errors="coerce")
        d["competition_id"] = d["competition_id"].astype(str).str.strip()
        d["ngay_dt"] = pd.to_datetime(d["date"].astype(str).str.strip(), format="%Y-%m-%d", errors="coerce")
        d = d.dropna(subset=["player_id", "player_club_id", "ngay_dt", "minutes_played"])
        d = d[(d["minutes_played"] > 0) & (d["competition_id"].isin(MA_GIAI))]
        if d.empty:
            return _ve_13_cot(pd.DataFrame(columns=COT_13))
        d["player_id"] = d["player_id"].astype("Int64")
        d["club_id"] = d["player_club_id"].astype("Int64")
        d["so_phut"] = d["minutes_played"].astype("Int64")
        d["giai"] = d["competition_id"].map(MA_GIAI)
        d["mua"] = self._lay_mua(d["ngay_dt"])
        d["ngay"] = d["ngay_dt"].dt.strftime("%Y-%m-%d")
        return _ve_13_cot(d.drop_duplicates(subset=["player_id", "club_id", "ngay", "giai"]))


class HopNhatNguon:
    """Làm sạch định giá và hợp nhất 3 nguồn dữ liệu."""

    def __init__(self) -> None:
        self._lech_ngay: int = CAU_HINH["lech_ngay"]
        self._gia_tri_thieu: int = CAU_HINH["gia_tri_thieu"]

    def lam_sach_dinh_gia(self, df: pd.DataFrame) -> pd.DataFrame:
        """Làm sạch bảng định giá thô."""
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
        """Nối trận đấu --(ngày + club_id)--> ra sân --(player_id)--> định giá."""
        td, rs, dg = tran_dau.copy(), ra_san.copy(), dinh_gia.copy()
        td["ngay_td"] = pd.to_datetime(td["ngay"], errors="coerce")
        rs["ngay_rs"] = pd.to_datetime(rs["ngay"], errors="coerce")
        dg["ngay_dg"] = pd.to_datetime(dg["ngay"], errors="coerce")
        ghep = pd.merge(
            td[["ma_tran", "giai", "mua", "ngay", "ngay_td", "club_id", "doi_thu_id", "san_nha", "ban_thang", "ban_thua", "xu_thang"]].dropna(subset=["ngay_td", "club_id"]),
            rs[["club_id", "ngay_rs", "player_id", "so_phut"]].dropna(subset=["ngay_rs", "club_id", "player_id"]),
            on="club_id",
            how="inner",
        )
        ghep = ghep[(ghep["ngay_td"] - ghep["ngay_rs"]).abs().dt.days <= self._lech_ngay]
        ghep = ghep.drop_duplicates(subset=["ma_tran", "club_id", "player_id"])
        if ghep.empty:
            return _ve_13_cot(pd.DataFrame(columns=COT_13))
        ghep = ghep.sort_values("ngay_td").reset_index(drop=True)
        dg_sap = dg[["player_id", "ngay_dg", "gia_tri"]].dropna(subset=["ngay_dg", "player_id", "gia_tri"]).sort_values("ngay_dg").reset_index(drop=True)
        ghep["player_id"] = ghep["player_id"].astype("int64")
        dg_sap["player_id"] = dg_sap["player_id"].astype("int64")
        kq = pd.merge_asof(ghep, dg_sap, left_on="ngay_td", right_on="ngay_dg", by="player_id", direction="backward")
        kq["gia_tri"] = kq["gia_tri"].fillna(self._gia_tri_thieu).astype("Int64")
        return _ve_13_cot(kq.sort_values(["ngay", "ma_tran", "club_id", "player_id"]))


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Nhận diện bảng qua tên cột, làm sạch và trả về DataFrame 13 cột."""
    if df is None or df.empty:
        raise BangRongError("Bảng rỗng.")
    cot = set(df.columns)
    if set(COT_TRAN_DAU).issubset(cot):
        return LamSachTranDau(ChuanHoaTenDoi()).xu_ly(df)
    if set(COT_RA_SAN).issubset(cot):
        return LamSachRaSan().xu_ly(df)
    if set(COT_DINH_GIA).issubset(cot):
        return HopNhatNguon().lam_sach_dinh_gia(df)
    raise ThieuCotError(f"Không nhận diện được bảng: {list(df.columns)}")


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Thống kê số dòng trước, sau và số dòng bị loại."""
    if truoc is None or truoc.empty:
        raise BangRongError("Bảng trước rỗng.")
    if not any(set(c).issubset(truoc.columns) for c in (COT_TRAN_DAU, COT_RA_SAN, COT_DINH_GIA)):
        raise ThieuCotError("Bảng trước thiếu cột bắt buộc.")
    if not set(COT_13).issubset(sau.columns):
        raise ThieuCotError("Bảng sau thiếu cột chuẩn.")
    return {
        "so_dong_truoc": int(len(truoc)),
        "so_dong_sau": int(len(sau)),
        "so_dong_loai": max(0, int(len(truoc)) - int(len(sau))),
    }