# Sơ đồ cho slide – Green City (Nhóm 10)

Các sơ đồ viết bằng Mermaid (dán vào https://mermaid.live hoặc xem ảnh PNG trong `docs/diagrams/`).

## T1 – Sơ đồ vòng lượt (game loop theo turn) & kiến trúc

```mermaid
flowchart LR
    A[Bắt đầu lượt] --> B[Người chơi quyết định<br/>xây / nâng cấp / chính sách / thu bong bóng]
    B --> C{Hết 7 giây<br/>hoặc bấm 'Lượt tiếp'}
    C --> D["City.step()"]
    D --> D1[Thu tiền thuê − phí duy trì]
    D1 --> D2[Cập nhật CO₂, AQI, rác]
    D2 --> D3[Dân số dịch về mục tiêu]
    D3 --> D4[Chính sách đếm trễ + sự kiện ngẫu nhiên]
    D4 --> E{Đạt mọi mục tiêu?}
    E -- Có --> W[Thắng → tính sao → lưu tiến độ → API]
    E -- Không --> F{Hết lượt / phá sản?}
    F -- Có --> L[Thua → màn tổng kết]
    F -- Không --> A
```

```mermaid
flowchart TB
    subgraph Client["Client – Python + Pygame (pygame-ce)"]
      M[main.py<br/>asyncio loop] --> APP[game/app.py<br/>Scenes & HUD]
      APP --> R[game/render.py<br/>isometric]
      APP --> C[game/city.py<br/>mô phỏng]
      C --> P[policies.py] & E[events.py]
      APP --> S[storage.py]
    end
    Client -- pygbag --> WEB[WebAssembly<br/>trình duyệt]
    S -- REST JSON --> API[FastAPI<br/>server/app.py]
    API --> DB[(SQLite / PostgreSQL)]
```

## T2 – Sơ đồ quan hệ giữa các chỉ số

```mermaid
flowchart LR
    RES[Nhà ở] -->|+ dân| POP[Dân số]
    RES -->|− điện| EN[Năng lượng]
    COM[Thương mại] -->|++ tiền| B[Ngân sách]
    IND[Nhà máy hóa chất] -->|+++ tiền| B
    IND -->|++ CO₂, −− lá, + rác| CO2[CO₂ / AQI]
    COAL[Nhiệt điện than] -->|+ điện| EN
    COAL -->|++ CO₂| CO2
    GREEN[Công viên / rừng / đường dạo] -->|hấp thụ CO₂| CO2
    GREEN -->|+ lá, + tiền thuê lân cận| ECO[Điểm lá xanh]
    REN[Gió / mặt trời] -->|+ điện sạch| EN
    REC[Trạm xử lý rác] -->|− rác| W[Rác]
    CO2 -->|AQI > 100 trừ lá| ECO
    W -->|trừ lá, giảm vui| ECO
    EN -->|thiếu điện: thu nhập ×0.5–1| B
    ECO -->|lá > 0: tiền thuê +25%| B
    ECO -->|tích lũy lá| UP[Nâng cấp chung cư]
    POP -->|khách hàng| COM
    ECO & CO2 & EN & W --> HAP[Mức vui] --> POP
```

## T3 – Lưu đồ xử lý lượt và sự kiện ngẫu nhiên

```mermaid
flowchart TB
    S[Mỗi lượt] --> P1[Chính sách pending: left − 1]
    P1 --> P2{left = 0?}
    P2 -- Có --> P3[Chuyển active<br/>thuế carbon / xe buýt]
    P2 -- Không --> R
    P3 --> R[Trồng rừng: tuổi + 1<br/>hiệu quả = tuổi / 4]
    R --> E0["rng = Random(seed màn)"]
    E0 --> E1{AQI ≥ 150?}
    E1 -- Có --> E2[Khói bụi p=35%]
    E1 -- Không --> E3[Khói bụi p=2%]
    E0 --> G[Công nghệ xanh p=5%<br/>−30% chi phí 10 lượt]
    E0 --> K{Có nhà máy?}
    K -- Có --> K1[Rò rỉ p=4%×số nhà máy]
    K1 --> K2{Người chơi chi tiền?}
    K2 -- Có --> K3[Dọn rác, −$1200]
    K2 -- Không --> K4[−40 lá trong 6 lượt]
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
    PLAYERS { int id PK
              string name UK
              float created_at }
    PROGRESS { int player_id FK
               int level "1..48"
               int stars "0..3"
               int best_turns
               float best_seconds }
    ACHIEVEMENTS { int player_id FK
                   string ach_id "25 loại"
                   float unlocked_at }
    RUNS { int id PK
           int player_id FK
           int level
           int stars
           int turns
           float seconds
           int eco
           int co2_cut }
```
