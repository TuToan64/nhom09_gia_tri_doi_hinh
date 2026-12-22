"""Kiểm thử cơ bản cho lam_sach.py."""

from pathlib import Path

import pandas as pd
import pytest

from gia_tri_doi_hinh.lam_sach import COT_13, lam_sach, thong_ke_lam_sach
from gia_tri_doi_hinh.lop_co_so import BangRongError, CotRongError, ThieuCotError

THU_MUC_MAU = Path(__file__).parent / "du_lieu_mau"
TEP_TD = THU_MUC_MAU / "mau_tran_dau_tho.csv"
TEP_RS = THU_MUC_MAU / "mau_ra_san_tho.csv"
TEP_DG = THU_MUC_MAU / "mau_dinh_gia_tho.csv"


def test_lam_sach_bang_rong() -> None:
    df = pd.read_csv(TEP_TD).iloc[0:0]
    with pytest.raises(BangRongError):
        lam_sach(df)


def test_lam_sach_thieu_cot() -> None:
    df = pd.read_csv(TEP_RS).drop(columns=["minutes_played"])
    with pytest.raises(ThieuCotError):
        lam_sach(df)


def test_lam_sach_cot_toan_gia_tri_thieu() -> None:
    df = pd.read_csv(TEP_DG)
    df["market_value_in_eur"] = pd.NA
    with pytest.raises(CotRongError):
        lam_sach(df)


def test_thong_ke_lam_sach_thieu_cot() -> None:
    df_truoc = pd.read_csv(TEP_TD)
    df_sau = lam_sach(df_truoc).drop(columns=["gia_tri"])
    with pytest.raises(ThieuCotError):
        thong_ke_lam_sach(df_truoc, df_sau)


def test_lam_sach_khong_sua_dau_vao() -> None:
    for tep in (TEP_TD, TEP_RS, TEP_DG):
        df = pd.read_csv(tep)
        ban_goc = df.copy(deep=True)
        kq = lam_sach(df)
        pd.testing.assert_frame_equal(df, ban_goc)          # khong sua df
        pd.testing.assert_frame_equal(kq, lam_sach(df))     # goi lan 2 ra giong lan 1
        assert list(kq.columns) == COT_13


def test_thong_ke_lam_sach_khop_so_tinh_tay() -> None:
    truoc = pd.DataFrame(
        [
            ["premier_league", "2016-17", "2016-08-13", "Hull City", "Leicester City", "2-1"],
            ["premier_league", "2016-17", "2016-08-13", "Hull City", "Leicester City", "2-1"],
            ["premier_league", "2016-17", "2016-08-14", "Arsenal", "Liverpool", "1-0"],
            ["premier_league", "2016-17", "2016-08-15", "Chelsea", "West Ham", "[cancelled]"],
        ],
        columns=["giai", "mua", "ngay_tho", "doi_nha", "doi_khach", "ty_so_tho"],
    )
    assert thong_ke_lam_sach(truoc, lam_sach(truoc)) == {
        "gia_tri_thieu": 1,       # dong 4: [cancelled]
        "ban_ghi_trung": 1,       # dong 2 trung dong 1
        "kieu_sai": 4,            # 2 dong giu lai x (ngay, ty so)
        "danh_muc_chuan_hoa": 4,  # 2 dong giu lai x (doi nha, doi khach)
    }