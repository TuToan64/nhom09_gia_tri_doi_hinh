"""Kiem thu don vi cho mo-dun gia_tri_doi_hinh.bieu_do."""

from pathlib import Path

import pandas as pd
import pytest

from gia_tri_doi_hinh.bieu_do import ve_bieu_do
from gia_tri_doi_hinh.lop_co_so import BangRongError

DUONG_DAN_MAU = Path(__file__).parent / "du_lieu_mau" / "mau_cau_thu_tran.csv"


def test_ve_bieu_do_tao_du_hinh(tmp_path: Path) -> None:
    """Kiem tra ve_bieu_do tao du 4 tep PNG dung ten h1..h4 va co dung luong > 0.

    Tham so:
        tmp_path: thu muc tam do pytest cung cap.
    """
    df = pd.read_csv(DUONG_DAN_MAU)
    ds_hinh = ve_bieu_do(df, tmp_path)

    assert len(ds_hinh) == 4
    for duong_dan in ds_hinh:
        assert isinstance(duong_dan, Path)
        assert duong_dan.exists()
        assert duong_dan.suffix == ".png"
        assert duong_dan.stat().st_size > 0

    ten_mong_doi = {
        "h1_ket_qua_theo_chenh_lech.png",
        "h2_spearman_giai_mua.png",
        "h3_gia_tri_tuong_doi_diem.png",
        "h4_vuot_ky_vong_doi.png",
    }
    assert {p.name for p in ds_hinh} == ten_mong_doi


def test_ve_bieu_do_bang_rong(tmp_path: Path) -> None:
    """Kiem tra ve_bieu_do nem BangRongError khi nhan DataFrame rong.

    Tham so:
        tmp_path: thu muc tam do pytest cung cap.
    """
    with pytest.raises(BangRongError):
        ve_bieu_do(pd.DataFrame(), tmp_path)
