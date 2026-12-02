from pathlib import Path

import pandas as pd
import pytest

from gia_tri_doi_hinh.lop_co_so import BangRongError, ThieuCotError
from gia_tri_doi_hinh.phan_tich import tong_hop, tra_loi_cau_hoi

DUONG_DAN_MAU = Path(__file__).parent / "du_lieu_mau" / "mau_cau_thu_tran.csv"


def _doc_du_lieu_mau() -> pd.DataFrame:
    return pd.read_csv(DUONG_DAN_MAU)


def test_tong_hop_bang_xep_hang() -> None:
    df = _doc_du_lieu_mau()
    b1 = tong_hop(df, ["giai", "mua", "club_id"])

    assert not b1.empty
    for cot in ("giai", "mua", "club_id", "so_tran", "diem", "diem_moi_tran", "gia_tri_doi_hinh", "thu_hang"):
        assert cot in b1.columns

    pl = b1[(b1["giai"] == "premier_league") & (b1["mua"] == "2018-19")]
    assert len(pl) == 4
    assert pl["thu_hang"].tolist() == [1, 2, 3, 4]
    assert int(pl.iloc[0]["club_id"]) == 281
    assert int(pl.iloc[0]["diem"]) == 9


def test_tong_hop_thieu_cot() -> None:
    df = _doc_du_lieu_mau().drop(columns=["gia_tri"])
    with pytest.raises(ThieuCotError):
        tong_hop(df, ["giai", "mua", "club_id"])


def test_tra_loi_cau_hoi_thuong() -> None:
    df = _doc_du_lieu_mau()
    ket_qua = tra_loi_cau_hoi(df)

    assert isinstance(ket_qua, dict)
    assert {"muc_tran", "muc_mua", "muc_doi"}.issubset(ket_qua.keys())
    # Tổng 12 trận, loại 1 trận xử thắng (PL_1819_06) và 1 trận thiếu đội hình (PL_1819_05) -> 10 trận
    assert ket_qua["muc_tran"]["so_tran_hop_le"] == 10

    def _kiem_tra_kieu_python(obj: object) -> None:
        if isinstance(obj, dict):
            for v in obj.values():
                _kiem_tra_kieu_python(v)
        elif isinstance(obj, list):
            for v in obj:
                _kiem_tra_kieu_python(v)
        else:
            assert type(obj) in (int, float, str, bool)

    _kiem_tra_kieu_python(ket_qua)


def test_tra_loi_cau_hoi_bang_rong() -> None:
    with pytest.raises(BangRongError):
        tra_loi_cau_hoi(pd.DataFrame())
