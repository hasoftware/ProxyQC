# -*- coding: utf-8 -*-
"""
i18n.py — Đa ngôn ngữ cho giao diện + báo cáo.
Ngôn ngữ: Tiếng Việt (vi), English (en), 中文 (zh), Русский (ru).

Dùng:
    import i18n
    i18n.set_lang("en")
    i18n.tr("btn_start")
    i18n.tr("verdict_good", p=99.7)
"""

_LANG = "vi"
LANGS = [("vi", "Tiếng Việt"), ("en", "English"), ("zh", "中文"), ("ru", "Русский")]


def set_lang(code):
    global _LANG
    if code in TR:
        _LANG = code


def get_lang():
    return _LANG


def tr(key, **kw):
    s = TR.get(_LANG, {}).get(key)
    if s is None:
        s = TR["vi"].get(key, key)
    return s.format(**kw) if kw else s


TR = {
    # ============================ VIETNAMESE ============================
    "vi": {
        "nav_overview": "Tổng quan", "nav_clean": "Độ sạch IP",
        "nav_about": "Giới thiệu", "nav_log": "Nhật ký",
        "lang_label": "Ngôn ngữ",
        "cfg_title": "Cấu hình", "cfg_proxy": "PROXY (IP:PORT:USER:PASS)",
        "cfg_requests": "SỐ REQUEST", "cfg_concurrency": "ĐỒNG THỜI",
        "cfg_timeout": "TIMEOUT (giây)", "cfg_retry": "Retry khi lỗi",
        "cfg_repcheck": "Kèm kiểm tra độ sạch IP (≤100 IP, chậm)",
        "btn_start": "Bắt đầu", "btn_stop": "Dừng", "btn_save": "Lưu báo cáo",
        "kpi_done": "Đã gửi", "kpi_ok": "Thành công", "kpi_unique": "IP unique",
        "kpi_rps": "Tốc độ req/s", "kpi_err": "Lỗi", "kpi_dup": "Trùng lặp",
        "kpi_subnets": "Subnet /24+/48", "kpi_lat": "Độ trễ TB",
        "tbl_title": "Danh sách exit IP", "tbl_ip": "Exit IP", "tbl_ms": "ms",
        "tbl_type": "Loại", "tbl_cc": "QG", "tbl_clean": "Sạch",
        "val_clean": "Sạch", "val_dirty": "Bẩn",
        "chart_health": "Tình trạng (OK / Lỗi)", "chart_lat": "Phân bố độ trễ",
        "chart_clean": "Độ sạch IP", "chart_country": "Top quốc gia",
        "chart_nodata": "chưa có dữ liệu",
        "chart_legend_health": "OK {ok}   ·   Lỗi {err}",
        "chart_legend_clean": "Sạch {clean}   ·   Bẩn {dirty}",
        "verdict_prefix": "Kết luận: ", "verdict_error": "Có lỗi — xem tab Nhật ký.",
        "status_ready": "Sẵn sàng", "status_running": "Đang chạy",
        "status_done": "Hoàn tất", "status_stopped": "Đã dừng",
        "log_error_prefix": "LỖI: ",
        "clean_title": "Chi tiết độ sạch",
        "clean_placeholder": "Bật 'Kèm kiểm tra độ sạch IP' rồi chạy để xem ở đây.",
        "clean_c_clean": "IP sạch", "clean_c_black": "Dính blacklist",
        "clean_c_proxy": "Cờ proxy", "clean_c_mobile": "Cờ mobile (tốt)",
        "clean_d_checked": "Đã kiểm tra: {n}/{total} IP",
        "clean_d_clean": "IP sạch (không blacklist, không cờ proxy/hosting): {clean} ({cp:.0f}%)",
        "clean_d_flags": "Dính blacklist: {black} · Cờ proxy: {proxy} · Cờ hosting: {host} · Cờ mobile: {mobile}",
        "clean_d_blacklist": "Blacklist dính nhiều nhất: {items}",
        "clean_v_good": "=> Pool khá sạch, tốt cho nuôi acc.",
        "clean_v_mid": "=> Trung bình: nên lọc IP trước khi dùng.",
        "clean_v_bad": "=> NHIỀU IP BẨN: rủi ro cao khi nuôi acc!",
        "about_ver": "Phiên bản {ver}   ·   © HASOFTWARE",
        "about_q_what": "Phần mềm này dùng để làm gì?",
        "about_desc": ("Công cụ kiểm tra chất lượng proxy unlimited (xoay / backconnect) — "
                       "giúp bạn kiểm chứng proxy đã mua có đúng như quảng cáo không:\n\n"
                       "•  Đo độ đa dạng pool: tỉ lệ IP unique, trùng lặp, số subnet và ước "
                       "lượng kích thước pool (Lincoln-Petersen, Chao1, birthday).\n"
                       "•  Kiểm tra proxy có THẬT SỰ xoay IP ở mỗi request hay không.\n"
                       "•  Đánh giá ĐỘ SẠCH IP: blacklist (DNSBL), cờ proxy/hosting/mobile, "
                       "phân bố quốc gia — quan trọng cho việc nuôi / quản lý nhiều tài khoản.\n"
                       "•  Theo dõi độ ổn định: tỉ lệ thành công, độ trễ, tốc độ."),
        "about_q_credit": "Bản quyền & tác giả",
        "about_credit": ("Bản quyền © HASOFTWARE.\nLập trình viên: HoangAnhDev.\n"
                         "Được phát triển với sự hỗ trợ của Claude Code."),
        "about_warn": ("⚠  PHẦN MỀM HOÀN TOÀN MIỄN PHÍ. Nghiêm cấm mua bán, cho thuê hay "
                       "thương mại hoá dưới mọi hình thức. Nếu bạn phải TRẢ TIỀN để có phần "
                       "mềm này thì bạn đã bị lừa — hãy tải bản gốc miễn phí tại kênh chính "
                       "thức của HASOFTWARE bên dưới."),
        "about_q_links": "Liên kết chính thức",
        "about_link_tg_ha": "Telegram HASOFTWARE", "about_link_gh_ha": "GitHub HASOFTWARE",
        "about_link_tg_dev": "Telegram Dev — HoangAnhDev",
        # ---- báo cáo ----
        "r_h1": "KẾT QUẢ KIỂM TRA CHẤT LƯỢNG PROXY",
        "r_s1": "[1] ĐỘ ỔN ĐỊNH", "r_total": "Tổng request gửi",
        "r_ok": "Thành công", "r_err": "Lỗi",
        "r_noip": "Không thu được exit IP nào => không thể đánh giá pool.",
        "r_latency": "Độ trễ (ms): nhỏ nhất={mn} · trung vị={md} · trung bình={av} · p95={p95} · lớn nhất={mx}",
        "r_s2": "[2] ĐA DẠNG & TRÙNG LẶP POOL", "r_iptype": "Loại IP",
        "r_fullunique": "IP full unique", "r_unitunique": "Đơn vị unique (/64 cho IPv6)",
        "r_dup": "Số request bị trùng", "r_subnets": "Subnet (/24 v4, /48 v6) khác nhau",
        "r_repeated": "IP bị lặp nhiều nhất:", "r_times": "lần",
        "r_norepeat": "-> Không có IP nào bị lặp. Rất tốt!",
        "r_s3": "[3] KIỂM TRA XOAY IP",
        "r_warn_gw": "CẢNH BÁO: exit IP trùng gateway {gw} (có thể không xoay).",
        "r_warn_one": "CẢNH BÁO: chỉ có 1 exit IP duy nhất => proxy KHÔNG xoay!",
        "r_rotate_ok": "OK: phát hiện {n} đơn vị IP khác nhau => có xoay.",
        "r_s4": "[4] ƯỚC LƯỢNG KÍCH THƯỚC POOL",
        "r_lp": "Lincoln-Petersen: ~{n} (khoảng tin cậy 95%: {lo} – {hi})",
        "r_lp_no": "Lincoln-Petersen: chưa đủ trùng lặp (pool >> số mẫu, tăng số request)",
        "r_chao": "Chao1: ~{n} (khoảng tin cậy 95%: {lo} – {hi})",
        "r_chao_pt": "Chao1: ~{n}",
        "r_birthday": "Kiểm chứng birthday: ~{n} ({c} va chạm)",
        "r_birthday_no": "Kiểm chứng birthday: 0 va chạm -> pool lớn hơn nhiều số mẫu",
        "r_s5": "[5] ĐƯỜNG CONG IP MỚI (request -> số IP unique tích lũy)",
        "r_curve_row": "{req} req | {uniq} unique",
        "r_curve_flat": "-> Đường cong ĐÃ NGANG: pool nhỏ/sắp cạn, IP bắt đầu lặp lại.",
        "r_curve_rising": "-> Đường cong CÒN TĂNG: pool lớn hơn số request đã gửi.",
        "v_noip": "Không thu được IP — kiểm tra lại proxy.",
        "v_excellent": "Xuất sắc: {p:.1f}% IP khác nhau, pool đa dạng cao.",
        "v_good": "Tốt: {p:.1f}% IP khác nhau.",
        "v_mid": "Trung bình: chỉ {p:.1f}% IP khác nhau, có trùng lặp đáng kể.",
        "v_poor": "Kém: chỉ {p:.1f}% IP khác nhau — pool nhỏ/xoay vòng.",
    },
    # ============================ ENGLISH ============================
    "en": {
        "nav_overview": "Overview", "nav_clean": "IP Cleanliness",
        "nav_about": "About", "nav_log": "Log",
        "lang_label": "Language",
        "cfg_title": "Configuration", "cfg_proxy": "PROXY (IP:PORT:USER:PASS)",
        "cfg_requests": "REQUESTS", "cfg_concurrency": "CONCURRENCY",
        "cfg_timeout": "TIMEOUT (s)", "cfg_retry": "Retry on error",
        "cfg_repcheck": "Include IP cleanliness check (≤100 IPs, slow)",
        "btn_start": "Start", "btn_stop": "Stop", "btn_save": "Save report",
        "kpi_done": "Sent", "kpi_ok": "Success", "kpi_unique": "Unique IPs",
        "kpi_rps": "Speed req/s", "kpi_err": "Errors", "kpi_dup": "Duplicates",
        "kpi_subnets": "Subnets /24+/48", "kpi_lat": "Avg latency",
        "tbl_title": "Exit IP list", "tbl_ip": "Exit IP", "tbl_ms": "ms",
        "tbl_type": "Type", "tbl_cc": "CC", "tbl_clean": "Clean",
        "val_clean": "Clean", "val_dirty": "Dirty",
        "chart_health": "Status (OK / Error)", "chart_lat": "Latency distribution",
        "chart_clean": "IP cleanliness", "chart_country": "Top countries",
        "chart_nodata": "no data",
        "chart_legend_health": "OK {ok}   ·   Error {err}",
        "chart_legend_clean": "Clean {clean}   ·   Dirty {dirty}",
        "verdict_prefix": "Conclusion: ", "verdict_error": "An error occurred — see Log tab.",
        "status_ready": "Ready", "status_running": "Running",
        "status_done": "Done", "status_stopped": "Stopped",
        "log_error_prefix": "ERROR: ",
        "clean_title": "Cleanliness details",
        "clean_placeholder": "Enable 'Include IP cleanliness check' then run to see results here.",
        "clean_c_clean": "Clean IPs", "clean_c_black": "Blacklisted",
        "clean_c_proxy": "Proxy flag", "clean_c_mobile": "Mobile flag (good)",
        "clean_d_checked": "Checked: {n}/{total} IPs",
        "clean_d_clean": "Clean IPs (no blacklist, no proxy/hosting flag): {clean} ({cp:.0f}%)",
        "clean_d_flags": "Blacklisted: {black} · Proxy flag: {proxy} · Hosting flag: {host} · Mobile flag: {mobile}",
        "clean_d_blacklist": "Most hit blacklists: {items}",
        "clean_v_good": "=> Pool is fairly clean, good for account farming.",
        "clean_v_mid": "=> Average: filter IPs before using.",
        "clean_v_bad": "=> MANY DIRTY IPs: high risk for account farming!",
        "about_ver": "Version {ver}   ·   © HASOFTWARE",
        "about_q_what": "What does this software do?",
        "about_desc": ("A tool to check the quality of unlimited (rotating / backconnect) "
                       "proxies — to verify your purchased proxy matches its advertising:\n\n"
                       "•  Measure pool diversity: unique-IP ratio, duplicates, subnet count "
                       "and pool-size estimation (Lincoln-Petersen, Chao1, birthday).\n"
                       "•  Check whether the proxy ACTUALLY rotates the IP on each request.\n"
                       "•  Assess IP CLEANLINESS: blacklists (DNSBL), proxy/hosting/mobile "
                       "flags, country distribution — key for managing many accounts.\n"
                       "•  Track stability: success rate, latency, speed."),
        "about_q_credit": "Copyright & author",
        "about_credit": ("Copyright © HASOFTWARE.\nDeveloper: HoangAnhDev.\n"
                         "Built with the help of Claude Code."),
        "about_warn": ("⚠  THIS SOFTWARE IS COMPLETELY FREE. Selling, renting or any "
                       "commercialization is strictly forbidden. If you had to PAY for this "
                       "software, you have been scammed — download the original free version "
                       "from HASOFTWARE's official channels below."),
        "about_q_links": "Official links",
        "about_link_tg_ha": "Telegram HASOFTWARE", "about_link_gh_ha": "GitHub HASOFTWARE",
        "about_link_tg_dev": "Telegram Dev — HoangAnhDev",
        "r_h1": "PROXY QUALITY CHECK RESULTS",
        "r_s1": "[1] STABILITY", "r_total": "Total requests sent",
        "r_ok": "Success", "r_err": "Errors",
        "r_noip": "No exit IP collected => cannot evaluate the pool.",
        "r_latency": "Latency (ms): min={mn} · median={md} · avg={av} · p95={p95} · max={mx}",
        "r_s2": "[2] DIVERSITY & DUPLICATION", "r_iptype": "IP type",
        "r_fullunique": "Full unique IPs", "r_unitunique": "Unique units (/64 for IPv6)",
        "r_dup": "Duplicated requests", "r_subnets": "Distinct subnets (/24 v4, /48 v6)",
        "r_repeated": "Most repeated IPs:", "r_times": "times",
        "r_norepeat": "-> No repeated IP. Excellent!",
        "r_s3": "[3] ROTATION CHECK",
        "r_warn_gw": "WARNING: exit IP equals gateway {gw} (may not rotate).",
        "r_warn_one": "WARNING: only 1 unique exit IP => proxy does NOT rotate!",
        "r_rotate_ok": "OK: detected {n} distinct IP units => it rotates.",
        "r_s4": "[4] POOL SIZE ESTIMATION",
        "r_lp": "Lincoln-Petersen: ~{n} (95% CI: {lo} – {hi})",
        "r_lp_no": "Lincoln-Petersen: not enough overlap (pool >> sample, increase requests)",
        "r_chao": "Chao1: ~{n} (95% CI: {lo} – {hi})",
        "r_chao_pt": "Chao1: ~{n}",
        "r_birthday": "Birthday check: ~{n} ({c} collisions)",
        "r_birthday_no": "Birthday check: 0 collisions -> pool far larger than the sample",
        "r_s5": "[5] NEW-IP CURVE (requests -> cumulative unique IPs)",
        "r_curve_row": "{req} req | {uniq} unique",
        "r_curve_flat": "-> Curve FLATTENED: small/near-exhausted pool, IPs start repeating.",
        "r_curve_rising": "-> Curve STILL RISING: pool larger than requests sent.",
        "v_noip": "No IP collected — check the proxy.",
        "v_excellent": "Excellent: {p:.1f}% distinct IPs, highly diverse pool.",
        "v_good": "Good: {p:.1f}% distinct IPs.",
        "v_mid": "Average: only {p:.1f}% distinct IPs, notable duplication.",
        "v_poor": "Poor: only {p:.1f}% distinct IPs — small/cycling pool.",
    },
    # ============================ CHINESE ============================
    "zh": {
        "nav_overview": "概览", "nav_clean": "IP 纯净度",
        "nav_about": "关于", "nav_log": "日志",
        "lang_label": "语言",
        "cfg_title": "配置", "cfg_proxy": "代理 (IP:PORT:USER:PASS)",
        "cfg_requests": "请求数", "cfg_concurrency": "并发",
        "cfg_timeout": "超时 (秒)", "cfg_retry": "出错重试",
        "cfg_repcheck": "包含 IP 纯净度检测 (≤100 个, 较慢)",
        "btn_start": "开始", "btn_stop": "停止", "btn_save": "保存报告",
        "kpi_done": "已发送", "kpi_ok": "成功", "kpi_unique": "唯一 IP",
        "kpi_rps": "速度 req/s", "kpi_err": "错误", "kpi_dup": "重复",
        "kpi_subnets": "子网 /24+/48", "kpi_lat": "平均延迟",
        "tbl_title": "出口 IP 列表", "tbl_ip": "出口 IP", "tbl_ms": "ms",
        "tbl_type": "类型", "tbl_cc": "国家", "tbl_clean": "纯净",
        "val_clean": "纯净", "val_dirty": "脏",
        "chart_health": "状态 (成功 / 错误)", "chart_lat": "延迟分布",
        "chart_clean": "IP 纯净度", "chart_country": "国家排行",
        "chart_nodata": "暂无数据",
        "chart_legend_health": "成功 {ok}   ·   错误 {err}",
        "chart_legend_clean": "纯净 {clean}   ·   脏 {dirty}",
        "verdict_prefix": "结论：", "verdict_error": "发生错误 — 请查看日志。",
        "status_ready": "就绪", "status_running": "运行中",
        "status_done": "完成", "status_stopped": "已停止",
        "log_error_prefix": "错误: ",
        "clean_title": "纯净度详情",
        "clean_placeholder": "勾选 '包含 IP 纯净度检测' 并运行后在此查看结果。",
        "clean_c_clean": "纯净 IP", "clean_c_black": "黑名单",
        "clean_c_proxy": "代理标记", "clean_c_mobile": "移动标记 (好)",
        "clean_d_checked": "已检测：{n}/{total} 个 IP",
        "clean_d_clean": "纯净 IP (无黑名单、无代理/主机标记)：{clean} ({cp:.0f}%)",
        "clean_d_flags": "黑名单：{black} · 代理标记：{proxy} · 主机标记：{host} · 移动标记：{mobile}",
        "clean_d_blacklist": "命中最多的黑名单：{items}",
        "clean_v_good": "=> IP 池较纯净，适合养号。",
        "clean_v_mid": "=> 一般：使用前建议筛选 IP。",
        "clean_v_bad": "=> 大量脏 IP：养号风险高！",
        "about_ver": "版本 {ver}   ·   © HASOFTWARE",
        "about_q_what": "本软件用来做什么？",
        "about_desc": ("用于检测 unlimited (轮换 / 反向连接) 代理质量的工具 —— "
                       "帮你验证所购代理是否与宣传相符：\n\n"
                       "•  测量 IP 池多样性：唯一 IP 比例、重复、子网数量，并估算池大小 "
                       "(Lincoln-Petersen、Chao1、birthday)。\n"
                       "•  检测代理是否在每次请求时真正轮换 IP。\n"
                       "•  评估 IP 纯净度：黑名单 (DNSBL)、代理/主机/移动标记、国家分布 —— "
                       "对管理多账号至关重要。\n"
                       "•  跟踪稳定性：成功率、延迟、速度。"),
        "about_q_credit": "版权与作者",
        "about_credit": ("版权所有 © HASOFTWARE。\n开发者：HoangAnhDev。\n"
                         "在 Claude Code 协助下开发。"),
        "about_warn": ("⚠  本软件完全免费。严禁以任何形式买卖、出租或商业化。"
                       "如果你为获取本软件付了钱，那你被骗了 —— 请从下方 HASOFTWARE "
                       "官方渠道下载原始免费版本。"),
        "about_q_links": "官方链接",
        "about_link_tg_ha": "Telegram HASOFTWARE", "about_link_gh_ha": "GitHub HASOFTWARE",
        "about_link_tg_dev": "Telegram 开发者 — HoangAnhDev",
        "r_h1": "代理质量检测结果",
        "r_s1": "[1] 稳定性", "r_total": "发送请求总数",
        "r_ok": "成功", "r_err": "错误",
        "r_noip": "未获取到出口 IP => 无法评估 IP 池。",
        "r_latency": "延迟 (ms)：最小={mn} · 中位={md} · 平均={av} · p95={p95} · 最大={mx}",
        "r_s2": "[2] 多样性与重复", "r_iptype": "IP 类型",
        "r_fullunique": "完整唯一 IP", "r_unitunique": "唯一单元 (IPv6 按 /64)",
        "r_dup": "重复请求数", "r_subnets": "不同子网 (/24 v4, /48 v6)",
        "r_repeated": "重复最多的 IP：", "r_times": "次",
        "r_norepeat": "-> 没有重复 IP。非常好！",
        "r_s3": "[3] 轮换检测",
        "r_warn_gw": "警告：出口 IP 等于网关 {gw} (可能不轮换)。",
        "r_warn_one": "警告：只有 1 个唯一出口 IP => 代理不轮换！",
        "r_rotate_ok": "OK：检测到 {n} 个不同 IP 单元 => 会轮换。",
        "r_s4": "[4] IP 池大小估算",
        "r_lp": "Lincoln-Petersen：~{n} (95% 置信区间：{lo} – {hi})",
        "r_lp_no": "Lincoln-Petersen：重叠不足 (池 >> 样本，请增加请求数)",
        "r_chao": "Chao1：~{n} (95% 置信区间：{lo} – {hi})",
        "r_chao_pt": "Chao1：~{n}",
        "r_birthday": "Birthday 校验：~{n} ({c} 次碰撞)",
        "r_birthday_no": "Birthday 校验：0 次碰撞 -> 池远大于样本",
        "r_s5": "[5] 新增 IP 曲线 (请求数 -> 累计唯一 IP)",
        "r_curve_row": "{req} 请求 | {uniq} 唯一",
        "r_curve_flat": "-> 曲线已走平：池小/将耗尽，IP 开始重复。",
        "r_curve_rising": "-> 曲线仍在上升：池大于已发送的请求数。",
        "v_noip": "未获取到 IP —— 请检查代理。",
        "v_excellent": "优秀：{p:.1f}% 不同 IP，池非常多样。",
        "v_good": "良好：{p:.1f}% 不同 IP。",
        "v_mid": "一般：仅 {p:.1f}% 不同 IP，重复明显。",
        "v_poor": "较差：仅 {p:.1f}% 不同 IP —— 池小/循环。",
    },
    # ============================ RUSSIAN ============================
    "ru": {
        "nav_overview": "Обзор", "nav_clean": "Чистота IP",
        "nav_about": "О программе", "nav_log": "Журнал",
        "lang_label": "Язык",
        "cfg_title": "Настройки", "cfg_proxy": "ПРОКСИ (IP:PORT:USER:PASS)",
        "cfg_requests": "ЗАПРОСЫ", "cfg_concurrency": "ПОТОКИ",
        "cfg_timeout": "ТАЙМАУТ (с)", "cfg_retry": "Повтор при ошибке",
        "cfg_repcheck": "Проверка чистоты IP (≤100 IP, медленно)",
        "btn_start": "Старт", "btn_stop": "Стоп", "btn_save": "Сохранить отчёт",
        "kpi_done": "Отправлено", "kpi_ok": "Успешно", "kpi_unique": "Уникальные IP",
        "kpi_rps": "Скорость req/s", "kpi_err": "Ошибки", "kpi_dup": "Повторы",
        "kpi_subnets": "Подсети /24+/48", "kpi_lat": "Ср. задержка",
        "tbl_title": "Список exit IP", "tbl_ip": "Exit IP", "tbl_ms": "мс",
        "tbl_type": "Тип", "tbl_cc": "Страна", "tbl_clean": "Чистый",
        "val_clean": "Чистый", "val_dirty": "Грязный",
        "chart_health": "Статус (OK / Ошибка)", "chart_lat": "Распределение задержки",
        "chart_clean": "Чистота IP", "chart_country": "Топ стран",
        "chart_nodata": "нет данных",
        "chart_legend_health": "OK {ok}   ·   Ошибка {err}",
        "chart_legend_clean": "Чистых {clean}   ·   Грязных {dirty}",
        "verdict_prefix": "Вывод: ", "verdict_error": "Произошла ошибка — см. вкладку Журнал.",
        "status_ready": "Готов", "status_running": "Выполняется",
        "status_done": "Готово", "status_stopped": "Остановлено",
        "log_error_prefix": "ОШИБКА: ",
        "clean_title": "Детали чистоты",
        "clean_placeholder": "Включите 'Проверка чистоты IP' и запустите, чтобы увидеть результат.",
        "clean_c_clean": "Чистые IP", "clean_c_black": "В чёрных списках",
        "clean_c_proxy": "Метка proxy", "clean_c_mobile": "Метка mobile (хорошо)",
        "clean_d_checked": "Проверено: {n}/{total} IP",
        "clean_d_clean": "Чистые IP (нет в ЧС, нет меток proxy/hosting): {clean} ({cp:.0f}%)",
        "clean_d_flags": "В ЧС: {black} · proxy: {proxy} · hosting: {host} · mobile: {mobile}",
        "clean_d_blacklist": "Чаще всего в списках: {items}",
        "clean_v_good": "=> Пул довольно чистый, подходит для фарма аккаунтов.",
        "clean_v_mid": "=> Средне: отфильтруйте IP перед использованием.",
        "clean_v_bad": "=> МНОГО ГРЯЗНЫХ IP: высокий риск для аккаунтов!",
        "about_ver": "Версия {ver}   ·   © HASOFTWARE",
        "about_q_what": "Что делает эта программа?",
        "about_desc": ("Инструмент для проверки качества unlimited (ротационных / backconnect) "
                       "прокси — чтобы убедиться, что купленный прокси соответствует рекламе:\n\n"
                       "•  Измерение разнообразия пула: доля уникальных IP, повторы, число "
                       "подсетей и оценка размера пула (Lincoln-Petersen, Chao1, birthday).\n"
                       "•  Проверка, действительно ли прокси меняет IP на каждый запрос.\n"
                       "•  Оценка ЧИСТОТЫ IP: чёрные списки (DNSBL), метки proxy/hosting/mobile, "
                       "распределение по странам — важно для управления аккаунтами.\n"
                       "•  Контроль стабильности: успех, задержка, скорость."),
        "about_q_credit": "Авторские права и автор",
        "about_credit": ("Авторские права © HASOFTWARE.\nРазработчик: HoangAnhDev.\n"
                         "Создано с помощью Claude Code."),
        "about_warn": ("⚠  ПРОГРАММА ПОЛНОСТЬЮ БЕСПЛАТНА. Продажа, аренда или любая "
                       "коммерциализация строго запрещены. Если вы ЗАПЛАТИЛИ за эту программу — "
                       "вас обманули. Скачайте оригинальную бесплатную версию из официальных "
                       "каналов HASOFTWARE ниже."),
        "about_q_links": "Официальные ссылки",
        "about_link_tg_ha": "Telegram HASOFTWARE", "about_link_gh_ha": "GitHub HASOFTWARE",
        "about_link_tg_dev": "Telegram разработчика — HoangAnhDev",
        "r_h1": "РЕЗУЛЬТАТЫ ПРОВЕРКИ КАЧЕСТВА ПРОКСИ",
        "r_s1": "[1] СТАБИЛЬНОСТЬ", "r_total": "Всего отправлено запросов",
        "r_ok": "Успешно", "r_err": "Ошибки",
        "r_noip": "Не получено ни одного exit IP => невозможно оценить пул.",
        "r_latency": "Задержка (мс): мин={mn} · медиана={md} · сред={av} · p95={p95} · макс={mx}",
        "r_s2": "[2] РАЗНООБРАЗИЕ И ПОВТОРЫ", "r_iptype": "Тип IP",
        "r_fullunique": "Полностью уникальных IP", "r_unitunique": "Уникальных единиц (/64 для IPv6)",
        "r_dup": "Повторных запросов", "r_subnets": "Разных подсетей (/24 v4, /48 v6)",
        "r_repeated": "Чаще всего повторяются IP:", "r_times": "раз",
        "r_norepeat": "-> Нет повторов IP. Отлично!",
        "r_s3": "[3] ПРОВЕРКА РОТАЦИИ",
        "r_warn_gw": "ВНИМАНИЕ: exit IP равен шлюзу {gw} (возможно, без ротации).",
        "r_warn_one": "ВНИМАНИЕ: всего 1 уникальный exit IP => прокси НЕ меняет IP!",
        "r_rotate_ok": "OK: обнаружено {n} разных единиц IP => ротация есть.",
        "r_s4": "[4] ОЦЕНКА РАЗМЕРА ПУЛА",
        "r_lp": "Lincoln-Petersen: ~{n} (95% ДИ: {lo} – {hi})",
        "r_lp_no": "Lincoln-Petersen: мало пересечений (пул >> выборки, увеличьте запросы)",
        "r_chao": "Chao1: ~{n} (95% ДИ: {lo} – {hi})",
        "r_chao_pt": "Chao1: ~{n}",
        "r_birthday": "Birthday-оценка: ~{n} ({c} совпадений)",
        "r_birthday_no": "Birthday-оценка: 0 совпадений -> пул много больше выборки",
        "r_s5": "[5] КРИВАЯ НОВЫХ IP (запросы -> накопл. уникальные IP)",
        "r_curve_row": "{req} зап | {uniq} уник",
        "r_curve_flat": "-> Кривая ВЫРОВНЯЛАСЬ: пул мал/почти исчерпан, IP повторяются.",
        "r_curve_rising": "-> Кривая РАСТЁТ: пул больше числа отправленных запросов.",
        "v_noip": "IP не получены — проверьте прокси.",
        "v_excellent": "Отлично: {p:.1f}% разных IP, очень разнообразный пул.",
        "v_good": "Хорошо: {p:.1f}% разных IP.",
        "v_mid": "Средне: лишь {p:.1f}% разных IP, заметные повторы.",
        "v_poor": "Плохо: лишь {p:.1f}% разных IP — малый/циклический пул.",
    },
}
