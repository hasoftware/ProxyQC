#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
target_test.py — Đo TỈ LỆ THÀNH CÔNG khi truy cập SITE THẬT qua proxy.

Khác với test IP echo (gần như luôn pass), test này đánh vào các mục tiêu thật
để xem proxy có bị chặn/CAPTCHA hay không. Với mục đích nuôi acc, hãy thêm
chính các platform bạn dùng vào --targets.

Dùng requests (auth proxy chuẩn). Số lượng request ít nên threads là đủ.

Ví dụ:
  python target_test.py -p "host:port:user:pass" -n 100
  python target_test.py -p "host:port:user:pass" --targets https://www.google.com https://www.instagram.com
"""

import argparse
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

DEFAULT_TARGETS = [
    "https://www.google.com/",
    "https://www.amazon.com/",
    "https://www.cloudflare.com/",
]

BLOCK_KEYWORDS = [
    "captcha", "unusual traffic", "access denied", "are you a robot",
    "verify you are human", "bot detection", "request blocked",
    "has been blocked", "cf-error", "ray id",
]

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def build_proxies(raw):
    parts = raw.strip().split(":")
    if len(parts) == 2:
        url = f"http://{parts[0]}:{parts[1]}"
    elif len(parts) == 4:
        url = f"http://{parts[2]}:{parts[3]}@{parts[0]}:{parts[1]}"
    else:
        raise ValueError("Sai định dạng proxy. Dùng 'IP:PORT' hoặc 'IP:PORT:USER:PASS'.")
    return {"http": url, "https": url}


def classify(status, body_lower):
    if status in (403, 429) or status in (503, 520, 521, 522, 523, 524):
        return "blocked"
    hit = next((k for k in BLOCK_KEYWORDS if k in body_lower), None)
    if hit:
        return "captcha" if any(w in hit for w in ("captcha", "robot", "human")) else "blocked"
    return "ok" if status == 200 else "http_err"


def hit_target(proxies, url, timeout):
    t0 = time.perf_counter()
    try:
        r = requests.get(url, proxies=proxies, timeout=timeout,
                         headers={"User-Agent": UA}, allow_redirects=True)
        return {"url": url, "status": r.status_code,
                "verdict": classify(r.status_code, r.text[:5000].lower()),
                "latency": (time.perf_counter() - t0) * 1000, "error": None}
    except requests.exceptions.RequestException as e:
        return {"url": url, "status": None, "verdict": "conn_err",
                "latency": (time.perf_counter() - t0) * 1000, "error": type(e).__name__}


def _pct(part, whole):
    return (part / whole * 100) if whole else 0.0


def main():
    ap = argparse.ArgumentParser(
        description="Đo tỉ lệ thành công khi truy cập site thật qua proxy.")
    ap.add_argument("-p", "--proxy", required=True)
    ap.add_argument("--targets", nargs="+", default=DEFAULT_TARGETS)
    ap.add_argument("-n", "--requests", type=int, default=60,
                    help="Số request MỖI mục tiêu")
    ap.add_argument("-c", "--concurrency", type=int, default=20)
    ap.add_argument("--timeout", type=float, default=20.0)
    args = ap.parse_args()

    proxies = build_proxies(args.proxy)
    jobs = [url for url in args.targets for _ in range(args.requests)]
    print(f"Test {len(args.targets)} mục tiêu x {args.requests} request "
          f"= {len(jobs)} lượt, đồng thời={args.concurrency}\n")

    by_target = defaultdict(list)
    done = 0
    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futs = [pool.submit(hit_target, proxies, url, args.timeout) for url in jobs]
        for fut in as_completed(futs):
            res = fut.result()
            by_target[res["url"]].append(res)
            done += 1
            print(f"\r[{done}/{len(jobs)}] {res['verdict']:<10}", end="", flush=True)
    print("\n")

    print("=" * 60)
    print(" KẾT QUẢ TRUY CẬP SITE THẬT")
    print("=" * 60)
    grand = defaultdict(int)
    for url in args.targets:
        rows = by_target[url]
        counts = defaultdict(int)
        for r in rows:
            counts[r["verdict"]] += 1
            grand[r["verdict"]] += 1
        oks = counts["ok"]
        lats = sorted(r["latency"] for r in rows if r["verdict"] == "ok")
        print(f"\n{url}")
        print(f"  Thành công (ok)    : {oks}/{len(rows)} ({_pct(oks, len(rows)):.1f}%)")
        for v, label in [("blocked", "bị chặn"), ("captcha", "captcha"),
                         ("http_err", "lỗi HTTP"), ("conn_err", "lỗi kết nối")]:
            if counts[v]:
                print(f"  {label:<18} : {counts[v]} ({_pct(counts[v], len(rows)):.1f}%)")
        if lats:
            print(f"  Độ trễ ok (ms)     : trung vị={lats[len(lats)//2]:.0f} "
                  f"lớn nhất={lats[-1]:.0f}")

    total = sum(grand.values())
    print("\n" + "-" * 60)
    print(f"TỔNG: {grand['ok']}/{total} thành công ({_pct(grand['ok'], total):.1f}%) "
          f"| bị chặn={grand['blocked']} captcha={grand['captcha']} "
          f"lỗi kết nối={grand['conn_err']}")
    rate = _pct(grand['ok'], total)
    if rate >= 90:
        print("-> Rất tốt: proxy vượt qua hầu hết mục tiêu.")
    elif rate >= 70:
        print("-> Khá: bị chặn ở một số site, cần retry.")
    else:
        print("-> Yếu: bị chặn nhiều. Kiểm tra độ sạch IP (ip_reputation.py).")


if __name__ == "__main__":
    main()
