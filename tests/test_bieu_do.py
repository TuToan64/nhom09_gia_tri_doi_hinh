from pathlib import Path

import pandas as pd
import pytest

from gia_tri_doi_hinh.bieu_do import ve_bieu_do
from gia_tri_doi_hinh.lop_co_so import BangRongError

DUONG_DAN_MAU = Path(__file__).parent / "du_lieu_mau" / "mau_cau_thu_tran.csv"


def test_ve_bieu_do_tao_du_hinh(tmp_path: Path) -> None:
    df = pd.read_csv(DUONG_DAN_MAU)
    ds_hinh = ve_bieu_do(df, tmp_path)

    assert len(ds_hinh) == 3
    for duong_dan in ds_hinh:
        assert isinstance(duong_dan, Path)
        assert duong_dan.exists()
        assert duong_dan.suffix == ".png"
        assert duong_dan.stat().st_size > 0


def test_ve_bieu_do_bang_rong(tmp_path: Path) -> None:
    with pytest.raises(BangRongError):
        ve_bieu_do(pd.DataFrame(), tmp_path)
