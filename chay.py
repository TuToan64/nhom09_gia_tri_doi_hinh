"""Điểm vào duy nhất của chương trình.

Cách gọi, tại thư mục gốc của kho:
    python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
    python chay.py --giai-doan nap        # 27 tệp thô -> 3 bảng trong data/interim/
    python chay.py --giai-doan lam-sach   # data/interim/ -> data/processed/
    python chay.py --giai-doan phan-tich  # data/processed/ -> ket_qua/bang/
    python chay.py --giai-doan bieu-do    # data/processed/ -> ket_qua/hinh/

Mỗi giai đoạn đọc đầu vào từ đĩa và ghi kết quả xuống đĩa, nên chạy lẻ từng giai đoạn
được, miễn là giai đoạn đứng trước nó đã chạy ít nhất một lần.
"""

import argparse
import json
import logging
import platform
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from src.gia_tri_doi_hinh import (
    lam_sach,
    nap_du_lieu,
    thong_ke_lam_sach,
    tong_hop,
    tra_loi_cau_hoi,
    ve_bieu_do,
)
from src.gia_tri_doi_hinh.cau_hinh import CauHinh
from src.gia_tri_doi_hinh.lam_sach import HopNhatNguon
from src.gia_tri_doi_hinh.lop_co_so import KiemTraMaBam, LoiDuAn, ThieuTepError
from src.gia_tri_doi_hinh.phan_tich import MoHinhPoisson, PhanTichGiaTri, TongHop

GIAI_DOAN = ["nap", "lam-sach", "phan-tich", "bieu-do"]
KHOA_THONG_KE = ["gia_tri_thieu", "ban_ghi_trung", "kieu_sai", "danh_muc_chuan_hoa"]
# Các khóa của tom_tat.json do từng giai đoạn tính ra
KHOA_THEO_GIAI_DOAN = ["so_dong_tho", "so_dong_sach", "thong_ke_lam_sach",
                       "ket_qua", "hinh", "bang"]

nhat_ky = logging.getLogger("chay")


def doc_tham_so(danh_sach: list[str] | None = None) -> argparse.Namespace:
    """Đọc tham số dòng lệnh. Giá trị --giai-doan không hợp lệ thì argparse thoát với mã 2.

    Tham số:
        danh_sach: danh sách tham số; bỏ trống thì lấy từ dòng lệnh.

    Trả về:
        Đối tượng có hai thuộc tính giai_doan và cau_hinh.
    """
    trinh_doc = argparse.ArgumentParser(description="Phan tich gia tri doi hinh va thu hang")
    trinh_doc.add_argument("--giai-doan", required=True, choices=[*GIAI_DOAN, "tat-ca"],
                           help="giai doan can chay")
    trinh_doc.add_argument("--cau-hinh", default="cau_hinh.yaml",
                           help="duong dan toi tep cau hinh (mac dinh: cau_hinh.yaml)")
    return trinh_doc.parse_args(danh_sach)


def cai_nhat_ky(duong_dan: Path) -> None:
    """Ghi nhật ký của cả chương trình, kể cả cảnh báo của thư viện, vào một tệp.

    Tệp bị ghi đè mỗi lần chạy nên luôn là nhật ký của lần chạy gần nhất.

    Tham số:
        duong_dan: đường dẫn tệp nhật ký.
    """
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=duong_dan,
        filemode="w",
        encoding="utf-8",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True,
    )
    logging.captureWarnings(True)


def doc_csv(duong_dan: Path, giai_doan_truoc: str, dang_chuoi: bool = False) -> pd.DataFrame:
    """Đọc một bảng CSV do giai đoạn trước ghi ra.

    Tham số:
        duong_dan: đường dẫn tệp CSV.
        giai_doan_truoc: giai đoạn sinh ra tệp này, dùng để gợi ý khi chưa có tệp.
        dang_chuoi: True thì giữ mọi ô là chuỗi, ô trống là chuỗi rỗng, dùng như lúc nạp.

    Trả về:
        Bảng đọc được.

    Ngoại lệ:
        ThieuTepError: khi chưa có tệp.
    """
    if not duong_dan.is_file():
        raise ThieuTepError(
            f"Chua co {duong_dan.as_posix()}: hay chay --giai-doan {giai_doan_truoc} truoc"
        )
    if dang_chuoi:
        return pd.read_csv(duong_dan, dtype=str, keep_default_na=False, encoding="utf-8")
    return pd.read_csv(duong_dan, encoding="utf-8")


def ghi_csv(bang: pd.DataFrame, duong_dan: Path) -> str:
    """Ghi bảng ra tệp CSV mã hoá UTF-8, tạo thư mục nếu chưa có.

    Tham số:
        bang: bảng cần ghi.
        duong_dan: đường dẫn tệp CSV.

    Trả về:
        Đường dẫn dạng chuỗi dùng dấu /, dùng cho tom_tat.json.
    """
    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    bang.to_csv(duong_dan, index=False, encoding="utf-8")
    nhat_ky.info("Ghi %s: %d dong", duong_dan.as_posix(), len(bang))
    return duong_dan.as_posix()


def lam_phang(tu_dien: dict[str, object], tien_to: str = "") -> dict[str, object]:
    """Đổi từ điển lồng nhau thành một cấp, ví dụ {"a": {"b": 1}} -> {"a_b": 1}.

    Tham số:
        tu_dien: từ điển có thể lồng nhau.
        tien_to: chuỗi gắn vào đầu mỗi khóa, dùng khi gọi đệ quy.

    Trả về:
        Từ điển một cấp, mỗi giá trị là một số hoặc một chuỗi.
    """
    phang: dict[str, object] = {}
    for khoa, gia_tri in tu_dien.items():
        if isinstance(gia_tri, dict):
            phang.update(lam_phang(gia_tri, f"{tien_to}{khoa}_"))
        else:
            phang[f"{tien_to}{khoa}"] = gia_tri
    return phang


def chay_nap(cau_hinh: CauHinh) -> dict[str, object]:
    """Giai đoạn nạp: kiểm tra tệp thô rồi nạp thành 3 bảng trong data/interim/.

    Tham số:
        cau_hinh: cấu hình đã đọc.

    Trả về:
        Phần của tom_tat.json do giai đoạn này tính: so_dong_tho.

    Ngoại lệ:
        ThieuTepError, SaiMaBamError: khi tệp thô thiếu hoặc khác phiên bản đã ghi.
        LoiDuAn: lỗi khi đọc từng tệp, xem nap_du_lieu.
    """
    thu_muc_raw = cau_hinh.lay_duong_dan("raw")
    if cau_hinh["kiem_tra_sha256"]:
        bo_kiem = KiemTraMaBam(thu_muc_raw, cau_hinh["sha256"])
        bo_kiem.kiem_tra()
        nhat_ky.info("Kiem SHA-256 %d tep trong %s: khop het", len(bo_kiem), thu_muc_raw)
    else:
        nhat_ky.warning("Bo qua kiem tra SHA-256 vi kiem_tra_sha256: false")

    # Mỗi giải, mỗi mùa một tệp <giai>_<mua>.txt; thiếu tệp nào thì nap_du_lieu báo ngay.
    # Sắp xếp để thứ tự dòng không phụ thuộc thứ tự khóa trong cau_hinh.yaml.
    thu_muc_tran = cau_hinh.lay_duong_dan("thu_muc_tran_dau")
    cac_tep_tran = [thu_muc_tran / f"{giai}_{mua}.txt"
                    for giai in sorted(cau_hinh["giai"]) for mua in sorted(cau_hinh["mua"])]
    tran_dau = pd.concat([nap_du_lieu(tep) for tep in cac_tep_tran], ignore_index=True)

    thu_muc_tm = cau_hinh.lay_duong_dan("thu_muc_transfermarkt")
    ra_san = nap_du_lieu(thu_muc_tm / cau_hinh["transfermarkt"]["ra_san"]["tep"])
    dinh_gia = nap_du_lieu(thu_muc_tm / cau_hinh["transfermarkt"]["dinh_gia"]["tep"])

    ghi_csv(tran_dau, cau_hinh.lay_duong_dan("tran_dau_tho"))
    ghi_csv(ra_san, cau_hinh.lay_duong_dan("ra_san_tho"))
    ghi_csv(dinh_gia, cau_hinh.lay_duong_dan("dinh_gia_tho"))

    so_dong_tho = len(tran_dau) + len(ra_san) + len(dinh_gia)
    nhat_ky.info(
        "nap: %d tep tran dau -> %d tran; ra san %d dong; dinh gia %d dong; tong %d dong tho "
        "(dong sai khuon, dong ngoai pham vi va ly do: xem cac dong nap tung tep phia tren)",
        len(cac_tep_tran), len(tran_dau), len(ra_san), len(dinh_gia), so_dong_tho,
    )
    return {"so_dong_tho": so_dong_tho}


def chay_lam_sach(cau_hinh: CauHinh) -> dict[str, object]:
    """Giai đoạn làm sạch: làm sạch 3 bảng thô rồi hợp nhất thành bảng cầu thủ - trận.

    Tham số:
        cau_hinh: cấu hình đã đọc.

    Trả về:
        Phần của tom_tat.json do giai đoạn này tính: so_dong_sach, thong_ke_lam_sach.

    Ngoại lệ:
        ThieuTepError: khi chưa chạy giai đoạn nap.
        LoiDuAn: lỗi khi làm sạch, xem lam_sach.
    """
    thong_ke = dict.fromkeys(KHOA_THONG_KE, 0)
    bang_sach = {}
    for ten in ["tran_dau_tho", "ra_san_tho", "dinh_gia_tho"]:
        tho = doc_csv(cau_hinh.lay_duong_dan(ten), "nap", dang_chuoi=True)
        sach = lam_sach(tho)
        thong_ke_bang = thong_ke_lam_sach(tho, sach)
        for khoa in KHOA_THONG_KE:
            thong_ke[khoa] += int(thong_ke_bang[khoa])
        # Bảng trận đấu sạch tách mỗi trận thành 2 lượt đội-trận, nên đếm theo trận để so sánh
        so_ra = sach["ma_tran"].nunique() if ten == "tran_dau_tho" else len(sach)
        nhat_ky.info("lam sach %s: vao %d dong, ra %d dong, loai %d dong; so o/dong da xu ly %s",
                     ten, len(tho), so_ra, len(tho) - so_ra, thong_ke_bang)
        bang_sach[ten] = sach

    tran_dau = bang_sach["tran_dau_tho"]
    ra_san = bang_sach["ra_san_tho"]
    cau_thu_tran = HopNhatNguon().hop_nhat(tran_dau, ra_san, bang_sach["dinh_gia_tho"])

    # Đếm phần khóa không khớp để ghi nhật ký, không để mất dữ liệu mà không ai biết
    co_cau_thu = cau_thu_tran.dropna(subset=["player_id"])
    so_luot_co_doi_hinh = len(co_cau_thu[["ma_tran", "club_id"]].drop_duplicates())
    nhat_ky.info(
        "hop nhat: vao %d luot doi-tran va %d dong ra san, ra %d dong cau thu-tran",
        len(tran_dau), len(ra_san), len(cau_thu_tran),
    )
    nhat_ky.info("hop nhat: %d luot doi-tran khong ghep duoc cau thu nao (khong co doi hinh)",
                 len(tran_dau) - so_luot_co_doi_hinh)
    nhat_ky.info("hop nhat: loai %d dong ra san khong khop tran nao (khac ngay hoac khac doi)",
                 len(ra_san) - len(co_cau_thu))

    ghi_csv(tran_dau, cau_hinh.lay_duong_dan("tran_dau_sach"))
    ghi_csv(cau_thu_tran, cau_hinh.lay_duong_dan("cau_thu_tran"))
    return {"so_dong_sach": len(cau_thu_tran), "thong_ke_lam_sach": thong_ke}


def chay_phan_tich(cau_hinh: CauHinh) -> dict[str, object]:
    """Giai đoạn phân tích: lập 4 bảng kết quả và trả lời câu hỏi phân tích.

    Tham số:
        cau_hinh: cấu hình đã đọc.

    Trả về:
        Phần của tom_tat.json do giai đoạn này tính: ket_qua, bang.

    Ngoại lệ:
        ThieuTepError: khi chưa chạy giai đoạn lam-sach.
        LoiDuAn: lỗi khi phân tích, xem tong_hop và tra_loi_cau_hoi.
    """
    cau_thu_tran = doc_csv(cau_hinh.lay_duong_dan("cau_thu_tran"), "lam-sach")
    mo_hinh = MoHinhPoisson(int(cau_hinh["phan_tich"]["so_ban_toi_da"]))
    phan_tich = PhanTichGiaTri(TongHop(cau_hinh), mo_hinh, cau_hinh)
    cac_bang = {
        "bang_xep_hang": tong_hop(cau_thu_tran, ["giai", "mua", "club_id"]),
        "bang_muc_tran": phan_tich.bang_muc_tran(cau_thu_tran),
        "bang_muc_doi": phan_tich.bang_muc_doi(cau_thu_tran),
        # b4 là bảng chéo giải x mùa, đưa giải từ chỉ số ra thành cột trước khi ghi
        "bang_spearman": phan_tich.bang_spearman(cau_thu_tran).reset_index(),
    }
    duong_dan_bang = [ghi_csv(bang, cau_hinh.lay_duong_dan(ten)) for ten, bang in cac_bang.items()]

    ket_qua = lam_phang(tra_loi_cau_hoi(cau_thu_tran))
    nhat_ky.info("phan tich: vao %d dong cau thu-tran cua %d tran; bang muc tran bo tran xu thang "
                 "va luot khong co doi hinh (so tran con lai: xem ket qua ben duoi)",
                 len(cau_thu_tran), cau_thu_tran["ma_tran"].nunique())
    for khoa, gia_tri in ket_qua.items():
        nhat_ky.info("ket qua %s = %s", khoa, gia_tri)
    return {"ket_qua": ket_qua, "bang": duong_dan_bang}


def chay_bieu_do(cau_hinh: CauHinh) -> dict[str, object]:
    """Giai đoạn biểu đồ: vẽ các biểu đồ vào ket_qua/hinh/.

    Tham số:
        cau_hinh: cấu hình đã đọc.

    Trả về:
        Phần của tom_tat.json do giai đoạn này tính: hinh.

    Ngoại lệ:
        ThieuTepError: khi chưa chạy giai đoạn lam-sach.
        LoiDuAn: lỗi khi vẽ, xem ve_bieu_do.
    """
    cau_thu_tran = doc_csv(cau_hinh.lay_duong_dan("cau_thu_tran"), "lam-sach")
    cac_hinh = [Path(hinh).as_posix()
                for hinh in ve_bieu_do(cau_thu_tran, cau_hinh.lay_duong_dan("hinh"))]
    nhat_ky.info("bieu do: vao %d dong, ve %d hinh: %s",
                 len(cau_thu_tran), len(cac_hinh), ", ".join(cac_hinh))
    return {"hinh": cac_hinh}


CHAY_GIAI_DOAN = {
    "nap": chay_nap,
    "lam-sach": chay_lam_sach,
    "phan-tich": chay_phan_tich,
    "bieu-do": chay_bieu_do,
}


def ghi_tom_tat(cau_hinh: CauHinh, so_lieu: dict[str, object], thoi_gian_giay: float) -> None:
    """Ghi ket_qua/tom_tat.json với đúng các khóa, đúng thứ tự ở mục 5.4 của đề bài.

    Khóa của giai đoạn chưa chạy trong lần này thì giữ số của lần chạy trước,
    chưa từng chạy thì để null.

    Tham số:
        cau_hinh: cấu hình đã đọc.
        so_lieu: các khóa do những giai đoạn vừa chạy tính ra.
        thoi_gian_giay: thời gian chạy tính từ lúc bắt đầu, đơn vị giây.
    """
    duong_dan = cau_hinh.lay_duong_dan("tom_tat")
    cu = json.loads(duong_dan.read_text(encoding="utf-8")) if duong_dan.is_file() else {}

    tom_tat = {khoa: cau_hinh[khoa] for khoa in ["nhom", "thanh_vien", "cau_hoi", "nguon_du_lieu"]}
    for khoa in KHOA_THEO_GIAI_DOAN:
        tom_tat[khoa] = so_lieu.get(khoa, cu.get(khoa))
    tom_tat["seed"] = cau_hinh["seed"]
    tom_tat["phien_ban_python"] = platform.python_version()
    tom_tat["thoi_gian_chay_giay"] = round(thoi_gian_giay, 1)

    duong_dan.parent.mkdir(parents=True, exist_ok=True)
    duong_dan.write_text(json.dumps(tom_tat, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8")


def main(danh_sach_tham_so: list[str] | None = None) -> int:
    """Chạy các giai đoạn được chọn, mỗi giai đoạn xong in một dòng [xong] <giai doan>.

    Tham số:
        danh_sach_tham_so: tham số dòng lệnh; bỏ trống thì lấy từ sys.argv.

    Trả về:
        Mã thoát: 0 khi thành công, 1 khi có lỗi.
    """
    tham_so = doc_tham_so(danh_sach_tham_so)
    bat_dau = time.perf_counter()

    # Nhật ký nằm ở đường dẫn ghi trong cấu hình, nên lỗi cấu hình chỉ in ra màn hình
    try:
        CauHinh.duong_dan_mac_dinh = Path(tham_so.cau_hinh)  # các lớp khác đọc cùng tệp này
        cau_hinh = CauHinh.tu_tep()
        cai_nhat_ky(cau_hinh.lay_duong_dan("nhat_ky"))
    except (LoiDuAn, OSError) as loi:
        print(f"[loi] {loi}", file=sys.stderr)
        return 1

    cac_giai_doan = GIAI_DOAN if tham_so.giai_doan == "tat-ca" else [tham_so.giai_doan]
    nhat_ky.info("Bat dau chay: --giai-doan %s --cau-hinh %s",
                 tham_so.giai_doan, tham_so.cau_hinh)
    random.seed(cau_hinh["seed"])
    np.random.seed(cau_hinh["seed"])

    so_lieu: dict[str, object] = {}
    try:
        for giai_doan in cac_giai_doan:
            nhat_ky.info("===== Bat dau giai doan %s", giai_doan)
            so_lieu.update(CHAY_GIAI_DOAN[giai_doan](cau_hinh))
            ghi_tom_tat(cau_hinh, so_lieu, time.perf_counter() - bat_dau)
            nhat_ky.info("===== Xong giai doan %s", giai_doan)
            print(f"[xong] {giai_doan}")
    except LoiDuAn as loi:
        nhat_ky.error("Dung o giai doan %s: %s", giai_doan, loi)
        print(f"[loi] {loi}", file=sys.stderr)
        return 1
    except Exception as loi:
        # Lỗi ngoài dự kiến: màn hình chỉ hiện thông báo gọn, truy vết đầy đủ nằm trong nhật ký
        nhat_ky.exception("Loi ngoai du kien o giai doan %s", giai_doan)
        print(f"[loi] Loi ngoai du kien o giai doan {giai_doan} ({type(loi).__name__}: {loi}). "
              f"Xem truy vet trong {cau_hinh.lay_duong_dan('nhat_ky').as_posix()}",
              file=sys.stderr)
        return 1

    nhat_ky.info("Chay xong sau %.1f giay", time.perf_counter() - bat_dau)
    return 0


if __name__ == "__main__":
    sys.exit(main())
