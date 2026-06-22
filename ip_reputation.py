#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ip_reputation.py — Kiểm tra ĐỘ SẠCH của exit IP (quan trọng nhất khi nuôi acc).

Đo 3 nhóm tín hiệu mà các site (Google/Facebook/Instagram...) hay dùng để
phát hiện và chặn tài khoản dùng proxy:

  1) BLACKLIST (DNSBL): IP có nằm trong các blacklist spam/abuse không
     (dùng truy vấn DNS thuần, không cần API key).
  2) CỜ PROXY / HOSTING / MOBILE: ip-api.com trả về cờ 'proxy','hosting',
     'mobile'. IP gắn cờ 'proxy' hoặc 'hosting' rất dễ bị site chặn.
  3) FRAUD SCORE (tuỳ chọn): nếu có API key IPQualityScore (biến môi trường
     IPQS_KEY) sẽ lấy thêm điểm gian lận 0-100.

Nguồn IP:
  --from-json proxy_report.json   : đọc IP đã thu thập từ lần chạy trước
  --proxy "IP:PORT:USER:PASS" -n N : lấy mẫu IP trực tiếp qua proxy

Ví dụ:
  python ip_reputation.py --from-json proxy_report.json --max 200
  python ip_reputation.py --proxy "host:port:user:pass" -n 300
"""

import argparse
import ipaddress
import json
import os
import socket
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

import core

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# Các DNSBL phổ biến (miễn phí, truy vấn qua DNS).
DNSBL_ZONES = [
    "zen.spamhaus.org",        # tổng hợp của Spamhaus (SBL+XBL+PBL)
    "b.barracudacentral.org",  # Barracuda
    "bl.spamcop.net",          # SpamCop
    "dnsbl.sorbs.net",         # SORBS
    "all.s5h.net",             # proxy/abuse
]

GEO_ENDPOINT = ("http://ip-api.com/json/{ip}?fields=status,message,country,"
                "countryCode,isp,as,proxy,hosting,mobile,query")
IPQS_ENDPOINT = "https://ipqualityscore.com/api/json/ip/{key}/{ip}"


def reverse_ipv4(ip):
    return ".".join(reversed(ip.split(".")))


def check_dnsbl(ip):
    """Trả về list các DNSBL mà IP bị liệt kê. Chỉ hỗ trợ IPv4."""
    try:
        if ipaddress.ip_address(ip).version != 4:
            return []
    except ValueError:
        return []
    rev = reverse_ipv4(ip)
    listed = []
    for zone in DNSBL_ZONES:
        try:
            socket.setdefaulttimeout(5)
            socket.gethostbyname(f"{rev}.{zone}")  # resolve được => bị liệt kê
            listed.append(zone)
        except (socket.gaierror, socket.timeout, OSError):
            pass
    return listed


def check_ipapi(ip, timeout=10):
    try:
        d = requests.get(GEO_ENDPOINT.format(ip=ip), timeout=timeout).json()
        if d.get("status") != "success":
            return None
        return {"country": d.get("country"), "countryCode": d.get("countryCode"),
                "isp": d.get("isp"), "as": d.get("as"),
                "proxy": bool(d.get("proxy")), "hosting": bool(d.get("hosting")),
                "mobile": bool(d.get("mobile"))}
    except (requests.exceptions.RequestException, ValueError):
        return None


def check_ipqs(ip, key, timeout=10):
    try:
        d = requests.get(IPQS_ENDPOINT.format(key=key, ip=ip),
                         params={"strictness": 1}, timeout=timeout).json()
        if not d.get("success"):
            return None
        return {"fraud_score": d.get("fraud_score"),
                "recent_abuse": d.get("recent_abuse"),
                "vpn": d.get("vpn"), "proxy": d.get("proxy")}
    except (requests.exceptions.RequestException, ValueError):
        return None


def load_ips_from_json(path, max_ips):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    seen, out = set(), []
    for r in data.get("results", []):
        ip = r.get("ip")
        if ip and ip not in seen:
            seen.add(ip)
            out.append(ip)
            if len(out) >= max_ips:
                break
    return out


def _pct(part, whole):
    return (part / whole * 100) if whole else 0.0


def main():
    ap = argparse.ArgumentParser(description="Kiểm tra độ sạch exit IP.")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--from-json", help="Đọc IP từ file proxy_report.json")
    src.add_argument("--proxy", help="Lấy mẫu IP trực tiếp: 'IP:PORT:USER:PASS'")
    ap.add_argument("-n", "--requests", type=int, default=300)
    ap.add_argument("-c", "--concurrency", type=int, default=50)
    ap.add_argument("--scheme", choices=["http", "https", "socks5"], default="http")
    ap.add_argument("--max", type=int, default=200,
                    help="Số IP unique tối đa để kiểm tra (ip-api giới hạn tốc độ)")
    ap.add_argument("--timeout", type=float, default=15.0)
    ap.add_argument("--dnsbl-workers", type=int, default=20)
    ap.add_argument("-o", "--output", default="ip_reputation_report.json")
    args = ap.parse_args()

    # 1) Lấy danh sách IP unique
    if args.from_json:
        ips = load_ips_from_json(args.from_json, args.max)
        print(f"Đọc {len(ips)} IP unique từ {args.from_json}")
    else:
        print(f"Lấy mẫu {args.requests} request để gom IP unique...")
        results = core.sample_ips(args.proxy, args.requests, args.concurrency,
                                  args.timeout, retries=1, scheme=args.scheme)
        seen, ips = set(), []
        for r in results:
            if r["ip"] and r["ip"] not in seen:
                seen.add(r["ip"])
                ips.append(r["ip"])
            if len(ips) >= args.max:
                break
        print(f"\nThu thập {len(ips)} IP unique.")

    if not ips:
        sys.exit("Không có IP nào để kiểm tra.")

    n_v4 = sum(1 for ip in ips if ipaddress.ip_address(ip).version == 4)
    ipqs_key = os.environ.get("IPQS_KEY")

    # 2) DNSBL song song
    print(f"\n[A] Kiểm tra DNSBL trên {n_v4} IPv4 ({len(DNSBL_ZONES)} blacklist)...")
    dnsbl_hits = {}
    with ThreadPoolExecutor(max_workers=args.dnsbl_workers) as pool:
        futs = {pool.submit(check_dnsbl, ip): ip for ip in ips}
        done = 0
        for fut in as_completed(futs):
            dnsbl_hits[futs[fut]] = fut.result()
            done += 1
            print(f"\r  dnsbl [{done}/{len(ips)}]", end="", flush=True)
    print()

    # 3) ip-api proxy/hosting flags (giới hạn ~45/phút)
    print("\n[B] Kiểm tra cờ proxy/hosting/mobile (ip-api, có giới hạn tốc độ)...")
    flags = {}
    for i, ip in enumerate(ips, 1):
        flags[ip] = check_ipapi(ip, args.timeout)
        print(f"\r  ip-api [{i}/{len(ips)}]", end="", flush=True)
        if i % 40 == 0 and i < len(ips):
            time.sleep(60)
    print()

    # 4) IPQS (tuỳ chọn)
    ipqs = {}
    if ipqs_key:
        print("\n[C] Fraud score (IPQualityScore)...")
        for i, ip in enumerate(ips, 1):
            ipqs[ip] = check_ipqs(ip, ipqs_key, args.timeout)
            print(f"\r  ipqs [{i}/{len(ips)}]", end="", flush=True)
        print()

    # 5) Tổng hợp
    blacklisted = [ip for ip in ips if dnsbl_hits.get(ip)]
    flagged_proxy = [ip for ip in ips if flags.get(ip) and flags[ip]["proxy"]]
    flagged_hosting = [ip for ip in ips if flags.get(ip) and flags[ip]["hosting"]]
    flagged_mobile = [ip for ip in ips if flags.get(ip) and flags[ip]["mobile"]]
    zone_counter = Counter()
    for hits in dnsbl_hits.values():
        zone_counter.update(hits)
    dirty = set(blacklisted) | set(flagged_proxy) | set(flagged_hosting)
    clean = [ip for ip in ips if ip not in dirty]

    print("\n" + "=" * 60)
    print(" BÁO CÁO ĐỘ SẠCH IP")
    print("=" * 60)
    print(f"\nTổng IP kiểm tra      : {len(ips)} (IPv4={n_v4})")
    print("\n[1] BLACKLIST (DNSBL)")
    print(f"  IP bị liệt kê        : {len(blacklisted)} "
          f"({_pct(len(blacklisted), n_v4):.1f}% của IPv4)")
    for zone, c in zone_counter.most_common():
        print(f"      - {zone}: {c} IP")
    print("\n[2] CỜ PROXY / HOSTING / MOBILE (ip-api)")
    print(f"  Gắn cờ 'proxy'       : {len(flagged_proxy)} "
          f"({_pct(len(flagged_proxy), len(ips)):.1f}%)")
    print(f"  Gắn cờ 'hosting'     : {len(flagged_hosting)} "
          f"({_pct(len(flagged_hosting), len(ips)):.1f}%)  <- xấu cho nuôi acc")
    print(f"  Gắn cờ 'mobile'      : {len(flagged_mobile)} "
          f"({_pct(len(flagged_mobile), len(ips)):.1f}%)  <- thường là điểm cộng")
    if ipqs:
        scores = [v["fraud_score"] for v in ipqs.values()
                  if v and v.get("fraud_score") is not None]
        if scores:
            scores.sort()
            high = sum(1 for s in scores if s >= 75)
            print("\n[3] FRAUD SCORE (IPQS)")
            print(f"  Trung bình           : {sum(scores)/len(scores):.0f}/100")
            print(f"  Trung vị             : {scores[len(scores)//2]}/100")
            print(f"  IP score >=75 (nguy) : {high} ({_pct(high, len(scores)):.1f}%)")

    clean_pct = _pct(len(clean), len(ips))
    print("\n[KẾT LUẬN]")
    print(f"  IP 'SẠCH' (không blacklist, không cờ proxy/hosting): "
          f"{len(clean)} ({clean_pct:.1f}%)")
    if clean_pct >= 80:
        print("  -> Pool khá sạch, tốt cho nuôi acc.")
    elif clean_pct >= 50:
        print("  -> Trung bình: nên lọc IP trước khi dùng cho acc quan trọng.")
    else:
        print("  -> NHIỀU IP BẨN: rủi ro cao khi nuôi acc. Cẩn thận!")

    detail = {ip: {"dnsbl": dnsbl_hits.get(ip, []), "flags": flags.get(ip),
                   "ipqs": ipqs.get(ip)} for ip in ips}
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump({"summary": {
            "total": len(ips), "ipv4": n_v4, "blacklisted": len(blacklisted),
            "flagged_proxy": len(flagged_proxy),
            "flagged_hosting": len(flagged_hosting),
            "flagged_mobile": len(flagged_mobile), "clean": len(clean),
            "clean_pct": round(clean_pct, 1)}, "detail": detail},
            f, ensure_ascii=False, indent=2)
    print(f"\nĐã lưu chi tiết: {args.output}")


if __name__ == "__main__":
    main()
