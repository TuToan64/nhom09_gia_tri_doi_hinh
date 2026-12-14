"""Tổng hợp, mô hình Poisson và phân tích giá trị đội hình."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import BangRongError, ThieuCotError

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


def _chuyen_kieu_python(gia_tri: Any, so_chu_so: int = 4) -> Any:
    """Chuyển đệ quy giá trị numpy/pandas về kiểu thuần Python; NaN trả về None.

    Tham số:
        gia_tri: đối tượng cần chuyển đổi (dict, list, tuple hoặc giá trị đơn).
        so_chu_so: số chữ số thập phân làm tròn đối với số thực.

    Trả về:
        Giá trị tương ứng thuộc kiểu thuần Python (int, float, str, bool hoặc None).
    """
    if isinstance(gia_tri, dict):
        return {str(k): _chuyen_kieu_python(v, so_chu_so) for k, v in gia_tri.items()}
    if isinstance(gia_tri, (list, tuple)):
        return [_chuyen_kieu_python(v, so_chu_so) for v in gia_tri]
    if gia_tri is None:
        return None
    if isinstance(gia_tri, (np.bool_, bool)):
        return bool(gia_tri)
    if isinstance(gia_tri, (np.integer, int)):
        return int(gia_tri)
    if isinstance(gia_tri, (np.floating, float)):
        if np.isnan(gia_tri):
            return None
        return round(float(gia_tri), so_chu_so)
    return str(gia_tri)


def _kiem_tra_bang(df: pd.DataFrame, cot_can: tuple[str, ...] | list[str]) -> None:
    """Kiểm tra DataFrame đầu vào không rỗng và có đủ các cột bắt buộc.

    Tham số:
        df: bảng dữ liệu cần kiểm tra.
        cot_can: danh sách tên cột bắt buộc phải có trong df.

    Ngoại lệ:
        BangRongError: khi df là None hoặc không có dòng nào.
        ThieuCotError: khi df thiếu ít nhất một cột trong cot_can.
    """
    if df is None or df.empty:
        raise BangRongError("Bang du lieu dau vao rong.")
    thieu = [c for c in cot_can if c not in df.columns]
    if thieu:
        raise ThieuCotError(f"Thieu cac cot bat buoc: {', '.join(thieu)}")


class MoHinhPoisson:
    """Mô hình Poisson hai chiều độc lập tính xác suất kết quả, kỳ vọng và phương sai điểm."""

    def __init__(self, so_ban_toi_da: int) -> None:
        """Khởi tạo mô hình Poisson với ngưỡng cộng xác suất so_ban_toi_da.

        Tham số:
            so_ban_toi_da: số bàn tối đa của mỗi đội khi tính tổng xác suất.

        Ngoại lệ:
            ValueError: khi so_ban_toi_da âm.
        """
        if so_ban_toi_da < 0:
            raise ValueError("so_ban_toi_da phai lon hon hoac bang 0.")
        self.so_ban_toi_da = int(so_ban_toi_da)

    @staticmethod
    def pmf(k: int, lam: float) -> float:
        """Tính hàm khối xác suất Poisson P(X = k) với tham số lam.

        Tham số:
            k: số bàn thắng (số nguyên không âm).
            lam: kỳ vọng số bàn thắng.

        Trả về:
            Xác suất P(X = k).

        Ngoại lệ:
            ValueError: khi k < 0 hoặc lam < 0.
        """
        if k < 0:
            raise ValueError("k phai lon hon hoac bang 0.")
        if lam < 0:
            raise ValueError("lam phai lon hon hoac bang 0.")
        if lam == 0:
            return 1.0 if k == 0 else 0.0
        return math.exp(-lam) * (lam**k) / math.factorial(k)

    def xac_suat_ket_qua(self, lam_a: float, lam_b: float) -> tuple[float, float, float]:
        """Tính xác suất (thắng, hoà, bại) của đội A khi ghi trung bình lam_a, thủng lam_b.

        Tham số:
            lam_a: kỳ vọng bàn thắng của đội A.
            lam_b: kỳ vọng bàn thắng của đội B.

        Trả về:
            Bộ ba (P_thang, P_hoa, P_bai) cộng đến so_ban_toi_da bàn.

        Ngoại lệ:
            ValueError: khi lam_a hoặc lam_b âm.
        """
        p_a = [self.pmf(i, lam_a) for i in range(self.so_ban_toi_da + 1)]
        p_b = [self.pmf(j, lam_b) for j in range(self.so_ban_toi_da + 1)]

        thang = 0.0
        hoa = 0.0
        bai = 0.0
        for i, pa in enumerate(p_a):
            for j, pb in enumerate(p_b):
                xac_suat = pa * pb
                if i > j:
                    thang += xac_suat
                elif i == j:
                    hoa += xac_suat
                else:
                    bai += xac_suat
        return thang, hoa, bai

    def diem_ky_vong(self, lam_a: float, lam_b: float) -> float:
        """Tính điểm kỳ vọng E[D] = 3*P(T) + P(H) của đội A.

        Tham số:
            lam_a: kỳ vọng bàn thắng của đội A.
            lam_b: kỳ vọng bàn thắng của đội B.

        Trả về:
            Điểm kỳ vọng một trận của đội A.

        Ngoại lệ:
            ValueError: khi lam_a hoặc lam_b âm.
        """
        thang, hoa, _ = self.xac_suat_ket_qua(lam_a, lam_b)
        return 3.0 * thang + hoa

    def phuong_sai_diem(self, lam_a: float, lam_b: float) -> float:
        """Tính phương sai điểm Var(D) = E[D^2] - (E[D])^2 của đội A.

        Tham số:
            lam_a: kỳ vọng bàn thắng của đội A.
            lam_b: kỳ vọng bàn thắng của đội B.

        Trả về:
            Phương sai điểm một trận của đội A.

        Ngoại lệ:
            ValueError: khi lam_a hoặc lam_b âm.
        """
        thang, hoa, _ = self.xac_suat_ket_qua(lam_a, lam_b)
        ky_vong = 3.0 * thang + hoa
        ky_vong_binh = 9.0 * thang + hoa
        return max(0.0, ky_vong_binh - ky_vong**2)


class TongHop:
    """Tính giá trị trên sân theo lượt đội-trận, điểm số và bảng xếp hạng đội-mùa."""

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Khởi tạo TongHop từ đối tượng CauHinh.

        Tham số:
            cau_hinh: đối tượng CauHinh đọc từ cau_hinh.yaml.

        Ngoại lệ:
            CauHinhSaiError: khi thiếu khóa trong cau_hinh.yaml.
        """
        self.cau_hinh = cau_hinh
        muc_pt = cau_hinh["phan_tich"]
        self.giai_mua_ppg: set[tuple[str, str]] = {
            (m["giai"], m["mua"]) for m in muc_pt["xep_hang_theo_diem_moi_tran"]
        }
        self.moc_ti_le: list[float] = [float(x) for x in muc_pt["moc_ti_le"]]
        self.nhan_nhom: list[str] = [str(x) for x in muc_pt["nhan_nhom"]]
        self.so_luot_bi_loai: int = 0

    def tinh_luot_doi_tran(self, df: pd.DataFrame) -> pd.DataFrame:
        """Gộp từ mức cầu thủ-trận lên mức lượt đội-trận kèm giá trị trên sân, d và nhom_d.

        Tham số:
            df: bảng cau_thu_tran gồm 13 cột chuẩn.

        Trả về:
            DataFrame mức lượt đội-trận có thêm gia_tri_tren_san, diem, d và nhom_d.

        Ngoại lệ:
            BangRongError: khi df rỗng.
            ThieuCotError: khi df thiếu cột bắt buộc.
        """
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

        luot["gia_tri_tren_san"] = np.where(
            luot["co_doi_hinh"],
            11.0 * luot["tong_tich"] / np.where(luot["tong_phut"] > 0, luot["tong_phut"], np.nan),
            np.nan,
        )

        # Ghép giá trị đối thủ trong cùng ma_tran để tính d = ln(V_doi / V_doi_thu)
        doi_thu = luot[["ma_tran", "club_id", "gia_tri_tren_san"]].rename(
            columns={"club_id": "doi_thu_id", "gia_tri_tren_san": "gia_tri_doi_thu"}
        )
        luot = luot.merge(doi_thu, on=["ma_tran", "doi_thu_id"], how="left")

        hop_le_v = (
            luot["gia_tri_tren_san"].notna()
            & (luot["gia_tri_tren_san"] > 0)
            & luot["gia_tri_doi_thu"].notna()
            & (luot["gia_tri_doi_thu"] > 0)
        )
        luot["d"] = np.where(
            hop_le_v,
            np.log(
                np.where(hop_le_v, luot["gia_tri_tren_san"], 1.0)
                / np.where(hop_le_v, luot["gia_tri_doi_thu"], 1.0)
            ),
            np.nan,
        )

        moc_ln = [-np.inf, *np.log(self.moc_ti_le).tolist(), np.inf]
        luot["nhom_d"] = pd.cut(
            luot["d"],
            bins=moc_ln,
            labels=self.nhan_nhom,
            right=False,
        )
        self.so_luot_bi_loai = int(luot["d"].isna().sum())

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
        """Tổng hợp dữ liệu theo các cột trong danh sách `theo`.

        Tham số:
            df: bảng cau_thu_tran gồm 13 cột chuẩn.
            theo: danh sách tên cột dùng để nhóm; ["giai", "mua", "club_id"] trả về bảng b1.

        Trả về:
            DataFrame đã tổng hợp; có thêm r, ln_r, thu_hang, hang_gia_tri, vuot_hang khi nhóm
            theo đội-mùa.

        Ngoại lệ:
            BangRongError: khi df rỗng.
            ThieuCotError: khi `theo` rỗng hoặc df thiếu cột bắt buộc.
        """
        if not theo:
            raise ThieuCotError("Danh sach cot nhom `theo` khong duoc rong.")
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
                tb_giai_mua = nhom_sap["gia_tri_doi_hinh"].mean()
                nhom_sap["r"] = (
                    nhom_sap["gia_tri_doi_hinh"] / tb_giai_mua
                    if pd.notna(tb_giai_mua) and tb_giai_mua > 0
                    else np.nan
                )
                hop_le_r = nhom_sap["r"].notna() & (nhom_sap["r"] > 0)
                nhom_sap["ln_r"] = np.where(
                    hop_le_r,
                    np.log(np.where(hop_le_r, nhom_sap["r"], 1.0)),
                    np.nan,
                )

                dung_ppg = (
                    (str(giai), str(mua)) in self.giai_mua_ppg
                    or nhom_sap["so_tran"].nunique() > 1
                )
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
                nhom_sap["vuot_hang"] = nhom_sap["hang_gia_tri"] - nhom_sap["thu_hang"]
                cac_nhom.append(nhom_sap)
            bang = pd.concat(cac_nhom, ignore_index=True)

        return bang


class PhanTichGiaTri:
    """Phân tích 3 mức câu hỏi (trận, mùa, đội) và sinh bảng b2, b3, b4."""

    def __init__(
        self,
        bo_tong_hop: TongHop,
        mo_hinh_poisson: MoHinhPoisson,
        cau_hinh: CauHinh,
    ) -> None:
        """Khởi tạo PhanTichGiaTri với TongHop, MoHinhPoisson và CauHinh.

        Tham số:
            bo_tong_hop: đối tượng TongHop.
            mo_hinh_poisson: đối tượng MoHinhPoisson.
            cau_hinh: đối tượng CauHinh.

        Ngoại lệ:
            CauHinhSaiError: khi thiếu khóa trong cau_hinh.yaml.
        """
        self.bo_tong_hop = bo_tong_hop
        self.mo_hinh_poisson = mo_hinh_poisson
        self.cau_hinh = cau_hinh

        muc_pt = cau_hinh["phan_tich"]
        self.moc_ti_le: list[float] = [float(x) for x in muc_pt["moc_ti_le"]]
        self.nhan_nhom: list[str] = [str(x) for x in muc_pt["nhan_nhom"]]
        self.so_doi_hien_thi: int = int(muc_pt["so_doi_hien_thi"])
        self.so_mua_toi_thieu: int = int(muc_pt["so_mua_toi_thieu"])
        self.ten_doi: dict[int, str] = {
            int(k): str(v) for k, v in cau_hinh["ten_doi"].items()
        }

    def tao_bang_tran_hop_le(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tạo bảng mức trận (1 dòng/trận), loại trận xử thắng và trận có V <= 0 hoặc trống.

        Tham số:
            df: bảng cau_thu_tran gồm 13 cột chuẩn.

        Trả về:
            DataFrame mức trận với ti_le_gia_tri, d, nhom_d, ket_qua_nha và ket_qua_dat_hon.

        Ngoại lệ:
            BangRongError: khi df rỗng.
            ThieuCotError: khi df thiếu cột bắt buộc.
        """
        luot = self.bo_tong_hop.tinh_luot_doi_tran(df)
        luot_hop_le = luot[
            (~luot["xu_thang"]) & luot["co_doi_hinh"] & luot["d"].notna()
        ].copy()

        nha = luot_hop_le[luot_hop_le["san_nha"].astype(bool)].copy()
        khach = luot_hop_le[~luot_hop_le["san_nha"].astype(bool)].copy()

        tran = nha.merge(
            khach[["ma_tran", "club_id", "gia_tri_tren_san", "ban_thang"]],
            on="ma_tran",
            suffixes=("_nha", "_khach"),
            how="inner",
        )
        # Loại các trận mà V_nha <= 0 hoặc V_khach <= 0 (tránh np.inf)
        tran = tran[
            (tran["gia_tri_tren_san_nha"] > 0) & (tran["gia_tri_tren_san_khach"] > 0)
        ].copy()

        if tran.empty:
            return pd.DataFrame(
                columns=[
                    "ma_tran",
                    "giai",
                    "mua",
                    "ban_thang_nha",
                    "ban_thang_khach",
                    "ti_le_gia_tri",
                    "d",
                    "nhom_d",
                    "ket_qua_nha",
                    "ket_qua_dat_hon",
                ]
            )

        gt_nha = tran["gia_tri_tren_san_nha"].to_numpy(dtype=float)
        gt_khach = tran["gia_tri_tren_san_khach"].to_numpy(dtype=float)
        bt_nha = tran["ban_thang_nha"].to_numpy(dtype=int)
        bt_khach = tran["ban_thang_khach"].to_numpy(dtype=int)

        tran["ti_le_gia_tri"] = gt_nha / gt_khach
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
        return tran

    def bang_muc_tran(self, df: pd.DataFrame) -> pd.DataFrame:
        """Trả về bảng b2: tỷ lệ thực tế và tỷ lệ tính theo mô hình Poisson theo nhom_d.

        Tham số:
            df: bảng cau_thu_tran gồm 13 cột chuẩn.

        Trả về:
            DataFrame b2 gồm tỷ lệ nhà thắng/hoà/khách thắng và các cột Poisson minh hoạ.

        Ngoại lệ:
            BangRongError: khi df rỗng.
            ThieuCotError: khi df thiếu cột bắt buộc.
        """
        tran = self.tao_bang_tran_hop_le(df)
        if tran.empty:
            return pd.DataFrame(
                columns=[
                    "nhom_d",
                    "so_tran",
                    "nha_thang",
                    "hoa",
                    "khach_thang",
                    "ty_le_nha_thang",
                    "ty_le_hoa",
                    "ty_le_khach_thang",
                    "lam_nha",
                    "lam_khach",
                    "t_poisson",
                    "h_poisson",
                    "b_poisson",
                    "diem_ky_vong_poisson",
                ]
            )

        tran["is_nha_thang"] = (tran["ket_qua_nha"] == "nha_thang").astype(int)
        tran["is_hoa"] = (tran["ket_qua_nha"] == "hoa").astype(int)
        tran["is_khach_thang"] = (tran["ket_qua_nha"] == "khach_thang").astype(int)

        b2 = tran.groupby("nhom_d", observed=False, as_index=False).agg(
            so_tran=("ma_tran", "count"),
            nha_thang=("is_nha_thang", "sum"),
            hoa=("is_hoa", "sum"),
            khach_thang=("is_khach_thang", "sum"),
            lam_nha=("ban_thang_nha", "mean"),
            lam_khach=("ban_thang_khach", "mean"),
        )
        mau = np.where(b2["so_tran"] > 0, b2["so_tran"], np.nan)
        b2["ty_le_nha_thang"] = np.where(b2["so_tran"] > 0, b2["nha_thang"] / mau, np.nan)
        b2["ty_le_hoa"] = np.where(b2["so_tran"] > 0, b2["hoa"] / mau, np.nan)
        b2["ty_le_khach_thang"] = np.where(b2["so_tran"] > 0, b2["khach_thang"] / mau, np.nan)

        t_list: list[float] = []
        h_list: list[float] = []
        b_list: list[float] = []
        dkv_list: list[float] = []
        for lam_n, lam_k in zip(b2["lam_nha"], b2["lam_khach"]):
            if pd.isna(lam_n) or pd.isna(lam_k):
                t_list.append(np.nan)
                h_list.append(np.nan)
                b_list.append(np.nan)
                dkv_list.append(np.nan)
            else:
                tp, hp, bp = self.mo_hinh_poisson.xac_suat_ket_qua(float(lam_n), float(lam_k))
                t_list.append(tp)
                h_list.append(hp)
                b_list.append(bp)
                dkv_list.append(3.0 * tp + hp)

        b2["t_poisson"] = t_list
        b2["h_poisson"] = h_list
        b2["b_poisson"] = b_list
        b2["diem_ky_vong_poisson"] = dkv_list
        b2["nhom_d"] = b2["nhom_d"].astype(str)
        return b2

    def bang_spearman(self, df: pd.DataFrame) -> pd.DataFrame:
        """Trả về bảng b4: ma trận hệ số tương quan Spearman (5 giải x 5 mùa).

        Tham số:
            df: bảng cau_thu_tran gồm 13 cột chuẩn.

        Trả về:
            DataFrame dạng bảng chéo (index=giai, columns=mua) chứa hệ số Spearman.

        Ngoại lệ:
            BangRongError: khi df rỗng.
            ThieuCotError: khi df thiếu cột bắt buộc.
        """
        b1 = self.bo_tong_hop.tong_hop(df, ["giai", "mua", "club_id"])
        dong: list[dict[str, Any]] = []
        for (giai, mua), nhom in b1.groupby(["giai", "mua"], sort=True):
            hop_le = nhom.dropna(subset=["hang_gia_tri", "thu_hang"])
            if len(hop_le) >= 2:
                rho = float(hop_le["hang_gia_tri"].rank().corr(hop_le["thu_hang"].rank()))
            else:
                rho = np.nan
            dong.append({"giai": str(giai), "mua": str(mua), "spearman": rho})

        bang_dai = pd.DataFrame(dong)
        if bang_dai.empty:
            return pd.DataFrame()
        return bang_dai.pivot(index="giai", columns="mua", values="spearman")

    def bang_muc_doi(self, df: pd.DataFrame, loc_so_mua: bool = True) -> pd.DataFrame:
        """Trả về bảng b3: điểm vượt kỳ vọng (PAE, PAE_38), phân tách hiệu số và dao động.

        Tham số:
            df: bảng cau_thu_tran gồm 13 cột chuẩn.
            loc_so_mua: True thì lọc các đội có so_mua >= so_mua_toi_thieu; False thì giữ tất cả.

        Trả về:
            DataFrame b3 xếp giảm dần theo pae_38.

        Ngoại lệ:
            BangRongError: khi df rỗng.
            ThieuCotError: khi df thiếu cột bắt buộc.
        """
        luot = self.bo_tong_hop.tinh_luot_doi_tran(df)
        luot_hl = luot[(~luot["xu_thang"]) & luot["nhom_d"].notna()].copy()

        # Bảng tra nhom_d x san_nha -> xpts = điểm trung bình thực tế của ô đó (không dùng Poisson)
        bang_tra = (
            luot_hl.groupby(["nhom_d", "san_nha"], observed=True, as_index=False)["diem"]
            .mean()
            .rename(columns={"diem": "xpts"})
        )
        luot_hl = luot_hl.merge(bang_tra, on=["nhom_d", "san_nha"], how="left")

        # Tính xpts_bt và phương sai điểm theo từng (giai, mua, club_id) bằng MoHinhPoisson
        luot_mua = luot_hl.groupby(["giai", "mua", "club_id"], as_index=False).agg(
            n_tran=("ma_tran", "count"),
            lam_ghi=("ban_thang", "mean"),
            lam_thung=("ban_thua", "mean"),
        )
        xpts_bt_mua: list[float] = []
        var_mua: list[float] = []
        for n_tr, l_ghi, l_thung in zip(
            luot_mua["n_tran"], luot_mua["lam_ghi"], luot_mua["lam_thung"]
        ):
            e_d = self.mo_hinh_poisson.diem_ky_vong(float(l_ghi), float(l_thung))
            v_d = self.mo_hinh_poisson.phuong_sai_diem(float(l_ghi), float(l_thung))
            xpts_bt_mua.append(float(n_tr) * e_d)
            var_mua.append(float(n_tr) * v_d)
        luot_mua["xpts_bt_mua"] = xpts_bt_mua
        luot_mua["var_mua"] = var_mua

        poisson_doi = luot_mua.groupby(["giai", "club_id"], as_index=False).agg(
            xpts_bt=("xpts_bt_mua", "sum"),
            tong_var=("var_mua", "sum"),
        )

        b3 = luot_hl.groupby(["giai", "club_id"], as_index=False).agg(
            so_mua=("mua", "nunique"),
            so_tran=("ma_tran", "count"),
            diem=("diem", "sum"),
            xpts=("xpts", "sum"),
            gia_tri_tb=("gia_tri_tren_san", "mean"),
        )
        b3 = b3.merge(poisson_doi, on=["giai", "club_id"], how="left")

        b3["pae"] = b3["diem"] - b3["xpts"]
        he_so_38 = 38.0 / b3["so_tran"]
        b3["pae_38"] = b3["pae"] * he_so_38
        b3["phan_hieu_so"] = (b3["xpts_bt"] - b3["xpts"]) * he_so_38
        b3["phan_phan_bo_ban"] = (b3["diem"] - b3["xpts_bt"]) * he_so_38
        b3["sd_dao_dong"] = np.sqrt(b3["tong_var"]) * he_so_38
        b3["ten_doi"] = b3["club_id"].map(
            lambda cid: self.ten_doi.get(int(cid), f"Club {int(cid)}")
        )
        b3 = b3.drop(columns=["tong_var"])

        if loc_so_mua:
            b3 = b3[b3["so_mua"] >= self.so_mua_toi_thieu].copy()

        return b3.sort_values(
            by=["pae_38", "diem", "club_id"],
            ascending=[False, False, True],
        ).reset_index(drop=True)

    def tra_loi_cau_hoi(self, df: pd.DataFrame) -> dict[str, object]:
        """Trả lời 3 mức câu hỏi (trận, mùa, đội) dưới dạng dict phẳng kiểu thuần Python.

        Tham số:
            df: bảng cau_thu_tran gồm 13 cột chuẩn.

        Trả về:
            Từ điển phẳng gồm các khóa tran_*, mua_*, doi_* với giá trị int, float, str.

        Ngoại lệ:
            BangRongError: khi df rỗng.
            ThieuCotError: khi df thiếu cột bắt buộc.
        """
        _kiem_tra_bang(df, COT_BAT_BUOC)

        # 1. Mức trận
        tran = self.tao_bang_tran_hop_le(df)
        so_tran_hop_le = int(len(tran))
        if so_tran_hop_le > 0:
            ty_le_thang = float((tran["ket_qua_dat_hon"] == "thang").mean())
            ty_le_hoa = float((tran["ket_qua_dat_hon"] == "hoa").mean())
            ty_le_thua = float((tran["ket_qua_dat_hon"] == "thua").mean())
        else:
            ty_le_thang = np.nan
            ty_le_hoa = np.nan
            ty_le_thua = np.nan

        # 2. Mức mùa: Spearman riêng từng giải-mùa (từ bang_spearman), Pearson(ln_r, diem/tran),
        #    tỉ lệ đội đắt nhất vô địch và tỉ lệ top-4
        b1 = self.bo_tong_hop.tong_hop(df, ["giai", "mua", "club_id"])
        b4 = self.bang_spearman(df)
        ds_rho = b4.to_numpy(dtype=float).ravel()
        ds_rho = ds_rho[~np.isnan(ds_rho)]
        spearman_trung_vi = float(np.median(ds_rho)) if len(ds_rho) > 0 else np.nan
        spearman_tb = float(np.mean(ds_rho)) if len(ds_rho) > 0 else np.nan

        b1_hl = b1.dropna(subset=["ln_r", "diem_moi_tran"])
        pearson_ln_r = (
            float(b1_hl["ln_r"].corr(b1_hl["diem_moi_tran"]))
            if len(b1_hl) >= 2
            else np.nan
        )

        so_giai_mua = 0
        so_dat_nhat_vo_dich = 0
        tong_top4_gt = 0
        so_top4_trung = 0
        for _, nhom in b1.groupby(["giai", "mua"], sort=True):
            so_giai_mua += 1
            dat_nhat = nhom[nhom["hang_gia_tri"] == 1]
            if not dat_nhat.empty and (dat_nhat["thu_hang"] == 1).any():
                so_dat_nhat_vo_dich += 1
            top4_gt = nhom[nhom["hang_gia_tri"] <= 4]
            tong_top4_gt += len(top4_gt)
            so_top4_trung += int((top4_gt["thu_hang"] <= 4).sum())

        ti_le_vo_dich = so_dat_nhat_vo_dich / so_giai_mua if so_giai_mua > 0 else np.nan
        ti_le_top4 = so_top4_trung / tong_top4_gt if tong_top4_gt > 0 else np.nan

        # 3. Mức đội
        b3 = self.bang_muc_doi(df, loc_so_mua=True)
        if b3.empty:
            b3 = self.bang_muc_doi(df, loc_so_mua=False)
        doi_tot_nhat = b3.iloc[0]

        ket_qua = {
            "tran_so_tran": so_tran_hop_le,
            "tran_so_luot_bi_loai": int(self.bo_tong_hop.so_luot_bi_loai),
            "tran_ty_le_dat_hon_thang": ty_le_thang,
            "tran_ty_le_hoa": ty_le_hoa,
            "tran_ty_le_dat_hon_thua": ty_le_thua,
            "mua_so_luot_doi_mua": int(len(b1)),
            "mua_spearman_trung_vi": spearman_trung_vi,
            "mua_spearman_tb": spearman_tb,
            "mua_pearson_ln_r_diem": pearson_ln_r,
            "mua_ti_le_dat_nhat_vo_dich": ti_le_vo_dich,
            "mua_ti_le_top4": ti_le_top4,
            "doi_tot_nhat": str(doi_tot_nhat["ten_doi"]),
            "doi_tot_nhat_id": int(doi_tot_nhat["club_id"]),
            "doi_tot_nhat_giai": str(doi_tot_nhat["giai"]),
            "doi_tot_nhat_pae_38": float(doi_tot_nhat["pae_38"]),
            "doi_tot_nhat_sd_dao_dong": float(doi_tot_nhat["sd_dao_dong"]),
        }
        return _chuyen_kieu_python(ket_qua, so_chu_so=4)


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Hàm công khai tổng hợp dữ liệu theo danh sách cột `theo`.

    Tham số:
        df: bảng cau_thu_tran gồm 13 cột chuẩn.
        theo: danh sách tên cột dùng để nhóm.

    Trả về:
        DataFrame đã tổng hợp.

    Ngoại lệ:
        BangRongError: khi df rỗng.
        ThieuCotError: khi `theo` rỗng hoặc df thiếu cột bắt buộc.
        CauHinhSaiError: khi cau_hinh.yaml thiếu khóa bắt buộc.
    """
    cau_hinh = CauHinh.tu_tep()
    return TongHop(cau_hinh).tong_hop(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Hàm công khai trả lời 3 mức câu hỏi phân tích.

    Tham số:
        df: bảng cau_thu_tran gồm 13 cột chuẩn.

    Trả về:
        Từ điển phẳng chứa các chỉ số tran_*, mua_*, doi_*.

    Ngoại lệ:
        BangRongError: khi df rỗng.
        ThieuCotError: khi df thiếu cột bắt buộc.
        CauHinhSaiError: khi cau_hinh.yaml thiếu khóa bắt buộc.
    """
    cau_hinh = CauHinh.tu_tep()
    bo_tong_hop = TongHop(cau_hinh)
    mo_hinh_poisson = MoHinhPoisson(int(cau_hinh["phan_tich"]["so_ban_toi_da"]))
    return PhanTichGiaTri(bo_tong_hop, mo_hinh_poisson, cau_hinh).tra_loi_cau_hoi(df)
