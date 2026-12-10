from pathlib import Path

import pandas as pd
import pytest

from gia_tri_doi_hinh.cau_hinh import CauHinh
from gia_tri_doi_hinh.lop_co_so import BangRongError, ThieuCotError
from gia_tri_doi_hinh.phan_tich import (
    MoHinhPoisson,
    PhanTichGiaTri,
    TongHop,
    tong_hop,
    tra_loi_cau_hoi,
)

DUONG_DAN_MAU = Path(__file__).parent / "du_lieu_mau" / "mau_cau_thu_tran.csv"


def _doc_du_lieu_mau() -> pd.DataFrame:
    return pd.read_csv(DUONG_DAN_MAU)


def test_tong_hop_bang_xep_hang() -> None:
    df = _doc_du_lieu_mau()
    b1 = tong_hop(df, ["giai", "mua", "club_id"])

    assert not b1.empty
    for cot in (
        "giai",
        "mua",
        "club_id",
        "so_tran",
        "diem",
        "diem_moi_tran",
        "gia_tri_doi_hinh",
        "r",
        "ln_r",
        "thu_hang",
        "vuot_hang",
    ):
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
    assert {"tran_so_tran", "mua_spearman_trung_vi", "doi_tot_nhat"}.issubset(ket_qua.keys())
    assert ket_qua["tran_so_tran"] == 10
    assert all(type(v) in (int, float, str) for v in ket_qua.values())


def test_tra_loi_cau_hoi_bang_rong() -> None:
    with pytest.raises(BangRongError):
        tra_loi_cau_hoi(pd.DataFrame())


def test_xac_suat_ket_qua_lambda_bang_nhau() -> None:
    mo_hinh = MoHinhPoisson(so_ban_toi_da=10)
    t, h, b = mo_hinh.xac_suat_ket_qua(1.0, 1.0)

    assert t == pytest.approx(0.3457, abs=1e-4)
    assert b == pytest.approx(0.3457, abs=1e-4)
    assert h == pytest.approx(0.3085, abs=1e-4)
    assert (t + h + b) == pytest.approx(1.0, abs=1e-4)


def test_bang_muc_doi_tong_xpts_bang_tong_diem() -> None:
    df = _doc_du_lieu_mau()
    cau_hinh = CauHinh.tu_tep()
    bo_tong_hop = TongHop(cau_hinh)
    mo_hinh_poisson = MoHinhPoisson(int(cau_hinh["phan_tich"]["so_ban_toi_da"]))
    phan_tich = PhanTichGiaTri(bo_tong_hop, mo_hinh_poisson, cau_hinh)

    b3_truoc_loc = phan_tich.bang_muc_doi(df, loc_so_mua=False)
    assert b3_truoc_loc["xpts"].sum() == pytest.approx(b3_truoc_loc["diem"].sum(), abs=1e-9)


def test_tong_hop_xep_theo_diem_moi_tran() -> None:
    # Dung giai = "ligue_1", mua = "2019-20"; club 583 da 1 tran thang (3 diem, ppg=3.0),
    # club 1041 da 3 tran duoc 4 diem (ppg=1.333) -> club 583 phai xep hang 1
    cot = [
        "ma_tran", "giai", "mua", "ngay", "club_id", "doi_thu_id",
        "san_nha", "ban_thang", "ban_thua", "xu_thang",
        "player_id", "so_phut", "gia_tri",
    ]
    du_lieu = [
        ["L1_1", "ligue_1", "2019-20", "2019-08-11", 583, 1041, True, 2, 0, False, 1, 90, 50000000],
        ["L1_1", "ligue_1", "2019-20", "2019-08-11", 1041, 583, False, 0, 2, False, 2, 90, 30000000],
        ["L1_2", "ligue_1", "2019-20", "2019-08-18", 1041, 162, True, 1, 0, False, 2, 90, 30000000],
        ["L1_2", "ligue_1", "2019-20", "2019-08-18", 162, 1041, False, 0, 1, False, 3, 90, 20000000],
        ["L1_3", "ligue_1", "2019-20", "2019-08-25", 1041, 162, True, 1, 1, False, 2, 90, 30000000],
        ["L1_3", "ligue_1", "2019-20", "2019-08-25", 162, 1041, False, 1, 1, False, 3, 90, 20000000],
    ]
    df_nho = pd.DataFrame(du_lieu, columns=cot)
    b1 = tong_hop(df_nho, ["giai", "mua", "club_id"])

    assert int(b1.iloc[0]["club_id"]) == 583
    assert int(b1.iloc[0]["thu_hang"]) == 1
    assert int(b1.iloc[1]["club_id"]) == 1041
