from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from .lop_co_so import BangRongError
from .phan_tich import PhanTichGiaTri, TongHop


class VeBieuDo:
    """Vẽ 3 biểu đồ tương ứng 3 câu hỏi phân tích bằng matplotlib.figure.Figure."""

    def __init__(self, phan_tich: PhanTichGiaTri | None = None) -> None:
        if phan_tich is None:
            phan_tich = PhanTichGiaTri(TongHop())
        self.phan_tich = phan_tich

    def _luu_hinh(self, fig: Figure, duong_dan: Path) -> Path:
        FigureCanvasAgg(fig)
        fig.savefig(duong_dan, dpi=150, bbox_inches="tight")
        return duong_dan

    def _ve_muc_tran(self, b2: pd.DataFrame, thu_muc: Path) -> Path:
        fig = Figure(figsize=(9, 5))
        ax = fig.add_subplot(111)

        nhom = b2["nhom_ti_le"].astype(str).tolist()
        x = np.arange(len(nhom))
        rong = 0.25

        ax.bar(x - rong, b2["ty_le_nha_thang"] * 100, width=rong, label="Đội nhà thắng", color="#2E86AB")
        ax.bar(x, b2["ty_le_hoa"] * 100, width=rong, label="Hòa", color="#F6AE2D")
        ax.bar(x + rong, b2["ty_le_khach_thang"] * 100, width=rong, label="Đội khách thắng", color="#E63946")

        ax.set_xticks(x)
        ax.set_xticklabels(nhom, rotation=12, ha="right")
        ax.set_ylim(0, 105)
        ax.set_xlabel("Nhóm tỉ lệ giá trị trên sân (Đội nhà / Đội khách)")
        ax.set_ylabel("Tỷ lệ kết quả (%)")
        ax.set_title("Mức trận: Tỷ lệ kết quả theo chênh lệch giá trị đội hình (Nhà / Khách)")
        ax.legend()
        ax.grid(axis="y", linestyle="--", alpha=0.4)

        return self._luu_hinh(fig, thu_muc / "bieu_do_1_muc_tran.png")

    def _ve_muc_mua(self, b1: pd.DataFrame, thu_muc: Path) -> Path:
        fig = Figure(figsize=(8, 5))
        ax = fig.add_subplot(111)

        hop_le = b1.dropna(subset=["hang_gia_tri", "thu_hang"])
        rho = (
            float(hop_le["hang_gia_tri"].rank().corr(hop_le["thu_hang"].rank()))
            if len(hop_le) >= 2
            else 0.0
        )

        ax.scatter(
            hop_le["hang_gia_tri"],
            hop_le["thu_hang"],
            alpha=0.75,
            color="#1D3557",
            edgecolors="white",
            s=55,
        )
        if len(hop_le) > 0:
            max_hang = int(max(hop_le["hang_gia_tri"].max(), hop_le["thu_hang"].max()))
            ax.plot([1, max_hang], [1, max_hang], linestyle="--", color="#E63946", label="Đường kỳ vọng (y = x)")
            ax.set_xlim(0.5, max_hang + 0.5)
            ax.set_ylim(max_hang + 0.5, 0.5)

        ax.set_xlabel("Hạng giá trị đội hình (1 = đắt nhất)")
        ax.set_ylabel("Thứ hạng cuối mùa (1 = cao nhất)")
        ax.set_title(f"Mức mùa: Hạng giá trị đội hình vs Thứ hạng (Spearman r = {rho:.3f})")
        ax.legend()
        ax.grid(True, linestyle="--", alpha=0.4)

        return self._luu_hinh(fig, thu_muc / "bieu_do_2_muc_mua.png")

    def _ve_muc_doi(self, b3: pd.DataFrame, thu_muc: Path) -> Path:
        fig = Figure(figsize=(9, 5.5))
        ax = fig.add_subplot(111)

        so_doi = self.phan_tich.so_doi_hien_thi
        top = b3.head(so_doi).iloc[::-1]
        nhan = [f"{ten} ({giai})" for ten, giai in zip(top["ten_doi"], top["giai"])]
        gia_tri = top["vuot_ky_vong_tb"].to_numpy(dtype=float)
        mau = ["#2A9D8F" if v >= 0 else "#E76F51" for v in gia_tri]

        ax.barh(nhan, gia_tri, color=mau)
        ax.axvline(0, color="black", linewidth=0.9)
        ax.set_xlabel("Mức vượt kỳ vọng trung bình (Hạng giá trị − Thứ hạng thực tế)")
        ax.set_ylabel("Đội bóng")
        ax.set_title(f"Mức đội: Top {len(top)} đội thi đấu vượt kỳ vọng nhất so với giá trị đội hình")
        ax.grid(axis="x", linestyle="--", alpha=0.4)

        return self._luu_hinh(fig, thu_muc / "bieu_do_3_muc_doi.png")

    def ve(self, df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
        if df is None or df.empty:
            raise BangRongError("Không thể vẽ biểu đồ từ bảng dữ liệu rỗng.")

        thu_muc = Path(thu_muc_ra)
        thu_muc.mkdir(parents=True, exist_ok=True)

        b1 = self.phan_tich.bo_tong_hop.tong_hop(df, ["giai", "mua", "club_id"])
        b2 = self.phan_tich.bang_muc_tran(df)
        b3 = self.phan_tich.bang_muc_doi(df)

        return [
            self._ve_muc_tran(b2, thu_muc),
            self._ve_muc_mua(b1, thu_muc),
            self._ve_muc_doi(b3, thu_muc),
        ]


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Hàm công khai vẽ 3 biểu đồ và lưu vào `thu_muc_ra`."""
    return VeBieuDo().ve(df, thu_muc_ra)