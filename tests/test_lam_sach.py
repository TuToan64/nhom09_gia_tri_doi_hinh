"""Kiểm thử cơ bản cho lam_sach.py."""

from pathlib import Path

import pandas as pd
import pytest

from lam_sach import COT_13, lam_sach, thong_ke_lam_sach
from lop_co_so import BangRongError, CotRongError, ThieuCotError

TEP_TD = Path("mau_tran_dau_tho.csv")
TEP_RS = Path("mau_ra_san_tho.csv")
TEP_DG = Path("mau_dinh_gia_tho.csv")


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
        pd.testing.assert_frame_equal(df, ban_goc)
        assert list(kq.columns) == COT_13


def test_thong_ke_lam_sach_khop_so_tinh_tay() -> None:
    df_td = pd.read_csv(TEP_TD)
    assert thong_ke_lam_sach(df_td, lam_sach(df_td)) == {
        "so_dong_truoc": 50,
        "so_dong_sau": 96,
        "so_dong_loai": 0,
    }

    df_rs = pd.read_csv(TEP_RS)
    assert thong_ke_lam_sach(df_rs, lam_sach(df_rs)) == {
        "so_dong_truoc": 50,
        "so_dong_sau": 48,
        "so_dong_loai": 2,
    }

    df_dg = pd.read_csv(TEP_DG)
    assert thong_ke_lam_sach(df_dg, lam_sach(df_dg)) == {
        "so_dong_truoc": 50,
        "so_dong_sau": 49,
        "so_dong_loai": 1,
    }