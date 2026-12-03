"""Đa ngôn ngữ (beta): dịch chữ ngay tại chỗ vẽ (ui.text / ui.wrap / đo chữ).

Mã nguồn vẫn viết tiếng Việt; khi chọn English, mỗi chuỗi được tra theo thứ tự:
  1. bảng EXACT (câu cố định), 2. danh sách PATTERNS (câu có số, dùng regex),
  3. ký hiệu đầu dòng (✓ • ◆ ★ ☆ ⚠) được giữ lại rồi dịch phần còn lại.
Chuỗi chưa có bản dịch giữ nguyên tiếng Việt. Kết quả được nhớ lại nên không tốn công mỗi khung hình.
"""
import re

lang = "vi"
_cache = {}


def set_lang(code):
    global lang
    lang = code if code in ("vi", "en") else "vi"
    _cache.clear()


def tr(s):
    if lang == "vi" or not s:
        return s
    out = _cache.get(s)
    if out is None:
        out = _translate(s)
        if len(_cache) > 6000:
            _cache.clear()
        _cache[s] = out
    return out


_MARKS = ("✓  ", "•  ", "✓ ", "• ", "◆ ", "★ ", "☆ ", "⚠ ", "✗ ", "· ", "  ")


def _translate(s):
    if s in EXACT:
        return EXACT[s]
    for pat, rep in PATTERNS:
        m = pat.match(s)
        if m:
            return m.expand(rep) if isinstance(rep, str) else rep(m)
    for mk in _MARKS:
        if s.startswith(mk) and len(s) > len(mk):
            return mk + _translate(s[len(mk):])
    return s


EXACT = {
    # ---- menu & màn hình chung
    "Chơi": "Play", "Tiếp tục": "Continue", "Tự do": "Sandbox", "Thử thách ngày": "Daily",
    "Nâng cấp": "Upgrades", "Thành tựu": "Achievements", "Bảng xếp hạng": "Leaderboard", "Hướng dẫn": "Help",
    "Cài đặt": "Settings", "‹ Menu": "‹ Menu", "‹ Chọn màn": "‹ Levels", "Đóng": "Close",
    "Tên thị trưởng (bấm để sửa):": "Mayor name (click to edit):", "Thị trưởng": "Mayor",
    "Tên thị trưởng (bấm để sửa)": "Mayor name (click to edit)", "Chế độ chơi": "Game modes", "Khác": "More",
    "Chọn màn chơi": "Choose a level", "Thử thách trùm ›": "Boss challenges ›",
    "Phím U: mở khóa tất cả màn (chế độ demo)": "Key U: unlock all levels (demo mode)",
    "Phím U: mở khóa tất cả màn (chế độ demo) – ĐANG BẬT": "Key U: unlock all levels (demo mode) – ON",
    "Khởi đầu – Thị trấn xanh": "Beginnings – Green town",
    "Phát triển – Công nghiệp & năng lượng": "Growth – Industry & energy",
    "Thử thách – Siêu đô thị bền vững": "Challenge – Sustainable megacity",
    "Nhạc: Bật": "Music: On", "Nhạc: Tắt": "Music: Off", "Hiệu ứng: Bật": "Sound: On", "Hiệu ứng: Tắt": "Sound: Off",
    "Hướng dẫn chơi": "How to play", "Nâng cấp thành phố": "City upgrades", "Hoàn lại toàn bộ sao": "Refund all stars",
    "Chưa mua": "Not bought", "Tối đa": "Max",
    # ---- chế độ tự do / thử thách ngày / trùm
    "Chế độ Tự do": "Sandbox mode", "Vùng đất": "Land", "Ngân sách": "Budget", "Bắt đầu xây!": "Start building!",
    "Thường: $30.000": "Normal: $30,000", "Không giới hạn": "Unlimited", "Có thiên tai": "Disasters on",
    "Không thiên tai": "Disasters off", "Thiên tai theo vùng đất (lũ, bão, hạn hán)": "Regional disasters (floods, storms, droughts)",
    "Không mục tiêu, không giới hạn thời gian, mở sẵn mọi công trình – bản đồ rộng gấp đôi để mở rộng đất.":
        "No goals, no time limit, everything unlocked – a double-size map to expand into.",
    "Nhận thử thách!": "Accept challenge!", "Chưa chơi hôm nay": "Not played today",
    "Hôm nay chưa thắng – thử lại nhé!": "No win today yet – try again!",
    "Thử thách trùm": "Boss challenges", "Vào trận": "Play", "Các màn trùm": "Boss levels",
    "Không giới hạn thời gian": "No time limit",
    "Mọi công trình, chính sách và nghiên cứu đều đã mở.": "All buildings, policies and research are unlocked.",
    "Bản đồ có vành đất hoang rộng – bấm E để mua thêm đất.": "The map has a wide wild border – press E to buy land.",
    "Thiên tai: có, theo vùng đất": "Disasters: on, by land type", "Thiên tai: tắt": "Disasters: off",
    "Thoát bất cứ lúc nào bằng Menu → Về menu chính.": "Leave any time with Menu → Main menu.",
    # ---- vùng đất
    "Đồng bằng": "Plains", "Vùng ven biển": "Coast", "Rừng ngập mặn": "Mangroves", "Cao nguyên": "Highlands",
    "Thung lũng": "Valley", "Vùng khô hạn": "Drylands",
    "Đất lành, không có tác động đặc biệt": "Gentle land, no special effects",
    "Điện gió +20%, bãi rác tự nhiên giảm một nửa": "Wind power +20%, natural landfill halved",
    "Điện mặt trời +20%, cây hút CO₂ +20%, gió −15%, ít nước hơn": "Solar +20%, trees absorb +20% CO₂, wind −15%, less water",
    "Cây hút CO₂ +40%, nhà và nhà máy đắt hơn 6%, nhiều nước": "Trees absorb +40% CO₂, homes and factories cost 6% more, lots of water",
    "Điện mặt trời +30%, cây hút CO₂ −25%, cầu điện +12%, khan nước": "Solar +30%, trees absorb −25% CO₂, power demand +12%, scarce water",
    "Tiền nhà +5%, thương mại +10%, CO₂ tan chậm, sông nhiều nước": "Rent +5%, commerce +10%, CO₂ clears slowly, rich river water",
    # ---- trong màn: HUD, nút
    "Menu": "Menu", "Lượt tiếp ▸": "Next turn ▸", "Chế độ Tự do • ": "Sandbox • ",
    "Tạm dừng": "Paused", "Chơi lại màn này": "Restart level", "Chọn màn khác (đã lưu)": "Other level (saved)",
    "Về menu chính (đã lưu)": "Main menu (saved)", "Bắt đầu!": "Start!", "Xây tùy thích, không giới hạn": "Build freely, no limits",
    "E: mở rộng đất • R: nghiên cứu": "E: expand land • R: research", "MỚI": "NEW", "Chưa có ở màn này": "Not in this level",
    "Chuột phải / ESC: hủy": "Right-click / ESC: cancel", "Nếu xây ở đây:": "If built here:",
    "✕ Hủy": "✕ Cancel", "✕ Thoát": "✕ Exit",
    "Dân cư": "Residential", "Thương mại": "Commercial", "Sinh thái": "Green", "Năng lượng": "Energy",
    "Công nghiệp": "Industry", "Vật liệu & rác": "Materials & waste", "Hạ tầng: nước & giao thông": "Infrastructure: water & transport",
    "Chính sách thành phố": "City policies", "Dashboard chỉ số – hậu quả quyết định": "Dashboard – consequences of decisions",
    "Tài chính": "Finance", "Môi trường (lá xanh)": "Environment (leaf)", "Không khí, rác & giao thông": "Air, waste & traffic",
    "Điện, nước & dân số": "Power, water & population", "Quyết định gần đây (vạch dọc trên biểu đồ):": "Recent decisions (vertical lines on charts):",
    "Nghiên cứu công nghệ": "Technology research", "Đã xong ✓": "Done ✓",
    "Dùng lá xanh để nghiên cứu, mỗi lúc một đề tài. Hiệu lực trong màn này.":
        "Spend leaves on research, one topic at a time. Lasts for this level.",
    "HOÀN THÀNH!": "COMPLETE!", "THẤT BẠI": "FAILED", "Hoàn thành mục tiêu": "Goals completed", "Chơi lại": "Retry",
    "Chọn màn": "Levels", "Xếp hạng": "Ranking", "Màn tiếp ›": "Next level ›", "Về menu": "Main menu",
    "Thời gian": "Time", "Dân số": "Population", "Ngân sách / vật liệu": "Budget / materials", "Điểm lá xanh": "Leaf score",
    "AQI cuối": "Final AQI", "CO₂ cắt giảm nhờ năng lượng tái tạo": "CO₂ cut by renewables",
    "Công trình đã xây / nâng cấp": "Built / upgraded", "Bong bóng đã thu": "Bubbles collected", "Diễn biến": "Trend",
    "Thành phố phá sản!": "The city went bankrupt!", "Hết thời gian!": "Out of time!",
    "Chi tiết khi rê chuột": "Hover for details",
    # ---- bảng thông tin công trình
    "Thu nhập/lượt": "Income/turn", "Hệ số tiền thuê": "Rent multiplier", "Môi trường lân cận": "Local environment",
    "Điện": "Power", "CO₂ / Rác": "CO₂ / Waste", "Điểm lá": "Leaf", "Sức chứa dân": "Capacity", "Vật liệu/lượt": "Materials/turn",
    "Cấp nước": "Water supply", "Sức chở": "Transit capacity", "Độ hài lòng (cả TP)": "Happiness (city)",
    "Khói xe (cả TP)": "Traffic smoke (city)", "Điện tái tạo thêm": "Extra renewables",
    "ĐÃ HỎNG – phá dỡ để xây công trình mới!": "BROKEN – demolish and rebuild!",
    "BỊ BỎ HOANG – ô nhiễm lân cận quá nặng!": "ABANDONED – pollution nearby is too heavy!",
    # ---- công trình & bậc nâng cấp
    "Nhà riêng": "House", "Chung cư": "Apartments", "Chung cư cao tầng": "Green tower", "Khu văn phòng": "Office block",
    "Văn phòng hạng A": "Grade-A offices", "Cao ốc văn phòng": "Office tower", "TT thương mại": "Shopping centre",
    "Khu mua sắm lớn": "Large mall", "Phức hợp thương mại": "Retail complex", "Đường đi dạo": "Promenade",
    "Công viên": "Park", "Khu bảo tồn rừng": "Forest reserve", "Cối xay gió": "Windmill", "Nhà máy điện gió": "Wind farm",
    "Nhà máy điện mặt trời": "Solar farm", "Nhiệt điện than": "Coal plant", "Nhà máy hóa chất": "Chemical plant",
    "Trạm xử lý rác": "Recycling centre", "Cửa hàng": "Shop", "Cửa hàng tiện lợi": "Convenience store",
    "Siêu thị mini": "Mini market", "Xưởng vật liệu": "Materials workshop", "Trường học": "School",
    "Trạm sạc xe điện": "EV charging station", "Trạm pin lưu trữ": "Battery storage", "Tháp nước": "Water tower",
    "Nhà máy nước": "Water plant", "Trạm xe buýt": "Bus stop", "Ga tàu điện ngầm": "Metro station",
    # ---- chính sách
    "Thuế carbon": "Carbon tax", "Xe buýt điện": "Electric buses", "Trồng rừng": "Reforestation",
    "Tạm dừng nhà máy": "Pause factories", "Hạn chế đồ nhựa": "Plastic restrictions",
    "Tiết kiệm điện giờ cao điểm": "Peak-hour power saving", "Trợ giá điện mặt trời áp mái": "Rooftop solar subsidy",
    "Làn xe đạp": "Bike lanes", "Tắt": "Off", "Bật": "On",
    "Sau 3 lượt: CO₂ công nghiệp/than giảm 40%, lợi nhuận nhà máy giảm 20%, thu thuế theo lượng xả.":
        "After 3 turns: industrial/coal CO₂ −40%, factory profit −20%, tax collected per emission.",
    "Sau 2 lượt: CO₂ giao thông dân cư/thương mại giảm 35%, dân vui hơn. Tốn phí vận hành mỗi lượt.":
        "After 2 turns: residential/commercial traffic CO₂ −35%, happier citizens. Running cost per turn.",
    "Mỗi chương trình: điểm lá và hấp thụ CO₂ tăng dần trong 4 lượt rồi giữ mãi.":
        "Each programme: leaf score and CO₂ absorption grow over 4 turns, then stay.",
    "Có hiệu lực ngay: nhà máy hóa chất ngừng xả thải nhưng cũng ngừng tạo tiền.":
        "Immediate: chemical plants stop polluting but also stop earning.",
    "Sau 2 lượt: rác thải sinh ra giảm 25%, nhưng doanh thu thương mại giảm 5%.":
        "After 2 turns: waste generated −25%, but commercial revenue −5%.",
    "Sau 1 lượt: nhu cầu điện giảm 12%, dân hơi phiền lòng (độ hài lòng -3%). Không tốn tiền.":
        "After 1 turn: power demand −12%, citizens slightly annoyed (happiness −3%). Free.",
    "Sau 3 lượt: mỗi nhà ở có điện mặt trời áp mái (+1,8 điện sạch/nhà). Càng nhiều nhà càng lợi.":
        "After 3 turns: every home gets rooftop solar (+1.8 clean power each). More homes, more power.",
    "Sau 2 lượt: lượng xe trên đường giảm 12%, dân vui hơn một chút (+2%).":
        "After 2 turns: road trips −12%, citizens slightly happier (+2%).",
    # ---- sự kiện
    "Cảnh báo khói bụi!": "Smog alert!", "Đột phá công nghệ xanh": "Green tech breakthrough",
    "Rò rỉ chất thải công nghiệp": "Industrial waste leak", "Nắng nóng kéo dài": "Heatwave", "Lễ hội thành phố": "City festival",
    "Hậu quả rò rỉ": "Leak aftermath", "Lũ lụt!": "Flood!", "Nước lũ tràn vào": "Floodwater rushes in",
    "Đê đã giữ được": "The dike held", "Hạn hán": "Drought", "Bão lớn": "Severe storm",
    "Chấp nhận rủi ro": "Take the risk", "Bỏ qua (mất điểm lá)": "Ignore (lose leaf score)",
    "Nước sông dâng cao, khu dân cư có nguy cơ ngập. Đắp đê khẩn cấp hay chấp nhận rủi ro?":
        "The river is rising and homes may flood. Build an emergency dike or take the risk?",
    "CO₂ và rác thải tăng đột biến. Chi ngân sách xử lý ngay?": "CO₂ and waste spiked. Spend budget to clean up now?",
    # ---- nghiên cứu
    "Pin thế hệ mới": "Next-gen batteries", "Nhà thông minh": "Smart homes", "Lọc khí công nghiệp": "Industrial filters",
    "Vật liệu tái chế": "Recycled materials", "Xe điện phổ thông": "Mass-market EVs", "Phân loại rác AI": "AI waste sorting",
    "Cây bản địa chịu hạn": "Drought-hardy native trees", "Đê sinh thái": "Eco dikes", "Mái nhà xanh": "Green roofs",
    "Đô thị": "Urban", "Thiên nhiên": "Nature",
    # ---- lớp bản đồ
    "Phủ sóng xe buýt & tàu điện": "Bus & metro coverage", "Tình trạng công trình": "Building condition",
    "Giá đất (hệ số tiền thuê)": "Land value (rent multiplier)", "Ô nhiễm ≤ −20: nhà bị bỏ hoang": "Pollution ≤ −20: homes abandoned",
    "Hơi ô nhiễm": "Slightly polluted", "Trung tính": "Neutral", "Trong lành": "Clean", "Thấp (< 0,8)": "Low (< 0.8)",
    "Bình thường (1,0)": "Normal (1.0)", "Cao (≥ 1,3)": "High (≥ 1.3)", "Có xe buýt/tàu điện": "Has bus/metro",
    "Nhà ở chưa có": "Homes without", "Hoạt động tốt": "Working well", "Xuống cấp": "Worn", "Bỏ hoang / hỏng": "Abandoned / broken",
    "Dân đang yêu cầu": "Citizen request",
    # ---- cố vấn / hướng dẫn
    "Cô Lá cảnh báo!": "Leafy warns!", "Cô Lá nhắc": "Leafy reminds", "Cô Lá gợi ý": "Leafy suggests",
    "Bỏ qua hướng dẫn": "Skip tutorial", "Tiếp ›": "Next ›", "Xong!": "Done!",
    "Chào thị trưởng! Mình là Cô Lá. Thành phố cần dân, hãy xây một Nhà riêng nhé.":
        "Hello mayor! I'm Leafy. The city needs people – let's build a House.",
    "Tuyệt! Mỗi ngôi nhà cần điện – ô tia sét trên cùng là cung/cầu điện. Hãy xây Cối xay gió.":
        "Great! Every home needs power – the lightning box at the top shows supply/demand. Build a Windmill.",
    "Đặt Đường đi dạo sát nhà: nhà bên cạnh có tiền thuê cao hơn và thêm điểm lá.":
        "Place a Promenade next to the house: neighbours pay more rent and you gain leaf score.",
    "Thời gian bắt đầu chạy! Bong bóng $ và lá sẽ nổi trên công trình – rê chuột qua (hoặc bấm) để thu thưởng.":
        "Time is running! $ and leaf bubbles float over buildings – move the mouse over them (or click) to collect.",
    "Bảng Mục tiêu bên phải (phím G) cho biết cần gì để thắng. Khi thành phố gặp chuyện, mình sẽ nhắc ở góc này – phím C để bật/tắt. Chúc may mắn!":
        "The Goals panel on the right (key G) shows what you need to win. When something goes wrong I'll tell you here – press C to toggle me. Good luck!",
    "Bấm vào ô đất trống trên bản đồ để xây (ô được đánh dấu là chỗ tốt).": "Click an empty lot on the map to build (the marked lot is a good spot).",
    "Chờ một chút để bong bóng xuất hiện…": "Wait a moment for a bubble to appear…",
    # ---- cài đặt
    "Ngôn ngữ": "Language", "Nhạc nền": "Music", "Hiệu ứng âm thanh": "Sound effects", "Cố vấn Cô Lá": "Advisor Leafy",
    "Ngày/đêm & mây trôi": "Day/night & clouds", "Màu cho người mù màu (đỏ–lục)": "Colour-blind mode (red–green)",
    "Độ nét màn hình (mở lại game để áp dụng)": "Display sharpness (restart to apply)", "Tự động": "Auto",
    "Xem lại hướng dẫn màn 1": "Replay level-1 tutorial", "Hướng dẫn màn 1 sẽ hiện lại lần tới.": "The level-1 tutorial will show again next time.",
    "Đã bật": "Enabled", "Đã tắt": "Disabled",
    "Cảm ứng: chạm để bấm • kéo một ngón để di chuyển bản đồ • chụm hai ngón để phóng to • giữ lâu để hủy":
        "Touch: tap to click • drag one finger to pan • pinch to zoom • long-press to cancel",
}


def _p(pattern, rep):
    return re.compile("^" + pattern + "$"), rep


PATTERNS = [
    # mục tiêu
    _p(r"Dân số ≥ (\d+)", r"Population ≥ \1"), _p(r"Ngân sách ≥ \$(\d+)", r"Budget ≥ $\1"),
    _p(r"Điểm lá ≥ (\d+) \(3 sao môi trường\)", r"Leaf ≥ \1 (3-star environment)"), _p(r"Điểm lá ≥ (\d+)", r"Leaf ≥ \1"),
    _p(r"Điểm lá không âm", "Leaf score not negative"), _p(r"Xây ≥ (\d+) căn nhà", r"Build ≥ \1 houses"),
    _p(r"Thu nhập ≥ (\d+) xu/lượt", r"Income ≥ \1 coins/turn"), _p(r"Công trình sinh thái ≥ (\d+)", r"Green structures ≥ \1"),
    _p(r"Đủ điện cho thành phố", "Enough power"), _p(r"Đủ nước cho thành phố", "Enough water"),
    _p(r"Có ≥ (\d+) khu văn phòng", r"≥ \1 office blocks"), _p(r"Điện tái tạo ≥ (\d+)%", r"Renewables ≥ \1%"),
    _p(r"Thu ≥ (\d+) bong bóng", r"Collect ≥ \1 bubbles"), _p(r"Xây ≥ (\d+) cửa hàng", r"Build ≥ \1 shops"),
    _p(r"Có ≥ (\d+) cối xay gió", r"≥ \1 windmills"), _p(r"Có ≥ (\d+) rừng bảo tồn", r"≥ \1 forest reserves"),
    _p(r"Xây ≥ (\d+) công viên", r"Build ≥ \1 parks"), _p(r"Nâng hạng xanh ≥ (\d+) tòa nhà", r"Green-upgrade ≥ \1 buildings"),
    _p(r"Chạy ≥ (\d+) chương trình trồng rừng", r"Run ≥ \1 reforestation programmes"),
    _p(r"Tích trữ ≥ (\d+) vật liệu", r"Stockpile ≥ \1 materials"), _p(r"Nâng ≥ (\d+) nhà lên Chung cư", r"Upgrade ≥ \1 homes to Apartments"),
    _p(r"Có ≥ (\d+) trang trại điện gió", r"≥ \1 wind farms"), _p(r"Có ≥ (\d+) trạm xử lý rác", r"≥ \1 recycling centres"),
    _p(r"Độ hài lòng ≥ (\d+)%", r"Happiness ≥ \1%"), _p(r"Không xây nhiệt điện than", "No coal plants"),
    _p(r"Vận hành xe buýt điện", "Run electric buses"), _p(r"Không có công trình bị bỏ hoang", "No abandoned buildings"),
    _p(r"Có ≥ (\d+) xưởng vật liệu", r"≥ \1 materials workshops"), _p(r"Rác tồn đọng ≤ (\d+)", r"Waste stock ≤ \1"),
    _p(r"Có ≥ (\d+) trang trại điện mặt trời", r"≥ \1 solar farms"), _p(r"Có ≥ (\d+) TT thương mại", r"≥ \1 shopping centres"),
    _p(r"Có ≥ (\d+) đường đi dạo", r"≥ \1 promenades"), _p(r"Kẹt xe ≤ (\d+)% sức chứa", r"Congestion ≤ \1% of capacity"),
    _p(r"Không có công trình hỏng / bỏ hoang", "No broken / abandoned buildings"),
    # HUD
    _p(r"Màn (\d+) • Lượt (\d+)/(\d+)", r"Level \1 • Turn \2/\3"), _p(r"Màn trùm (\d+) • Lượt (\d+)/(\d+)", r"Boss \1 • Turn \2/\3"),
    _p(r"Thử thách ngày • Lượt (\d+)/(\d+)", r"Daily • Turn \1/\2"),
    _p(r"Chế độ Tự do • Ngày (\d+) • Lượt (\d+)", r"Sandbox • Day \1 • Turn \2"),
    _p(r"Đã mua (\d+) lô đất • (\d+) công trình", r"\1 plots bought • \2 buildings"),
    _p(r"★★ nếu xong trước lượt (\d+)", r"★★ if done before turn \1"), _p(r"Mục tiêu \(G\)  (\d+)/(\d+)", r"Goals (G)  \1/\2"),
    _p(r"★2: xong trước lượt (\d+)", r"★2: finish before turn \1"), _p(r"★3: điểm lá ≥ (\d+)", r"★3: leaf ≥ \1"),
    _p(r"Vui (\d+)%", r"Happy \1%"), _p(r"([+-]\d+)/lượt", r"\1/turn"), _p(r"Dân tối đa: (\d+)", r"Peak population: \1"),
    _p(r"Cần dân ≥ (\d+)", r"Needs pop ≥ \1"), _p(r"Màn (\d+)", r"Level \1"),
    _p(r"Màn (\d+) – (.+)", lambda m: "Level %s – %s" % (m.group(1), tr(m.group(2)))),
    _p(r"Thời gian: (\d+) lượt \((\d+) giây ở tốc độ x1\)", r"Time: \1 turns (\2 s at x1 speed)"),
    _p(r"3 sao: thắng trước lượt (\d+) và điểm lá ≥ (\d+)", r"3 stars: win before turn \1 with leaf ≥ \2"),
    _p(r"Vùng đất – (.+?): (.+)", lambda m: "Land – %s: %s" % (tr(m.group(1)), tr(m.group(2)))),
    _p(r"Gợi ý: (.+)", lambda m: "Tip: " + tr(m.group(1))),
    # menu
    _p(r"(\d+) / 144 sao", r"\1 / 144 stars"), _p(r"(\d+) / (\d+) thành tựu", r"\1 / \2 achievements"),
    _p(r"(\d+) / 144 sao   •   (\d+) / (\d+) thành tựu", r"\1 / 144 stars   •   \2 / \3 achievements"),
    _p(r"Ván đang chơi dở: (.+) • lượt (\d+)", lambda m: "Unfinished game: %s • turn %s" % (tr(m.group(1)), m.group(2))),
    _p(r"Thành tựu  (\d+)/(\d+)", r"Achievements  \1/\2"), _p(r"Còn (\d+) sao để dùng", r"\1 stars to spend"),
    _p(r"Mua: (\d+) sao", r"Buy: \1 ★"), _p(r"Cần (\d+) ★", r"Needs \1 ★"),
    _p(r"Cần (\d+) ★ \(còn thiếu (\d+)\)", r"Needs \1 ★ (\2 more)"),
    _p(r"Thử thách (\d+)/(\d+)", r"Daily challenge \1/\2"),
    _p(r"Luật hôm nay: (.+)", lambda m: "Today's rule: " + tr(m.group(1))),
    # dashboard & bảng
    _p(r"Trạng thái: (.+)", lambda m: "Status: " + {"off": "off", "hiệu lực": "active", "chưa mở khóa": "locked"}.get(
        m.group(1), m.group(1).replace("chờ", "in").replace("lượt", "turns").replace("mở từ màn", "unlocks at level"))),
    _p(r"Phí duy trì chính sách đang bật: \$(\d+)/lượt", r"Upkeep of active policies: $\1/turn"),
    _p(r"Nghiên cứu: (\d+) lá", r"Research: \1 leaves"), _p(r"Còn (\d+) lượt…", r"\1 turns left…"),
    _p(r"Cần: (.+)", lambda m: "Requires: " + tr(m.group(1))),
    _p(r"Giá: \$(\d+) \+ (\d+) vật liệu", r"Cost: $\1 + \2 materials"),
    _p(r"Phí duy trì: \$(\d+)/lượt", r"Upkeep: $\1/turn"),
    _p(r"  (Sức chứa dân|Thu nhập/lượt|Điểm lá|Điện dư|Nước dư|Kẹt xe|Độ hài lòng|CO₂ mỗi lượt|Rác mỗi lượt): (.+)",
       lambda m: "  %s: %s" % ({"Sức chứa dân": "Capacity", "Thu nhập/lượt": "Income/turn", "Điểm lá": "Leaf",
                                 "Điện dư": "Power surplus", "Nước dư": "Water surplus", "Kẹt xe": "Congestion",
                                 "Độ hài lòng": "Happiness", "CO₂ mỗi lượt": "CO₂ per turn",
                                 "Rác mỗi lượt": "Waste per turn"}[m.group(1)], m.group(2))),
    _p(r"Thời gian: (\d+) lượt", r"Time: \1 turns"),
    _p(r"(.+) \((\d+)\)", lambda m: "%s (%s)" % (tr(m.group(1)), m.group(2)) if m.group(1) in EXACT else m.group(0)),
]

# ---------------------------------------------------------------- thành tựu, hướng dẫn, cài đặt, màn trùm
EXACT.update({
    "Viên gạch đầu tiên": "First brick", "Xây công trình đầu tiên": "Build your first structure",
    "Phố phường trong lành": "Fresh streets", "Đạt điểm lá ≥ 100": "Reach leaf score ≥ 100",
    "Thị trưởng xanh": "Green mayor", "Đạt điểm lá trên 500": "Reach leaf score above 500",
    "Kiến trúc sư tài ba": "Master architect", "Nâng cấp tối đa 10 chung cư cao tầng (cộng dồn)": "Max out 10 green towers (in total)",
    "Thị trấn đông vui": "Lively town", "Dân số đạt 500": "Reach 500 citizens", "Thành phố sầm uất": "Bustling city",
    "Dân số đạt 1000": "Reach 1000 citizens", "Siêu đô thị": "Megacity", "Dân số đạt 2000": "Reach 2000 citizens",
    "Ngân khố dồi dào": "Full treasury", "Có $50.000 trong ngân sách": "Have $50,000 in the budget",
    "Đón gió": "Catch the wind", "Sở hữu 5 công trình điện gió": "Own 5 wind power structures",
    "Vua mặt trời": "Sun king", "Sở hữu 3 nhà máy điện mặt trời": "Own 3 solar farms",
    "100% năng lượng sạch": "100% clean energy", "Toàn bộ điện là tái tạo, nhu cầu ≥ 50": "All power renewable, demand ≥ 50",
    "Không rác thải": "Zero waste", "Xây 3 trạm xử lý rác": "Build 3 recycling centres",
    "Người giữ rừng": "Forest keeper", "Có 5 khu bảo tồn rừng": "Have 5 forest reserves",
    "Người đánh thuế khói": "Smoke taxer", "Bật thuế carbon": "Enable the carbon tax",
    "Giao thông xanh": "Green transport", "Phủ xanh đồi trọc": "Regreen the hills",
    "Chạy 3 chương trình trồng rừng": "Run 3 reforestation programmes", "Vượt qua khói bụi": "Through the smog",
    "Sống sót qua một đợt khủng hoảng ô nhiễm": "Survive a pollution crisis", "Ứng cứu kịp thời": "Rapid response",
    "Chi tiền xử lý rò rỉ chất thải": "Pay to clean up a waste leak", "Nhanh tay": "Quick hands",
    "Thu 50 bong bóng trong một màn": "Collect 50 bubbles in one level", "Hoàn hảo": "Perfect",
    "Đạt 3 sao ở một màn": "Get 3 stars on a level", "Thần tốc": "Lightning fast",
    "Thắng khi dùng ≤ 50% thời gian": "Win using ≤ 50% of the time", "Thị trấn xanh": "Green town",
    "Hoàn thành màn 12": "Complete level 12", "Công nghiệp sạch": "Clean industry", "Hoàn thành màn 28": "Complete level 28",
    "Đô thị bền vững": "Sustainable city", "Hoàn thành màn 48": "Complete level 48", "Nhà sưu tập sao": "Star collector",
    "Tích lũy 60 sao": "Collect 60 stars", "Nhà khoa học": "Scientist",
    "Hoàn thành 3 nghiên cứu trong một màn": "Finish 3 research topics in one level",
    "Lắng nghe người dân": "Listening mayor", "Đáp ứng 5 yêu cầu của dân trong một màn": "Fulfil 5 citizen requests in one level",
    "Vững vàng trước lũ": "Flood-proof", "Đắp đê chống lũ thành công": "Build a flood dike in time",
    "Mở mang bờ cõi": "Expanding borders", "Mua 5 lô đất trong một màn": "Buy 5 land plots in one level",
    "Thử thách mỗi ngày": "Daily challenger", "Hoàn thành một thử thách hằng ngày": "Complete a daily challenge",
    "Người hùng vùng đất": "Hero of the land", "Hạ một màn trùm": "Beat a boss level",
    "Huyền thoại xanh": "Green legend", "Hạ cả 6 màn trùm": "Beat all 6 boss levels",
    "Không còn kẹt xe": "No more jams", "Có tàu điện ngầm, dân ≥ 1000 mà đường dưới 70% sức chứa":
        "Have a metro, ≥ 1000 citizens and roads below 70% capacity",
    "Nước sạch mọi nhà": "Clean water for all", "Có ≥ 2 nhà máy nước và đủ nước cho dân ≥ 800":
        "Have ≥ 2 water plants and enough water for ≥ 800 citizens",
    "Nhà đầu tư": "Investor", "Sở hữu tổng cộng 10 bậc nâng cấp thành phố": "Own 10 city-upgrade tiers in total",
    # nâng cấp sao
    "Quỹ khởi nghiệp": "Startup fund", "Vườn ươm": "Nursery", "Khu phố đáng sống": "Liveable streets",
    "Kiến trúc mô-đun": "Modular architecture", "Cánh quạt nhẹ": "Light blades", "Tấm pin thế hệ mới": "Next-gen panels",
    "Nhà tiết kiệm điện": "Efficient homes", "Quỹ công trình xanh": "Green building fund", "Giống cây bản địa": "Native trees",
    "Bộ lọc khí thải": "Exhaust filters", "Phân loại tại nguồn": "Sorting at source", "Tay nhanh mắt tinh": "Sharp eyes",
    "Quy hoạch đất đai": "Land planning", "Tiết kiệm nước": "Water saving", "Đèn giao thông thông minh": "Smart traffic lights",
    "Viện nghiên cứu": "Research institute",
    # cài đặt
    "‹ Quay lại": "‹ Back", "Bật lại": "Show again", "■ Tốt": "■ Good", "■ Xấu": "■ Bad",
    "Mùa & thời tiết (chỉ là hình ảnh)": "Seasons & weather (visual only)",
    "Mùa xuân đã đến": "Spring has arrived", "Mùa hạ đã đến": "Summer has arrived",
    "Mùa thu đã đến": "Autumn has arrived", "Mùa đông đã đến": "Winter has arrived",
    "Mùa xuân": "Spring", "Mùa hạ": "Summer", "Mùa thu": "Autumn", "Mùa đông": "Winter",
    # màn trùm & luật thử thách ngày
    "Thị trấn khói than": "Coal smoke town", "Cảng biển sau bão": "Port after the storm",
    "Rừng đước bị tàn phá": "Ravaged mangroves", "Đô thị dốc kẹt xe": "Gridlocked hill city",
    "Thung lũng sương khói": "Smoggy valley", "Thành phố khát nước": "Thirsty city",
    "Hai nhà máy nhiệt điện than cũ phủ khói lên cả thị trấn. Hãy chuyển sang điện sạch mà vẫn đủ điện cho người dân đang ở lại.":
        "Two old coal plants blanket the town in smoke. Switch to clean power while keeping the lights on for those who stayed.",
    "Cơn bão vừa đi qua: nhà cửa xuống cấp, rác ngập bờ biển và mùa lũ vẫn chưa hết. Dọn dẹp, sửa nhà và chuẩn bị cho những đợt nước dâng tiếp theo.":
        "The storm has passed: homes are worn, rubbish floods the beach and flood season isn't over. Clean up, repair and prepare for the next surge.",
    "Nhà máy hóa chất đã lấn vào rừng ngập mặn. Trồng lại rừng, giảm ô nhiễm và đưa người dân trở về.":
        "Chemical plants have eaten into the mangroves. Replant the forest, cut pollution and bring the people back.",
    "Thành phố trên cao nguyên đông đúc, xe cộ nối đuôi nhau cả ngày. Hãy giải tỏa giao thông trong khi thành phố vẫn tiếp tục lớn lên.":
        "The highland city is packed and cars queue all day. Ease the traffic while the city keeps growing.",
    "Khói từ hai nhà máy và một nhà máy than bị núi giữ lại, CO₂ tan rất chậm. Làm sạch bầu trời thung lũng và vẫn giữ ngân sách vững vàng.":
        "Smoke from two factories and a coal plant is trapped by the mountains and CO₂ clears slowly. Clean the valley sky and keep the budget strong.",
    "Hạn hán kéo dài, giếng cạn và nhà máy vẫn đòi nước. Bảo đảm nước sạch cho mọi nhà và giữ thành phố xanh.":
        "A long drought has dried the wells while factories still demand water. Secure clean water for every home and keep the city green.",
    "Cấm nhiệt điện than": "No coal plants", "Chỉ năng lượng sạch: cấm nhiệt điện than và nhà máy hóa chất":
        "Clean energy only: no coal or chemical plants",
    "Ngân sách eo hẹp: tiền đầu màn −30%, mục tiêu ngân sách −20%": "Tight budget: starting money −30%, budget goal −20%",
    "Chạy đua thời gian: ít hơn 20% lượt chơi, tiền đầu màn +20%": "Race against time: 20% fewer turns, starting money +20%",
    "Không được mở rộng đất": "No land expansion", "Mùa thiên tai: thiên tai xảy ra nhiều gấp 3": "Disaster season: 3× more disasters",
    # hướng dẫn chơi
    "Bạn là thị trưởng. Mỗi lượt (7 giây) thành phố thu tiền thuê, sinh khí thải, rác và dân số thay đổi.":
        "You are the mayor. Every turn (7 s) the city collects rent, produces emissions and waste, and its population changes.",
    "Chọn nhóm công trình bên trái (phím 1–8) → bấm thẻ ở dưới → bấm ô đất trống để xây. Chuột phải/ESC để hủy.":
        "Pick a building group on the left (keys 1–8) → click a card below → click an empty lot to build. Right-click/ESC to cancel.",
    "Đặt công viên, đường đi dạo, rừng sát nhà ở để tăng tiền thuê (hiệu ứng lan tỏa). Nhà máy đặt gần dân → dân bỏ đi!":
        "Place parks, promenades and forests next to homes to raise rent (spill-over). Factories next to homes drive people away!",
    "Chiếc lá (trên cùng) = điểm môi trường: đỏ khi âm. Lá xanh tích lũy dùng để nâng cấp nhà → chung cư cao tầng.":
        "The leaf (top) is your environment score: red when negative. Saved leaves upgrade homes into green towers.",
    "Bấm bong bóng $ và lá nổi trên công trình để thu thưởng – nhanh tay như Green City!":
        "Click the $ and leaf bubbles above buildings to collect rewards – be quick!",
    "Thanh điện: cung/cầu. Thiếu điện → thu nhập giảm, dân không vui. Điện gió/mặt trời sạch, than rẻ nhưng bẩn.":
        "Power bar: supply/demand. Shortages cut income and happiness. Wind/solar are clean, coal is cheap but dirty.",
    "Chính sách (P): thuế carbon, xe buýt điện, trồng rừng, tạm dừng nhà máy – hiệu lực sau vài lượt.":
        "Policies (P): carbon tax, electric buses, reforestation, pausing factories – they take a few turns to work.",
    "Sự kiện ngẫu nhiên: khói bụi, đột phá công nghệ xanh, rò rỉ chất thải, nắng nóng, lễ hội.":
        "Random events: smog, green-tech breakthroughs, waste leaks, heatwaves, festivals.",
    "Dashboard (TAB): biểu đồ tiền, lá, AQI, điện; vạch dọc màu = các quyết định của bạn.":
        "Dashboard (TAB): charts of money, leaves, AQI and power; coloured lines mark your decisions.",
    "Phím: SPACE tạm dừng • N lượt tiếp • G mục tiêu • X phá bỏ • WASD/mũi tên hoặc kéo chuột phải để di chuyển.":
        "Keys: SPACE pause • N next turn • G goals • X demolish • WASD/arrows or right-drag to pan.",
    "3 sao: hoàn thành + xong trước 70% thời gian + đạt ngưỡng lá. Dùng sao để mua nâng cấp ở Menu.":
        "3 stars: complete + finish within 70% of the time + reach the leaf target. Spend stars on upgrades in the Menu.",
    "Mỗi 4 màn là một vùng đất mới: gió, nắng, đất và khí hậu thay đổi cách bạn quy hoạch. Phải đủ tổng số sao mới đến được vùng xa hơn.":
        "Every 4 levels is a new land: wind, sun, soil and climate change how you plan. You need enough stars to reach further lands.",
    "Văn phòng và trung tâm thương mại cũng nâng cấp được bằng tiền. Bấm vào công trình để xem lãi thêm và số lượt hoàn vốn trước khi chi.":
        "Offices and malls can be upgraded with money too. Click a building to see the extra profit and payback time first.",
    "Thu bong bóng liên tiếp trong 2 giây để nhận thưởng liên hoàn, tới +50% – càng nhanh tay càng nhiều tiền.":
        "Collect bubbles within 2 s of each other for a combo bonus up to +50% – the faster, the richer.",
    "Công trình mới: Trường học (dân vui hơn), Trạm sạc xe điện (bớt khói xe), Trạm pin lưu trữ (tăng điện tái tạo). Chính sách mới: hạn chế đồ nhựa, tiết kiệm điện giờ cao điểm, điện mặt trời áp mái.":
        "New buildings: School (happier citizens), EV charging (less traffic smoke), Battery storage (more renewable power). New policies: plastic restrictions, peak-hour saving, rooftop solar.",
    "Mở rộng đất (phím E): mua thêm lô đất hoang có biển bán quanh thành phố, lô sau đắt hơn lô trước. Phím L bật/tắt ngày đêm và mây trôi.":
        "Expand land (key E): buy wild plots marked for sale around the city; each plot costs more than the last. Key L toggles day/night and clouds.",
    "Nước (giọt nước) và giao thông (xe) ở dòng thứ hai: thiếu nước thì dân kém vui; đường kẹt (trên 85%) thì CO₂ tăng, thương mại ế. Nhóm Hạ tầng (phím 7): tháp nước, nhà máy nước, trạm xe buýt, ga tàu điện ngầm.":
        "Water (drop) and traffic (car) are on the second row: water shortages upset citizens; jammed roads (over 85%) raise CO₂ and hurt shops. Infrastructure (key 7): water tower, water plant, bus stop, metro.",
    "V: lớp bản đồ (môi trường, giá đất, xe buýt, tình trạng). Z: hoàn tác lần xây/nâng cấp/mua đất trong lượt. Khi đặt công trình, bảng gợi ý cho biết trước dân, tiền, điểm lá, điện, nước, kẹt xe sẽ đổi ra sao.":
        "V: map layers (environment, land value, buses, condition). Z: undo a build/upgrade/land purchase this turn. While placing, the tooltip previews changes to population, money, leaves, power, water and traffic.",
    "Game tự lưu mỗi lượt – nút Tiếp tục ở menu mở lại ván dở. Chọn màn → Thử thách trùm: 6 màn cứu thành phố, thắng lần đầu được thêm sao.":
        "The game autosaves every turn – Continue in the menu resumes it. Levels → Boss challenges: 6 rescue missions with bonus stars for a first win.",
    "Menu có Chế độ Tự do và Thử thách ngày. Phím R: nghiên cứu công nghệ bằng lá xanh. Bong bóng lời thoại trên nhà là yêu cầu của dân. Lũ, bão, hạn hán xảy ra tùy vùng đất.":
        "The menu has Sandbox and Daily challenge. Key R: research technology with leaves. Speech bubbles over homes are citizen requests. Floods, storms and droughts depend on the land.",
    "Cố vấn Cô Lá nhắc ở góc dưới phải khi thiếu điện, nhà sắp bị bỏ hoang, rác tăng… Bấm vào lời nhắc để xem công trình liên quan, phím C để bật/tắt.":
        "Advisor Leafy speaks up in the bottom-right when power runs short, homes are about to be abandoned, waste piles up… Click the note to see the building; key C toggles her.",
})

# mô tả có số: nâng cấp sao và công nghệ ({} là chỗ điền số)
_PERK_EN = {
    "Ngân sách đầu màn +${}": "Starting budget +${}", "Lá xanh đầu màn +{}": "Starting leaves +{}",
    "Tiền thuê nhà +{}%": "Rent +{}%", "Nâng cấp công trình rẻ hơn {}%": "Upgrades {}% cheaper", "Điện gió +{}%": "Wind power +{}%",
    "Điện mặt trời +{}%": "Solar power +{}%", "Nhu cầu điện −{}%": "Power demand −{}%",
    "Công trình xanh rẻ hơn {}%": "Green buildings {}% cheaper", "Cây xanh hút CO₂ +{}%": "Trees absorb +{}% CO₂",
    "CO₂ nhà máy −{}%": "Factory CO₂ −{}%", "Xử lý thêm {} rác mỗi lượt": "Process {} extra waste per turn",
    "Bong bóng thưởng +{}%": "Bubble rewards +{}%", "Mua lô đất rẻ hơn {}%": "Land plots {}% cheaper",
    "Nhu cầu nước −{}%": "Water demand −{}%", "Sức chứa đường +{}%": "Road capacity +{}%",
    "Nghiên cứu tốn ít lá hơn {}%": "Research costs {}% fewer leaves",
    "Điện gió và mặt trời +{}%": "Wind and solar +{}%", "Nhu cầu điện toàn thành phố −{}%": "City power demand −{}%",
    "CO₂ nhà máy hóa chất và nhiệt điện −{}%": "Chemical & coal plant CO₂ −{}%",
    "Xây và nâng cấp tốn ít vật liệu hơn {}%": "Building and upgrading use {}% fewer materials",
    "Khói xe của nhà ở và thương mại −{}%": "Home and shop traffic smoke −{}%", "Rác thải sinh ra −{}%": "Waste generated −{}%",
    "Cây hút CO₂ +{}%, hạn hán chỉ còn một nửa tác hại": "Trees absorb +{}% CO₂, droughts do half the harm",
    "Đắp đê chống lũ rẻ hơn {}%, lũ làm hỏng ít hơn 1 công trình": "Flood dikes {}% cheaper, floods damage 1 fewer building",
    "Mỗi nhà ở +{} điểm lá": "Each home +{} leaf",
}
for _vi, _en in _PERK_EN.items():
    _rx = re.escape(_vi).replace(r"\{\}", r"(\S+?)")
    PATTERNS.insert(0, (re.compile("^" + _rx + "$"), lambda m, en=_en: en.replace("{}", m.group(1).replace(",", "."))))

PATTERNS += [
    _p(r"Tiếp: (.+)", lambda m: "Next: " + tr(m.group(1))),
    _p(r"Tình huống: (.+)", lambda m: "Situation: " + tr(m.group(1))),
    _p(r"Trùm: (.+)", lambda m: "Boss: " + tr(m.group(1))),
    _p(r"Dựa trên màn (\d+) • (.+) • (\d+) lượt • \$(\d+)",
       lambda m: "Based on level %s • %s • %s turns • $%s" % (m.group(1), tr(m.group(2)), m.group(3), m.group(4))),
    _p(r"Chuỗi ngày hoàn thành: (\d+)  •  Lần đầu thắng mỗi ngày: \+(\d+) sao để mua nâng cấp",
       r"Daily streak: \1  •  First win each day: +\2 stars for upgrades"),
    _p(r"Tốt nhất hôm nay: (\d+) ★ trong (\d+) lượt", r"Best today: \1 ★ in \2 turns"),
    _p(r"Bạn có (\d+) ★ • thắng lần đầu mỗi màn: \+(\d+) sao để mua nâng cấp",
       r"You have \1 ★ • first win on each: +\2 stars for upgrades"),
    _p(r"Vùng đất: (.+)", lambda m: "Land: " + tr(m.group(1))),
    _p(r"Độ bền (\d+)% \(-(\S+) mỗi lượt\)", r"Condition \1% (−\2 per turn)"),
    _p(r"Nâng cấp → (.+)", lambda m: "Upgrade → " + tr(m.group(1))),
    _p(r"Phá bỏ \(hoàn (\d+)\$\)", r"Demolish (refund $\1)"),
    _p(r"Thưởng (hạ màn trùm|thử thách ngày): \+(\d+) sao để mua nâng cấp!",
       lambda m: "Bonus for %s: +%s stars for upgrades!" % ("beating a boss" if "trùm" in m.group(1) else "the daily",
                                                             m.group(2))),
    _p(r"Nhanh: xong trước lượt (\d+) \(bạn: (\d+)\)", r"Fast: finish before turn \1 (you: \2)"),
    _p(r"Môi trường: điểm lá ≥ (\d+) \(bạn: (-?\d+)\)", r"Environment: leaf ≥ \1 (you: \2)"),
    _p(r"(\d+) lượt • (\d+):(\d+)", r"\1 turns • \2:\3"), _p(r"(\d+) tấn", r"\1 t"),
    _p(r"Bật \(\$(\d+)\)", r"On ($\1)"), _p(r"Thêm \(\$(\d+)\)", r"Add ($\1)"),
    _p(r"Chi \$(\d+) xử lý ngay", r"Pay $\1 to clean up"), _p(r"Chi \$(\d+) đắp đê khẩn cấp", r"Pay $\1 for an emergency dike"),
    # bảng gợi ý khi đặt công trình
    _p(r"(.+)  \((\d+)×(\d+) ô\)", lambda m: "%s  (%s×%s tiles)" % (tr(m.group(1)), m.group(2), m.group(3))),
    _p(r"Tiền thuê/lãi: ([+-]\d+)   Điện: ([+-]\d+)", r"Rent/profit: \1   Power: \2"),
    _p(r"CO₂: (\S+)   Lá: (\S+)   Rác: (\S+)", r"CO₂: \1   Leaf: \2   Waste: \3"),
    _p(r"Dùng nước: −(\S+)", r"Water use: −\1"), _p(r"Cấp nước: \+(\d+)", r"Water supply: +\1"),
    _p(r"Hoàn vốn ~(\d+) lượt khi đủ dân và điện", r"Pays back in ~\1 turns with enough people and power"),
    _p(r"Nâng cấp bằng tiền \+ vật liệu \+ lá xanh", "Upgradable with money + materials + leaves"),
    _p(r"Nâng cấp bằng tiền \+ vật liệu", "Upgradable with money + materials"),
    _p(r"Chuột phải / ESC: hủy • trỏ vào ô trống để xem tác động", "Right-click / ESC: cancel • hover an empty lot to preview"),
    _p(r"Lan tỏa r=(\d+): tiền thuê \+(\d+)%, lá ([+-]\d+)", r"Spill-over r=\1: rent +\2%, leaf \3"),
    _p(r"Sản xuất vật liệu: \+(\d+)/lượt \(khi đủ điện\)", r"Produces +\1 materials/turn (with power)"),
    _p(r"Chở thêm (\d+) lượt đi lại mỗi lượt \(giảm kẹt xe\)", r"Carries \1 extra trips per turn (less congestion)"),
    _p(r"Dân vui hơn \+(\d+)% \(cộng dồn tối đa \+(\d+)%\)", r"Happiness +\1% (stacks up to +\2%)"),
    _p(r"Khói xe cả thành phố −(\d+)% \(cộng dồn tối đa −(\d+)%\)", r"City traffic smoke −\1% (stacks up to −\2%)"),
    _p(r"Điện gió/mặt trời \+(\d+)% \(cộng dồn tối đa \+(\d+)%\)", r"Wind/solar +\1% (stacks up to +\2%)"),
    _p(r"  ⚠ (\d+) công trình lân cận sẽ bị BỎ HOANG!", r"  ⚠ \1 nearby buildings will be ABANDONED!"),
    # bảng thông tin công trình
    _p(r"Hạng xanh (\d+)/(\d+): CO₂ (\d+)%, rác (\d+)%, điện (\d+)%, điểm lá ([+-]\d+)",
       r"Green tier \1/\2: CO₂ \3%, waste \4%, power \5%, leaf \6"),
    _p(r"Hạng xanh (\d+): \$(\d+) \+ (\d+) lá", r"Green tier \1: $\2 + \3 leaves"),
    _p(r"Nâng cấp: \$(\d+)(.*)", lambda m: "Upgrade: $%s%s" % (m.group(1), m.group(2).replace("VL", "mat.").replace("lá", "leaves"))),
    _p(r"XUỐNG CẤP \(độ bền (\d+)%\) – thu nhập -(\d+)%", r"WORN (condition \1%) – income −\2%"),
    _p(r"([+-]\d+)/lượt, hoàn vốn ~(\d+) lượt", r"\1/turn, pays back in ~\2 turns"),
    # lớp bản đồ & HUD
    _p(r"(.+): môi trường lân cận ([+-]\d+), hệ số tiền thuê x(\S+)( – nhà ở đây sẽ bị bỏ hoang!)?",
       lambda m: "%s: local environment %s, rent x%s%s" % (tr(m.group(1)), m.group(2), m.group(3),
                                                           " – homes here would be abandoned!" if m.group(4) else "")),
    _p(r"Lớp bản đồ \(V\): (.+)", lambda m: "Map layer (V): " + tr(m.group(1))),
    _p(r"Hoàn tác \(Z\): (.+)", lambda m: "Undo (Z): " + m.group(1)),
    _p(r"Không có gì để hoàn tác trong lượt này", "Nothing to undo this turn"),
    _p(r"Nghiên cứu \(R\)", "Research (R)"), _p(r"tắt", "off"),
    # hướng dẫn tương tác
    _p(r"Bấm thẻ (.+) ở dưới\.", lambda m: "Click the %s card below." % tr(m.group(1))),
    _p(r"Mở nhóm (.+) ở thanh bên trái \(phím (\d+)\)\.",
       lambda m: "Open the %s group on the left bar (key %s)." % (tr(m.group(1)), m.group(2))),
    _p(r"Cô Lá hướng dẫn  •  bước (\d+)/(\d+)", r"Leafy's tutorial  •  step \1/\2"),
    _p(r"(Mùa \S+) – chỉ là hình ảnh, tắt trong Cài đặt", lambda m: tr(m.group(1)) + " – visual only, toggle in Settings"),
]

# ---- xã hội & dịch vụ công (thuế, việc làm, cứu hỏa, an ninh, y tế, tiếng ồn, nước bẩn, giao thương)
EXACT.update({
    "Trạm cứu hỏa": "Fire station", "Đồn công an": "Police station", "Bệnh viện": "Hospital",
    "Dịch vụ công: cứu hỏa, an ninh, y tế": "Public services: fire, police, health",
    "Dịch vụ công": "Public services", "Cứu hỏa": "Fire", "An ninh": "Police", "Y tế": "Health",
    "Nhà ở": "Housing", "Thương mại": "Commerce", "Công nghiệp": "Industry",
    "Ngân sách, thuế & giao thương": "Budget, taxes & trade", "Ngân sách, thuế & giao thương (B)": "Budget, taxes & trade (B)",
    "Thuế suất": "Tax rates", "Thuế": "Tax", "Về mặc định 10%": "Reset to 10%",
    "Thuế cao: thu nhiều tiền, dân kém vui. Thuế thấp: ngược lại.": "High tax: more money, less happy citizens. Low tax: the opposite.",
    "Việc làm & dịch vụ công": "Jobs & public services", "Thu chi mỗi lượt": "Income & spending per turn",
    "Tiền thuê nhà ở": "Housing rent", "Thuế carbon": "Carbon tax", "Bán điện, nước": "Power & water sales",
    "Duy trì công trình": "Building upkeep", "Duy trì chính sách": "Policy upkeep", "Thu nhập ròng": "Net income",
    "Giao thương với vùng lân cận": "Trade with neighbouring regions",
    "Bán điện dư": "Sell spare power", "Bán nước dư": "Sell spare water",
    "Ngừng bán điện dư": "Stop selling power", "Ngừng bán nước dư": "Stop selling water",
    "Mẹo: bán điện từ gió, mặt trời là cách kiếm tiền sạch. Bán bớt vật liệu thừa khi cần tiền gấp, mua vật liệu khi xưởng không kịp sản xuất.":
        "Tip: selling wind and solar power is clean money. Sell spare materials when you need cash, buy them when workshops can't keep up.",
    "Dịch vụ công: cứu hỏa, an ninh, y tế ": "Public services: fire, police, health", "Tiếng ồn": "Noise",
    "Đủ dịch vụ đang cần": "All needed services", "Thiếu 1 dịch vụ": "Missing 1 service",
    "Thiếu từ 2 dịch vụ": "Missing 2+ services", "Vùng phủ của trạm (ô trống)": "Station coverage (empty lots)",
    "Yên tĩnh": "Quiet", "Hơi ồn (2–4)": "Somewhat noisy (2–4)", "Rất ồn (≥ 5)": "Very noisy (≥ 5)",
    "Được cây xanh làm dịu": "Softened by greenery", "Chỗ làm việc": "Jobs", "Bán kính phủ sóng": "Service radius",
    "Nhà ở được phục vụ": "Homes served",
    "Môi trường (điểm lá)": "Environment (leaf)", "Không khí ô nhiễm": "Air pollution", "Thiếu điện": "Power shortage",
    "Rác tồn đọng": "Waste piling up", "Chính sách & sự kiện": "Policies & events", "Trường học": "School",
    "Thiếu nước": "Water shortage", "Kẹt xe": "Traffic jams", "Thất nghiệp": "Unemployment",
    "Thiếu y tế & an ninh": "Missing health & police", "Nước bẩn": "Polluted water",
    "Không có yếu tố nào đáng kể": "Nothing significant", "Dân chỉ ở kín nhà khi hài lòng ≥ 100%": "Homes fill up only at ≥ 100% happiness",
    "Thành phố an toàn": "Safe city", "Ai cũng có việc": "Jobs for all", "Xuất khẩu điện sạch": "Clean power exporter",
    "Dân ≥ 600 và mọi nhà ở đều có cứu hỏa, an ninh, y tế": "Population ≥ 600 and every home has fire, police and health",
    "Dân ≥ 500 mà thất nghiệp dưới 5%": "Population ≥ 500 with unemployment under 5%",
    "Thu ≥ $100 mỗi lượt nhờ bán điện, nước": "Earn ≥ $100 per turn selling power and water",
    "làm nghề tự do": "self-employed", "đang tìm việc": "looking for work",
    "Thành phố đông dân cần dịch vụ công (phím 8): trạm cứu hỏa, đồn công an, bệnh viện. Dân cần việc làm; nhà máy "
    "gây ồn và làm bẩn nước. Phím B: chỉnh thuế, bán điện/nước dư, mua bán vật liệu. Rê chuột lên ô Vui để xem lý do.":
        "Big cities need public services (key 8): fire stations, police, hospitals. Citizens need jobs; factories are noisy "
        "and pollute water. Key B: set taxes, sell spare power/water, trade materials. Hover the Happy box to see why.",
})
PATTERNS += [
    _p(r"Gia đình (\S+) (\S+)", r"The \1 \2 family"),
    _p(r"(\d+) người • làm ở (.+)", lambda m: "%s people • works at %s" % (m.group(1), tr(m.group(2)))),
    _p(r"(\d+) người • (.+)", lambda m: "%s people • %s" % (m.group(1), tr(m.group(2)))),
    _p(r"Tâm trạng (\d+)%", r"Mood \1%"), _p(r"Độ hài lòng (\d+)% \(gốc 100%\)", r"Happiness \1% (base 100%)"),
    _p(r"Thu ([+-]\d+)%  •  Vui ([+-]\S+)%", r"Income \1%  •  Happiness \2%"),
    _p(r"Chỗ làm (\d+) • Người lao động (\d+) • Thất nghiệp (\d+)%", r"Jobs \1 • Workers \2 • Unemployment \3%"),
    _p(r"Thiếu người làm: thương mại/công nghiệp chỉ chạy (\d+)% \(thu −(\d+)%\)",
       r"Labour shortage: commerce/industry at \1% (income −\2%)"),
    _p(r"chưa cần \(dân < (\d+)\)", r"not needed yet (pop < \1)"), _p(r"phủ (\d+)% nhà ở", r"covers \1% of homes"),
    _p(r"Mở từ màn (\d+)\.", r"Opens at level \1."), _p(r"Giao thương mở từ màn (\d+)", r"Trade opens at level \1"),
    _p(r"Bán (\d+) vật liệu \(\+\$(\d+)\)", r"Sell \1 materials (+$\2)"),
    _p(r"Mua (\d+) vật liệu \(−\$(\d+)\)", r"Buy \1 materials (−$\2)"),
    _p(r"Đã bán (\d+) vật liệu \(\+\$(\d+)\)", r"Sold \1 materials (+$\2)"),
    _p(r"Đã mua (\d+) vật liệu \(−\$(\d+)\)", r"Bought \1 materials (−$\2)"),
    _p(r"Điện dư (\d+) × \$(\S+) • nước dư (\d+) × \$(\S+) mỗi lượt\. Đang thu \$(\d+)/lượt\.",
       r"Spare power \1 × $\2 • spare water \3 × $\4 per turn. Earning $\5/turn."),
    _p(r"Phủ sóng (.+) bán kính (\d+) ô \(vùng sáng trên bản đồ\)",
       lambda m: "%s coverage radius %s tiles (lit area on the map)" % (tr(m.group(1).capitalize()), m.group(2))),
    _p(r"Tạo (\d+) chỗ làm việc", r"Creates \1 jobs"),
    _p(r"Gây ồn \+(\S+) cho nhà trong (\d+) ô", r"Noise +\1 for homes within \2 tiles"),
    _p(r"Làm dịu tiếng ồn (\S+) trong (\d+) ô", r"Reduces noise by \1 within \2 tiles"),
    _p(r"Làm bẩn (\S+) nguồn nước sạch mỗi lượt", r"Pollutes \1 clean water per turn"),
    _p(r"Lọc (\S+) nước bẩn", r"Cleans \1 polluted water"),
    _p(r"(\d+) ô", r"\1 tiles"), _p(r"(\d+) \((\d+) dân\)", r"\1 (\2 people)"),
    _p(r"Cháy ở (.+) – trạm cứu hỏa đã dập kịp, thiệt hại nhỏ\.",
       lambda m: "Fire at %s – the fire station put it out, minor damage." % tr(m.group(1))),
    _p(r"Cháy lớn ở (.+)! Độ bền giảm mạnh\. Khu này chưa có trạm cứu hỏa\.",
       lambda m: "Big fire at %s! Heavy damage. No fire station covers this area." % tr(m.group(1))),
    _p(r"Thuế (nhà ở|thương mại|công nghiệp) (\d+)%",
       lambda m: "%s tax %s%%" % ({"nhà ở": "Housing", "thương mại": "Commerce", "công nghiệp": "Industry"}[m.group(1)], m.group(2))),
    _p(r"Thất nghiệp ≤ (\d+)%", r"Unemployment ≤ \1%"),
]


# ---- chế độ mới: kịch bản giáo dục, hành trình ngẫu nhiên, trình tạo màn, Net Zero 2050
EXACT.update({
    "Kịch bản": "Scenarios", "Hành trình": "Journey", "Tạo màn của bạn": "Make your own level", "Xếp hạng": "Rankings",
    "Kịch bản giáo dục": "Learning scenarios", "Hành trình ngẫu nhiên": "Random journey", "Màn tự tạo": "Custom levels",
    "Bắt đầu": "Start", "+ Tạo màn mới": "+ New level", "Dán mã chia sẻ": "Paste share code", "Chơi ›": "Play ›",
    "Sửa": "Edit", "Chép mã": "Copy code", "Xóa": "Delete", "Chắc chưa?": "Sure?",
    "Thiết lập & mục tiêu": "Settings & goals", "Lưu": "Save", "Chơi thử ›": "Test play ›", "Lưu & thoát": "Save & exit",
    "Xóa hết": "Clear", "Thiết lập màn chơi": "Level settings", "Tên màn:": "Name:", "Xong": "Done",
    "Kích thước": "Size", "Ngân sách": "Budget", "Số lượt": "Turns", "Lá cho ★3": "Leaf for ★3", "Thiên tai": "Disasters",
    "Có": "On", "Không": "Off", "Tiếp tục sửa": "Keep editing", "Thoát không lưu": "Exit without saving",
    "Chơi tiếp Net Zero ›": "Continue: Net Zero ›", "Hành trình Net Zero 2050": "Net Zero 2050 journey",
    "Kịch bản khác": "Other scenarios", "Chặng tiếp ›": "Next stage ›", "Bỏ hành trình": "Abandon journey",
    "Bắt đầu hành trình mới": "Start a new journey", "Chọn lá này": "Pick this card", "LỢI THẾ": "BOON",
    "THỎA THUẬN": "DEAL", "Chưa có kỷ lục": "No record yet", "Thời gian đứng yên khi sửa màn": "Time is frozen while editing",
    "Sài Gòn chống ngập": "Saigon vs. floods", "Hà Nội trời xanh": "Blue skies over Hanoi",
    "Miền Tây mùa hạn mặn": "Mekong salt-water drought", "Cao nguyên giữ rừng": "Highland forests",
    "Thành phố không rác": "Zero-waste city", "Cam kết Net Zero": "The Net Zero pledge",
    "Mùa gió lộng": "Windy season", "Nắng vàng": "Golden sun", "Quỹ đầu tư xanh": "Green fund",
    "Phố phường đáng sống": "Liveable streets", "Bộ lọc khí thải": "Exhaust filters", "Kho vật liệu": "Material stockpile",
    "Thời gian vàng": "Golden time", "Hạt giống quý": "Precious seeds", "Nhà tiết kiệm điện": "Efficient homes",
    "Quy hoạch thông minh": "Smart planning", "Tay nhanh mắt tinh": "Quick hands", "Phân loại tại nguồn": "Sort at source",
    "Kiến trúc mô-đun": "Modular building", "Vườn ươm": "Nursery", "Mùa bão lũ": "Storm season",
    "Thắt lưng buộc bụng": "Austerity", "Hạn hán kéo dài": "Long drought", "Chạy nước rút": "Sprint",
    "Khói bụi tồn đọng": "Lingering smog", "Thành phố chật chội": "Crowded city",
    "Quá hạn vẫn chơi tiếp được, nhưng cột mốc đó tính là trễ hẹn.": "You can keep playing after a deadline, but that milestone counts as missed.",
    "Màn tự tạo không cộng sao nâng cấp. File: custom_levels/<mã>.json (máy tính).":
        "Custom levels give no upgrade stars. Files: custom_levels/<id>.json (desktop).",
    "Đã xóa mọi công trình dựng sẵn": "Cleared all pre-placed buildings",
})
PATTERNS += [
    _p(r"Vào chặng (\d+) ›", r"Enter stage \1 ›"), _p(r"Chặng (\d+)/(\d+) • (\d+) ★ đã có", r"Stage \1/\2 • \3 ★ so far"),
    _p(r"Hành trình – chặng (\d+)/(\d+)", r"Journey – stage \1/\2"), _p(r"Chặng (\d+)/5", r"Stage \1/5"),
    _p(r"Kịch bản: (.+)", lambda m: "Scenario: " + tr(m.group(1))),
    _p(r"Trình tạo màn: (.+)", lambda m: "Level editor: " + tr(m.group(1))), _p(r"Bạn có biết\? (.+)", lambda m: "Did you know? " + tr(m.group(1))),
    _p(r"Net Zero 2050 • Năm (\d+) • Lượt (\d+)", r"Net Zero 2050 • Year \1 • Turn \2"),
    _p(r"Net Zero • (\d+)/(\d+) cột mốc", r"Net Zero • \1/\2 milestones"),
    _p(r"Kỷ lục: qua (\d+)/(\d+) chặng, (\d+) ★", r"Record: \1/\2 stages, \3 ★"),
    _p(r"Lá bài đang giữ: (.+)", lambda m: "Cards held: " + ", ".join(tr(x) for x in m.group(1).split(", "))),
    _p(r"Đã lưu \"(.+)\"(.*)", r'Saved "\1"\2'),
    _p(r"Cột mốc (\d+) đạt được \(năm (\d+)\): (.+)", r"Milestone \1 reached (year \2): \3"),
    _p(r"Trễ hẹn cột mốc (\d+): (.+)", r"Missed milestone \1: \2"),
]


# ---- bảng xếp hạng online, chia sẻ, phát lại
EXACT.update({
    "Màn": "Levels", "Màn trùm": "Bosses", "Tổng sao": "Total stars", "Chia sẻ & phát lại ›": "Share & replays ›",
    "Chia sẻ & phát lại": "Share & replays", "‹ Xếp hạng": "‹ Rankings", "Dán": "Paste", "Mở ›": "Open ›",
    "Người chơi": "Player", "Sao": "Stars", "Số màn": "Levels", "Lượt • thời gian": "Turns • time",
    "Điểm (chặng × 100 + sao)": "Score (stages × 100 + stars)", "Thời gian": "Time", "Đang tải…": "Loading…",
    "Nguồn: server": "Source: server", "Nguồn: máy này": "Source: this device",
    "Chưa có kết quả nào trên bảng này.": "No results on this board yet.",
    "Tổng số sao (màn chiến dịch)": "Total stars (campaign)", "Hành trình ngẫu nhiên": "Random journey",
    "Xem lại ▶": "Watch ▶", "Mã ngắn": "Short code", "Lưu ảnh thành phố": "Save city picture",
    "Xem lại ván ▶": "Watch replay ▶", "Mã thách đấu": "Challenge code", "Chia sẻ": "Share",
    "Hết phát lại": "Replay finished", "Xem lại từ đầu": "Watch again", "Thoát": "Exit",
    "✓ Kết quả trùng khớp với ván gốc": "✓ Result matches the original game",
    "Dán mã thách đấu, mã phát lại, mã màn tự tạo – hoặc gõ mã ngắn 6 ký tự:":
        "Paste a challenge, replay or custom-level code – or type a 6-character short code:",
    "Chơi xong một màn là ván đó được lưu ở đây.": "Every finished game is saved here.",
    "Ván này không xem lại được.": "This game can't be replayed.",
    "Thắng": "Won", "Thua": "Lost", "Dở dang": "Unfinished",
})
PATTERNS += [
    _p(r"Server: (\S+) \(trực tuyến\)", r"Server: \1 (online)"),
    _p(r"Server: (\S+) \(ngoại tuyến – (.+)\)", lambda m: "Server: %s (offline – %s)" % (m.group(1), tr(m.group(2)))),
    _p(r"Server: (\S+) \(đang kết nối…\)", r"Server: \1 (connecting…)"),
    _p(r"(\d+)/(\d+)/(\d+) \(hôm nay\)", r"\1/\2/\3 (today)"),
    _p(r"(\d+) lượt • (\d+)s", r"\1 turns • \2s"),
    _p(r"(\d+)  \(qua (\d+) chặng, (\d+) ★\)", r"\1  (\2 stages, \3 ★)"),
    _p(r"Lượt (\d+): (.+)", lambda m: "Turn %s: %s" % (m.group(1), tr(m.group(2)))),
    _p(r"Lượt (\d+)/(\d+)", r"Turn \1/\2"),
    _p(r"PHÁT LẠI • (.+)", lambda m: "REPLAY • " + m.group(1)),
    _p(r"Các ván đã chơi gần đây \((\d+)\) – xem lại từng nước đi, hoặc gửi cho bạn bè:",
       r"Recent games (\1) – watch every move again, or send them to friends:"),
    _p(r"Mã thách đấu ngắn: (\S+) \(đã chép\).*", r"Short challenge code: \1 (copied) – friends enter it under Rankings → Share."),
    _p(r"Mã ngắn: (\S+).*", r"Short code: \1 (copied)"),
    _p(r"Đã lưu ảnh: (.+)", r"Picture saved: \1"),
    _p(r"Thách đấu: (.+)", lambda m: "Challenge: " + tr(m.group(1))),
    _p(r"Mã thách đấu: (\S+).*", r"Challenge code: \1 (Rankings → Share)"),
    _p(r"Bạn THẮNG thách đấu! Bạn: (\d)★ (\d+) lượt • (.+): (\d)★ (\d+) lượt",
       r"You WON the challenge! You: \1★ \2 turns • \3: \4★ \5 turns"),
    _p(r"Bạn chưa vượt được Bạn: (\d)★ (\d+) lượt • (.+): (\d)★ (\d+) lượt",
       r"Not beaten yet. You: \1★ \2 turns • \3: \4★ \5 turns"),
]


# ---- phần 4: lời khuyên của Cô Lá, thông báo nổi, kịch bản, dashboard, trình tạo màn (đo bằng tools/i18n_audit.py)
def _names(s):
    """Dịch danh sách tên cách nhau bởi dấu phẩy (công trình, thành tựu…)."""
    return ", ".join(tr(x.strip()) for x in s.split(","))


def _pair(m):
    """"Tiêu đề: mô tả" – dịch từng phần (sự kiện, nghiên cứu…)."""
    return tr(m.group(1)) + m.group(2) + tr(m.group(3))


EXACT.update({
    "Tiếng Việt": "Tiếng Việt", "Lá": "Leaf", "Thu nhập": "Income", "Rác": "Waste", "Kẹt xe%": "Traffic%",
    "Thất nghiệp%": "Unemployment%", "Cầu": "Demand", "Nước": "Water", "Dân/10": "Pop/10", "Điện / Điểm lá": "Power / Leaf",
    "Màn của tôi": "My level", "bấm để đóng  •  C: tắt cố vấn": "click to close  •  C: advisor off",
    "bấm để xem công trình  •  C: tắt cố vấn": "click to see the building  •  C: advisor off",
    "Vùng đất (đổi vùng hoặc kích thước sẽ dựng lại bản đồ, giữ các công trình còn vừa):":
        "Land (changing land or size rebuilds the map and keeps the buildings that still fit):",
    "Đặt công trình dựng sẵn ngay trên bản đồ (miễn phí). Bấm vào công trình để nâng cấp hoặc phá.":
        "Place starting buildings right on the map (free). Click a building to upgrade or remove it.",
    "Có ≥ 3 trạm sạc xe điện": "≥ 3 EV charging stations", "Có ≥ 3 nhà máy nước": "≥ 3 water plants",
    "Không còn nước bẩn": "No polluted water left", "Bật chính sách hạn chế đồ nhựa": "Turn on the plastic ban",
    "Điện tái tạo 100%": "100% renewable power", "Không còn nhiệt điện than": "No coal power plants left",
    "Hấp thụ CO₂ nhiều hơn thải ra ≥ 10": "CO₂ absorbed exceeds emitted by ≥ 10",
    "Phát thải ròng ≤ 0 (CO₂ thải ≤ hấp thụ)": "Net emissions ≤ 0 (CO₂ emitted ≤ absorbed)",
    "5 chặng liên tiếp, khó dần từ thị trấn nhỏ tới siêu đô thị; vùng đất mỗi chặng là ngẫu nhiên.":
        "5 stages in a row, from small town to megacity; the land of each stage is random.",
    "Trước mỗi chặng chọn 1 trong 3 lá bài. Lá bài giữ hiệu lực tới hết hành trình.":
        "Before each stage pick 1 of 3 cards. Cards last until the end of the journey.",
    "Lá xanh là lợi thế; lá cam là thỏa thuận: một bất lợi đổi lấy phần thưởng lớn.":
        "Green cards are boons; orange cards are deals: a drawback in exchange for a big reward.",
    "Thua một chặng là kết thúc. Mỗi lần chơi là một hành trình khác!": "Lose a stage and it's over. Every journey is different!",
    "Chưa có màn nào. Bấm \"Tạo màn mới\" để thiết kế thành phố và mục tiêu của riêng bạn!":
        "No levels yet. Click \"New level\" to design your own city and goals!",
    "Màn do bạn bè gửi: bấm \"Dán mã chia sẻ\", hoặc chép file .json vào thư mục custom_levels/.":
        "Levels from friends: click \"Paste share code\", or copy the .json file into the custom_levels/ folder.",
    "Đê đã giữ được: Thành phố an toàn qua mùa lũ.": "The dike held: the city made it safely through the floods.",
    # cốt truyện kịch bản
    "Triều cường và mưa lớn khiến nhiều khu phố ngập sâu. Hãy phủ xanh thành phố, giữ cho nhà cửa không bị hư hỏng và vẫn đón thêm cư dân mới.":
        "High tides and heavy rain flood many streets. Green the city, keep homes from being damaged and still welcome new residents.",
    "Những ngày mùa đông, bụi mịn phủ kín bầu trời thủ đô. Giảm khói xe và khói nhà máy để người dân lại được hít thở không khí trong lành.":
        "In winter, fine dust blankets the capital's sky. Cut traffic and factory smoke so people can breathe clean air again.",
    "Mùa khô kéo dài, nước mặn lấn sâu vào kênh rạch, nước ngọt ngày càng hiếm. Bảo đảm nước sạch cho mọi nhà mà vẫn giữ được ruộng vườn xanh tốt.":
        "The dry season drags on, salt water creeps up the canals and fresh water grows scarce. Supply clean water to every home and keep the land green.",
    "Thành phố trên cao nguyên lớn nhanh, đồi rừng bị thay bằng bê tông và đường phố ngày càng đông xe. Phát triển mà vẫn giữ rừng xanh và không khí mát lành.":
        "The highland city grows fast: forested hills turn to concrete and streets fill with traffic. Grow while keeping the forests and the cool, fresh air.",
    "Bãi rác quá tải, mùi hôi lan khắp thung lũng. Xây hệ thống xử lý rác, khuyến khích hạn chế đồ nhựa và biến rác thành vật liệu xây dựng.":
        "The landfill is overflowing and the smell fills the valley. Build waste treatment, cut plastics and turn waste into building materials.",
    "Thành phố cam kết đạt phát thải ròng bằng 0. Dần thay nhà máy nhiệt điện than bằng điện sạch, trồng thêm rừng mà vẫn đủ điện cho dân cư đông đúc.":
        "The city has pledged net-zero emissions. Replace coal power with clean energy, plant forests and still power a busy city.",
    # "Bạn có biết?"
    "Nhiều khu vực ở TP.HCM có địa hình thấp, nên dễ ngập khi triều cường xảy ra cùng lúc với mưa lớn.":
        "Many parts of Ho Chi Minh City are low-lying, so they flood easily when high tides coincide with heavy rain.",
    "Cây xanh, công viên và mặt đất thấm nước giúp giữ lại nước mưa, giảm lượng nước chảy tràn trên đường phố.":
        "Trees, parks and permeable ground hold rainwater and reduce runoff on the streets.",
    "Rừng ngập mặn Cần Giờ được UNESCO công nhận là Khu dự trữ sinh quyển thế giới vào năm 2000.":
        "The Can Gio mangrove forest was recognised by UNESCO as a World Biosphere Reserve in 2000.",
    "Rừng ngập mặn ven biển giúp giảm sức mạnh của sóng và bảo vệ bờ biển khỏi xói lở.":
        "Coastal mangroves weaken waves and protect the shore from erosion.",
    "Bụi mịn PM2.5 là các hạt nhỏ hơn 2,5 micromet, đủ nhỏ để đi sâu vào phổi.":
        "PM2.5 fine dust is made of particles smaller than 2.5 micrometres – small enough to reach deep into the lungs.",
    "Năm 2021, Tổ chức Y tế Thế giới (WHO) khuyến nghị nồng độ PM2.5 trung bình năm không nên vượt quá 5 µg/m³.":
        "In 2021 the World Health Organization (WHO) recommended that annual average PM2.5 should not exceed 5 µg/m³.",
    "Khí thải giao thông, sản xuất công nghiệp và việc đốt rác, đốt rơm rạ đều góp phần làm tăng bụi mịn.":
        "Traffic exhaust, industry and burning waste or straw all add to fine dust.",
    "Xe buýt, tàu điện và xe điện giúp giảm khí thải so với việc mỗi người đi một xe máy chạy xăng.":
        "Buses, trains and electric vehicles cut emissions compared with everyone riding a petrol motorbike.",
    "Mùa khô 2019–2020, xâm nhập mặn ở Đồng bằng sông Cửu Long được đánh giá là rất nghiêm trọng.":
        "In the 2019–2020 dry season, salt-water intrusion in the Mekong Delta was assessed as very severe.",
    "Trữ nước ngọt trong mùa mưa và dùng nước tiết kiệm giúp người dân vượt qua mùa khô.":
        "Storing fresh water in the rainy season and using water sparingly helps people get through the dry season.",
    "Nước thải công nghiệp chưa xử lý làm ô nhiễm nguồn nước, khiến nước sạch càng khan hiếm.":
        "Untreated industrial wastewater pollutes water sources and makes clean water even scarcer.",
    "Nhà máy nước lọc và khử trùng nước để người dân có nước an toàn cho sinh hoạt.":
        "Water plants filter and disinfect water so people have safe water at home.",
    "Cây xanh hấp thụ CO₂ và tạo bóng mát, giúp giảm hiệu ứng \"đảo nhiệt\" ở đô thị.":
        "Trees absorb CO₂ and give shade, reducing the urban \"heat island\" effect.",
    "Bê tông và nhựa đường hấp thụ nhiệt ban ngày và tỏa ra vào ban đêm, làm thành phố nóng hơn vùng quê.":
        "Concrete and asphalt soak up heat by day and release it at night, so cities are hotter than the countryside.",
    "Rừng đầu nguồn giữ đất, giữ nước, giúp giảm lũ quét và sạt lở khi mưa lớn.":
        "Upstream forests hold soil and water, reducing flash floods and landslides in heavy rain.",
    "Phương tiện công cộng chở được nhiều người hơn trên cùng một diện tích mặt đường.":
        "Public transport carries more people on the same amount of road space.",
    "Phân loại rác tại nguồn giúp tái chế được nhiều hơn và giảm lượng rác phải chôn lấp.":
        "Sorting waste at the source lets more be recycled and less go to landfill.",
    "Túi ni lông và đồ nhựa dùng một lần phải mất rất nhiều năm mới phân hủy trong tự nhiên.":
        "Plastic bags and single-use plastics take a very long time to break down in nature.",
    "Rác hữu cơ có thể ủ thành phân bón, rác xây dựng có thể nghiền làm vật liệu mới.":
        "Organic waste can be composted, and construction waste can be crushed into new materials.",
    "Rác tồn đọng gây mùi, thu hút ruồi muỗi và có thể làm ô nhiễm đất, nước ngầm.":
        "Piled-up waste smells, attracts flies and mosquitoes, and can pollute soil and groundwater.",
    "Tại Hội nghị COP26 năm 2021, Việt Nam cam kết đạt mức phát thải ròng bằng 0 vào năm 2050.":
        "At the COP26 conference in 2021, Vietnam pledged to reach net-zero emissions by 2050.",
    "\"Phát thải ròng bằng 0\" nghĩa là lượng khí nhà kính thải ra được cân bằng bởi lượng được hấp thụ hoặc loại bỏ.":
        "\"Net zero\" means greenhouse gases emitted are balanced by the amount absorbed or removed.",
    "Điện gió và điện mặt trời không thải CO₂ khi vận hành, khác với nhiệt điện than.":
        "Wind and solar power emit no CO₂ while running, unlike coal power.",
    "Pin lưu trữ giúp giữ điện tái tạo dư để dùng khi trời lặng gió hoặc không có nắng.":
        "Storage batteries keep spare renewable power for calm or cloudy times.",
    # gợi ý của màn (phần còn thiếu)
    "Xây nhà riêng để đón dân. Đặt đường đi dạo/công viên sát nhà để tăng tiền thuê!":
        "Build houses to attract residents. Put promenades/parks next to homes to raise rent!",
    "Rác tích tụ làm giảm điểm lá – xây trạm xử lý rác. Đường đông xe thì xây trạm xe buýt.":
        "Piling waste lowers your leaf score – build a waste plant. Busy roads? Build bus stops.",
    "Nhà máy hóa chất rất nhiều tiền nhưng ô nhiễm, ồn, làm bẩn nguồn nước và cần nhiều công nhân: đặt xa khu dân cư!":
        "Chemical plants make lots of money but pollute, make noise, foul the water and need many workers: keep them away from homes!",
    "Chính sách điện mặt trời áp mái: thành phố càng nhiều nhà càng dư điện sạch.":
        "Rooftop solar policy: the more homes, the more spare clean power.",
    "Sắp hết vật liệu. Xưởng vật liệu không tốn vật liệu để xây và cho thêm +8 mỗi lượt.":
        "Running out of materials. A workshop costs no materials to build and gives +8 per turn.",
    "Đủ tiền và lá xanh để nâng một nhà lên Chung cư cao tầng – chứa nhiều dân hơn mà không tốn đất.":
        "You can afford to upgrade a home to a High-rise – more residents without using more land.",
})
PATTERNS += [
    _p(r"(\d+)–(\d+): (.+)", lambda m: "%s–%s: %s" % (m.group(1), m.group(2), tr(m.group(3)))),
    _p(r"lượt (\d+)", r"turn \1"), _p(r"Mục tiêu màn (\d+)", r"Level \1 goals"),
    _p(r"(.+) • Lượt (\d+)/(\d+)", lambda m: "%s • Turn %s/%s" % (tr(m.group(1)), m.group(2), m.group(3))),
    _p(r"Tình huống dựa trên vấn đề môi trường có thật ở Việt Nam • thắng lần đầu: \+(\d+) sao để mua nâng cấp",
       r"Situations based on real environmental issues in Vietnam • first win: +\1 upgrade stars"),
    _p(r"(.+)   •   Đi hết lần đầu: \+(\d+) sao để mua nâng cấp",
       lambda m: "%s   •   First full journey: +%s upgrade stars" % (tr(m.group(1)), m.group(2))),
    _p(r"Chặng (\d+)/(\d+) dựa trên màn (\d+)\. Lá bài đang có: (.+)",
       lambda m: "Stage %s/%s based on level %s. Cards held: %s" % (m.group(1), m.group(2), m.group(3), _names(m.group(4)))),
    _p(r"Tip: (.+)", lambda m: "Tip: " + tr(m.group(1))),
    # thông báo nổi
    _p(r"Thành tựu mới: (.+)", lambda m: "New achievement: " + _names(m.group(1))),
    _p(r"Bản vẽ mới: (.+)", lambda m: "New blueprints: " + _names(m.group(1))),
    _p(r"Nghiên cứu xong: (.+?)( – )(.+)", lambda m: "Research done: " + _pair(m)),
    _p(r"Một hộ dân mong muốn: \"(.+)\" \(còn (\d+) lượt\)",
       lambda m: "A household wishes: \"%s\" (%s turns left)" % (tr(m.group(1)), m.group(2))),
    _p(r"Một hộ dân sắp hết kiên nhẫn: \"(.+)\" \(còn (\d+) lượt\)\. Đáp ứng để nhận thưởng tiền và lá xanh\.",
       lambda m: "A household is losing patience: \"%s\" (%s turns left). Meet it for money and leaves." % (tr(m.group(1)), m.group(2))),
    _p(r"Yêu cầu \"(.+)\" đã hết hạn\.", lambda m: "The request \"%s\" has expired." % tr(m.group(1))),
    _p(r"Người dân cảm ơn: \"(.+)\" đã được đáp ứng! \+\$(\d+), \+(\d+) lá",
       lambda m: "Residents say thanks: \"%s\" was met! +$%s, +%s leaves" % (tr(m.group(1)), m.group(2), m.group(3))),
    _p(r"(.+) đã hỏng hẳn – hãy phá dỡ và xây công trình mới!",
       lambda m: "%s is completely broken – demolish it and build a new one!" % tr(m.group(1))),
    _p(r"Chính sách '(.+)' đã có hiệu lực", lambda m: "Policy '%s' is now in effect" % tr(m.group(1))),
    _p(r"Thưởng (.+): \+(\d+) sao để mua nâng cấp!(.*)",
       lambda m: "Bonus for %s: +%s upgrade stars!%s" % (
           {"hạ màn trùm": "beating a boss", "thử thách ngày": "the daily challenge", "hoàn thành kịch bản": "a scenario",
            "đi hết hành trình": "the whole journey"}.get(m.group(1), m.group(1)), m.group(2), tr(m.group(3).strip()) and
           "   " + tr(m.group(3).strip()) if m.group(3).strip() else "")),
    # lời khuyên của Cô Lá
    _p(r"Đang dư (\d+) điện\. Mở bảng Ngân sách \(phím B\) để bán điện cho vùng lân cận lấy tiền\.",
       r"\1 spare power. Open the Budget panel (key B) to sell it to neighbouring regions."),
    _p(r"Ngân sách dồi dào \(\$(\d+)\)\. Đầu tư thêm nhà ở hoặc cây xanh để về đích sớm, lấy thêm sao\.",
       r"Plenty of budget ($\1). Invest in more homes or greenery to finish early for extra stars."),
    _p(r"Chỉ (\d+)% công trình có trạm cứu hỏa gần: cháy lớn sẽ phá hỏng nhà cửa\. Xây trạm cứu hỏa\.",
       r"Only \1% of buildings have a fire station nearby: big fires will wreck them. Build fire stations."),
    _p(r"Nhiều nhà chưa có bệnh viện gần \(chỉ (\d+)% được phủ\): dân lo lắng, kém vui\. Xây bệnh viện giữa khu dân cư\.",
       r"Many homes have no hospital nearby (only \1% covered): people worry and are less happy. Build a hospital among the homes."),
    _p(r"An ninh kém: chỉ (\d+)% nhà ở có đồn công an gần, cửa hàng hay bị trộm\. Xây đồn công an\.",
       r"Poor safety: only \1% of homes have a police station nearby, shops get robbed. Build police stations."),
    _p(r"(\d+)% người lao động đang thất nghiệp\. Cửa hàng, văn phòng, xưởng và nhà máy tạo việc làm\.",
       r"\1% of workers are unemployed. Shops, offices, workshops and factories create jobs."),
    _p(r"Thiếu công nhân: doanh nghiệp chỉ chạy (\d+)% công suất\. Xây thêm nhà ở để có người làm\.",
       r"Labour shortage: businesses run at only \1%. Build more homes to get workers."),
    _p(r"Rác tăng (\d+) mỗi lượt và đang làm giảm điểm lá\. Hãy (.+)\.",
       lambda m: "Waste grows by %s per turn and lowers your leaf score. %s." % (m.group(1), {
           "xây trạm xử lý rác": "Build a waste plant",
           "bớt công trình nhiều rác": "Cut buildings that make lots of waste"}.get(m.group(2).split(" hoặc ")[0], "Build a waste plant")
           + (" or turn on the plastic ban" if "hạn chế đồ nhựa" in m.group(2) else ""))),
    _p(r"(.+) đang sát nguồn ô nhiễm \(môi trường lân cận (-?\d+)\) và sắp bị bỏ hoang\. Đặt cây xanh cạnh nhà hoặc dời nhà máy ra xa\.",
       lambda m: "%s is next to pollution (local environment %s) and about to be abandoned. Plant trees next to it or move the factory away."
       % (tr(m.group(1)), m.group(2))),
    _p(r"(.+) đang xuống cấp, thu nhập giảm\. Nâng cấp sẽ cải tạo lại độ bền 100%\.",
       lambda m: "%s is worn and earns less. Upgrading renovates it back to 100%% condition." % tr(m.group(1))),
    _p(r"(.+) đang xuống cấp và sẽ hỏng khi độ bền về 0%\. Chuẩn bị tiền để phá dỡ, xây mới\.",
       lambda m: "%s is worn and will break at 0%% condition. Save money to rebuild it." % tr(m.group(1))),
    _p(r"(.+) đã hỏng hẳn và không còn hoạt động\. Phá dỡ để lấy lại đất rồi xây mới\.",
       lambda m: "%s is completely broken. Demolish it to free the land and build again." % tr(m.group(1))),
    _p(r"(.+) đã bị bỏ hoang vì ô nhiễm\. Phá công trình gây ô nhiễm gần đó hoặc xây rừng/công viên bên cạnh\.",
       lambda m: "%s was abandoned because of pollution. Remove the polluter nearby or build a forest/park next to it." % tr(m.group(1))),
    _p(r"(.+) quá ồn \((\S+)\), tiền thuê bị giảm\. Trồng rừng hoặc công viên bên cạnh để làm dịu tiếng ồn\.",
       lambda m: "%s is too noisy (%s), rent is reduced. Plant a forest or park next to it to soften the noise." % (tr(m.group(1)), m.group(2))),
    _p(r"Điểm lá đang âm \((-?\d+)\)\. Xây đường đi dạo, công viên sát nhà: vừa tăng lá vừa tăng tiền thuê\.",
       r"Leaf score is negative (\1). Build promenades and parks next to homes: more leaves and higher rent."),
    _p(r"Sắp hết đất trống! Bấm nút Mở rộng đất \(phím E\) để mua thêm lô, giá từ \$(\d+)\.",
       r"Almost out of land! Use Expand land (key E) to buy plots, from $\1."),
    _p(r"Thiếu (\d+) điện: thu nhập giảm và dân kém vui\. Hãy xây thêm (.+)\.",
       lambda m: "Short of %s power: income drops and people are unhappy. Build more %s." % (m.group(1), tr(m.group(2)).lower())),
    _p(r"Thiếu (\d+) nước: dân kém vui, tiền thuê nhà giảm\. Hãy xây thêm (.+)\.",
       lambda m: "Short of %s water: people are unhappy and rent drops. Build more %s." % (m.group(1), tr(m.group(2)).lower())),
    _p(r"Dân chỉ vui (\d+)% nên nhà không kín người\. Hãy (.+)\.",
       lambda m: "People are only %s%% happy so homes aren't full. %s." % (m.group(1), "Build a school" if "trường" in m.group(2)
                                                                           else "Cut pollution, supply power and clear waste")),
    _p(r"Thương mại thiếu khách \(chỉ (\d+)% công suất\)\. Xây thêm nhà ở trước khi mở cửa hàng mới\.",
       r"Shops lack customers (only \1% busy). Build more homes before opening new shops."),
    _p(r"Chỉ còn (\d+) lượt! Chưa đạt: (.+)\.",
       lambda m: "Only %s turns left! Still missing: %s." % (m.group(1), "; ".join(tr(x) for x in m.group(2).split("; ")))),
    _p(r"Nhà máy làm bẩn (\d+) nguồn nước sạch mỗi lượt\. Hãy (.+) hoặc trồng rừng\.",
       lambda m: "Factories pollute %s clean water per turn. %s or plant forests." % (
           m.group(1), "Build a water plant to clean it" if "nhà máy nước" in m.group(2) else "Cut polluting factories")),
    _p(r"AQI (\d+) – không khí ô nhiễm, dễ gặp khói bụi\. Hãy (.+)\.",
       lambda m: "AQI %s – polluted air, smog is likely. %s." % (m.group(1), "; ".join(
           {"xây rừng, công viên": "Build forests and parks", "bật thuế carbon": "turn on the carbon tax",
            "xây trạm sạc xe điện": "build EV charging stations"}.get(x.strip(), x) for x in m.group(2).split(", ")))),
    _p(r"Đường phố kẹt xe \((\d+)% sức chứa\): CO₂ tăng, thương mại ế\. (.*)",
       lambda m: "Traffic jams (%s%% of capacity): more CO₂, fewer shoppers. %s" % (m.group(1), "Build " + ", ".join(
           tr(x.strip()).lower() for x in m.group(2)[len("Hãy xây "):-1].split(",")) + "." if m.group(2).startswith("Hãy xây")
           else "Spread out factories and offices.")),
    _p(r"Bão làm tua-bin gió giảm công suất trong vài lượt\.(.*)",
       lambda m: "A storm cuts wind turbine output for a few turns." + (" A storage battery keeps power during storms."
                                                                         if m.group(1) else "")),
    _p(r"Trạm pin lưu trữ chỉ hoạt động khi có điện gió hoặc mặt trời để tích trữ\.",
       "A storage battery only works with wind or solar power to store."),
    _p(r"Ngân sách sắp cạn mà mỗi lượt vẫn lỗ (\d+) xu! Xây nhà hoặc cửa hàng để có thu nhập, tắt bớt chính sách tốn phí\.",
       r"The budget is nearly empty and you lose \1 coins per turn! Build homes or shops for income, turn off costly policies."),
    # sự kiện
    _p(r"(Nắng nóng kéo dài|Đột phá công nghệ xanh|Lễ hội thành phố|Hạn hán|Bão lớn|Khủng hoảng khói bụi|Lũ lụt)(: )(.+)", _pair),
    _p(r"Nếu không đắp đê: khoảng (\d+) công trình mất (\d+)% độ bền và rác \+(\d+)\. Mỗi rừng hoặc 2 công viên bớt được 1 công trình bị ngập\.",
       r"Without a dike: about \1 buildings lose \2% condition and waste +\3. Each forest or 2 parks saves 1 building."),
    _p(r"CO₂ \+(\d+), rác \+(\d+) đã xả ra môi trường\. Nếu bỏ qua: điểm lá -(\d+) trong (\d+) lượt\.",
       r"CO₂ +\1 and waste +\2 have leaked. If ignored: leaf −\3 for \4 turns."),
    # chính sách, dashboard
    _p(r"Sau (\d+) lượt: (.+?)( Phí: \$(\d+)/lượt\.)?$",
       lambda m: tr("Sau %s lượt: %s" % (m.group(1), m.group(2))) + (" Upkeep: $%s/turn." % m.group(4) if m.group(3) else "")),
    _p(r"L(\d+) (Xây|Nghiên cứu|Phá|Nâng cấp|Bật|Tắt) (.+)", lambda m: "T%s %s %s" % (m.group(1), {
        "Xây": "Build", "Nghiên cứu": "Research", "Phá": "Remove", "Nâng cấp": "Upgrade", "Bật": "On:", "Tắt": "Off:"}[m.group(2)],
        tr(m.group(3)))),
    _p(r"CO₂ đã cắt giảm nhờ năng lượng tái tạo: (\d+)   •   Đã chi: \$(-?\d+)   •   Đã thu: \$(-?\d+)",
       r"CO₂ saved by renewables: \1   •   Spent: $\2   •   Earned: $\3"),
    _p(r"(.+?): (Điện mặt trời .+|Đất lành.+|Điện gió .+|Cây hút .+|Tiền nhà .+)",
       lambda m: "%s: %s" % (tr(m.group(1)), tr(m.group(2)))),
    # lớp bản đồ
    _p(r"(.+): chưa có trạm trong bán kính 2 ô \(tàu điện: 3 ô\)", lambda m: "%s: no stop within 2 tiles (metro: 3)" % tr(m.group(1))),
    _p(r"(.+): có xe buýt/tàu điện trong tầm đi bộ", lambda m: "%s: bus/metro within walking distance" % tr(m.group(1))),
    _p(r"(.+): tốt, thu nhập ([+-]\d+)/lượt", lambda m: "%s: good, income %s/turn" % (tr(m.group(1)), m.group(2))),
    _p(r"(.+): (tốt|xuống cấp|đã hỏng hẳn|bị bỏ hoang vì ô nhiễm)(.*), thu nhập ([+-]\d+)/lượt",
       lambda m: "%s: %s%s, income %s/turn" % (tr(m.group(1)), {"tốt": "good", "xuống cấp": "worn", "đã hỏng hẳn": "broken",
                                                                "bị bỏ hoang vì ô nhiễm": "abandoned (pollution)"}[m.group(2)],
                                                m.group(3).replace("độ bền", "condition"), m.group(4))),
    _p(r"(.+): tiếng ồn (\S+)(.*)", lambda m: "%s: noise %s%s" % (tr(m.group(1)), m.group(2), m.group(3).replace(
        " – nhà ở đây tiền thuê giảm ", " – homes here lose ").replace("%", "% rent") if m.group(3) else "")),
    _p(r"(.+): (thiếu .+|đủ dịch vụ đang cần)", lambda m: "%s: %s" % (tr(m.group(1)), "all needed services"
                                                                       if m.group(2).startswith("đủ") else "missing " + ", ".join(
        tr(x.strip().capitalize()).lower() for x in m.group(2)[5:].split(",")))),
    _p(r"(.+): phủ sóng bán kính (\d+) ô", lambda m: "%s: service radius %s tiles" % (tr(m.group(1)), m.group(2))),
    # trình tạo màn
    _p(r"\+ (.+)", lambda m: "+ " + tr(m.group(1))),
    _p(r"Tác giả: (.+)", r"Author: \1"),
    _p(r"(.+) • (\d+)×(\d+) • (\d+) công trình • (\d+) mục tiêu",
       lambda m: "%s • %s×%s • %s buildings • %s goals" % (tr(m.group(1)), m.group(2), m.group(3), m.group(4), m.group(5))),
    _p(r"Dân (\d+) • điện (\d+)/(\d+) • nước (\d+)/(\d+)", r"Pop \1 • power \2/\3 • water \4/\5"),
    _p(r"Điểm lá ([+-]\d+) • AQI ban đầu (\d+)", r"Leaf \1 • starting AQI \2"),
    _p(r"≈ (\d+) phút ở tốc độ x1 • ★2 khi xong trước lượt (\d+)", r"≈ \1 min at x1 speed • ★2 if done before turn \2"),
    _p(r"Mục tiêu \(chọn 1–(\d+), bấm để bật/tắt, −/\+ để chỉnh\):", r"Goals (pick 1–\1, click to toggle, −/+ to adjust):"),
    _p(r"Có ≥ (\d+) (trạm sạc xe điện|nhà máy nước|trạm xử lý rác|trang trại điện mặt trời|trang trại điện gió|xưởng vật liệu|TT thương mại)",
       lambda m: "≥ %s %s" % (m.group(1), {"trạm sạc xe điện": "EV charging stations", "nhà máy nước": "water plants",
                                           "trạm xử lý rác": "waste plants", "trang trại điện mặt trời": "solar farms",
                                           "trang trại điện gió": "wind farms", "xưởng vật liệu": "workshops",
                                           "TT thương mại": "shopping centres"}[m.group(2)])),
    _p(r"Rác tồn đọng ≤ (\d+)", r"Waste ≤ \1"), _p(r"Kẹt xe ≤ (\d+)% sức chứa", r"Traffic ≤ \1% of capacity"),
    _p(r"Y tế phủ ≥ (\d+)% nhà ở", r"Health covers ≥ \1% of homes"),
    _p(r"Không có công trình hỏng / bỏ hoang", "No broken / abandoned buildings"),
]


# ---- mô tả sự kiện, yêu cầu của dân, lỗi kết nối
EXACT.update({
    "AQI vượt ngưỡng nguy hại – điểm lá tụt mạnh. Hãy xây rừng hoặc tạm dừng nhà máy.":
        "AQI is at a hazardous level – your leaf score drops sharply. Build forests or pause factories.",
    "Giảm 30% chi phí công trình sinh thái, năng lượng tái tạo và nâng cấp.":
        "Green buildings, renewables and upgrades cost 30% less.",
    "Nhu cầu điện tăng 25% trong vài lượt.": "Power demand rises 25% for a few turns.",
    "Thương mại đông khách, doanh thu tăng 30%.": "Shops are busy: commerce income +30%.",
    "Không xử lý rò rỉ – dân phản đối, điểm lá giảm.": "The leak wasn't cleaned up – residents protest and the leaf score drops.",
    "Một số công trình bị ngập, xuống cấp nặng và rác tăng. Cây xanh giúp giữ đất, giảm thiệt hại.":
        "Some buildings flooded, were badly damaged and waste rose. Greenery holds the soil and limits damage.",
    "Thành phố an toàn qua mùa lũ.": "The city made it safely through the floods.",
    "Cây hút CO₂ kém đi, điểm lá giảm, nhu cầu điện tăng trong vài lượt.":
        "Trees absorb less CO₂, leaf score drops and power demand rises for a few turns.",
    "Tua-bin gió phải giảm công suất, dân ngại ra đường. Trạm pin lưu trữ giúp giữ điện.":
        "Wind turbines must slow down and people stay indoors. Storage batteries help keep the power on.",
    "Mong có cây xanh ngay cạnh nhà": "We'd love some greenery next to our home",
    "Cần chỗ mua sắm gần nhà": "We need a shop near home", "Con tôi cần trường học gần nhà": "My child needs a school nearby",
    "Nhà tôi hay bị cúp điện": "Our power keeps cutting out", "Không khí quanh nhà ô nhiễm quá": "The air around our home is too polluted",
    "Nước máy nhà tôi chảy yếu quá": "Our tap water barely flows", "Cần trạm xe buýt gần nhà để đi làm": "We need a bus stop to get to work",
    "Gia đình đông người, muốn nhà rộng hơn": "Big family – we need a bigger home",
    "không kết nối được server": "can't reach the server", "ngoại tuyến": "offline", "không tìm thấy mã": "code not found",
    "Màn của tôi": "My level",
})


# ---- suy nghĩ của hộ dân (thẻ hộ dân khi bấm vào nhà)
EXACT.update({
    "Bệnh viện xa quá, con ốm phải đi cả tiếng.": "The hospital is so far – an hour's trip when the kids are sick.",
    "Cuối tuần cả nhà đi chợ phiên, vui ghê.": "The whole family goes to the weekend market – great fun.",
    "Khu phố yên bình, hàng xóm tốt bụng.": "A peaceful street with kind neighbours.",
    "Khói bụi từ nhà máy làm cả nhà ho suốt.": "Factory smoke has the whole family coughing.",
    "Không khí trong lành, cây xanh mát rượi.": "Fresh air and cool green trees.",
    "Kẹt xe cả tiếng mới tới chỗ làm.": "An hour stuck in traffic to get to work.",
    "Lại cúp điện rồi, tủ lạnh hỏng hết đồ ăn.": "Another power cut – all the food in the fridge spoiled.",
    "Nghe nói khu này mà cháy thì xe cứu hỏa tới không kịp.": "They say if a fire starts here, the fire trucks won't arrive in time.",
    "Rác chất đống ở đầu hẻm, bốc mùi khó chịu.": "Rubbish piles up at the end of the alley and it stinks.",
    "Sáng nào cũng đi dạo trong công viên, thích lắm!": "A walk in the park every morning – love it!",
    "Thuế nhà cao quá, cuối tháng chẳng còn đồng nào.": "Housing tax is so high, nothing's left at the end of the month.",
    "Thuế thấp, cuối tháng còn dư chút tiền tiết kiệm.": "Low taxes – a little left over to save each month.",
    "Thành phố mỗi ngày một đẹp hơn.": "The city gets more beautiful every day.",
    "Tháng này vẫn chưa xin được việc làm.": "Still haven't found a job this month.",
    "Tối nay lại có trộm, ước gì có đồn công an gần đây.": "Another burglary tonight – I wish there were a police station nearby.",
    "Vòi nước nhỏ giọt, phải xách nước từ đầu ngõ.": "The tap only drips – we carry water from the end of the lane.",
    "Ồn quá, đêm nào cũng mất ngủ.": "So noisy, I can't sleep at night.",
})
PATTERNS += [
    _p(r"\u201c(.+)\u201d", lambda m: "\u201c" + tr(m.group(1)) + "\u201d"),
]


PATTERNS += [
    _p(r"Kỳ vọng của người dân: mục tiêu dân số, ngân sách, thu nhập \+(\d+)% vì thành phố đã có nâng cấp sao",
       r"Citizens' expectations: population, budget and income goals +\1% because your city has star upgrades"),
]


# ---- công trình bộ mở rộng
EXACT.update({
 "Nhà phố": "Townhouse",
 "Khu nhà sinh thái": "Eco village",
 "Thư viện": "Library",
 "Chợ nông sản": "Farmers' market",
 "Khách sạn": "Hotel",
 "Vườn cộng đồng": "Community garden",
 "Đài phun nước": "Fountain",
 "Hồ điều hòa": "Retention pond",
 "Thủy điện nhỏ": "Small hydro plant",
 "Điện sinh khối": "Biomass plant",
 "Xưởng dệt may": "Textile mill",
 "Khu công nghệ cao": "Tech park",
 "Trạm ủ phân hữu cơ": "Compost station",
 "Lò đốt rác phát điện": "Waste-to-energy plant",
 "Bể chứa nước mưa": "Rainwater tank",
 "Trạm xe đạp công cộng": "Bike-share station",
 "Trạm y tế": "Health clinic"
})

EXACT.update({"Rê chuột qua bong bóng là thu luôn": "Collect bubbles by hovering the mouse"})
