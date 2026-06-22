#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
core.py — Lõi async dùng chung cho bộ công cụ kiểm tra proxy.

Vì sao dùng asyncio THUẦN (socket thô) thay cho threads/aiohttp:
  - Cách cũ (100 OS thread + requests) đốt 100% CPU trên máy nhiều nhân do
    tranh GIL. Async chạy 1 thread + 1 event loop => CPU thấp.
  - aiohttp truyền proxy-auth không hợp với một số proxy. Ở đây ta TỰ gửi header
    'Proxy-Authorization: Basic ...' qua socket, y hệt cách requests làm => chuẩn.
  - Dùng chế độ forward HTTP (GET http://...) nên không cần TLS => nhẹ nhất.
    (Đã kiểm chứng chạy tốt: 998/1000 request với proxy đang dùng.)
  - Mỗi request mở KẾT NỐI MỚI (HTTP/1.0, Connection: close) nên proxy vẫn cấp
    IP khác nhau (giữ đúng tính xoay IP).

Module này KHÔNG in ra màn hình. Mọi hàm trả về dữ liệu để CLI/GUI tự hiển thị.
"""

import asyncio
import base64
import ipaddress
import math
import re
import sys
from collections import Counter

# Endpoint chỉ trả về địa chỉ IP. Lưu dạng (host, path), gọi qua HTTP (cổng 80).
IP_ECHO_ENDPOINTS = [
    ("api.ipify.org", "/"),
    ("ifconfig.me", "/ip"),
    ("icanhazip.com", "/"),
    ("checkip.amazonaws.com", "/"),
]

_TOKEN_RE = re.compile(r"[0-9A-Fa-f:.]+")


# ----------------------- Phân tích chuỗi proxy -----------------------

def parse_proxy(raw, scheme="http"):
    """
    'IP:PORT' hoặc 'IP:PORT:USER:PASS' -> (proxy_info | None, gateway_host).
    proxy_info = {"host", "port", "auth"} với auth là chuỗi base64 'user:pass'
    (hoặc None nếu không có auth). Trả (None, None) nếu raw rỗng (chạy trực tiếp).
    """
    if not raw or not raw.strip():
        return None, None
    if scheme == "socks5":
        raise ValueError(
            "Bản này chưa hỗ trợ SOCKS5. Hầu hết proxy unlimited dùng http — "
            "hãy chọn giao thức 'http'.")
    parts = raw.strip().split(":")
    if len(parts) == 2:
        host, port = parts
        auth = None
    elif len(parts) == 4:
        host, port, user, pwd = parts
        auth = base64.b64encode(f"{user}:{pwd}".encode()).decode()
    else:
        raise ValueError(
            "Sai định dạng proxy. Dùng 'IP:PORT' hoặc 'IP:PORT:USER:PASS'.")
    try:
        port = int(port)
    except ValueError:
        raise ValueError(f"Cổng không hợp lệ: {port!r}")
    return {"host": host, "port": port, "auth": auth}, host


def _extract_ip(text):
    """Tìm địa chỉ IP đầu tiên hợp lệ trong text (chịu được khung chunked)."""
    for tok in _TOKEN_RE.findall(text):
        try:
            ipaddress.ip_address(tok)
            return tok
        except ValueError:
            continue
    return None


def _parse_http(raw):
    """Tách (status_code, body_text) từ phản hồi HTTP thô."""
    head, _, body = raw.partition(b"\r\n\r\n")
    line = head.split(b"\r\n", 1)[0]
    bits = line.split(b" ")
    try:
        status = int(bits[1])
    except (IndexError, ValueError):
        status = 0
    return status, body.decode("utf-8", "replace")


# ----------------------- Engine lấy mẫu (asyncio thuần) -----------------------

async def _fetch_one(proxy_info, host, path, timeout, retries, loop):
    """1 request lấy exit IP. Trả (ip, latency_ms, error, attempts)."""
    attempts = 0
    last_err = None
    latency = 0.0
    while attempts <= retries:
        attempts += 1
        t0 = loop.time()
        writer = None
        try:
            if proxy_info:
                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(proxy_info["host"], proxy_info["port"]),
                    timeout)
                req = f"GET http://{host}{path} HTTP/1.0\r\nHost: {host}\r\n"
                if proxy_info["auth"]:
                    req += f"Proxy-Authorization: Basic {proxy_info['auth']}\r\n"
            else:  # chạy trực tiếp, không proxy (để test engine)
                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(host, 80), timeout)
                req = f"GET {path} HTTP/1.0\r\nHost: {host}\r\n"
            req += "User-Agent: pqc/1.0\r\nAccept: */*\r\nConnection: close\r\n\r\n"
            writer.write(req.encode())
            await writer.drain()
            raw = await asyncio.wait_for(reader.read(), timeout)
            latency = (loop.time() - t0) * 1000
            status, body = _parse_http(raw)
            if status != 200:
                last_err = f"HTTP {status}" if status else "Phản hồi không hợp lệ"
                continue
            ip = _extract_ip(body)
            if ip is None:
                last_err = f"Phản hồi không phải IP: {body[:40]!r}"
                continue
            return ip, latency, None, attempts
        except asyncio.TimeoutError:
            latency = (loop.time() - t0) * 1000
            last_err = "Timeout"
        except (ConnectionError, OSError) as e:
            latency = (loop.time() - t0) * 1000
            last_err = type(e).__name__
        except Exception as e:
            latency = (loop.time() - t0) * 1000
            last_err = type(e).__name__
        finally:
            if writer is not None:
                try:
                    writer.close()
                except Exception:
                    pass
    return None, latency, last_err, attempts


async def sample_ips_async(proxy_str, n, concurrency, timeout, retries=1,
                           scheme="http", progress_cb=None, stop_event=None):
    """Gửi n request đồng thời (giới hạn bằng semaphore), thu thập exit IP."""
    proxy_info, _ = parse_proxy(proxy_str, scheme)
    loop = asyncio.get_event_loop()
    sem = asyncio.Semaphore(concurrency)
    results = []
    done = 0
    step = max(1, min(25, n // 100 or 1))

    async def worker(i):
        nonlocal done
        if stop_event is not None and stop_event.is_set():
            return
        async with sem:
            if stop_event is not None and stop_event.is_set():
                return
            host, path = IP_ECHO_ENDPOINTS[i % len(IP_ECHO_ENDPOINTS)]
            ip, latency, err, attempts = await _fetch_one(
                proxy_info, host, path, timeout, retries, loop)
            results.append({"order": i, "ip": ip, "latency": latency,
                            "error": err, "attempts": attempts})
            done += 1
            # Truyền cả danh sách results để GUI tính thống kê tích lũy real-time.
            if progress_cb and (done % step == 0 or done == n):
                progress_cb(done, n, results)

    tasks = [asyncio.ensure_future(worker(i)) for i in range(n)]
    await asyncio.gather(*tasks, return_exceptions=True)
    results.sort(key=lambda r: r["order"])
    return results


def _make_loop():
    if sys.platform.startswith("win"):
        try:
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        except AttributeError:
            pass
    return asyncio.new_event_loop()


def sample_ips(proxy_str, n, concurrency, timeout, retries=1, scheme="http",
               progress_cb=None, stop_event=None):
    """Bản đồng bộ (chạy event loop) cho CLI và luồng nền của GUI."""
    loop = _make_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(sample_ips_async(
            proxy_str, n, concurrency, timeout, retries, scheme,
            progress_cb, stop_event))
    finally:
        loop.close()


# ----------------------- Gom nhóm mạng -----------------------

def net_prefix(ip, v4_bits=24, v6_bits=64):
    """Prefix mạng của IP: IPv4 mặc định /24, IPv6 mặc định /64."""
    addr = ipaddress.ip_address(ip)
    bits = v4_bits if addr.version == 4 else v6_bits
    return str(ipaddress.ip_network(f"{ip}/{bits}", strict=False))


def dedup_key(ip):
    """Đơn vị 'IP khác nhau': IPv4 = cả địa chỉ; IPv6 = prefix /64."""
    addr = ipaddress.ip_address(ip)
    return ip if addr.version == 4 else net_prefix(ip, v6_bits=64)


# ----------------------- Ước lượng kích thước pool -----------------------

def estimate_lincoln_petersen(keys):
    """Mark-recapture (Chapman). Trả (N, se, ci_low, ci_high) hoặc None."""
    if len(keys) < 4:
        return None
    half = len(keys) // 2
    s1, s2 = set(keys[:half]), set(keys[half:])
    n1, n2, m = len(s1), len(s2), len(s1 & s2)
    if m == 0:
        return None
    n_hat = (n1 + 1) * (n2 + 1) / (m + 1) - 1
    var = ((n1 + 1) * (n2 + 1) * (n1 - m) * (n2 - m)
           / ((m + 1) ** 2 * (m + 2)))
    se = var ** 0.5
    return n_hat, se, max(n_hat - 1.96 * se, 0.0), n_hat + 1.96 * se


def estimate_chao1(keys):
    """Chao1: S_obs + f1^2/(2 f2). Ước lượng cận dưới của pool."""
    counts = Counter(keys)
    s_obs = len(counts)
    f1 = sum(1 for v in counts.values() if v == 1)
    f2 = sum(1 for v in counts.values() if v == 2)
    if f2 == 0:
        return s_obs + f1 * (f1 - 1) / 2
    return s_obs + (f1 * f1) / (2 * f2)


def estimate_birthday(keys):
    """N ~= n^2/(2*va_chạm). Trả (N, collisions) hoặc None nếu 0 va chạm."""
    n = len(keys)
    collisions = n - len(set(keys))
    if collisions == 0:
        return None
    return (n * n) / (2 * collisions), collisions


def chao1_ci(keys):
    """
    Khoảng tin cậy 95% cho Chao1 bằng công thức phương sai giải tích (Chao 1987)
    + biến đổi log-chuẩn (CI bất đối xứng, không tụt dưới số quan sát được).
    Trả (low, high) hoặc None nếu không đủ điều kiện.

    Lưu ý: KHÔNG dùng bootstrap resample — với dữ liệu ít va chạm, bootstrap
    tạo trùng lặp giả khiến CI sai bét (tụt xuống dưới cả điểm ước lượng).
    """
    counts = Counter(keys)
    s_obs = len(counts)
    f1 = sum(1 for v in counts.values() if v == 1)
    f2 = sum(1 for v in counts.values() if v == 2)
    if f1 == 0 or f2 == 0:
        return None  # không đủ doubleton để ước lượng phương sai
    a = f1 / f2
    var = f2 * (0.5 * a ** 2 + a ** 3 + 0.25 * a ** 4)
    d = f1 * f1 / (2 * f2)  # phần thêm vào ngoài s_obs
    if d <= 0 or var <= 0:
        return None
    c = math.exp(1.96 * math.sqrt(math.log(1 + var / (d * d))))
    return s_obs + d / c, s_obs + d * c


def new_ip_curve(keys, buckets=10):
    """Các điểm (số_request, số_đơn_vị_unique_tích_lũy)."""
    seen, curve = set(), []
    step = max(1, len(keys) // buckets)
    for i, k in enumerate(keys, 1):
        seen.add(k)
        if i % step == 0 or i == len(keys):
            curve.append((i, len(seen)))
    return curve


# ----------------------- Phân tích tổng hợp -----------------------

def analyze(results):
    """Nhận list kết quả từ sample_ips, trả dict chỉ số đầy đủ (không in)."""
    ok = [r for r in results if r["ip"]]
    err = [r for r in results if not r["ip"]]
    ips = [r["ip"] for r in ok]
    out = {
        "total": len(results), "ok": len(ok), "err": len(err),
        "errors": dict(Counter(r["error"] for r in err).most_common()),
        "ips": ips,
    }
    if not ips:
        return out

    units = [dedup_key(ip) for ip in ips]
    counts = Counter(units)
    unique = set(units)
    lats = sorted(r["latency"] for r in ok)
    n_v4 = sum(1 for ip in ips if ":" not in ip)
    p95 = lats[int(len(lats) * 0.95) - 1] if lats else 0

    out.update({
        "n_v4": n_v4, "n_v6": len(ips) - n_v4,
        "full_unique": len(set(ips)),
        "unit_unique": len(unique), "unit_total": len(units),
        "dup": len(units) - len(unique),
        "subnets": len(set(net_prefix(ip, 24, 48) for ip in ips)),
        "repeated": [(ip, c) for ip, c in counts.most_common() if c > 1],
        "lat_min": lats[0], "lat_median": lats[len(lats) // 2],
        "lat_avg": sum(lats) / len(lats), "lat_p95": p95, "lat_max": lats[-1],
        "lincoln_petersen": estimate_lincoln_petersen(units),
        "chao1": estimate_chao1(units),
        "chao1_ci": chao1_ci(units),
        "birthday": estimate_birthday(units),
        "curve": new_ip_curve(units),
        "units": units,
    })
    return out
