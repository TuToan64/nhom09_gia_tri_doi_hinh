# Cách lấy dữ liệu thô

Chương trình cần đủ 52 tệp gốc trong `data/raw/` và chỉ đọc, không sửa các tệp này. Khi chạy,
`chay.py` tính mã SHA-256 của từng tệp rồi so với mục `sha256` trong `cau_hinh.yaml`. Thiếu tệp
hoặc sai mã thì chương trình dừng và báo tên tệp.

## Tóm tắt: cả 52 tệp đã có sẵn trong kho

| Tệp | Số tệp | Cách lưu trong kho |
|---|---|---|
| `openfootball/*.txt` | 50 | Git thường |
| `transfermarkt/player_valuations.csv` | 1 | Git thường |
| `transfermarkt/appearances.csv` | 1 | Git LFS, vì tệp nặng 198,4 MB, vượt giới hạn 100 MB mỗi tệp của GitHub |

```
data/raw/
|-- CACH_LAY_DU_LIEU.md
|-- openfootball/              # 50 tệp <giai>_<mua>.txt
`-- transfermarkt/
    |-- appearances.csv        # 198,4 MB, lưu bằng Git LFS
    `-- player_valuations.csv  # 39,6 MB
```

Tệp `.gitattributes` ở gốc kho bảo Git giữ nguyên từng byte của mọi tệp trong `data/raw/` (không
đổi ký tự xuống dòng), nên sau khi tải kho về, mã SHA-256 vẫn khớp `cau_hinh.yaml`.

## 1. Lấy `appearances.csv`

Trong kho, Git chỉ lưu một tệp con trỏ vài trăm byte; tệp thật nằm ở kho Git LFS của GitHub và
được tải về khi clone.

1. Clone kho trên máy đã có Git LFS (Git for Windows đã kèm sẵn, kiểm tra bằng `git lfs version`):
   ```
   git lfs install
   git clone https://github.com/TuToan64/nhom09_gia_tri_doi_hinh.git
   ```
2. Nếu `appearances.csv` chỉ nặng vài trăm byte (kho được clone khi máy chưa có Git LFS), đứng ở
   thư mục gốc kho và chạy:
   ```
   git lfs pull
   ```
3. Kiểm tra mã (PowerShell, đứng ở thư mục gốc kho):
   ```
   Get-FileHash data\raw\transfermarkt\appearances.csv -Algorithm SHA256
   ```
   Kết quả phải là `C4BA5327F9005E4A9914C0F78C3B07132EF2CF1A4BABDA379BBF54FFD207EBEC`
   (macOS/Linux: `sha256sum data/raw/transfermarkt/appearances.csv`, ra cùng mã viết thường).

**Cách dự phòng** khi không dùng được Git LFS, ví dụ tải kho bằng nút "Download ZIP" mà
`appearances.csv` chỉ nặng vài trăm byte: tải tệp từ nguồn gốc.

1. Mở [Kaggle `davidcariboo/player-scores`](https://www.kaggle.com/datasets/davidcariboo/player-scores)
   (giấy phép CC0, cần đăng nhập tài khoản Kaggle).
2. Ở mục Version, chọn **Version 679**. Bộ dữ liệu này được cập nhật hằng tuần; bản mới hơn có thêm
   dòng nên mã SHA-256 sẽ khác và chương trình dừng ở bước kiểm tra.
3. Tải `archive.zip`, giải nén, chỉ lấy tệp `appearances.csv`.
4. Đặt tệp vào `data/raw/transfermarkt/`, ghi đè tệp con trỏ.
5. Kiểm tra mã như bước 3 ở trên.

Chương trình chỉ dùng một phần tệp này: khi đọc, `nap.py` giữ 5 cột và các dòng thuộc 5 giải
(`GB1`, `ES1`, `L1`, `IT1`, `FR1`) trong 10 mùa, tức 527 027 trên 1 894 350 dòng.

## 2. Nguồn gốc của các tệp

Không cần làm gì với các tệp này; mục này ghi nguồn để kiểm lại khi cần.

### openfootball: 50 tệp `.txt` (5 giải × 10 mùa, 2016-17 đến 2025-26)

Lấy từ các kho GitHub của openfootball (giấy phép CC0 1.0), mỗi tệp từ một commit cố định nên tải
lại vẫn ra đúng nội dung này. Đường dẫn từng tệp có trong bảng ở mục 4.

| Giải | Kho | Commit |
|---|---|---|
| Premier League 2016-17 đến 2020-21 | `openfootball/england` | `9ee7a0c351805c99cc334478a9bf04b7d0432fec` |
| Premier League 2021-22 đến 2025-26 | `openfootball/england` | `6e4993ec11ef5f5951ad0d6406f2c98eafa57c34` |
| La Liga | `openfootball/espana` | `2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd` |
| Bundesliga | `openfootball/deutschland` | `c34532ab6950aa0089ef1c736ffdb8c818c3356f` |
| Serie A | `openfootball/italy` | `a2397b0ffd9cbbb609c77950f9e496de28f4db99` |
| Ligue 1 | `openfootball/europe` (thư mục `france/`) | `ad0889ecbffdeee33bb2681cb9c7c4e72f1b76ab` |

Premier League cần hai commit vì tệp mùa 2019-20 ở commit mới đã bị sửa so với bản nhóm dùng.

### Transfermarkt: `player_valuations.csv`

Cùng nguồn với `appearances.csv`: Kaggle `davidcariboo/player-scores`, Version 679, nằm trong cùng
tệp `archive.zip`.

## 3. Kiểm tra mã SHA-256

- `chay.py` tự kiểm cả 52 tệp mỗi lần chạy, không cần làm tay.
- Xem mã của một tệp: `Get-FileHash <đường dẫn> -Algorithm SHA256` (PowerShell) hoặc
  `sha256sum <đường dẫn>` (macOS/Linux). PowerShell in chữ hoa; chương trình so không phân biệt
  hoa thường.
- In mã của cả 52 tệp đúng khuôn mục `sha256` trong `cau_hinh.yaml`: đứng ở thư mục gốc kho, gõ
  `python` rồi dán đoạn sau.
  ```python
  import hashlib
  from pathlib import Path

  goc = Path("data/raw")
  for tep in sorted(goc.glob("*/*")):
      if tep.suffix in {".txt", ".csv"}:
          with open(tep, "rb") as f:
              ma = hashlib.file_digest(f, "sha256").hexdigest()
          print(f"  {tep.relative_to(goc).as_posix()}: {ma}")
  ```
- Nếu thay dữ liệu thô, chạy lại đoạn trên và cập nhật mục `sha256` trong `cau_hinh.yaml`.

## 4. Danh sách tệp

| Tệp (trong `data/raw/`) | Nguồn | Dung lượng (byte) | SHA-256 | Trong kho |
|---|---|---|---|---|
| `openfootball/bundesliga_2016-17.txt` | [deutschland/c34532a/2016-17/1-bundesliga.txt](https://raw.githubusercontent.com/openfootball/deutschland/c34532ab6950aa0089ef1c736ffdb8c818c3356f/2016-17/1-bundesliga.txt) | 24.456 | `a4acd95dd4b4b0215ef99faee8bdd36f3bcb05fe6ec43678ae35272760781fa9` | có |
| `openfootball/bundesliga_2017-18.txt` | [deutschland/c34532a/2017-18/1-bundesliga.txt](https://raw.githubusercontent.com/openfootball/deutschland/c34532ab6950aa0089ef1c736ffdb8c818c3356f/2017-18/1-bundesliga.txt) | 24.529 | `51ef8420dbd5c6016ce06c5a4d885a379317c20b2bbf0de78481933b6beb52cb` | có |
| `openfootball/bundesliga_2018-19.txt` | [deutschland/c34532a/2018-19/1-bundesliga.txt](https://raw.githubusercontent.com/openfootball/deutschland/c34532ab6950aa0089ef1c736ffdb8c818c3356f/2018-19/1-bundesliga.txt) | 24.595 | `f5f9cd985326672bf99042341f7bd6b18476d4877ee5fb825d3e7726ed828087` | có |
| `openfootball/bundesliga_2019-20.txt` | [deutschland/c34532a/2019-20/1-bundesliga.txt](https://raw.githubusercontent.com/openfootball/deutschland/c34532ab6950aa0089ef1c736ffdb8c818c3356f/2019-20/1-bundesliga.txt) | 24.628 | `48cd18364e37b2873ae398fc32b55cc81bd29524c64b925cc1d29532683d5930` | có |
| `openfootball/bundesliga_2020-21.txt` | [deutschland/c34532a/2020-21/1-bundesliga.txt](https://raw.githubusercontent.com/openfootball/deutschland/c34532ab6950aa0089ef1c736ffdb8c818c3356f/2020-21/1-bundesliga.txt) | 21.113 | `365832ec60bd8978365a3217a49783b3a512b171ee0abf27e377560ece388997` | có |
| `openfootball/bundesliga_2021-22.txt` | [deutschland/c34532a/2021-22/1-bundesliga.txt](https://raw.githubusercontent.com/openfootball/deutschland/c34532ab6950aa0089ef1c736ffdb8c818c3356f/2021-22/1-bundesliga.txt) | 21.304 | `46032813d658fb2003281e1e2d05cfb68716c1d7c79aca009f2758b49243887c` | có |
| `openfootball/bundesliga_2022-23.txt` | [deutschland/c34532a/2022-23/1-bundesliga.txt](https://raw.githubusercontent.com/openfootball/deutschland/c34532ab6950aa0089ef1c736ffdb8c818c3356f/2022-23/1-bundesliga.txt) | 20.964 | `69af1fbc06a5cde9a203fe70e142f627f9ac36ef7e03768d52d11acb2145b737` | có |
| `openfootball/bundesliga_2023-24.txt` | [deutschland/c34532a/2023-24/1-bundesliga.txt](https://raw.githubusercontent.com/openfootball/deutschland/c34532ab6950aa0089ef1c736ffdb8c818c3356f/2023-24/1-bundesliga.txt) | 21.263 | `77093efd6edf1090b9638f266e970236a7cc3f7ea5864f4cd8785bbbe4e91e64` | có |
| `openfootball/bundesliga_2024-25.txt` | [deutschland/c34532a/2024-25/1-bundesliga.txt](https://raw.githubusercontent.com/openfootball/deutschland/c34532ab6950aa0089ef1c736ffdb8c818c3356f/2024-25/1-bundesliga.txt) | 24.497 | `ec0f75ef3eb01eee6f2176998a05fbfce35cf6a5a82203fce676c7024b84bd3d` | có |
| `openfootball/bundesliga_2025-26.txt` | [deutschland/c34532a/2025-26/1-bundesliga.txt](https://raw.githubusercontent.com/openfootball/deutschland/c34532ab6950aa0089ef1c736ffdb8c818c3356f/2025-26/1-bundesliga.txt) | 45.729 | `c1858a191c8dddf7cc04014c29c63f401b400af0be4d20329d85af893a6b7e56` | có |
| `openfootball/la_liga_2016-17.txt` | [espana/2a585f7/2016-17/1-liga.txt](https://raw.githubusercontent.com/openfootball/espana/2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd/2016-17/1-liga.txt) | 30.619 | `454baaf709f5a77775c1e168c62d31f6940054e4727d63669d6b4dcb65ac2d50` | có |
| `openfootball/la_liga_2017-18.txt` | [espana/2a585f7/2017-18/1-liga.txt](https://raw.githubusercontent.com/openfootball/espana/2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd/2017-18/1-liga.txt) | 30.587 | `a03549e0390eb28ccd649f3d14d4bdc193c798c1df0c93a7db3a251f194a9b44` | có |
| `openfootball/la_liga_2018-19.txt` | [espana/2a585f7/2018-19/1-liga.txt](https://raw.githubusercontent.com/openfootball/espana/2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd/2018-19/1-liga.txt) | 30.384 | `01121b41832cdd3349771de9e2bfc8c656b35961555f1198254f0648253a14fc` | có |
| `openfootball/la_liga_2019-20.txt` | [espana/2a585f7/2019-20/1-liga.txt](https://raw.githubusercontent.com/openfootball/espana/2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd/2019-20/1-liga.txt) | 30.180 | `0923ab019bf02832b5922780c396c08d1fd0c9cc6bf104174b7250f3927a759a` | có |
| `openfootball/la_liga_2020-21.txt` | [espana/2a585f7/2020-21/1-liga.txt](https://raw.githubusercontent.com/openfootball/espana/2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd/2020-21/1-liga.txt) | 25.515 | `1e1aab72bce76ade31c5b1359eac26b00d0d51bb6342585c96e1b5ad3f7b9bb9` | có |
| `openfootball/la_liga_2021-22.txt` | [espana/2a585f7/2021-22/1-liga.txt](https://raw.githubusercontent.com/openfootball/espana/2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd/2021-22/1-liga.txt) | 25.983 | `bf303f9b6800ad3600693f46e657c61908e1d717669aecfd0906a3aa4210122b` | có |
| `openfootball/la_liga_2022-23.txt` | [espana/2a585f7/2022-23/1-liga.txt](https://raw.githubusercontent.com/openfootball/espana/2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd/2022-23/1-liga.txt) | 25.973 | `96f29c344e6d257f20b673c004ff5b279332336b7ad4fac3dc68549151a67480` | có |
| `openfootball/la_liga_2023-24.txt` | [espana/2a585f7/2023-24/1-liga.txt](https://raw.githubusercontent.com/openfootball/espana/2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd/2023-24/1-liga.txt) | 25.830 | `d76af43f3d344065510393ad175927e8054c255953ab1de86dbfe50d929e3d50` | có |
| `openfootball/la_liga_2024-25.txt` | [espana/2a585f7/2024-25/1-liga.txt](https://raw.githubusercontent.com/openfootball/espana/2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd/2024-25/1-liga.txt) | 30.996 | `4d882637dbcab8c99ff87dc16b7033acbaaeaa6ae91cc304cf19e0395852665f` | có |
| `openfootball/la_liga_2025-26.txt` | [espana/2a585f7/2025-26/1-liga.txt](https://raw.githubusercontent.com/openfootball/espana/2a585f770010c88d2bd9875f7ab9ecbcf8a9d5dd/2025-26/1-liga.txt) | 50.394 | `baf2a9ae42c4c6a919eb39aa2476f1d44b9d3b18050adfc6386d36ef2a98e956` | có |
| `openfootball/ligue_1_2016-17.txt` | [europe/ad0889e/france/2016-17_fr1.txt](https://raw.githubusercontent.com/openfootball/europe/ad0889ecbffdeee33bb2681cb9c7c4e72f1b76ab/france/2016-17_fr1.txt) | 30.063 | `24642e33c7c57b16973b87aebd306eda6ec7bda53ebe1a8e9eb4445974ea4749` | có |
| `openfootball/ligue_1_2017-18.txt` | [europe/ad0889e/france/2017-18_fr1.txt](https://raw.githubusercontent.com/openfootball/europe/ad0889ecbffdeee33bb2681cb9c7c4e72f1b76ab/france/2017-18_fr1.txt) | 30.081 | `44697ffbe26524c4538e28def6597722479a26ab06f6c63dc1df83d322f5a343` | có |
| `openfootball/ligue_1_2018-19.txt` | [europe/ad0889e/france/2018-19_fr1.txt](https://raw.githubusercontent.com/openfootball/europe/ad0889ecbffdeee33bb2681cb9c7c4e72f1b76ab/france/2018-19_fr1.txt) | 30.221 | `664c8be6445cee6268ac15fd95a559ad6e232d50d47a759b54a8264db8b7d6d1` | có |
| `openfootball/ligue_1_2019-20.txt` | [europe/ad0889e/france/2019-20_fr1.txt](https://raw.githubusercontent.com/openfootball/europe/ad0889ecbffdeee33bb2681cb9c7c4e72f1b76ab/france/2019-20_fr1.txt) | 30.182 | `5cf3583441ac7510fe6fc2334e217157e19ab21a062e19569069915f3900124d` | có |
| `openfootball/ligue_1_2020-21.txt` | [europe/ad0889e/france/2020-21_fr1.txt](https://raw.githubusercontent.com/openfootball/europe/ad0889ecbffdeee33bb2681cb9c7c4e72f1b76ab/france/2020-21_fr1.txt) | 30.017 | `40f8e3575843933c43d7e6941ae6543475900917878b437d5105b6602926dd73` | có |
| `openfootball/ligue_1_2021-22.txt` | [europe/ad0889e/france/2021-22_fr1.txt](https://raw.githubusercontent.com/openfootball/europe/ad0889ecbffdeee33bb2681cb9c7c4e72f1b76ab/france/2021-22_fr1.txt) | 29.988 | `a534c4c765b3dfcaed072e6f2bd32513f542f2c84fb61ce44ad24c067ed7984f` | có |
| `openfootball/ligue_1_2022-23.txt` | [europe/ad0889e/france/2022-23_fr1.txt](https://raw.githubusercontent.com/openfootball/europe/ad0889ecbffdeee33bb2681cb9c7c4e72f1b76ab/france/2022-23_fr1.txt) | 29.882 | `bfb04c9b90a8aff058e7631d740f5c9c4d968025a1c14d752c6261cbfd1828aa` | có |
| `openfootball/ligue_1_2023-24.txt` | [europe/ad0889e/france/2023-24_fr1.txt](https://raw.githubusercontent.com/openfootball/europe/ad0889ecbffdeee33bb2681cb9c7c4e72f1b76ab/france/2023-24_fr1.txt) | 24.525 | `c4a6995827f65e7c1d36bdc528d5cea284684f27d1fa8f5e5c88fd7d373f8ca9` | có |
| `openfootball/ligue_1_2024-25.txt` | [europe/ad0889e/france/2024-25_fr1.txt](https://raw.githubusercontent.com/openfootball/europe/ad0889ecbffdeee33bb2681cb9c7c4e72f1b76ab/france/2024-25_fr1.txt) | 24.519 | `169b86f635d04fefb786cf8e644e57d21bbd5c1dcc36ca1f1469560c699af19b` | có |
| `openfootball/ligue_1_2025-26.txt` | [europe/ad0889e/france/2025-26_fr1.txt](https://raw.githubusercontent.com/openfootball/europe/ad0889ecbffdeee33bb2681cb9c7c4e72f1b76ab/france/2025-26_fr1.txt) | 41.179 | `d173d6d5e41ca1f42c1b6b0b4b65fd7eabdd49130867c47dfd3ad2007869d347` | có |
| `openfootball/premier_league_2016-17.txt` | [england/9ee7a0c/2016-17/1-premierleague.txt](https://raw.githubusercontent.com/openfootball/england/9ee7a0c351805c99cc334478a9bf04b7d0432fec/2016-17/1-premierleague.txt) | 25.033 | `6d66020cb09c03c15abdc005e8832c83ca89697ae0dfa3b44859369fdf2883af` | có |
| `openfootball/premier_league_2017-18.txt` | [england/9ee7a0c/2017-18/1-premierleague.txt](https://raw.githubusercontent.com/openfootball/england/9ee7a0c351805c99cc334478a9bf04b7d0432fec/2017-18/1-premierleague.txt) | 25.299 | `c20171e80a6dd35d1177c11166a7be402daa58bfa3fd5689f76e2705ecfb74b7` | có |
| `openfootball/premier_league_2018-19.txt` | [england/9ee7a0c/2018-19/1-premierleague.txt](https://raw.githubusercontent.com/openfootball/england/9ee7a0c351805c99cc334478a9bf04b7d0432fec/2018-19/1-premierleague.txt) | 25.485 | `58db3b0250ae01086f0f1df7a38e1315fc933423da53de94fdd36c7b977ca877` | có |
| `openfootball/premier_league_2019-20.txt` | [england/9ee7a0c/2019-20/1-premierleague.txt](https://raw.githubusercontent.com/openfootball/england/9ee7a0c351805c99cc334478a9bf04b7d0432fec/2019-20/1-premierleague.txt) | 25.416 | `fdc8300c09e0700faa0c517ff408bc630b8b6a77b6f1aa68e5858f9adae6f72d` | có |
| `openfootball/premier_league_2020-21.txt` | [england/9ee7a0c/2020-21/1-premierleague.txt](https://raw.githubusercontent.com/openfootball/england/9ee7a0c351805c99cc334478a9bf04b7d0432fec/2020-21/1-premierleague.txt) | 27.068 | `2123fa19c676d0194c69380dceb61f9413bfe6b89eb6c538cd269d8d856ba255` | có |
| `openfootball/premier_league_2021-22.txt` | [england/6e4993e/2021-22/1-premierleague.txt](https://raw.githubusercontent.com/openfootball/england/6e4993ec11ef5f5951ad0d6406f2c98eafa57c34/2021-22/1-premierleague.txt) | 26.953 | `592df232fbc7c2f36ec3e643eef608f77fcbf7d8da0706c94c99248d60b932b3` | có |
| `openfootball/premier_league_2022-23.txt` | [england/6e4993e/2022-23/1-premierleague.txt](https://raw.githubusercontent.com/openfootball/england/6e4993ec11ef5f5951ad0d6406f2c98eafa57c34/2022-23/1-premierleague.txt) | 26.495 | `c85a2f8ac64975435b8359eb923eaa09e48f33d47672c8b32d2c6e99a8cec5f0` | có |
| `openfootball/premier_league_2023-24.txt` | [england/6e4993e/2023-24/1-premierleague.txt](https://raw.githubusercontent.com/openfootball/england/6e4993ec11ef5f5951ad0d6406f2c98eafa57c34/2023-24/1-premierleague.txt) | 26.357 | `0bfb4a7fffe0b1bf7318955686eafeb28fc9676346ae433259e7409d69551450` | có |
| `openfootball/premier_league_2024-25.txt` | [england/6e4993e/2024-25/1-premierleague.txt](https://raw.githubusercontent.com/openfootball/england/6e4993ec11ef5f5951ad0d6406f2c98eafa57c34/2024-25/1-premierleague.txt) | 30.316 | `e39716b01af0c8654a9fae7b5555e6b02f506ea05239e0d0eef41936ba80e1e3` | có |
| `openfootball/premier_league_2025-26.txt` | [england/6e4993e/2025-26/1-premierleague.txt](https://raw.githubusercontent.com/openfootball/england/6e4993ec11ef5f5951ad0d6406f2c98eafa57c34/2025-26/1-premierleague.txt) | 51.782 | `38c1de56c9e9b6662c7efc1420b7e1fe00dddbb502fe72d8f759e773ba3c093b` | có |
| `openfootball/serie_a_2016-17.txt` | [italy/a2397b0/2016-17/1-seriea.txt](https://raw.githubusercontent.com/openfootball/italy/a2397b0ffd9cbbb609c77950f9e496de28f4db99/2016-17/1-seriea.txt) | 29.943 | `509165bf94ccb39223d0565815147bedab330aefc979edc9fab68d06372962ba` | có |
| `openfootball/serie_a_2017-18.txt` | [italy/a2397b0/2017-18/1-seriea.txt](https://raw.githubusercontent.com/openfootball/italy/a2397b0ffd9cbbb609c77950f9e496de28f4db99/2017-18/1-seriea.txt) | 29.791 | `d408017a68e299966d0735f4c9329fedf9861c7b22044fb8965b37b0127f2704` | có |
| `openfootball/serie_a_2018-19.txt` | [italy/a2397b0/2018-19/1-seriea.txt](https://raw.githubusercontent.com/openfootball/italy/a2397b0ffd9cbbb609c77950f9e496de28f4db99/2018-19/1-seriea.txt) | 30.015 | `e46a64bdb7e0853250b2a5a4f8db049440d43ad870bca8cb08af4f90ab3add0c` | có |
| `openfootball/serie_a_2019-20.txt` | [italy/a2397b0/2019-20/1-seriea.txt](https://raw.githubusercontent.com/openfootball/italy/a2397b0ffd9cbbb609c77950f9e496de28f4db99/2019-20/1-seriea.txt) | 30.109 | `79e02e24b4e940440163262947035e8d5ba26b81ce11fac121d4af3e42978a31` | có |
| `openfootball/serie_a_2020-21.txt` | [italy/a2397b0/2020-21/1-seriea.txt](https://raw.githubusercontent.com/openfootball/italy/a2397b0ffd9cbbb609c77950f9e496de28f4db99/2020-21/1-seriea.txt) | 25.035 | `7159a81e510786917059af31d607883edcee537a3549a839259b6da265635205` | có |
| `openfootball/serie_a_2021-22.txt` | [italy/a2397b0/2021-22/1-seriea.txt](https://raw.githubusercontent.com/openfootball/italy/a2397b0ffd9cbbb609c77950f9e496de28f4db99/2021-22/1-seriea.txt) | 24.905 | `5102980f4c6b04189c57358da2243c8d8f2d0f27f53581c45363c7879d28c1ef` | có |
| `openfootball/serie_a_2022-23.txt` | [italy/a2397b0/2022-23/1-seriea.txt](https://raw.githubusercontent.com/openfootball/italy/a2397b0ffd9cbbb609c77950f9e496de28f4db99/2022-23/1-seriea.txt) | 24.791 | `a62e782eeff447946ad0f9c48ed4f32eafb240f5a0a96b6fec03df67a84529d5` | có |
| `openfootball/serie_a_2023-24.txt` | [italy/a2397b0/2023-24/1-seriea.txt](https://raw.githubusercontent.com/openfootball/italy/a2397b0ffd9cbbb609c77950f9e496de28f4db99/2023-24/1-seriea.txt) | 25.022 | `c638a06f138285d65ce9ba8ac5cc1e89a32caa1912e68811ea9e592d61485227` | có |
| `openfootball/serie_a_2024-25.txt` | [italy/a2397b0/2024-25/1-seriea.txt](https://raw.githubusercontent.com/openfootball/italy/a2397b0ffd9cbbb609c77950f9e496de28f4db99/2024-25/1-seriea.txt) | 30.442 | `e8eaa0bfed869b661ee86df792c0d53b336ca4c9f2a9c27306fb6b4897b0fc0e` | có |
| `openfootball/serie_a_2025-26.txt` | [italy/a2397b0/2025-26/1-seriea.txt](https://raw.githubusercontent.com/openfootball/italy/a2397b0ffd9cbbb609c77950f9e496de28f4db99/2025-26/1-seriea.txt) | 46.098 | `a746c3bb7c1c3a90fa54c50d52b7dd3b5ad5f5c440ebcadb044bbc8554c93a82` | có |
| `transfermarkt/appearances.csv` | Kaggle `davidcariboo/player-scores`, Version 679 | 198.398.405 | `c4ba5327f9005e4a9914c0f78c3b07132ef2cf1a4babda379bbf54ffd207ebec` | có, qua Git LFS |
| `transfermarkt/player_valuations.csv` | Kaggle `davidcariboo/player-scores`, Version 679 | 39.647.280 | `9caf4ff707905f71463a04253c5ac640b3ff9575e07912fd7c50365697efa47d` | có |
