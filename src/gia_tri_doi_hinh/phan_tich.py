from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import BangRongError, CauHinhSaiError, ThieuCotError, ThieuTepError

COT_BAT_BUOC: tuple[str, ...] = (
    "ma_tran",
    "giai",
    "mua",
    "ngay",
    "club_id",
    "doi_thu_id",
    "san_nha",
    "ban_thang",
    "ban_thua",
    "xu_thang",
    "player_id",
    "so_phut",
    "gia_tri",
)

MAC_DINH_XEP_HANG_DIEM_MOI_TRAN: list[tuple[str, str]] = [("ligue_1", "2019-20")]
MAC_DINH_MOC_TI_LE: list[float] = [0.5, 0.8, 1.25, 2.0]
MAC_DINH_NHAN_NHOM: list[str] = [
    "Khach dat gap hon 2 lan",
    "Khach dat hon",
    "Ngang nhau",
    "Nha dat hon",
    "Nha dat gap hon 2 lan",
]
MAC_DINH_SO_DOI_HIEN_THI: int = 10


def _tai_cau_hinh_mac_dinh() -> CauHinh | None:
    """Tải CauHinh từ tệp mặc định (tôn trọng CauHinh.duong_dan_mac_dinh do chay.py đặt)."""
    try:
        return CauHinh.tu_tep()
    except (ThieuTepError, CauHinhSaiError):
        return None


def _doc_khoa_cau_hinh(
    cau_hinh: CauHinh | dict[str, Any] | None,
    khoa: str,
    mac_dinh: Any,
    nhom_con: str | None = None,
) -> Any:
    """Đọc khóa từ CauHinh bằng cú pháp cau_hinh[khoa] (hỗ trợ cả khóa trong mục con)."""
    if cau_hinh is None:
        return mac_dinh

    if nhom_con is not None:
        try:
            muc_con = cau_hinh[nhom_con]
            if isinstance(muc_con, dict) and khoa in muc_con:
                return muc_con[khoa]
        except (KeyError, CauHinhSaiError):
            pass

    try:
        return cau_hinh[khoa]
    except (KeyError, CauHinhSaiError):
        return mac_dinh


def _chuan_hoa_danh_sach_giai_mua(gia_tri: Any) -> set[tuple[str, str]]:
    """Chuyển cấu hình xep_hang_theo_diem_moi_tran về tập hợp (giai, mua)."""
    ket_qua: set[tuple[str, str]] = set()
    if not gia_tri:
        return ket_qua
    for muc in gia_tri:
        if isinstance(muc, dict) and "giai" in muc and "mua" in muc:
            ket_qua.add((str(muc["giai"]), str(muc["mua"])))
        elif isinstance(muc, (list, tuple)) and len(muc) == 2:
            ket_qua.add((str(muc[0]), str(muc[1])))
        elif isinstance(muc, str) and ":" in muc:
            giai, mua = muc.split(":", 1)
            ket_qua.add((giai.strip(), mua.strip()))
    return ket_qua


def _chuyen_kieu_python(gia_tri: Any, so_chu_so: int = 4) -> Any:
    """Đảm bảo mọi giá trị trả về là kiểu thuần Python (int, float, str, bool)."""
    if isinstance(gia_tri, dict):
        return {str(k): _chuyen_kieu_python(v, so_chu_so) for k, v in gia_tri.items()}
    if isinstance(gia_tri, (list, tuple)):
        return [_chuyen_kieu_python(v, so_chu_so) for v in gia_tri]
    if isinstance(gia_tri, (np.bool_, bool)):
        return bool(gia_tri)
    if isinstance(gia_tri, (np.integer, int)):
        return int(gia_tri)
    if isinstance(gia_tri, (np.floating, float)):
        if np.isnan(gia_tri):
            return 0.0
        return round(float(gia_tri), so_chu_so)
    return str(gia_tri)


def _kiem_tra_bang(df: pd.DataFrame, cot_can: tuple[str, ...] | list[str]) -> None:
    if df is None or df.empty:
        raise BangRongError("Bảng dữ liệu đầu vào rỗng.")
    thieu = [c for c in cot_can if c not in df.columns]
    if thieu:
        raise ThieuCotError(f"Thiếu các cột bắt buộc: {', '.join(thieu)}")


class TongHop:
    """Tính giá trị trên sân theo lượt đội-trận, điểm số và bảng xếp hạng đội-mùa."""

    def __init__(self, cau_hinh: CauHinh | dict[str, Any] | None = None) -> None:
        self.cau_hinh = cau_hinh if cau_hinh is not None else _tai_cau_hinh_mac_dinh()
        ds_ppg = _doc_khoa_cau_hinh(
            self.cau_hinh,
            "xep_hang_theo_diem_moi_tran",
            MAC_DINH_XEP_HANG_DIEM_MOI_TRAN,
            nhom_con="phan_tich",
        )
        self.giai_mua_ppg: set[tuple[str, str]] = _chuan_hoa_danh_sach_giai_mua(ds_ppg)

    def tinh_luot_doi_tran(self, df: pd.DataFrame) -> pd.DataFrame:
        """Gộp từ mức cầu thủ-trận lên mức lượt đội-trận kèm giá trị trên sân."""
        _kiem_tra_bang(df, COT_BAT_BUOC)

        ban_sao = df.copy()
        ban_sao["so_phut"] = pd.to_numeric(ban_sao["so_phut"], errors="coerce")
        co_doi_hinh = ban_sao["so_phut"].notna() & (ban_sao["so_phut"] > 0)
        gia_tri_so = pd.to_numeric(ban_sao["gia_tri"], errors="coerce").fillna(0.0)
        ban_sao["tich_gia_tri_phut"] = np.where(
            co_doi_hinh, gia_tri_so * ban_sao["so_phut"].fillna(0.0), 0.0
        )
        ban_sao["so_phut_hop_le"] = np.where(
            co_doi_hinh, ban_sao["so_phut"].fillna(0.0), 0.0
        )

        khoa_luot = ["ma_tran", "giai", "mua", "ngay", "club_id", "doi_thu_id", "san_nha"]
        luot = ban_sao.groupby(khoa_luot, as_index=False, dropna=False).agg(
            ban_thang=("ban_thang", "first"),
            ban_thua=("ban_thua", "first"),
            xu_thang=("xu_thang", "first"),
            tong_phut=("so_phut_hop_le", "sum"),
            tong_tich=("tich_gia_tri_phut", "sum"),
        )

        luot["ban_thang"] = pd.to_numeric(luot["ban_thang"], errors="coerce").fillna(0).astype(int)
        luot["ban_thua"] = pd.to_numeric(luot["ban_thua"], errors="coerce").fillna(0).astype(int)
        luot["xu_thang"] = luot["xu_thang"].astype(bool)
        luot["co_doi_hinh"] = luot["tong_phut"] > 0

        # Giá trị trên sân = 11 * tổng(gia_tri * so_phut) / tổng(so_phut)
        luot["gia_tri_tren_san"] = np.where(
            luot["co_doi_hinh"],
            11.0 * luot["tong_tich"] / np.where(luot["tong_phut"] > 0, luot["tong_phut"], np.nan),
            np.nan,
        )

        # Điểm từng trận: thắng 3, hòa 1, thua 0
        luot["diem"] = np.select(
            [luot["ban_thang"] > luot["ban_thua"], luot["ban_thang"] == luot["ban_thua"]],
            [3, 1],
            default=0,
        ).astype(int)
        luot["thang"] = (luot["ban_thang"] > luot["ban_thua"]).astype(int)
        luot["hoa"] = (luot["ban_thang"] == luot["ban_thua"]).astype(int)
        luot["thua"] = (luot["ban_thang"] < luot["ban_thua"]).astype(int)
        luot["hieu_so"] = luot["ban_thang"] - luot["ban_thua"]

        return luot.drop(columns=["tong_phut", "tong_tich"])

    def tong_hop(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Tổng hợp theo `theo`; với ["giai", "mua", "club_id"] trả về bảng xếp hạng (bảng b1)."""
        if not theo:
            raise ThieuCotError("Danh sách cột nhóm `theo` không được rỗng.")
        _kiem_tra_bang(df, list(COT_BAT_BUOC) + [c for c in theo if c not in COT_BAT_BUOC])

        luot = self.tinh_luot_doi_tran(df)

        bang = luot.groupby(theo, as_index=False).agg(
            so_tran=("ma_tran", "count"),
            thang=("thang", "sum"),
            hoa=("hoa", "sum"),
            thua=("thua", "sum"),
            ban_thang=("ban_thang", "sum"),
            ban_thua=("ban_thua", "sum"),
            hieu_so=("hieu_so", "sum"),
            diem=("diem", "sum"),
            gia_tri_doi_hinh=("gia_tri_tren_san", "mean"),
        )
        bang["diem_moi_tran"] = bang["diem"] / bang["so_tran"]

        if {"giai", "mua", "club_id"}.issubset(set(theo)):
            cac_nhom: list[pd.DataFrame] = []
            for (giai, mua), nhom in bang.groupby(["giai", "mua"], sort=True):
                nhom_sap = nhom.copy()
                dung_ppg = (str(giai), str(mua)) in self.giai_mua_ppg
                cot_chinh = "diem_moi_tran" if dung_ppg else "diem"
                nhom_sap = nhom_sap.sort_values(
                    by=[cot_chinh, "hieu_so", "ban_thang", "club_id"],
                    ascending=[False, False, False, True],
                ).reset_index(drop=True)
                nhom_sap["thu_hang"] = np.arange(1, len(nhom_sap) + 1, dtype=int)
                nhom_sap["hang_gia_tri"] = (
                    nhom_sap["gia_tri_doi_hinh"]
                    .rank(ascending=False, method="min")
                    .astype(int)
                )
                nhom_sap["vuot_ky_vong"] = nhom_sap["hang_gia_tri"] - nhom_sap["thu_hang"]
                cac_nhom.append(nhom_sap)
            bang = pd.concat(cac_nhom, ignore_index=True)

        return bang

class PhanTichGiaTri:
    """Phân tích 3 mức câu hỏi (trận, mùa, đội) và sinh bảng b2, b3 cho chay.py."""

    def __init__(
        self,
        bo_tong_hop: TongHop,
        cau_hinh: CauHinh | dict[str, Any] | None = None,
    ) -> None:
        self.bo_tong_hop = bo_tong_hop
        self.cau_hinh = cau_hinh if cau_hinh is not None else bo_tong_hop.cau_hinh

        moc_raw = _doc_khoa_cau_hinh(
            self.cau_hinh, "moc_ti_le", MAC_DINH_MOC_TI_LE, nhom_con="phan_tich"
        )
        self.moc_ti_le: list[float] = [float(x) for x in moc_raw]
        self.nhan_nhom: list[str] = [
            str(x)
            for x in _doc_khoa_cau_hinh(
                self.cau_hinh, "nhan_nhom", MAC_DINH_NHAN_NHOM, nhom_con="phan_tich"
            )
        ]
        self.so_doi_hien_thi: int = int(
            _doc_khoa_cau_hinh(
                self.cau_hinh,
                "so_doi_hien_thi",
                MAC_DINH_SO_DOI_HIEN_THI,
                nhom_con="phan_tich",
            )
        )
        ten_doi_raw = _doc_khoa_cau_hinh(self.cau_hinh, "ten_doi", {})
        self.ten_doi: dict[int, str] = (
            {int(k): str(v) for k, v in ten_doi_raw.items()}
            if isinstance(ten_doi_raw, dict)
            else {}
        )

    def _tao_bien_chia_nhom(self) -> list[float]:
        """Nếu len(moc_ti_le) == len(nhan_nhom) - 1, tự bọc [-inf, ..., +inf]."""
        if len(self.moc_ti_le) == len(self.nhan_nhom) - 1:
            return [-np.inf, *self.moc_ti_le, np.inf]
        return list(self.moc_ti_le)

    def tao_bang_tran_hop_le(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tạo bảng mức trận (1 dòng/trận), loại trận xử thắng và lượt không có đội hình."""
        luot = self.bo_tong_hop.tinh_luot_doi_tran(df)
        luot_hop_le = luot[(~luot["xu_thang"]) & (luot["co_doi_hinh"])].copy()

        nha = luot_hop_le[luot_hop_le["san_nha"].astype(bool)].copy()
        khach = luot_hop_le[~luot_hop_le["san_nha"].astype(bool)].copy()

        tran = nha.merge(
            khach[["ma_tran", "club_id", "gia_tri_tren_san", "ban_thang"]],
            on="ma_tran",
            suffixes=("_nha", "_khach"),
            how="inner",
        )
        if tran.empty:
            return pd.DataFrame(
                columns=[
                    "ma_tran",
                    "giai",
                    "mua",
                    "ti_le_gia_tri",
                    "nhom_ti_le",
                    "ket_qua_nha",
                    "ket_qua_dat_hon",
                ]
            )

        gt_nha = tran["gia_tri_tren_san_nha"].to_numpy(dtype=float)
        gt_khach = tran["gia_tri_tren_san_khach"].to_numpy(dtype=float)
        bt_nha = tran["ban_thang_nha"].to_numpy(dtype=int)
        bt_khach = tran["ban_thang_khach"].to_numpy(dtype=int)

        # Tỉ lệ giá trị theo cau_hinh.yaml: doi_nha / doi_khach
        tran["ti_le_gia_tri"] = np.where(gt_khach > 0, gt_nha / gt_khach, np.inf)
        tran["ket_qua_nha"] = np.select(
            [bt_nha > bt_khach, bt_nha == bt_khach],
            ["nha_thang", "hoa"],
            default="khach_thang",
        )

        nha_dat_hon = gt_nha >= gt_khach
        bt_dat = np.where(nha_dat_hon, bt_nha, bt_khach)
        bt_re = np.where(nha_dat_hon, bt_khach, bt_nha)
        tran["ket_qua_dat_hon"] = np.select(
            [bt_dat > bt_re, bt_dat == bt_re],
            ["thang", "hoa"],
            default="thua",
        )

        tran["nhom_ti_le"] = pd.cut(
            tran["ti_le_gia_tri"],
            bins=self._tao_bien_chia_nhom(),
            labels=self.nhan_nhom,
            include_lowest=True,
            right=False,
        )
        return tran

    def bang_muc_tran(self, df: pd.DataFrame) -> pd.DataFrame:
        """Trả về bảng b2: tỷ lệ nhà thắng / hòa / khách thắng theo nhóm tỉ lệ giá trị (nhà/khách)."""
        tran = self.tao_bang_tran_hop_le(df)
        if tran.empty:
            return pd.DataFrame(
                columns=[
                    "nhom_ti_le",
                    "so_tran",
                    "nha_thang",
                    "hoa",
                    "khach_thang",
                    "ty_le_nha_thang",
                    "ty_le_hoa",
                    "ty_le_khach_thang",
                ]
            )

        tran["is_nha_thang"] = (tran["ket_qua_nha"] == "nha_thang").astype(int)
        tran["is_hoa"] = (tran["ket_qua_nha"] == "hoa").astype(int)
        tran["is_khach_thang"] = (tran["ket_qua_nha"] == "khach_thang").astype(int)

        b2 = tran.groupby("nhom_ti_le", observed=False, as_index=False).agg(
            so_tran=("ma_tran", "count"),
            nha_thang=("is_nha_thang", "sum"),
            hoa=("is_hoa", "sum"),
            khach_thang=("is_khach_thang", "sum"),
        )
        mau = np.where(b2["so_tran"] > 0, b2["so_tran"], np.nan)
        b2["ty_le_nha_thang"] = np.where(b2["so_tran"] > 0, b2["nha_thang"] / mau, 0.0)
        b2["ty_le_hoa"] = np.where(b2["so_tran"] > 0, b2["hoa"] / mau, 0.0)
        b2["ty_le_khach_thang"] = np.where(b2["so_tran"] > 0, b2["khach_thang"] / mau, 0.0)
        b2["nhom_ti_le"] = b2["nhom_ti_le"].astype(str)
        return b2

    def bang_muc_doi(self, df: pd.DataFrame) -> pd.DataFrame:
        """Trả về bảng b3: mức độ vượt kỳ vọng của từng đội so với giá trị đội hình."""
        b1 = self.bo_tong_hop.tong_hop(df, ["giai", "mua", "club_id"])
        b3 = (
            b1.groupby(["giai", "club_id"], as_index=False)
            .agg(
                so_mua=("mua", "count"),
                thu_hang_tb=("thu_hang", "mean"),
                hang_gia_tri_tb=("hang_gia_tri", "mean"),
                vuot_ky_vong_tb=("vuot_ky_vong", "mean"),
                diem_moi_tran_tb=("diem_moi_tran", "mean"),
                gia_tri_tb=("gia_tri_doi_hinh", "mean"),
            )
            .sort_values(
                by=["vuot_ky_vong_tb", "diem_moi_tran_tb", "club_id"],
                ascending=[False, False, True],
            )
            .reset_index(drop=True)
        )
        b3["ten_doi"] = b3["club_id"].map(lambda cid: self.ten_doi.get(int(cid), f"Club {int(cid)}"))
        return b3

    def tra_loi_cau_hoi(self, df: pd.DataFrame) -> dict[str, object]:
        """Trả lời 3 mức câu hỏi (mức trận, mức mùa, mức đội) bằng kiểu thuần Python."""
        _kiem_tra_bang(df, COT_BAT_BUOC)

        # 1. Mức trận
        tran = self.tao_bang_tran_hop_le(df)
        so_tran_hop_le = int(len(tran))
        if so_tran_hop_le > 0:
            ty_le_thang = float((tran["ket_qua_dat_hon"] == "thang").mean())
            ty_le_hoa = float((tran["ket_qua_dat_hon"] == "hoa").mean())
            ty_le_thua = float((tran["ket_qua_dat_hon"] == "thua").mean())
        else:
            ty_le_thang = ty_le_hoa = ty_le_thua = 0.0

        # 2. Mức mùa (tương quan hạng bằng a.rank().corr(b.rank()))
        b1 = self.bo_tong_hop.tong_hop(df, ["giai", "mua", "club_id"])
        b1_hop_le = b1.dropna(subset=["gia_tri_doi_hinh", "thu_hang"])
        if len(b1_hop_le) >= 2:
            tuong_quan_hang = float(
                b1_hop_le["hang_gia_tri"].rank().corr(b1_hop_le["thu_hang"].rank())
            )
            tuong_quan_gia_tri_diem = float(
                b1_hop_le["gia_tri_doi_hinh"].rank().corr(b1_hop_le["diem_moi_tran"].rank())
            )
        else:
            tuong_quan_hang = 0.0
            tuong_quan_gia_tri_diem = 0.0

        # 3. Mức đội
        b3 = self.bang_muc_doi(df)
        doi_tot_nhat = b3.iloc[0]

        ket_qua = {
            "muc_tran": {
                "so_tran_hop_le": so_tran_hop_le,
                "ty_le_thang_doi_dat_hon": ty_le_thang,
                "ty_le_hoa": ty_le_hoa,
                "ty_le_thua_doi_dat_hon": ty_le_thua,
            },
            "muc_mua": {
                "so_luot_doi_mua": int(len(b1_hop_le)),
                "tuong_quan_hang_gia_tri_va_thu_hang": tuong_quan_hang,
                "tuong_quan_gia_tri_va_diem_moi_tran": tuong_quan_gia_tri_diem,
            },
            "muc_doi": {
                "club_id_tot_nhat": int(doi_tot_nhat["club_id"]),
                "ten_doi_tot_nhat": str(doi_tot_nhat["ten_doi"]),
                "giai": str(doi_tot_nhat["giai"]),
                "vuot_ky_vong_tb": float(doi_tot_nhat["vuot_ky_vong_tb"]),
                "thu_hang_tb": float(doi_tot_nhat["thu_hang_tb"]),
                "hang_gia_tri_tb": float(doi_tot_nhat["hang_gia_tri_tb"]),
            },
        }
        return _chuyen_kieu_python(ket_qua, so_chu_so=4)

def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Hàm công khai tổng hợp dữ liệu theo các cột `theo`."""
    return TongHop().tong_hop(df, theo)

def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Hàm công khai trả lời 3 câu hỏi phân tích."""
    return PhanTichGiaTri(TongHop()).tra_loi_cau_hoi(df)
