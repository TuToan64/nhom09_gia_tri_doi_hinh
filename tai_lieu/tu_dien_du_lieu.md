# Từ điển dữ liệu

Mô tả ý nghĩa, kiểu, đơn vị và miền giá trị của từng cột trong các bảng chương trình sinh ra.
Miền giá trị lấy từ lần chạy trên dữ liệu trong `data/raw/` (openfootball ghim theo commit,
Transfermarkt phiên bản 679 trên Kaggle).

## 1. Bảng trung gian (giai đoạn `nap`, chưa làm sạch)

Ba bảng giữ nguyên giá trị như nguồn ghi: mọi ô lưu dạng chữ, việc đổi kiểu để cho khâu làm sạch.

### data/interim/tran_dau_tho.csv

Nguồn: 50 tệp `.txt` của openfootball. Mỗi dòng là một trận. 18.038 dòng.

| Cột | Kiểu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| giai | chuỗi | Giải đấu, lấy từ tên tệp | — | premier_league, la_liga, bundesliga, serie_a, ligue_1 |
| mua | chuỗi | Mùa giải, lấy từ tên tệp | — | 10 mùa, từ 2016-17 đến 2025-26 |
| ngay_tho | chuỗi | Ngày đá, giữ như tệp ghi | — | `Sat Aug 13` (không có năm) hoặc `Fri Aug 12 2016`; 151 dòng có năm |
| doi_nha | chuỗi | Tên đội nhà, giữ như tệp ghi | — | 243 cách viết (tính chung hai cột đội) cho 161 câu lạc bộ |
| doi_khach | chuỗi | Tên đội khách, giữ như tệp ghi | — | Như `doi_nha` |
| ty_so_tho | chuỗi | Tỷ số cả trận, kèm tỷ số hiệp một nếu có | bàn thắng | `2-1 (1-0)`: 16.866 dòng; `2-1`: 1.067; `[cancelled]`: 101 (Ligue 1 2019-20); `0-2 [awarded]`: 4 |

### data/interim/ra_san_tho.csv

Nguồn: `appearances.csv` của Transfermarkt, đã lọc 5 giải và khoảng ngày 01/07/2016 – 30/06/2026.
Mỗi dòng là một cầu thủ ra sân trong một trận. 527.027 dòng (tệp gốc 1.894.350 dòng).

| Cột | Kiểu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| player_id | số nguyên (lưu dạng chữ) | Mã cầu thủ trên Transfermarkt | — | 8.285 cầu thủ |
| player_club_id | số nguyên (lưu dạng chữ) | Mã câu lạc bộ cầu thủ khoác áo trong trận đó | — | 161 câu lạc bộ |
| date | chuỗi `YYYY-MM-DD` | Ngày đá | ngày | 2016-08-12 đến 2026-05-24 |
| competition_id | chuỗi | Mã giải của Transfermarkt | — | GB1 (Premier League), ES1 (La Liga), L1 (Bundesliga), IT1 (Serie A), FR1 (Ligue 1) |
| minutes_played | số nguyên (lưu dạng chữ) | Số phút có mặt trên sân | phút | 0 đến 90 (1 dòng ghi 0 phút) |

### data/interim/dinh_gia_tho.csv

Nguồn: `player_valuations.csv` của Transfermarkt, không lọc dòng.
Mỗi dòng là một lần Transfermarkt định giá một cầu thủ. 656.301 dòng.

| Cột | Kiểu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| player_id | số nguyên (lưu dạng chữ) | Mã cầu thủ trên Transfermarkt | — | 41.528 cầu thủ |
| date | chuỗi `YYYY-MM-DD` | Ngày định giá | ngày | 2000-01-20 đến 2026-06-12 |
| market_value_in_eur | số nguyên (lưu dạng chữ) | Giá trị chuyển nhượng ước tính | euro (€) | 0 đến 200.000.000 |

## 2. Bảng đã làm sạch (giai đoạn `lam-sach`)

Hai bảng dùng chung khuôn 13 cột. Mỗi trận tách thành hai lượt đội-trận: một dòng cho đội nhà,
một dòng cho đội khách, nên mỗi `ma_tran` có hai phía.

### data/processed/tran_dau.csv

Nguồn: `tran_dau_tho.csv` sau khi làm sạch. Mỗi dòng là một đội trong một trận. 35.874 dòng
= 17.937 trận × 2; đã bỏ 101 trận bị huỷ của Ligue 1 2019-20 (18.038 − 101 = 17.937).

| Cột | Kiểu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| ma_tran | chuỗi | Mã trận dạng `<giai>_<mua>_<số>`, số là thứ tự dòng của trận trong `tran_dau_tho.csv` | — | 17.937 mã, mỗi mã 2 dòng; ví dụ `bundesliga_2016-17_0` |
| giai | chuỗi | Giải đấu | — | premier_league, la_liga, bundesliga, serie_a, ligue_1 |
| mua | chuỗi | Mùa giải | — | 10 mùa, từ 2016-17 đến 2025-26 |
| ngay | chuỗi `YYYY-MM-DD` | Ngày đá, đã điền năm (chọn năm của mùa khớp với thứ trong tuần) | ngày | 2016-08-12 đến 2026-05-24 |
| club_id | số nguyên | Mã câu lạc bộ trên Transfermarkt, đổi từ tên đội theo mục `chuan_hoa_ten_doi` trong `cau_hinh.yaml` | — | 161 câu lạc bộ |
| doi_thu_id | số nguyên | Mã câu lạc bộ của đối thủ trong trận | — | Như `club_id` |
| san_nha | số nguyên 0/1 | 1 nếu đội đá trên sân nhà | — | 0, 1; mỗi trận có một dòng 1 và một dòng 0 |
| ban_thang | số nguyên | Số bàn đội ghi được cả trận | bàn | 0 đến 9 |
| ban_thua | số nguyên | Số bàn đội để thủng cả trận | bàn | 0 đến 9 |
| xu_thang | số nguyên 0/1 | 1 nếu tỷ số do ban tổ chức xử thắng | — | 1 ở 4 trận (8 dòng); trận Verona–Roma 2020-21 chưa nhận diện được nên vẫn là 0 |
| player_id | — | Để trống: bảng mức trận không có cầu thủ, cột chỉ giữ cho đúng khuôn 13 cột | — | Trống ở mọi dòng |
| so_phut | — | Như `player_id` | — | Trống ở mọi dòng |
| gia_tri | — | Như `player_id` | — | Trống ở mọi dòng |

### data/processed/cau_thu_tran.csv

Nguồn: ghép `tran_dau.csv` với `ra_san_tho.csv` theo `club_id` và ngày đá (lệch tối đa 1 ngày),
rồi gắn giá trị cầu thủ từ `dinh_gia_tho.csv`. Mỗi dòng là một cầu thủ ra sân cho một đội trong
một trận. 527.029 dòng: 527.026 lượt ra sân (đã bỏ 1 dòng 0 phút) và 3 lượt đội-trận không có
đội hình (Granada 13/12/2020; Nantes và Toulouse 17/05/2026), giữ lại để tính bảng xếp hạng.

| Cột | Kiểu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| ma_tran, giai, mua, ngay, club_id, doi_thu_id, san_nha, ban_thang, ban_thua, xu_thang | Như `tran_dau.csv` | Thông tin của trận và của đội, lặp lại ở mọi cầu thủ của đội trong trận đó | Như `tran_dau.csv` | Như `tran_dau.csv` |
| player_id | số nguyên (ghi dạng `7602.0` vì cột có ô trống) | Mã cầu thủ trên Transfermarkt | — | 8.285 cầu thủ; trống ở 3 lượt không có đội hình |
| so_phut | số nguyên | Số phút cầu thủ có mặt trên sân | phút | 1 đến 90; trống ở 3 lượt không có đội hình |
| gia_tri | số nguyên | Giá trị chuyển nhượng của cầu thủ theo lần định giá gần nhất trước hoặc đúng ngày 01/07 năm đầu mùa | euro (€) | 0 đến 200.000.000; 0 ở 8.217 dòng (0,99 % số phút), chủ yếu là cầu thủ chưa có lần định giá nào trước mốc; trống ở 3 lượt không có đội hình |

## 3. Bảng kết quả (giai đoạn `phan-tich`)

Cả bốn bảng tính từ `cau_thu_tran.csv`. Ký hiệu V là giá trị đội hình trên sân của một đội trong
một trận: V = 11 × Σ(`gia_tri` × `so_phut`) / Σ `so_phut`, cộng trên các cầu thủ đội dùng trong
trận đó, đơn vị euro.

### ket_qua/bang/b1_xep_hang_doi_mua.csv

Mỗi dòng là một đội trong một mùa của một giải. 974 dòng: Premier League, La Liga, Serie A mỗi
giải 200; Bundesliga 180; Ligue 1 194 (từ 2023-24 còn 18 đội). Có tính 4 trận xử thắng.

| Cột | Kiểu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| giai | chuỗi | Giải đấu | — | 5 giải như `tran_dau.csv` |
| mua | chuỗi | Mùa giải | — | 2016-17 đến 2025-26 |
| club_id | số nguyên | Mã câu lạc bộ | — | 161 câu lạc bộ |
| so_tran | số nguyên | Số trận đội đã đá trong mùa | trận | 38; 34 (Bundesliga, Ligue 1 từ 2023-24); 27–28 (Ligue 1 2019-20 dừng sớm) |
| thang | số nguyên | Số trận thắng | trận | 2 đến 32 |
| hoa | số nguyên | Số trận hoà | trận | 1 đến 19 |
| thua | số nguyên | Số trận thua | trận | 0 đến 30 |
| ban_thang | số nguyên | Tổng số bàn ghi được | bàn | 20 đến 122 |
| ban_thua | số nguyên | Tổng số bàn để thủng | bàn | 20 đến 104 |
| hieu_so | số nguyên | `ban_thang` − `ban_thua` | bàn | −69 đến 86 |
| diem | số nguyên | Điểm: thắng 3, hoà 1, thua 0 | điểm | 12 đến 100 |
| gia_tri_doi_hinh | số thực | Trung bình V của đội qua các trận trong mùa | euro (€) | khoảng 8,7 triệu đến 806,8 triệu |
| diem_moi_tran | số thực | `diem` / `so_tran` | điểm/trận | 0,32 đến 2,65 |
| r | số thực | `gia_tri_doi_hinh` chia trung bình `gia_tri_doi_hinh` của các đội cùng giải-mùa; r = 2 là đắt gấp đôi đội trung bình | lần | 0,09 đến 5,94 |
| ln_r | số thực | Logarit tự nhiên của `r`; 0 là ngang trung bình giải-mùa | — | −2,41 đến 1,78 |
| thu_hang | số nguyên | Thứ hạng trong giải-mùa theo `diem` (Ligue 1 2019-20 theo `diem_moi_tran`); bằng điểm thì xét `hieu_so`, rồi `ban_thang`; không xét đối đầu nên có thể lệch bảng chính thức | hạng | 1 đến 20 |
| hang_gia_tri | số nguyên | Hạng theo `gia_tri_doi_hinh` trong giải-mùa, 1 là đội hình đắt nhất | hạng | 1 đến 20 |
| vuot_hang | số nguyên | `hang_gia_tri` − `thu_hang`; dương là xếp hạng cao hơn hạng giá trị | bậc | −13 đến 12 |

### ket_qua/bang/b2_ket_qua_theo_ti_le_gia_tri.csv

Mỗi dòng là một nhóm trận theo chênh lệch giá trị giữa hai đội. 5 dòng, tổng 17.931 trận: bỏ 4
trận xử thắng và 2 trận có một đội không có đội hình.

| Cột | Kiểu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| nhom_d | chuỗi | Nhóm theo tỉ lệ V đội nhà / V đội khách | — | Khách đắt gấp hơn 2 lần (dưới 0,5); Khách đắt hơn (0,5 đến dưới 0,8); Ngang nhau (0,8 đến dưới 1,25); Nhà đắt hơn (1,25 đến dưới 2); Nhà đắt gấp hơn 2 lần (từ 2 trở lên) |
| so_tran | số nguyên | Số trận trong nhóm | trận | 2.460 đến 5.313 |
| nha_thang | số nguyên | Số trận đội nhà thắng | trận | 904 đến 3.461 |
| hoa | số nguyên | Số trận hoà | trận | 668 đến 1.281 |
| khach_thang | số nguyên | Số trận đội khách thắng | trận | 551 đến 2.689 |
| lam_nha | số thực | Số bàn trung bình đội nhà ghi mỗi trận | bàn/trận | 1,07 đến 2,09 |
| lam_khach | số thực | Số bàn trung bình đội khách ghi mỗi trận | bàn/trận | 0,88 đến 1,72 |
| ty_le_nha_thang | số thực | `nha_thang` / `so_tran` | tỉ lệ (0–1) | 0,24 đến 0,65 |
| ty_le_hoa | số thực | `hoa` / `so_tran` | tỉ lệ (0–1) | 0,21 đến 0,29 |
| ty_le_khach_thang | số thực | `khach_thang` / `so_tran` | tỉ lệ (0–1) | 0,14 đến 0,52 |
| t_poisson | số thực | Xác suất đội nhà thắng nếu số bàn hai đội là hai biến Poisson độc lập với trung bình `lam_nha` và `lam_khach` | xác suất (0–1) | 0,24 đến 0,65 |
| h_poisson | số thực | Xác suất hoà theo cùng mô hình | xác suất (0–1) | 0,20 đến 0,26 |
| b_poisson | số thực | Xác suất đội khách thắng theo cùng mô hình | xác suất (0–1) | 0,15 đến 0,52 |
| diem_ky_vong_poisson | số thực | 3 × `t_poisson` + `h_poisson`: điểm trung bình mỗi trận của đội nhà theo mô hình | điểm/trận | 0,95 đến 2,16 |

### ket_qua/bang/b3_vuot_ky_vong_theo_doi.csv

Mỗi dòng là một đội trong một giải, cộng dồn mọi mùa đội đá ở giải đó. Chỉ giữ đội đá từ 3 mùa
trở lên (`so_mua_toi_thieu` trong `cau_hinh.yaml`): 122 dòng, xếp giảm dần theo `pae_38`. Không
tính trận xử thắng và trận thiếu V của một trong hai đội.

| Cột | Kiểu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| giai | chuỗi | Giải đấu | — | 5 giải như `tran_dau.csv` |
| club_id | số nguyên | Mã câu lạc bộ | — | 122 câu lạc bộ |
| so_mua | số nguyên | Số mùa đội đá ở giải | mùa | 3 đến 10 |
| so_tran | số nguyên | Số trận được tính | trận | 102 đến 380 |
| diem | số nguyên | Tổng điểm thực tế | điểm | 90 đến 865 |
| xpts | số thực | Điểm kỳ vọng theo giá trị: mỗi trận nhận điểm trung bình thực tế của mọi lượt cùng nhóm chênh lệch giá trị (nhìn từ phía đội) và cùng sân nhà hay sân khách, rồi cộng dồn | điểm | 92,7 đến 728,3 |
| gia_tri_tb | số thực | Trung bình V của đội qua các trận được tính | euro (€) | khoảng 16,3 triệu đến 578,4 triệu |
| xpts_bt | số thực | Điểm kỳ vọng theo bàn thắng và bàn thua: mỗi mùa lấy số trận × điểm kỳ vọng Poisson với số bàn ghi và thủng trung bình của đội, rồi cộng các mùa | điểm | 90,1 đến 868,8 |
| pae | số thực | `diem` − `xpts`: điểm vượt kỳ vọng theo giá trị | điểm | −97,1 đến 159,9 |
| pae_38 | số thực | `pae` × 38 / `so_tran`: điểm vượt kỳ vọng quy về một mùa 38 trận | điểm/38 trận | −12,2 đến 16,0 |
| phan_hieu_so | số thực | (`xpts_bt` − `xpts`) × 38 / `so_tran`: phần của `pae_38` đến từ hiệu số bàn thắng | điểm/38 trận | −14,1 đến 17,0 |
| phan_phan_bo_ban | số thực | (`diem` − `xpts_bt`) × 38 / `so_tran`: phần đến từ cách bàn thắng rải vào các trận; `pae_38` = `phan_hieu_so` + `phan_phan_bo_ban` | điểm/38 trận | −3,1 đến 5,2 |
| sd_dao_dong | số thực | Độ lệch chuẩn của điểm quy về 38 trận theo mô hình Poisson, thước đo dao động ngẫu nhiên khi đọc `pae_38` | điểm/38 trận | 2,18 đến 4,64 |
| ten_doi | chuỗi | Tên đội, lấy từ mục `ten_doi` trong `cau_hinh.yaml` | — | 122 đội |

### ket_qua/bang/b4_spearman_giai_mua.csv

Bảng chéo: mỗi dòng là một giải, mỗi cột là một mùa. 5 dòng × 11 cột.

| Cột | Kiểu | Ý nghĩa | Đơn vị | Miền giá trị |
|---|---|---|---|---|
| giai | chuỗi | Giải đấu | — | 5 giải như `tran_dau.csv` |
| 2016-17 … 2025-26 (10 cột) | số thực | Hệ số tương quan hạng Spearman giữa `hang_gia_tri` và `thu_hang` của các đội trong giải-mùa đó (lấy từ b1); 1 là thứ hạng trùng hoàn toàn thứ tự giá trị đội hình | — | Lý thuyết −1 đến 1; thực tế 0,44 đến 0,96 |
