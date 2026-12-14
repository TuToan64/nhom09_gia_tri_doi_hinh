# Từ điển dữ liệu

Mô tả ý nghĩa, kiểu, đơn vị và miền giá trị của từng cột trong các bảng chương trình sinh ra.
Miền giá trị lấy từ lần chạy trên dữ liệu trong `data/raw/` (openfootball ghim theo commit,
Transfermarkt phiên bản 679 trên Kaggle).

## 1. Bảng trung gian (giai đoạn `nap`, chưa làm sạch)

Ba bảng giữ nguyên giá trị như nguồn ghi: mọi ô lưu dạng chữ, việc đổi kiểu để cho khâu làm sạch.

### data/interim/tran_dau_tho.csv

Nguồn: 25 tệp `.txt` của openfootball. Mỗi dòng là một trận. 9.130 dòng.

| Cột | Kiểu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| giai | chuỗi | Giải đấu, lấy từ tên tệp | — | premier_league, la_liga, bundesliga, serie_a, ligue_1 |
| mua | chuỗi | Mùa giải, lấy từ tên tệp | — | 2016-17, 2017-18, 2018-19, 2019-20, 2020-21 |
| ngay_tho | chuỗi | Ngày đá, giữ như tệp ghi | — | `Sat Aug 13` (không có năm) hoặc `Fri Aug 12 2016`; 105 dòng có năm |
| doi_nha | chuỗi | Tên đội nhà, giữ như tệp ghi | — | 171 cách viết (tính chung hai cột đội) cho 139 câu lạc bộ |
| doi_khach | chuỗi | Tên đội khách, giữ như tệp ghi | — | Như `doi_nha` |
| ty_so_tho | chuỗi | Tỷ số cả trận, kèm tỷ số hiệp một nếu có | bàn thắng | `2-1 (1-0)`: 8.411 dòng; `2-1`: 615; `[cancelled]`: 101 (Ligue 1 2019-20); `0-3 [awarded]`: 3 |

### data/interim/ra_san_tho.csv

Nguồn: `appearances.csv` của Transfermarkt, đã lọc 5 giải và khoảng ngày 01/07/2016 – 30/06/2021.
Mỗi dòng là một cầu thủ ra sân trong một trận. 254.570 dòng (tệp gốc 1.894.350 dòng).

| Cột | Kiểu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| player_id | số nguyên (lưu dạng chữ) | Mã cầu thủ trên Transfermarkt | — | 5.266 cầu thủ |
| player_club_id | số nguyên (lưu dạng chữ) | Mã câu lạc bộ cầu thủ khoác áo trong trận đó | — | 139 câu lạc bộ |
| date | chuỗi `YYYY-MM-DD` | Ngày đá | ngày | 2016-08-12 đến 2021-05-23 |
| competition_id | chuỗi | Mã giải của Transfermarkt | — | GB1 (Premier League), ES1 (La Liga), L1 (Bundesliga), IT1 (Serie A), FR1 (Ligue 1) |
| minutes_played | số nguyên (lưu dạng chữ) | Số phút có mặt trên sân | phút | 1 đến 90 |

### data/interim/dinh_gia_tho.csv

Nguồn: `player_valuations.csv` của Transfermarkt, không lọc dòng.
Mỗi dòng là một lần Transfermarkt định giá một cầu thủ. 656.301 dòng.

| Cột | Kiểu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| player_id | số nguyên (lưu dạng chữ) | Mã cầu thủ trên Transfermarkt | — | 41.528 cầu thủ |
| date | chuỗi `YYYY-MM-DD` | Ngày định giá | ngày | 2000-01-20 đến 2026-06-12 |
| market_value_in_eur | số nguyên (lưu dạng chữ) | Giá trị chuyển nhượng ước tính | euro (€) | 0 đến 200.000.000 |

## 2. Bảng đã làm sạch (giai đoạn `lam-sach`)

### data/processed/tran_dau.csv

Kỷ điền khi chốt khâu làm sạch.

| Cột | Kiểu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| | | | | |

### data/processed/cau_thu_tran.csv

Kỷ điền khi chốt khâu làm sạch.

| Cột | Kiểu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| | | | | |

## 3. Bảng kết quả (giai đoạn `phan-tich`)

Thịnh điền khi chốt khâu phân tích: `ket_qua/bang/b1_xep_hang_doi_mua.csv`,
`ket_qua/bang/b2_ket_qua_theo_ti_le_gia_tri.csv`, `ket_qua/bang/b3_vuot_ky_vong_theo_doi.csv`,
`ket_qua/bang/b4_spearman_giai_mua.csv`.
