"""Vẽ 4 biểu đồ phân tích giá trị đội hình bằng matplotlib.figure.Figure."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from .cau_hinh import CauHinh
from .lop_co_so import BangRongError
from .phan_tich import MoHinhPoisson, PhanTichGiaTri, TongHop


class VeBieuDo:
    """Vẽ và lưu 4 biểu đồ phân tích bằng matplotlib.figure.Figure."""

    def __init__(self, phan_tich: PhanTichGiaTri) -> None:
        """Khởi tạo VeBieuDo với đối tượng PhanTichGiaTri.

        Tham số:
            phan_tich: đối tượng PhanTichGiaTri đã khởi tạo.
        """
        self.phan_tich = phan_tich

    def _luu_hinh(self, fig: Figure, duong_dan: Path) -> Path:
        """Gắn FigureCanvasAgg và lưu đối tượng Figure ra tệp PNG.

        Tham số:
            fig: đối tượng matplotlib.figure.Figure đã vẽ xong.
            duong_dan: đường dẫn tệp PNG đầu ra.

        Trả về:
            Đường dẫn Path tới tệp hình đã lưu.
        """
        FigureCanvasAgg(fig)
        fig.savefig(duong_dan, dpi=150, bbox_inches="tight")
        return duong_dan

    def _ve_muc_tran(self, b2: pd.DataFrame, thu_muc: Path) -> Path:
        """Vẽ h1: cột chồng 100% tỷ lệ kết quả thực tế kèm chấm tỷ lệ theo mô hình Poisson.

        Tham số:
            b2: bảng tổng hợp mức trận theo nhom_d.
            thu_muc: thư mục đích để lưu tệp PNG.

        Trả về:
            Đường dẫn Path tới tệp h1_ket_qua_theo_chenh_lech.png.
        """
        fig = Figure(figsize=(9.5, 5.5))
        ax = fig.add_subplot(111)

        nhom = b2["nhom_d"].astype(str).tolist()
        x = np.arange(len(nhom))
        p_nha = b2["ty_le_nha_thang"].fillna(0.0).to_numpy(dtype=float) * 100.0
        p_hoa = b2["ty_le_hoa"].fillna(0.0).to_numpy(dtype=float) * 100.0
        p_khach = b2["ty_le_khach_thang"].fillna(0.0).to_numpy(dtype=float) * 100.0

        ax.bar(x, p_nha, width=0.55, label="Đội nhà thắng (thực tế)", color="#2E86AB")
        ax.bar(x, p_hoa, bottom=p_nha, width=0.55, label="Hòa (thực tế)", color="#F6AE2D")
        ax.bar(
            x,
            p_khach,
            bottom=p_nha + p_hoa,
            width=0.55,
            label="Đội khách thắng (thực tế)",
            color="#E63946",
        )

        # Chấm Poisson minh hoạ ranh giới P(Nhà thắng) và P(Nhà thắng + Hoà)
        co_poisson = b2["t_poisson"].notna() & b2["h_poisson"].notna()
        if co_poisson.any():
            x_p = x[co_poisson.to_numpy()]
            t_p = b2.loc[co_poisson, "t_poisson"].to_numpy(dtype=float) * 100.0
            th_p = (
                b2.loc[co_poisson, "t_poisson"].to_numpy(dtype=float)
                + b2.loc[co_poisson, "h_poisson"].to_numpy(dtype=float)
            ) * 100.0
            ax.scatter(
                x_p,
                t_p,
                color="black",
                marker="o",
                s=55,
                zorder=5,
                label="Poisson: P(Nhà thắng)",
            )
            ax.scatter(
                x_p,
                th_p,
                color="white",
                edgecolors="black",
                marker="D",
                s=50,
                zorder=5,
                label="Poisson: P(Nhà thắng + Hòa)",
            )

        ax.set_xticks(x)
        ax.set_xticklabels(nhom, rotation=12, ha="right")
        ax.set_ylim(0, 105)
        ax.set_xlabel("Nhóm chênh lệch giá trị ln(V_nhà / V_khách)")
        ax.set_ylabel("Tỷ lệ kết quả (%)")
        ax.set_title("Mức trận: Tỷ lệ kết quả thực tế (cột chồng 100%) và dự báo Poisson")
        ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=8.5)
        ax.grid(axis="y", linestyle="--", alpha=0.4)

        return self._luu_hinh(fig, thu_muc / "h1_ket_qua_theo_chenh_lech.png")

    def _ve_spearman(
        self,
        b4: pd.DataFrame,
        spearman_trung_vi: float | None,
        thu_muc: Path,
    ) -> Path:
        """Vẽ h2: bản đồ nhiệt hệ số tương quan Spearman cho 5 giải x 5 mùa.

        Tham số:
            b4: bảng chéo Spearman (index=giai, columns=mua).
            spearman_trung_vi: trung vị hệ số Spearman lấy từ PhanTichGiaTri.
            thu_muc: thư mục đích để lưu tệp PNG.

        Trả về:
            Đường dẫn Path tới tệp h2_spearman_giai_mua.png.
        """
        fig = Figure(figsize=(8.5, 5.2))
        ax = fig.add_subplot(111)

        ma_tran = b4.to_numpy(dtype=float)
        im = ax.imshow(ma_tran, cmap="RdBu", vmin=-1.0, vmax=1.0, aspect="auto")
        fig.colorbar(im, ax=ax, label="Hệ số Spearman")

        ten_giai_cfg = self.phan_tich.cau_hinh["giai"]
        nhan_y = [
            ten_giai_cfg[g]["ten_hien_thi"] if g in ten_giai_cfg else str(g)
            for g in b4.index
        ]
        nhan_x = [str(m) for m in b4.columns]

        ax.set_yticks(np.arange(len(nhan_y)))
        ax.set_yticklabels(nhan_y)
        ax.set_xticks(np.arange(len(nhan_x)))
        ax.set_xticklabels(nhan_x, rotation=30, ha="right")

        for i in range(ma_tran.shape[0]):
            for j in range(ma_tran.shape[1]):
                val = ma_tran[i, j]
                if not np.isnan(val):
                    mau_chu = "white" if abs(val) > 0.55 else "black"
                    ax.text(j, i, f"{val:.2f}", ha="center", va="center", color=mau_chu, fontsize=9.5)

        tieu_de = "Mức mùa: Hệ số tương quan Spearman giữa hạng giá trị và thứ hạng"
        if spearman_trung_vi is not None:
            tieu_de += f" (trung vị = {spearman_trung_vi:.3f})"
        ax.set_title(tieu_de)
        ax.set_xlabel("Mùa giải")
        ax.set_ylabel("Giải đấu")

        return self._luu_hinh(fig, thu_muc / "h2_spearman_giai_mua.png")

    def _ve_gia_tri_tuong_doi(
        self,
        b1: pd.DataFrame,
        pearson_ln_r: float | None,
        thu_muc: Path,
    ) -> Path:
        """Vẽ h3: biểu đồ phân tán ln_r và diem_moi_tran, phân màu theo giải đấu.

        Tham số:
            b1: bảng xếp hạng đội-mùa có cột ln_r và diem_moi_tran.
            pearson_ln_r: hệ số tương quan Pearson lấy từ PhanTichGiaTri.
            thu_muc: thư mục đích để lưu tệp PNG.

        Trả về:
            Đường dẫn Path tới tệp h3_gia_tri_tuong_doi_diem.png.
        """
        fig = Figure(figsize=(8.5, 5.5))
        ax = fig.add_subplot(111)

        hop_le = b1.dropna(subset=["ln_r", "diem_moi_tran"])
        ten_giai_cfg = self.phan_tich.cau_hinh["giai"]
        bang_mau = ["#1D3557", "#E63946", "#2A9D8F", "#F4A261", "#6D597A"]

        for idx, (giai, nhom) in enumerate(hop_le.groupby("giai", sort=True)):
            ten_hien = (
                ten_giai_cfg[giai]["ten_hien_thi"] if giai in ten_giai_cfg else str(giai)
            )
            ax.scatter(
                nhom["ln_r"],
                nhom["diem_moi_tran"],
                label=ten_hien,
                color=bang_mau[idx % len(bang_mau)],
                alpha=0.8,
                edgecolors="white",
                s=55,
            )

        tieu_de = "Mức mùa: Giá trị đội hình tương đối và điểm mỗi trận"
        if pearson_ln_r is not None:
            tieu_de += f" (Pearson r = {pearson_ln_r:.3f})"
        ax.set_title(tieu_de)
        ax.set_xlabel("ln(giá trị đội / trung bình giải-mùa)")
        ax.set_ylabel("Điểm mỗi trận (điểm)")
        ax.set_ylim(bottom=0)
        ax.legend(title="Giải đấu")
        ax.grid(True, linestyle="--", alpha=0.4)

        return self._luu_hinh(fig, thu_muc / "h3_gia_tri_tuong_doi_diem.png")

    def _ve_muc_doi(self, b3: pd.DataFrame, thu_muc: Path) -> Path:
        """Vẽ h4: PAE_38 cho các đội đầu và cuối bảng, tách theo phần hiệu số và phần phân bổ bàn.

        Tham số:
            b3: bảng mức đội đã xếp giảm dần theo pae_38.
            thu_muc: thư mục đích để lưu tệp PNG.

        Trả về:
            Đường dẫn Path tới tệp h4_vuot_ky_vong_doi.png.
        """
        fig = Figure(figsize=(9.5, 6.2))
        ax = fig.add_subplot(111)

        k = self.phan_tich.so_doi_hien_thi
        if len(b3) <= 2 * k:
            chon = b3.copy()
        else:
            chon = pd.concat([b3.head(k), b3.tail(k)], ignore_index=True)

        chon = chon.iloc[::-1].reset_index(drop=True)
        nhan = [f"{ten} ({giai})" for ten, giai in zip(chon["ten_doi"], chon["giai"])]
        y = np.arange(len(chon))

        hs = chon["phan_hieu_so"].to_numpy(dtype=float)
        pb = chon["phan_phan_bo_ban"].to_numpy(dtype=float)
        pae = chon["pae_38"].to_numpy(dtype=float)

        cung_dau = (hs * pb) >= 0
        left_pb = np.where(cung_dau, hs, 0.0)

        ax.barh(y, hs, color="#2A9D8F", label="Phần hiệu số bàn thắng (thực lực)")
        ax.barh(y, pb, left=left_pb, color="#E76F51", label="Phần phân bố bàn thắng (may mắn)")
        ax.scatter(pae, y, color="black", s=28, zorder=5, label="Tổng PAE_38")

        ax.axvline(0, color="black", linewidth=0.9)
        ax.set_yticks(y)
        ax.set_yticklabels(nhan, fontsize=8.5)
        ax.set_xlabel("Điểm vượt kỳ vọng quy chuẩn 38 trận (PAE_38)")
        ax.set_ylabel("Đội bóng")
        ax.set_title("Mức đội: Top/Bottom đội vượt kỳ vọng (PAE_38) phân tách theo hiệu số và phân bố bàn")
        ax.legend(loc="lower right", fontsize=8.5)
        ax.grid(axis="x", linestyle="--", alpha=0.4)

        return self._luu_hinh(fig, thu_muc / "h4_vuot_ky_vong_doi.png")

    def ve(self, df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
        """Vẽ đủ 4 biểu đồ phân tích và lưu vào thu_muc_ra.

        Tham số:
            df: bảng cau_thu_tran gồm 13 cột chuẩn.
            thu_muc_ra: thư mục đích để lưu 4 tệp PNG.

        Trả về:
            Danh sách 4 đường dẫn Path tới các tệp hình đã lưu.

        Ngoại lệ:
            BangRongError: khi df rỗng.
            ThieuCotError: khi df thiếu cột bắt buộc.
        """
        if df is None or df.empty:
            raise BangRongError("Khong the ve bieu do tu bang du lieu rong.")

        thu_muc = Path(thu_muc_ra)
        thu_muc.mkdir(parents=True, exist_ok=True)

        b1 = self.phan_tich.bo_tong_hop.tong_hop(df, ["giai", "mua", "club_id"])
        b2 = self.phan_tich.bang_muc_tran(df)
        b3 = self.phan_tich.bang_muc_doi(df, loc_so_mua=True)
        if b3.empty:
            b3 = self.phan_tich.bang_muc_doi(df, loc_so_mua=False)
        b4 = self.phan_tich.bang_spearman(df)
        tom_tat = self.phan_tich.tra_loi_cau_hoi(df)

        return [
            self._ve_muc_tran(b2, thu_muc),
            self._ve_spearman(b4, tom_tat["mua_spearman_trung_vi"], thu_muc),
            self._ve_gia_tri_tuong_doi(b1, tom_tat["mua_pearson_ln_r_diem"], thu_muc),
            self._ve_muc_doi(b3, thu_muc),
        ]


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Hàm công khai vẽ 4 biểu đồ và lưu vào thu_muc_ra.

    Tham số:
        df: bảng cau_thu_tran gồm 13 cột chuẩn.
        thu_muc_ra: thư mục đích để lưu các tệp PNG.

    Trả về:
        Danh sách 4 đường dẫn Path tới các tệp hình đã lưu.

    Ngoại lệ:
        BangRongError: khi df rỗng.
        ThieuCotError: khi df thiếu cột bắt buộc.
        CauHinhSaiError: khi cau_hinh.yaml thiếu khóa bắt buộc.
    """
    cau_hinh = CauHinh.tu_tep()
    bo_tong_hop = TongHop(cau_hinh)
    mo_hinh_poisson = MoHinhPoisson(int(cau_hinh["phan_tich"]["so_ban_toi_da"]))
    phan_tich = PhanTichGiaTri(bo_tong_hop, mo_hinh_poisson, cau_hinh)
    return VeBieuDo(phan_tich).ve(df, thu_muc_ra)
