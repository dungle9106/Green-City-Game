# Sơ đồ cho slide – Green City (Nhóm 10)

Các sơ đồ viết bằng Mermaid (dán vào https://mermaid.live hoặc xem ảnh PNG trong `docs/diagrams/`).

## T1 – Sơ đồ vòng lượt (game loop theo turn) & kiến trúc

```mermaid
flowchart LR
    A[Bắt đầu lượt] --> B[Người chơi quyết định<br/>xây / nâng cấp / chính sách / thuế<br/>nghiên cứu / mua đất / thu bong bóng]
    B --> C{Hết 7 giây<br/>hoặc bấm 'Lượt tiếp'}
    C --> D["City.step()"]
    D --> D1[Cộng thu nhập ròng<br/>và vật liệu]
    D1 --> D2[Cập nhật CO₂, rác]
    D2 --> D3[Dân số dịch 30%<br/>về mục tiêu]
    D3 --> D4[Công trình giảm độ bền<br/>cháy nổ, mở bản vẽ]
    D4 --> D5[Chính sách đếm trễ, sự kiện<br/>nghiên cứu, yêu cầu của dân]
    D5 --> E{Đạt mọi mục tiêu?}
    E -- Có --> W[Thắng → tính sao<br/>→ lưu tiến độ → API]
    E -- Không --> F{Hết lượt / phá sản?}
    F -- Có --> L[Thua → màn tổng kết]
    F -- Không --> A
```

```mermaid
flowchart TB
    subgraph G0["Game: Python + pygame-ce, cùng mã nguồn cho máy tính và trình duyệt"]
      main["main.py<br/>vòng lặp asyncio"]
      eng["engine.py (app.py nhập lại)<br/>lớp Game: khung hình, chuyển màn hình, cảm ứng, tự lưu"]
      sc["scenes/<br/>menus, modes, play (hud, overlays), editor, summary, social, settings"]
      nd["Nội dung chơi<br/>levels, scenarios<br/>run, custom, netzero<br/>achievements<br/>advisor, coach"]
      ht["Hiển thị, âm thanh<br/>render*, art*, overlays<br/>ui, gfx, display<br/>audio<br/>i18n, access"]
      loi["Lõi mô phỏng<br/>city.py<br/>policies, events<br/>society, tech<br/>citizens, perks"]
      luu["Lưu và kết nối<br/>storage, savegame<br/>share, replay<br/>online (luồng nền<br/>trên máy tính)"]
      cfg["config.py + data/balance.json<br/>tham số cân bằng nằm ngoài code"]
      sav["Tiến độ trên máy<br/>file JSON / localStorage"]
    end
    subgraph G1["Máy chủ xếp hạng"]
      api["server/app.py<br/>FastAPI: điểm, xếp hạng,<br/>mã chia sẻ"]
      db["server/db.py<br/>truy vấn SQL"]
      pg["PostgreSQL / SQLite<br/>chọn theo DATABASE_URL"]
    end
    web["GitHub Actions + pygbag → GitHub Pages<br/>đóng gói WebAssembly, chạy trên trình duyệt"]
    tool["tools/, tests/, game/bots.py<br/>bot mô phỏng cân bằng, kiểm thử tự động"]
    main --> eng
    eng --> sc
    sc --> nd
    sc --> ht
    sc --> loi
    sc --> luu
    ht --> loi
    luu --> loi
    nd --> cfg
    ht --> cfg
    loi --> cfg
    luu --> sav
    luu -->|REST| api
    api --> db
    db --> pg
    G0 -->|đẩy code lên nhánh main| web
    tool -->|gọi thẳng lõi| loi
```

## T2 – Sơ đồ quan hệ giữa các chỉ số

```mermaid
flowchart LR
    RES[Nhà ở] -->|+ dân| POP[Dân số]
    RES -->|− điện| EN[Năng lượng]
    RES -->|− nước| WA[Nước sạch]
    COM[Thương mại] -->|++ tiền| B[Ngân sách]
    COM -->|+ chỗ làm| JOB[Việc làm]
    IND[Nhà máy] -->|+++ tiền| B
    IND -->|+ chỗ làm| JOB
    IND -->|++ CO₂| CO2[CO₂ / AQI]
    IND -->|làm bẩn nguồn nước| WA
    COAL[Nhiệt điện than] -->|+ điện| EN
    COAL -->|++ CO₂| CO2
    GREEN[Công viên / rừng / đường dạo] -->|hấp thụ CO₂| CO2
    GREEN -->|+ lá, + tiền thuê lân cận| ECO[Điểm lá xanh]
    REN[Gió / mặt trời / thủy điện] -->|+ điện sạch| EN
    REC[Trạm xử lý rác] -->|− rác| W[Rác]
    REC -->|+ vật liệu| MAT[Vật liệu]
    WS[Xưởng vật liệu] -->|+ vật liệu| MAT
    INF[Tháp nước / nhà máy nước] -->|+ nước| WA
    BUS[Xe buýt / tàu điện] -->|+ sức chứa| TR[Giao thông]
    POP -->|lượt đi lại| TR
    POP -->|khách hàng| COM
    TR -->|kẹt xe: CO₂ tới +50%| CO2
    CO2 -->|AQI > 100 trừ lá| ECO
    W -->|trừ lá| ECO
    EN -->|thiếu điện: thu nhập ×0.5–1| B
    ECO -->|thu nhập −30% đến +25%| B
    ECO -->|tích lũy lá| UP[Nâng cấp, hạng xanh, nghiên cứu]
    MAT --> UP
    TAX[Thuế suất 0–20%] -->|thuế cao: thu nhiều| B
    SVC[Y tế / an ninh] --> HAP
    TAX -->|thuế cao: kém vui| HAP
    ECO & CO2 & EN & W & WA & TR & JOB --> HAP[Độ hài lòng]
    HAP --> POP
```

## T3 – Lưu đồ xử lý lượt và sự kiện ngẫu nhiên

```mermaid
flowchart TB
    S[Mỗi lượt] --> P1[Chính sách đang chờ: left − 1]
    P1 --> P2{left = 0?}
    P2 -- Có --> P3[Có hiệu lực<br/>thuế carbon, xe buýt điện, hạn chế nhựa,<br/>tiết kiệm điện, điện áp mái, làn xe đạp]
    P2 -- Không --> R
    P3 --> R[Trồng rừng: tuổi + 1<br/>hiệu quả = tuổi / 4]
    R --> E0["Sự kiện: rng = Random(seed màn)"]
    E0 --> E1{AQI ≥ 150?}
    E1 -- Có --> E2[Khói bụi p=35%]
    E1 -- Không --> E3[Khói bụi p=2%<br/>chỉ khi AQI > 60]
    E0 --> G[Công nghệ xanh p=5%<br/>−30% chi phí 10 lượt]
    E0 --> H[Nắng nóng p=4%: cầu điện +25%<br/>Lễ hội p=4%: thương mại +30%]
    E0 --> K{Có nhà máy?}
    K -- Có --> K1[Rò rỉ p=4%×số nhà máy]
    K1 --> K2{Người chơi chi tiền?}
    K2 -- Có --> K3[Dọn rác, −$1200]
    K2 -- Không --> K4[−40 lá trong 6 lượt]
    R --> D0["Thiên tai theo vùng đất (từ màn 5)<br/>rng2 riêng"]
    D0 --> D1[Lũ lụt p=2%]
    D0 --> D2[Hạn hán p=2.5%<br/>3 lượt: cây hút CO₂ ×0.7]
    D0 --> D3[Bão p=1.8%<br/>2 lượt: điện gió ×0.5]
    D1 --> D4{Chi tiền đắp đê?}
    D4 -- Có --> D5[An toàn<br/>−$500 / 900 / 1400]
    D4 -- Không --> D6[Tối đa 3 công trình −35% độ bền<br/>rác +20]
```

## T4 – Lưu đồ mô phỏng cân bằng

```mermaid
flowchart LR
    A[data/balance.json<br/>tham số] --> B[tools/simulate.py]
    B --> C[48 màn × N seed × 4 bot<br/>giỏi / phổ thông / tham tiền / ngẫu nhiên]
    C --> D[Tỷ lệ thắng + sao + số lượt]
    D --> E{Đúng đường cong độ khó?}
    E -- Không --> F[Chỉnh tham số] --> A
    E -- Có --> G[docs/balance_report.md<br/>bảng trước / sau]
```

## T5 – ERD tiến độ & leaderboard

```mermaid
erDiagram
    PLAYERS ||--o{ PROGRESS : "đạt"
    PLAYERS ||--o{ ACHIEVEMENTS : "mở khóa"
    PLAYERS ||--o{ RUNS : "chơi"
    PLAYERS ||--o{ SCORES : "ghi điểm (API v2)"
    PLAYERS { int id PK
              string name UK
              float created_at }
    PROGRESS { int player_id FK
               int level "1..48"
               int stars "0..3"
               int best_turns
               float best_seconds }
    ACHIEVEMENTS { int player_id FK
                   string ach_id "38 loại"
                   float unlocked_at }
    RUNS { int id PK
           int player_id FK
           int level
           int stars
           int turns
           float seconds
           int eco
           int co2_cut
           int money
           int pop
           float created_at }
    SCORES { int id PK
             int player_id FK
             string board "level:N, daily, boss, scenario, run"
             int stars
             int turns
             float seconds
             int score
             int eco
             int pop
             float created_at }
    SHARES { string id PK "mã ngắn 6 ký tự"
             string kind "replay, challenge, level"
             string code
             float created_at }
```

## Ảnh chụp game (phiên bản hiện tại)

| Ảnh | Nội dung |
|---|---|
| [01_menu](screenshots/01_menu.png) | Menu chính |
| [02_intro](screenshots/02_intro.png) | Giới thiệu màn và mục tiêu |
| [03_choi](screenshots/03_choi.png) | Màn chơi chính |
| [04_dashboard](screenshots/04_dashboard.png) | Dashboard chỉ số |
| [05_chinh_sach](screenshots/05_chinh_sach.png) | Bảng 8 chính sách |
| [06_dat_cong_trinh](screenshots/06_dat_cong_trinh.png) | Đặt công trình, xem trước tác động |
| [07_chon_man](screenshots/07_chon_man.png) | Chọn màn (48 màn) |
| [08_ngan_sach](screenshots/08_ngan_sach.png) | Ngân sách, thuế và giao thương |
| [09_nghien_cuu](screenshots/09_nghien_cuu.png) | Cây công nghệ |
| [10_lop_ban_do](screenshots/10_lop_ban_do.png) | Lớp bản đồ môi trường lân cận |
| [11_thu_thach_trum](screenshots/11_thu_thach_trum.png) | Thử thách trùm |
| [12_tong_ket](screenshots/12_tong_ket.png) | Màn tổng kết |
