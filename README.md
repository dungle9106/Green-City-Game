# 🌿 GREEN CITY – Nhóm 10

**Game 7: Game mô phỏng thành phố xanh với tài nguyên và chỉ số bền vững**
Thể loại: City builder + quản lý tài nguyên theo lượt/thời gian thực (lấy cảm hứng từ *Green City*).

![Màn chơi](docs/screenshots/03_choi.png)

## 1. Cài đặt & chạy

```bash
pip install pygame-ce          # hoặc: pip install pygame
python main.py
```

| Việc cần làm | Lệnh |
|---|---|
| Chơi game | `python main.py` |
| Demo Task 1 – chạy 5 lượt liên tiếp (in chỉ số ra terminal) | `python tools/simulate.py --demo 5` |
| Demo Task 4 – mô phỏng hàng trăm ván, so sánh trước/sau khi chỉnh | `python tools/simulate.py --runs 8 --compare data/balance_before.json data/balance.json` |
| Chạy kiểm thử tự động (107 bài, ~33 giây, không cần cài thêm) | `python tests/run_all.py` (hoặc `python -m pytest tests` nếu đã cài pytest) |
| Kiểm tra mã: tên chưa định nghĩa, import thừa, lỗi cú pháp | `python tools/check_code.py` |
| Đo độ phủ kiểm thử (Python 3.12+, không cần cài gói) | `python tools/coverage_lite.py` (thêm `--missing city` để xem dòng chưa chạy) |
| Đo độ phủ bản dịch tiếng Anh | `python tools/i18n_audit.py` |
| Độ khó khi người chơi đã mua nâng cấp sao | `python tools/simulate.py --perks --runs 3` |
| So sánh bot giỏi với bot chuyên gia (dùng cả nội dung mới) | `python tools/simulate.py --expert --runs 4` |
| Chạy server leaderboard (FastAPI) | `pip install -r server/requirements.txt` rồi `uvicorn server.app:app --port 8000` |
| Server dự phòng (không cần cài gì) | `python -m server.dev_server` (thêm `--host 0.0.0.0 --port 9000` nếu cần) |
| Build bản web (WebAssembly) | `pip install pygbag` rồi `pygbag .` → mở http://localhost:8000 |

Game tự gửi kết quả lên server bảng xếp hạng (đang dùng `https://greencity-api-3kao.onrender.com`) mà không làm khựng game. Server chạy gói miễn phí nên sẽ ngủ khi rảnh, lần gọi đầu có thể mất gần một phút. Đổi địa chỉ bằng `"api_url"` trong `data/online.json` hoặc biến môi trường `GREENCITY_API` (biến môi trường được ưu tiên). Xem mục 7 để đưa server lên mạng. Không có server thì game vẫn chơi bình thường, lưu tiến độ vào `save_data.json` (trên web: `localStorage`).

## 2. Cách chơi

- Bạn là **thị trưởng**. Mỗi **lượt = 7 giây** (tạm dừng / x1 / x2 / x4, hoặc bấm **Lượt tiếp**). Đổi độ dài lượt ở `turn_seconds` trong `data/balance.json`.
- Chọn nhóm công trình bên trái (phím **1–8**) → bấm thẻ ở dưới → bấm ô đất trống để xây (có thể bấm liên tục nhiều ô); **chuột phải/ESC** để hủy.
- **Rê chuột qua** (hoặc bấm) **bong bóng $ và chiếc lá** nổi trên công trình để thu thưởng (cơ chế time-management). Không tự thu khi đang kéo bản đồ, mở bảng hay khi xem lại ván; tắt được trong Cài đặt để quay lại kiểu bấm.
- Bấm vào công trình để xem chỉ số, **nâng cấp** (Nhà riêng → Chung cư → Chung cư cao tầng, tốn tiền + lá xanh) hoặc **phá bỏ**.
- Phím tắt: `SPACE` tạm dừng • `N` lượt tiếp • `P` chính sách • `TAB` dashboard • `G` mục tiêu • `X` phá bỏ • `E` mở rộng đất • `R` nghiên cứu • `B` ngân sách, thuế & giao thương • `K`/`F12` chụp ảnh thành phố • `V` lớp bản đồ • `Z` hoàn tác • `C` bật/tắt cố vấn • `L` bật/tắt ngày đêm & mây • `WASD`/mũi tên hoặc kéo chuột phải để di chuyển bản đồ • **lăn chuột** để phóng to/thu nhỏ • `M` bật/tắt nhạc nền (nút Nhạc và Hiệu ứng ở menu chính và trong bảng Tạm dừng).
- Độ nét tự chọn theo màn hình (tối đa 2560×1440). Muốn đổi thì đặt biến môi trường `GREENCITY_SCALE`, ví dụ `1` cho máy yếu hoặc `3` cho toàn màn hình 4K.
- **Công trình nhiều ô:** thẻ xây có sơ đồ số ô (1×1, 1×2, 2×1, 2×2, khai báo ở `FOOTPRINTS` trong `game/config.py`). Mỗi khối đất rộng 2×2 nên cần sắp xếp để chừa chỗ cho công trình lớn.
- **Hạng xanh:** nhà ở, thương mại và nhà máy có 2 bậc nâng riêng từng tòa (tiền + lá xanh), giảm CO₂, rác, điện và tăng điểm lá (mục `eco_upgrade` trong `data/balance.json`).
- **Bản vẽ trong màn:** đầu màn chỉ có vài loại công trình, các loại khác mở khi dân số đạt mốc (mục `blueprints`; `blueprint_phase` giảm mốc ở các giai đoạn sau).
- Màn chọn level: nhấn **U** để mở khóa tất cả 48 màn (dùng khi demo/thuyết trình).
- **Vùng đất:** mỗi 4 màn là một vùng mới (đồng bằng, ven biển, rừng ngập mặn, cao nguyên, thung lũng, khô hạn), mỗi vùng có đặc tính riêng về điện, CO₂, rác hoặc chi phí (mục `lands` trong `data/balance.json`).
- **Sao mở vùng đất:** màn đầu của mỗi vùng cần đủ tổng số sao (5 sao cho mỗi vùng đã qua, chỉnh ở `region_stars`). Sao đã tiêu vào nâng cấp vẫn được tính.
- **Nâng cấp công trình thương mại:** văn phòng và TT thương mại có 2 bậc nâng cấp bằng tiền. Bảng thông tin công trình hiện lãi thêm và số lượt hoàn vốn.
- **Độ bền công trình:** nhà ở, thương mại, công nghiệp mất 2% độ bền mỗi lượt (trạm rác, xưởng 1,5%). Dưới 40% là **xuống cấp** (dấu ! cam, thu nhập -40%); về 0% là **hỏng hẳn** (dấu ! đỏ, không còn hoạt động, không nâng cấp được) – phải phá dỡ và xây công trình mới. Nâng cấp sẽ cải tạo, đưa độ bền về 100%. Chỉnh ở mục `wear` trong `data/balance.json`.
- **Thu liên hoàn:** thu bong bóng liên tiếp trong 2 giây, mỗi bong bóng sau được thêm 10%, tối đa +50%.
- **Nguyên vật liệu (ô gạch trên HUD):** xây và nâng cấp tốn tiền **và** vật liệu. Mỗi lượt có sẵn +2 vật liệu; **Xưởng vật liệu** (+8/lượt) và **Trạm xử lý rác** (+4/lượt, rác tái chế) sản xuất thêm khi đủ điện. Vật liệu đầu màn: 30 / 80 / 160 theo giai đoạn (`start_mat`, `mat`, `mat_prod` trong `data/balance.json`).
- **Cửa hàng:** công trình thương mại 1×1 rẻ (mở từ màn 2), nâng cấp thành Cửa hàng tiện lợi → Siêu thị mini.
- **Sao màn chơi trên HUD:** ô ★ x/3 là số sao dự kiến nếu hoàn thành ngay lúc này; bảng *Mục tiêu* ghi điều kiện ★2 (xong trước lượt N) và ★3 (điểm lá ≥ N).
- **Nhiệm vụ:** ngoài dân số, ngân sách, AQI, điện…, có thêm *Xây ≥ N căn nhà* (màn 1–8) và *Thu nhập ≥ X xu/lượt* (màn 5, 8, 11, các màn lẻ giai đoạn 2, các màn chẵn giai đoạn 3). Mỗi màn còn có **1 nhiệm vụ đặc trưng (◆)** không trùng với màn khác trong cùng giai đoạn: thu bong bóng, xây cửa hàng, rừng bảo tồn, nâng hạng xanh, trồng rừng, tích trữ vật liệu, xe buýt điện, không xây nhiệt điện than, không có nhà bỏ hoang, rác ≤ N, độ hài lòng ≥ N%… (danh sách `SIGNATURES` trong `game/levels.py`).
- **Công trình mới:** *Trường học* (Dân cư, 2×1, mở từ màn 5) tăng độ hài lòng +5% và tiền thuê nhà sát bên; *Trạm sạc xe điện* (Thương mại, màn 10) có lãi nhỏ và giảm 7% khói xe cả thành phố; *Trạm pin lưu trữ* (Năng lượng, màn 14) tăng 15% sản lượng điện gió/mặt trời. Hiệu ứng cộng dồn có trần (mục `building_caps` trong `data/balance.json`).
- **Chính sách mới:** *Hạn chế đồ nhựa* (màn 9: rác −25%, thương mại −5%), *Tiết kiệm điện giờ cao điểm* (màn 11: cầu điện −12%, hài lòng −3%), *Trợ giá điện mặt trời áp mái* (màn 20: +1,8 điện sạch cho mỗi nhà ở).
- **Hướng dẫn tương tác (màn 1):** Cô Lá chỉ từng bước bằng mũi tên: mở nhóm → chọn thẻ → bấm ô đất gợi ý, lần lượt nhà ở, cối xay gió, đường đi dạo, thu bong bóng. Chỉ hiện lần đầu (cờ `tutorial_done` trong save).
- **Cố vấn Cô Lá:** góc dưới phải nhắc khi thiếu điện, nhà sắp bị bỏ hoang, công trình xuống cấp, rác tăng, AQI cao, sắp hết giờ…; bấm vào lời nhắc để chọn công trình liên quan, phím **C** bật/tắt. Logic nằm ở `game/advisor.py` (không phụ thuộc Pygame), giao diện ở `game/coach.py`.
- **Mở rộng đất:** quanh thành phố có một vành đất hoang rộng 3 ô (cây rậm, hàng rào, biển bán đất). Bấm nút *Mở rộng đất* ở thanh trái (phím **E**) để xem giá rồi mua từng lô 3×3 kề đất đang có. Giá lô theo giai đoạn 600 / 1400 / 2400 xu, mỗi lô mua thêm đắt hơn 35% (mục `expansion` trong `data/balance.json`). Đất ban đầu giữ nguyên như bản đồ gốc nên cân bằng không đổi.
- **Ngày và đêm:** mỗi ngày dài 12 lượt và chỉ trôi khi thời gian chạy. Hoàng hôn ngả cam; ban đêm đèn đường, cửa sổ và đèn xe bật sáng. Ban ngày có bóng mây trôi, đàn chim bay khi không khí sạch (AQI < 70). Phím **L** để tắt nếu muốn.
- **Chế độ Tự do (Menu → Tự do):** chọn vùng đất, ngân sách ($30.000 hoặc không giới hạn) và bật/tắt thiên tai. Không mục tiêu, không giới hạn lượt, mở sẵn mọi công trình, chính sách và nghiên cứu; vành đất hoang rộng 6 ô để mở rộng (`sandbox_level` trong `game/levels.py`).
- **Thử thách hằng ngày (Menu → Thử thách ngày):** mỗi ngày một màn dựng từ màn 13–40, đổi vùng đất và thêm một luật đặc biệt (cấm than, chỉ năng lượng sạch, ngân sách eo hẹp, chạy đua thời gian, không mở rộng đất, mùa thiên tai). Cùng ngày thì mọi người chơi cùng màn và cùng chuỗi sự kiện. Lần đầu thắng mỗi ngày được **+2 sao** để mua nâng cấp; có đếm chuỗi ngày (`daily_level`, `storage.record_daily`).
- **Thiên tai theo vùng đất (từ màn 5):** *Lũ lụt* (ven biển, ngập mặn, thung lũng) cho chọn chi tiền đắp đê hoặc chịu thiệt hại; rừng và công viên giảm số công trình bị ngập. *Bão* (ven biển, đồng bằng, thung lũng) làm điện gió còn 50%, còn 80% nếu có trạm pin, kèm mưa trên màn hình. *Hạn hán* (khô hạn, cao nguyên) làm cây hút CO₂ kém đi, giảm điểm lá và tăng cầu điện. Thiên tai dùng bộ sinh ngẫu nhiên riêng nên các sự kiện cũ theo seed không đổi (`game/events.py`).
- **Yêu cầu của người dân:** thỉnh thoảng một ngôi nhà hiện bong bóng lời thoại: muốn cây xanh, cửa hàng, trường học, đủ điện, không khí sạch, hoặc nhà rộng hơn. Đáp ứng trong 7 lượt thì được thưởng tiền và lá xanh; quá hạn thì không bị phạt (`game/citizens.py`).
- **Cây công nghệ (phím R hoặc nút bình thí nghiệm, từ màn 3):** 3 nhánh × 3 bậc (Năng lượng, Đô thị, Thiên nhiên), dùng lá xanh, mỗi lúc nghiên cứu một đề tài trong 3–4 lượt, hiệu lực trong màn đang chơi (`game/tech.py`, mục `tech` trong `balance.json`).
- **Nước:** mỗi vùng đất có sẵn nước tự nhiên tăng theo giai đoạn (24 / 40 / 56) × hệ số vùng (khô hạn ×0,6, cao nguyên ×0,85, thung lũng ×1,2, ngập mặn ×1,3). Hạn hán làm nguồn nước còn 75%. Nhà ở dùng 1,2 (tăng theo bậc nâng cấp), thương mại 0,8, nhà máy 4, dịch vụ 0,5. Thiếu nước thì độ hài lòng giảm tới 30% và tiền thuê nhà giảm tới 20%. Xây *Tháp nước* (+10, từ màn 1) hoặc *Nhà máy nước* (+35, từ màn 8) trong nhóm **Hạ tầng** (phím 7). Mục `water` trong `balance.json`.
- **Giao thông thật:** lượt đi lại = dân + 40/công trình thương mại + 60/nhà máy, so với sức chứa = 15 × số ô đường trong đất thành phố, cộng *Trạm xe buýt* (+220, từ màn 6) và *Ga tàu điện ngầm* (+900, từ màn 18). Xe buýt điện thêm 15% sức chứa, chính sách *Làn xe đạp* (từ màn 10) giảm 12% lượt đi. Trên 85% sức chứa là bắt đầu kẹt: CO₂ giao thông tăng tới 50%, dân kém vui, thương mại giảm tới 20%. Trên bản đồ, xe đông và chậm lại khi kẹt; mở rộng đất cũng thêm đường. Mục `traffic` trong `balance.json`.
- **Lớp bản đồ (phím V hoặc nút ba tấm bản đồ):** lần lượt *Môi trường lân cận* (đỏ: ô nhiễm, nhà sẽ bị bỏ hoang; xanh: trong lành), *Giá đất* (hệ số tiền thuê nếu xây nhà ở ô đó), *Phủ sóng xe buýt & tàu điện* (nhà ở chưa có trạm tô cam), *Tình trạng công trình* (tốt, xuống cấp, bỏ hoang, dân đang yêu cầu), *Dịch vụ công* (nhà ở đủ / thiếu cứu hỏa, an ninh, y tế; vùng phủ của trạm) và *Tiếng ồn*. Có bảng chú thích; rê chuột lên ô để xem giá trị (`game/overlays.py`).
- **Hoàn tác (phím Z hoặc nút mũi tên vòng):** hủy lần xây, nâng cấp, nâng hạng xanh hoặc mua đất gần nhất và hoàn lại toàn bộ chi phí. Chỉ dùng trong lượt đang chơi, và không hoàn tác được nếu hành động đó đã giúp nhận thưởng từ người dân (`City.undo`).
- **Xem trước tác động:** khi đặt công trình và trỏ vào một ô trống, bảng gợi ý tính thử *Nếu xây ở đây*: sức chứa dân, thu nhập/lượt, điểm lá, điện dư, nước dư, kẹt xe, độ hài lòng, CO₂, rác, và cảnh báo nếu nhà lân cận sẽ bị bỏ hoang. Xanh là tốt, đỏ là xấu (`City.preview`).
- **Lưu giữa màn:** game tự lưu sau mỗi lượt, khi về menu và khi đóng cửa sổ (một ô lưu trong hồ sơ, `game/savegame.py`). Menu chính hiện nút **Tiếp tục** cùng tên màn và lượt đang dở; ván tiếp tục y hệt lúc thoát (kể cả sự kiện ngẫu nhiên) và bắt đầu ở trạng thái tạm dừng. Áp dụng cho cả Tự do, Thử thách ngày và màn trùm. Bắt đầu một ván khác sẽ ghi đè ô lưu.
- **Thử thách trùm (Chọn màn → Thử thách trùm):** 6 màn "cứu thành phố", mỗi vùng đất một màn: *Thị trấn khói than*, *Cảng biển sau bão*, *Rừng đước bị tàn phá*, *Đô thị dốc kẹt xe*, *Thung lũng sương khói*, *Thành phố khát nước*. Mỗi màn khởi đầu bằng một thành phố đang khủng hoảng, có cốt truyện và mục tiêu riêng; mở khi đạt 10 / 25 / 40 / 60 / 80 / 100 sao. Thắng lần đầu được **+3 sao** để mua nâng cấp (`BOSSES` trong `game/levels.py`).
- **Nâng cấp sao mới:** *Quy hoạch đất đai* (đất rẻ hơn tới 15%), *Tiết kiệm nước* (cầu nước −12%), *Đèn giao thông thông minh* (sức chứa đường +12%), *Viện nghiên cứu* (nghiên cứu rẻ hơn tới 22%). Tổng cộng 16 nâng cấp.
- **Cài đặt (Menu → Cài đặt, hoặc Menu trong màn → Cài đặt):** ngôn ngữ, bật/tắt và âm lượng nhạc nền, hiệu ứng, cố vấn Cô Lá, ngày/đêm & mây, chế độ màu cho người mù màu, độ nét màn hình (Tự động / 1x / 1.5x / 2x, áp dụng lần mở sau; biến `GREENCITY_SCALE` vẫn được ưu tiên), xem lại hướng dẫn màn 1. Tất cả được lưu trong hồ sơ.
- **Chế độ mù màu (đỏ–lục):** màu xanh lá báo "tốt" đổi sang xanh dương, đỏ báo "xấu" đổi sang cam, áp dụng cho chữ, thanh chỉ số và lớp bản đồ (`game/access.py`).
- **Cảm ứng (máy tính bảng, điện thoại qua bản web):** chạm để bấm, kéo một ngón để di chuyển bản đồ, chụm hai ngón để phóng to/thu nhỏ, giữ lâu để hủy (như chuột phải). Khi đang xây có nút **✕ Hủy** cạnh thẻ công trình; khi phá bỏ hoặc mua đất có nút **✕ Thoát** (`TouchInput` trong `game/app.py`).
- **English:** chọn trong Cài đặt. Bản dịch gắn vào chỗ vẽ chữ chung (`game/i18n.py`: bảng câu cố định + mẫu regex cho câu có số), phủ toàn bộ giao diện, lời khuyên của Cô Lá, thông báo nổi, cốt truyện và mẩu "Bạn có biết?" của kịch bản, suy nghĩ của hộ dân. `python tools/i18n_audit.py` cho bot chơi qua mọi chế độ bằng tiếng Anh và đếm câu còn tiếng Việt: hiện là 0/2129 câu (trước phần hoàn thiện là 31%). Câu dài được dịch một lần rồi mới ngắt dòng.
- **17 công trình bộ mở rộng** (mỗi loại là lựa chọn thay thế có đánh đổi riêng, không mạnh hơn hẳn công trình cũ; màn mở khóa trong ngoặc):
  - *Dân cư:* Nhà phố (màn 3, đông dân hơn nhà riêng nhưng kém xanh, không nâng cấp), Thư viện (7, dân vui +3%, tăng tiền thuê nhà sát bên), Khu nhà sinh thái 2×2 (21, 90 dân, điểm lá +8).
  - *Thương mại:* Chợ nông sản 2×1 (8, công trình xanh, ít cần khách), Khách sạn 1×2 (15, lãi cao nhưng cần đông khách).
  - *Sinh thái:* Vườn cộng đồng (2, rẻ), Đài phun nước (9, tiền thuê +15% quanh nó), Hồ điều hòa 2×2 (11, thêm 6 nước, lọc nước bẩn, giảm ồn).
  - *Năng lượng:* Thủy điện nhỏ 2×1 (14, 30 điện sạch; thung lũng +25%, cao nguyên +20%, rừng ngập mặn −10%, khô hạn −40%), Điện sinh khối 2×1 (16, điện tái tạo kèm xử lý 14 rác nhưng có thải CO₂).
  - *Công nghiệp:* Xưởng dệt may 2×1 (13, ô nhiễm vừa, cần nhiều công nhân), Khu công nghệ cao 2×2 (24, lãi cao, ít ô nhiễm, rất đắt, tốn điện).
  - *Vật liệu & rác:* Trạm ủ phân hữu cơ (4, rẻ, xử lý 10 rác), Lò đốt rác phát điện 2×1 (17, xử lý 40 rác và cho 8 điện nhưng thải CO₂, tính là điện hóa thạch).
  - *Hạ tầng:* Bể chứa nước mưa (2, +4 nước), Trạm xe đạp công cộng (6, chở 90 lượt, phủ bán kính 1 trên lớp bản đồ).
  - *Dịch vụ công:* Trạm y tế (9, phủ sóng y tế bán kính 2, rẻ hơn bệnh viện; mục `alt` của dịch vụ y tế).
- **Đồ họa (vẽ hoàn toàn bằng code):** vào màn là nhìn gần (zoom 1,3; lăn chuột có 6 mức từ 0,6 tới 2,0, kéo tới được mọi góc bản đồ). Mỗi khu đất 2×2 là một bệ cỏ có viền đá, vệt cắt cỏ và khóm hoa; đường phố có lòng đường hẹp, vỉa hè lát gạch và dải cỏ hai bên, vạch qua đường ở một nửa số giao lộ. Công trình có viền tối mảnh kiểu tranh hoạt hình cho nổi khối. Vùng ven biển có kè đá, cầu tàu gỗ với thuyền neo và thuyền buồm chạy ngoài khơi. Giao diện sáng, nút bấm bóng bẩy (chuyển sắc, vệt sáng, bóng đổ), ô chỉ số lõm màu sáng, đồng hồ vành bạc. Phong cách city builder casual nói chung, không dùng hình ảnh của game khác.
- **Bốn mùa (chỉ là hình ảnh):** mỗi mùa 24 lượt, mỗi màn bắt đầu ở một mùa khác nhau. *Xuân*: cây trổ hoa hồng, cánh hoa bay; *Hạ*: như thường; *Thu*: lá vàng cam, lá rơi; *Đông*: cây xám, cỏ nhạt, trời se lạnh. Có thông báo khi chuyển mùa và biểu tượng mùa cạnh đồng hồ.
- **Thời tiết:** mưa nhẹ ngẫu nhiên (vùng ven biển, ngập mặn và mùa hạ mưa nhiều hơn, khô hạn và mùa đông ít mưa), có vệt mưa và gợn nước. Khi AQI cao, khói bụi là các mảng sương nâu trôi chậm. Tắt mùa & thời tiết trong Cài đặt.
- **Âm thanh môi trường (tổng hợp bằng code):** chim hót ban ngày khi không khí sạch và có cây xanh, dế kêu ban đêm, sóng biển ở vùng có biển, tiếng mưa, tiếng xe cộ tăng theo dân số và mức kẹt xe. Âm lượng theo thanh *Hiệu ứng* trong Cài đặt (`audio.ambient`).
- **Thành tựu:** thêm 10 thành tựu mới (nghiên cứu, yêu cầu của dân, đắp đê, mua đất, thử thách ngày, hạ trùm, hạ cả 6 trùm, tàu điện không kẹt xe, nước sạch mọi nhà, nhà đầu tư), cộng 3 thành tựu xã hội (*Thành phố an toàn*, *Ai cũng có việc*, *Xuất khẩu điện sạch*), tổng cộng 38.
- **Thời lượng màn chơi dài hơn:** mỗi lượt 7 giây (trước là 5), số lượt mỗi màn tăng 25%: giai đoạn 1 có 40–50 lượt, giai đoạn 2 có 55–68 lượt, giai đoạn 3 có 68–85 lượt, màn trùm 48–80 lượt (`turns` trong `level_tuning`, `BOSSES` trong `game/levels.py`). Mục tiêu dân số và ngân sách của giai đoạn 3 được nâng lên tương ứng.
- **Dịch vụ công (nhóm thứ 8, phím 8):** *Trạm cứu hỏa* (1×1, mở từ màn 4, bán kính 3), *Đồn công an* (1×1, màn 7, bán kính 3), *Bệnh viện* (2×1, màn 10, bán kính 5). Khi đặt sẽ thấy vùng phủ sáng trên bản đồ. Mỗi dịch vụ chỉ bắt đầu cần khi dân số vượt ngưỡng (cứu hỏa 100, an ninh 260, y tế 340) và cần nhiều dần tới khi dân gấp đôi ngưỡng. Thiếu y tế làm dân kém vui tới 7%, thiếu an ninh kém vui tới 4,5% và cửa hàng ngoài vùng phủ bị trộm (thu nhập giảm tới 10%). **Cháy nổ:** mỗi lượt công trình có thể bốc cháy (mất 30% độ bền); trong vùng phủ của trạm cứu hỏa thì hiếm hơn và thiệt hại chỉ khoảng một phần ba; hạn hán làm cháy gấp đôi. Cháy dùng bộ sinh ngẫu nhiên riêng nên chuỗi sự kiện cũ theo seed không đổi (mục `services` trong `balance.json`, logic ở `game/society.py`).
- **Thuế & ngân sách (phím B hoặc nút Thuế):** chỉnh thuế nhà ở, thương mại, công nghiệp từ 0% đến 20% (mặc định 10%, đúng bằng cân bằng cũ). Mỗi 1% thuế thêm 3,5% thu nhập của nhóm đó nhưng dân kém vui (nhà ở −1%, thương mại −0,4%, công nghiệp −0,3%). Bảng còn hiện **thu chi mỗi lượt** theo từng nguồn: tiền thuê, thương mại, công nghiệp, thuế carbon, giao thương, phí duy trì (mục `taxes`).
- **Việc làm:** mỗi công trình tạo một số chỗ làm (văn phòng 35, TT thương mại 110, nhà máy hóa chất 70, bệnh viện 45…, mục `jobs` của từng công trình). Một nửa dân số là người lao động, 40% trong số đó tự làm nghề tự do. Khi dân trên 150, thất nghiệp quá 15% làm dân kém vui. Ngược lại, khi chỗ làm nhiều hơn người lao động (cộng người từ vùng khác đến làm: 20 / 60 / 120 theo giai đoạn), thương mại và công nghiệp thu ít đi tới 30%.
- **Tiếng ồn:** nhà máy hóa chất, nhiệt điện, TT thương mại, xưởng, trạm rác, nhà máy điện gió gây ồn trong bán kính 1 ô; kẹt xe làm ồn thêm khắp nơi. Đường đi dạo, công viên và rừng làm dịu tiếng ồn. Nhà ở bị ồn thì tiền thuê giảm 4% cho mỗi mức ồn (tối đa 40%) và dân kém vui (mục `noise`).
- **Ô nhiễm nước:** nhà máy hóa chất (6), nhiệt điện than (2,5), xưởng vật liệu (0,5) làm bẩn nguồn nước sạch mỗi lượt. Thuế carbon, tạm dừng nhà máy và hạng xanh làm giảm lượng xả. Nhà máy nước lọc được 8 đơn vị, rừng lọc 1,5. Nước bẩn trừ thẳng vào nguồn cấp nước và làm dân kém vui (mục `water_pollution`).
- **Giao thương (từ màn 3, trong bảng Ngân sách):** bật bán điện dư ($3 cho mỗi đơn vị dư mỗi lượt) và nước dư ($1,5); bán 10 vật liệu lấy $50 hoặc mua 10 vật liệu với giá $120 (mục `trade`).
- **Hộ dân có tên:** bấm vào một ngôi nhà để gặp gia đình sống ở đó: tên, số người, nơi làm việc, tâm trạng, dịch vụ đang có (✓/✗) và điều họ đang bận tâm nhất (cúp điện, bệnh viện xa, ồn, thất nghiệp, thuế cao…). Mỗi ngôi nhà luôn là cùng một gia đình (`resident` trong `game/society.py`).
- **Vì sao dân không vui?** Rê chuột lên ô *Vui* trên HUD để xem từng yếu tố cộng hoặc trừ độ hài lòng. Dashboard có thêm đường *Thất nghiệp%*. Cô Lá nhắc khi thiếu dịch vụ, thất nghiệp, thiếu công nhân, nước bẩn, nhà quá ồn hoặc khi đang dư điện có thể bán.
- **Kịch bản giáo dục (Menu → Kịch bản):** 6 tình huống dựa trên vấn đề môi trường có thật ở Việt Nam: *Sài Gòn chống ngập*, *Hà Nội trời xanh*, *Miền Tây mùa hạn mặn*, *Cao nguyên giữ rừng*, *Thành phố không rác*, *Cam kết Net Zero*. Mỗi kịch bản có thành phố dựng sẵn, mục tiêu riêng và các mẩu **"Bạn có biết?"** hiện ở bảng giới thiệu và cứ 8 lượt lại hiện một mẩu trong lúc chơi. Thông tin được viết ở mức khái quát, chỉ nêu những điều đã được công bố rộng rãi; số liệu trong game là số liệu trò chơi. Mở sẵn tất cả; thắng lần đầu mỗi kịch bản được **+2 sao** (`game/scenarios.py`).
- **Hành trình Net Zero 2050:** thắng một màn (chiến dịch, trùm, thử thách ngày, kịch bản, màn tự tạo) xong có thể bấm **Chơi tiếp Net Zero ›** để tiếp tục chính thành phố đó, không còn giới hạn lượt. Mỗi 4 lượt là một năm, bắt đầu từ 2026, với 5 cột mốc: 2030 (điện tái tạo ≥ 50%, AQI ≤ 80), 2035 (tái tạo ≥ 70%, rác ≤ 30), 2040 (tái tạo ≥ 85%, AQI ≤ 60, y tế phủ ≥ 80%), 2045 (không còn nhiệt điện than, thất nghiệp ≤ 10%), 2050 (NET ZERO: điện tái tạo 100%, CO₂ thải ≤ hấp thụ). Bảng cột mốc thay chỗ bảng mục tiêu. Quá hạn vẫn chơi tiếp, cột mốc đó tính là trễ hẹn (`game/netzero.py`).
- **Hành trình ngẫu nhiên (Menu → Hành trình):** 5 chặng liên tiếp, khó dần (lấy ngẫu nhiên từ màn 4–12, 13–20, 21–28, 29–38, 39–48), vùng đất ngẫu nhiên. Trước mỗi chặng chọn 1 trong 3 lá bài: 2 lá **lợi thế** (vd. điện gió +20%, tiền đầu chặng +25%, thêm 10% số lượt…) và 1 lá **thỏa thuận** (một bất lợi đổi lấy phần thưởng lớn, vd. thiên tai gấp 2,5 nhưng +$3000). Lá bài giữ hiệu lực tới hết hành trình. Thua một chặng là kết thúc; có lưu kỷ lục; đi hết lần đầu được **+3 sao** (`game/run.py`, 20 lá bài trong `CARDS`).
- **Trình tạo màn (Menu → Tạo màn của bạn):** đặt công trình dựng sẵn ngay trên bản đồ (miễn phí, có thể nâng cấp, phá, hoàn tác), rồi mở **Thiết lập & mục tiêu** để đặt tên, chọn vùng đất, kích thước 10/12/14, ngân sách, số lượt, ngưỡng lá cho ★3, bật/tắt thiên tai và chọn 1–6 mục tiêu trong 14 loại (dân số, ngân sách, thu nhập, điểm lá, AQI, điện tái tạo, đủ điện/nước, rác, kẹt xe, thất nghiệp, y tế, rừng, không bỏ hoang). Có nút **Chơi thử**. Màn được lưu trong hồ sơ và (trên máy tính) thành file `custom_levels/<mã>.json`. **Chia sẻ:** bấm *Chép mã* để chép mã dạng `GC1:…` vào clipboard, người nhận bấm *Dán mã chia sẻ*; hoặc gửi file .json để họ chép vào thư mục `custom_levels/` (tự nạp khi mở danh sách). Dữ liệu từ mã/file được kiểm tra và giới hạn trước khi dùng. Màn tự tạo không cộng sao nâng cấp (`game/custom.py`, `game/scenes/editor.py`).
- **Bảng xếp hạng online (Menu → Xếp hạng):** 6 tab: *Màn* (1–48), *Thử thách ngày* (xem được các ngày trước), *Màn trùm*, *Kịch bản*, *Hành trình* (xếp theo điểm = số chặng qua × 100 + tổng sao) và *Tổng sao*. Mỗi người chơi chỉ hiện thành tích tốt nhất; dòng của bạn được tô vàng. Có server thì lấy dữ liệu từ server, không có thì dùng kết quả trên máy này (`profile["boards"]`). Dòng cuối màn hình cho biết đang kết nối server nào và có trực tuyến không (`game/online.py`, `game/scenes/social.py`).
- **Chia sẻ ảnh thành phố:** nút *Lưu ảnh thành phố* ở màn tổng kết, hoặc phím `K`/`F12` bất cứ lúc nào. Ảnh gồm thành phố (không có bảng điều khiển) và thẻ thông tin: tên màn, thị trưởng, dân số, điểm lá, AQI, % điện sạch, số sao và mã thách đấu ngắn (nếu đã tạo). Máy tính: lưu vào thư mục `screenshots/`; web: trình duyệt tự tải file về.
- **Thách đấu bạn bè:** nút *Mã thách đấu* ở màn tổng kết chép mã `GCC1:…` vào clipboard và (nếu có server) tạo **mã ngắn 6 ký tự**. Bạn bè vào *Xếp hạng → Chia sẻ & phát lại*, dán mã hoặc gõ mã ngắn, rồi chơi đúng màn đó với cùng bản đồ và cùng chuỗi sự kiện. Màn tổng kết so điểm với người thách đấu. Ván thách đấu không cộng sao và không gửi điểm lên bảng xếp hạng (`game/share.py`).
- **Phát lại ván:** mỗi ván chơi xong được lưu lại (8 ván gần nhất) dưới dạng nhật ký hành động. Xem lại ở nút *Xem lại ván ▶* của màn tổng kết hoặc trong *Chia sẻ & phát lại*: thành phố tự xây lại đúng từng nước đi, có tua nhanh x1–x8 và bảng nhật ký. Hết ván, game kiểm tra kết quả có trùng khớp ván gốc không. Gửi ván cho bạn bè bằng *Chép mã* (`GCR1:…`) hoặc *Mã ngắn* (cần server). Cơ chế: game chạy theo seed, nên cùng màn, cùng nâng cấp sao và cùng hành động ở cùng lượt sẽ cho ra đúng ván đó (`game/replay.py`, nhật ký ở `City.actions`, có lưu cả khi tạm dừng rồi chơi tiếp).
- **Nâng cấp thành phố:** Menu → *Nâng cấp*, dùng sao kiếm được để mua 16 nâng cấp, mỗi loại 3 bậc, có hiệu lực ở mọi màn và hoàn lại sao miễn phí (mục `perks` trong `data/balance.json`, xử lý ở `game/perks.py`). **Kỳ vọng của người dân:** ở màn chiến dịch, mỗi sao đã tiêu vào nâng cấp làm mục tiêu dân số, ngân sách và thu nhập cao thêm 0,3% (tối đa +20%, mục `expectations`); bảng giới thiệu màn ghi rõ mức tăng. Nhờ vậy nâng cấp vẫn có ích (xây nhanh hơn, dễ lấy 3 sao hơn) mà độ khó cuối game không bị phá.

## 3. Mapping 5 Task → mã nguồn

| Task | Nội dung (theo File2 & bản thiết kế) | File chính | Demo |
|---|---|---|---|
| **T1** – Vòng chơi theo lượt & kiến trúc | Game loop theo turn, lưới thành phố Pygame (isometric), API, pygbag | `main.py`, `game/city.py` (`City.step`), `game/render.py`, `game/app.py`, `server/` | `python tools/simulate.py --demo 5` – chạy 5 lượt liên tiếp |
| **T2** – Mô hình tài nguyên & chỉ số | Ngân sách, dân số, năng lượng, giao thông (CO₂), cây xanh, ô nhiễm, rác + công thức quan hệ | `game/city.py` (`recompute`), `data/balance.json` (ma trận 14 công trình) | Thanh HUD đổi ngay khi xây/nâng cấp |
| **T3** – Chính sách, tác động theo thời gian, sự kiện ngẫu nhiên | Thuế carbon, xe buýt điện, trồng rừng (hiệu ứng trễ), tạm dừng nhà máy; sự kiện có seed: khói bụi, công nghệ xanh, rò rỉ, nắng nóng, lễ hội; hiệu ứng lan tỏa (adjacency) | `game/policies.py`, `game/events.py`, `City.recompute` (aura) | Bật **thuế carbon** → sau 3 lượt AQI giảm dần |
| **T4** – Cân bằng & mục tiêu chiến dịch | File tham số, script mô phỏng hàng trăm ván, 48 màn 3 giai đoạn, 25 thành tựu, 1–3 sao | `data/balance.json`, `data/balance_before.json`, `tools/simulate.py`, `game/bots.py`, `game/levels.py`, `game/achievements.py` | `docs/balance_report.md` – bảng tỷ lệ thắng trước/sau |
| **T5** – Dashboard, báo cáo, leaderboard, deploy | Biểu đồ hậu quả quyết định, màn tổng kết, lưu tiến độ, leaderboard REST, deploy web | `game/app.py` (Dashboard, SummaryScene, Leaderboard), `game/storage.py`, `server/app.py`, `server/db.py`, `.github/workflows/deploy-web.yml` | Màn báo cáo cuối ván |

Sơ đồ cho slide (Mermaid + ảnh PNG): `docs/so_do.md`, `docs/diagrams/`.

## 4. Mô hình chỉ số (Task 2)

| Nhóm | Công trình | Tiền/lượt | Điện | CO₂ | Lá (Eco) | Rác | Lan tỏa |
|---|---|---|---|---|---|---|---|
| Dân cư | Nhà riêng → Chung cư → Cao tầng | +45 × hệ số | −2 | +0.6 | −2 | +1.5 | – |
| Thương mại | Cửa hàng / Văn phòng / TT thương mại | +42 / +130 / +420 | −2 / −5 / −12 | +0.8 / +2 / +5 | −1 / −4 / −8 | +1 / +2 / +5 | – |
| Sinh thái | Đường đi dạo / Công viên / Rừng | 0 | 0 | −1 / −4 / −14 | +4 / +12 / +34 | 0 | tiền thuê +10–20%, lá lân cận + |
| Tái tạo | Cối xay gió / Điện gió / Mặt trời | 0 | +7 / +24 / +52 | 0 | 0…+5 | 0 | – |
| Hóa thạch | Nhiệt điện than | 0 | +40 | +16 | −22 | +4 | lá lân cận −12 (r=2) |
| Công nghiệp | Nhà máy hóa chất | **+360** | −10 | +14 | −26 | +9 | lá lân cận −16 (r=2) → dân bỏ đi |
| Dịch vụ | Trạm xử lý rác | 0 | −4 | 0 | +5 | −32 | +4 vật liệu/lượt |
| Dịch vụ công | Trạm cứu hỏa / Đồn công an / Bệnh viện | phí −8 / −10 / −24 | −1 / −2 / −6 | +0.2 / +0.3 / +0.5 | 0 / 0 / +2 | +0.2 / +0.3 / +1.5 | phủ sóng r = 3 / 3 / 5 |
| Vật liệu | Xưởng vật liệu | 0 | −3 | +1 | −3 | +1 | +8 vật liệu/lượt |

Công thức chính (mỗi lượt):
- `CO₂ = CO₂ × 0.85 + phát thải − hấp thụ`, `AQI = 0.8 × CO₂`
- `Lá = Σ lá công trình + trồng rừng + sự kiện − rác/5 − (AQI−100)/2`
- `Vui = 1 + lá/400 − (AQI−100)/400 − thiếu điện×0.5 − rác/600 (+ xe buýt điện) − thiếu nước − kẹt xe − (thuế − 10%)×hệ số − thất nghiệp − thiếu y tế, an ninh − tiếng ồn − nước bẩn`
- `Dân → dân + 30% × (sức chứa × vui − dân)`
- `Vật liệu/lượt = 2 + Σ sản lượng xưởng, trạm rác × (0.5 + 0.5 × tỉ lệ đủ điện)`
- `Tiền thuê = gốc × tỉ lệ lấp đầy × hệ số lan tỏa × (0.5 + 0.5 × tỉ lệ đủ điện) × (1 + lá/1000)`
- Nhà ở/thương mại có **môi trường lân cận ≤ −20** sẽ **bị bỏ hoang** (xám, bụi, không thu tiền) – đúng cơ chế "đặt nhà máy gần khu dân cư → dân bỏ đi".

## 5. Kết quả cân bằng (Task 4)

Trích `docs/balance_report.md` (8 ván × 48 màn × 4 kiểu người chơi ảo), bộ tham số hiện tại đã có thời lượng dài hơn (7 giây/lượt, +25% số lượt), dịch vụ công, việc làm, thuế, tiếng ồn, ô nhiễm nước và giao thương:

| Giai đoạn | Giỏi (trước → sau) | Phổ thông (trước → sau) | Chỉ chạy theo tiền | Xây ngẫu nhiên |
|---|---|---|---|---|
| 1 (màn 1–12) | 27% → **100%** | 25% → **99%** | 0% | 3% |
| 2 (màn 13–28) | 30% → **88%** | 30% → **84%** | 0% | 0% |
| 3 (màn 29–48) | 18% → **81%** | 9% → **55%** | 0% | 0% |

Cột "trước" là `balance_before.json`, bộ tham số ban đầu. Bot giỏi và bot phổ thông biết xây tháp nước, nhà máy nước, trạm xe buýt, tàu điện ngầm, xây dịch vụ công ở chỗ phủ được nhiều dân nhất, thêm chỗ làm khi thất nghiệp cao và mua thêm đất khi hết chỗ. Bot không chỉnh thuế, không bán điện, không dùng nâng cấp mua bằng sao, nên người chơi thật còn nhiều công cụ để bù lại. Bot *chuyên gia* (`--expert`, dùng thêm nghiên cứu, trạm pin, làn xe đạp, trường học, đáp ứng yêu cầu của dân) thắng 100% / 83% / 95% so với 100% / 86% / 82% của bot giỏi (4 ván mỗi màn). Các cột được tạo lại bằng lệnh ở mục 1 (`--runs 8 --compare`).

**Khi người chơi đã mua nâng cấp sao** (`--perks`: bot mua nâng cấp theo `bots.perk_plan` với ~1,7 sao cho mỗi màn đã qua): trước khi chỉnh, tỷ lệ thắng tăng vọt lên 100% / 100% (giai đoạn 2) và 100% / 80% (giai đoạn 3). Đã giảm hiệu lực các nâng cấp còn khoảng một nửa và thêm *kỳ vọng của người dân*; hiện tại có nâng cấp: 98% / 75% (giai đoạn 2), 85% / 57% (giai đoạn 3), so với chưa mua nâng cấp: 88% / 83% và 82% / 53% (giỏi / phổ thông, 3 ván mỗi màn).

Độ khó tăng dần qua 3 giai đoạn; chiến lược "chỉ xây nhà máy để kiếm tiền" luôn thua vì vi phạm mục tiêu môi trường – đúng thông điệp giáo dục của game.

## 6. Cấu trúc thư mục

```
GreenCity/
├── main.py                 # điểm vào (asyncio – chạy được trên pygbag)
├── data/balance.json       # toàn bộ tham số cân bằng (sau khi chỉnh)
├── data/balance_before.json# tham số ban đầu (để so sánh)
├── game/
│   ├── city.py             # lõi mô phỏng theo lượt (không phụ thuộc Pygame)
│   ├── policies.py events.py levels.py achievements.py bots.py perks.py
│   ├── society.py          # thuế, việc làm, dịch vụ công, cháy nổ, tiếng ồn, nước bẩn, giao thương, hộ dân
│   ├── scenarios.py        # kịch bản giáo dục + "Bạn có biết?"
│   ├── netzero.py          # hành trình Net Zero 2050 (chơi tiếp sau khi thắng)
│   ├── run.py              # hành trình ngẫu nhiên: 5 chặng, lá bài
│   ├── custom.py           # màn tự tạo: bản thiết kế, mã chia sẻ, file JSON
│   ├── advisor.py coach.py # cố vấn Cô Lá + hướng dẫn tương tác màn 1
│   ├── tech.py citizens.py # cây công nghệ, yêu cầu của người dân
│   ├── overlays.py         # lớp bản đồ (môi trường, giá đất, xe buýt, tình trạng)
│   ├── savegame.py         # lưu / tiếp tục ván dở
│   ├── i18n.py access.py   # đa ngôn ngữ (English beta), chế độ mù màu
│   ├── art.py              # họa sĩ vector: khung vẽ, xe, cây, người, công trường (vẽ siêu mẫu ở độ phân giải cao)
│   ├── art_buildings.py    # vẽ 24 loại công trình (nạp qua art.py)
│   ├── render.py           # ghép khung cảnh, xe cộ, công trình, zoom; các phần tách ra:
│   ├── render_ground.py render_sky.py render_marks.py   # nền/đường • trời, thời tiết, ngày đêm • bong bóng, lớp bản đồ
│   ├── display.py gfx.py   # cửa sổ và lớp vẽ giao diện ở độ phân giải thật (bố cục theo 1280×720)
│   ├── audio.py            # hiệu ứng, nhạc nền và âm thanh môi trường tổng hợp bằng code
│   ├── ui.py               # widget: chữ, nút, biểu tượng, biểu đồ
│   ├── engine.py           # vòng lặp Game, chuyển màn hình, tự lưu, cảm ứng
│   ├── scenes/             # các màn hình: base, menus, modes (Tự do/Ngày/Trùm/Kịch bản/Hành trình), editor, social,
│   │                       #   play (+ play_hud, play_overlays), summary, settings
│   ├── app.py              # giữ tương thích: nhập lại Game và các màn hình từ engine.py, scenes/
│   ├── online.py           # gọi server bảng xếp hạng ở luồng nền (web: XMLHttpRequest)
│   ├── share.py replay.py  # mã thách đấu, ảnh chụp, clipboard; phát lại ván
│   └── storage.py          # lưu tiến độ, bảng xếp hạng trên máy
├── server/                 # FastAPI + PostgreSQL/SQLite (app.py, db.py, dev_server.py, Dockerfile); render.yaml, Procfile ở thư mục gốc
├── tests/                  # kiểm thử tự động: mô phỏng, nội dung, xã hội, chế độ chơi, online/phát lại, sự kiện/nghiên cứu/
│                           #   chính sách/nâng cấp/lưu trữ/cố vấn, nhập liệu phím-chuột, mở thử mọi màn hình
├── tools/                  # simulate.py (cân bằng), check_code.py, coverage_lite.py, i18n_audit.py
├── assets/fonts/           # DejaVu Sans (hiển thị đủ dấu tiếng Việt)
└── docs/                   # sơ đồ, ảnh chụp, báo cáo cân bằng
```

## 7. Deploy lên web

1. `pip install pygbag` → `pygbag .` (thử ở máy) → `pygbag --build .` tạo thư mục `build/web`. Trên Windows cần chạy `set PYTHONUTF8=1` trước (PowerShell: `$env:PYTHONUTF8='1'`), nếu không pygbag báo lỗi `UnicodeDecodeError` ở `main.py`.
2. Hoặc push repo lên GitHub, bật **Settings → Pages → Source: GitHub Actions**; workflow `.github/workflows/deploy-web.yml` tự build và đăng game.
3. Trên web, tiến độ lưu vào `localStorage`.

### Leaderboard online

Server là `server/app.py` (FastAPI). Dữ liệu lưu ở **PostgreSQL** nếu có biến môi trường `DATABASE_URL`, không có thì dùng SQLite (`server/greencity.db`); `/api/health` cho biết đang dùng loại nào. API v2: `POST /api/v2/scores`, `GET /api/v2/leaderboard?board=…`, `POST /api/v2/shares`, `GET /api/v2/shares/{mã}`. Bảng (`board`): `level:1–48`, `daily:YYYYMMDD`, `boss:0–5`, `scenario:<id>`, `run`. Server kiểm tra mọi dữ liệu gửi lên, giới hạn 30 lần ghi mỗi phút cho mỗi địa chỉ IP, và cho phép gọi từ trình duyệt (CORS) để bản web dùng được. Tài liệu API tự sinh ở `/docs`.

Đưa server lên mạng (chọn một cách):
- **Render + Neon:** tạo cơ sở dữ liệu PostgreSQL ở [neon.com](https://neon.com), chép chuỗi kết nối `postgresql://…`. Render → *New → Blueprint* → chọn repo (dùng `render.yaml`) → dán chuỗi đó vào `DATABASE_URL`. Không đưa chuỗi kết nối lên GitHub vì nó chứa mật khẩu. (PostgreSQL miễn phí của chính Render hết hạn sau 30 ngày.)
- **Railway:** *New Project → Deploy from GitHub repo*; Railway đọc `Procfile`. Thêm PostgreSQL và đặt biến `DATABASE_URL`, hoặc thêm một *Volume* (vd. gắn vào `/data`) và đặt `GREENCITY_DB=/data/greencity.db`.
- **Docker / máy chủ riêng:** `docker build -f server/Dockerfile -t greencity-api .` rồi `docker run -p 8000:8000 -v greencity-data:/data greencity-api`.

Sau khi có địa chỉ (vd. `https://greencity-api.onrender.com`), mở `/api/health` để kiểm tra, rồi ghi địa chỉ vào `"api_url"` trong `data/online.json` và build lại bản web (hoặc đặt biến `GREENCITY_API` khi chạy trên máy). Màn *Xếp hạng* hiện "trực tuyến" là đã kết nối được.

---
Font DejaVu Sans – giấy phép tự do (xem `assets/fonts/LICENSE-DejaVu.txt`). Toàn bộ hình ảnh trong game được vẽ bằng code, không dùng tài nguyên có bản quyền.
