#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
proxy_quality_check.py — Kiểm tra chất lượng proxy unlimited (rotating).

Đo độ đa dạng pool, tỉ lệ trùng lặp, ước lượng kích thước pool (kèm khoảng
tin cậy), độ ổn định và (tuỳ chọn) phân bố địa lý/ISP/ASN.

Engine lấy mẫu dùng async (aiohttp) nên CPU thấp dù số request lớn.

Cách dùng:
    pip install -r requirements.txt
    python proxy_quality_check.py -p "IP:PORT:USER:PASS" -n 5000 -c 50
    python proxy_quality_check.py -p "IP:PORT" -n 1000 --geo
"""

import argparse
import csv
import json
import sys
import time
from collections import Counter

import core
import report

# Đảm bảo in tiếng Việt có dấu ra console Windows.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

GEO_ENDPOINT = "http://ip-api.com/json/{ip}?fields=status,country,city,isp,as,query"


def enrich_geo(unique_ips, timeout, max_ips=200):
    """Lấy Quốc gia/ISP/ASN cho các IP unique (ip-api giới hạn ~45 req/phút)."""
    import requests
    sample = list(unique_ips)[:max_ips]
    geo = {}
    print(f"\nĐang lấy thông tin địa lý cho {len(sample)} IP unique "
          f"(có giới hạn tốc độ, hơi chậm)...")
    for i, ip in enumerate(sample, 1):
        try:
            d = requests.get(GEO_ENDPOINT.format(ip=ip), timeout=timeout).json()
            if d.get("status") == "success":
                geo[ip] = {"country": d.get("country"), "city": d.get("city"),
                           "isp": d.get("isp"), "as": d.get("as")}
        except Exception:
            pass
        print(f"\r  địa lý [{i}/{len(sample)}]", end="", flush=True)
        if i % 40 == 0:
            time.sleep(60)
    print()
    return geo


def print_geo(geo):
    countries = Counter(g["country"] for g in geo.values() if g.get("country"))
    isps = Counter(g["isp"] for g in geo.values() if g.get("isp"))
    asns = Counter(g["as"] for g in geo.values() if g.get("as"))
    print(f"\n[6] PHÂN BỐ ĐỊA LÝ / ISP (trên {len(geo)} IP unique)")
    print("  Quốc gia:")
    for name, c in countries.most_common(8):
        print(f"      - {name}: {c}")
    print("  ISP:")
    for name, c in isps.most_common(8):
        print(f"      - {name}: {c}")
    print(f"  Số ASN khác nhau   : {len(asns)} "
          f"(càng nhiều càng giống residential thật)")


def save_outputs(results, geo, prefix):
    with open(f"{prefix}.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["order", "exit_ip", "latency_ms", "attempts", "error",
                    "country", "isp", "as"])
        for r in sorted(results, key=lambda x: x["order"]):
            g = geo.get(r["ip"], {}) if r["ip"] else {}
            w.writerow([r["order"], r["ip"] or "", f"{r['latency']:.0f}",
                        r.get("attempts", 1), r["error"] or "",
                        g.get("country", ""), g.get("isp", ""), g.get("as", "")])
    with open(f"{prefix}.json", "w", encoding="utf-8") as f:
        json.dump({"results": results, "geo": geo}, f,
                  ensure_ascii=False, indent=2)
    print(f"Đã lưu: {prefix}.csv , {prefix}.json")


def main():
    ap = argparse.ArgumentParser(
        description="Kiểm tra chất lượng proxy unlimited (rotating).")
    ap.add_argument("-p", "--proxy", required=True,
                    help="'IP:PORT' hoặc 'IP:PORT:USER:PASS'")
    ap.add_argument("-n", "--requests", type=int, default=5000)
    ap.add_argument("-c", "--concurrency", type=int, default=50)
    ap.add_argument("--scheme", choices=["http", "https", "socks5"],
                    default="http")
    ap.add_argument("--retries", type=int, default=1)
    ap.add_argument("--timeout", type=float, default=15.0)
    ap.add_argument("--geo", action="store_true",
                    help="Lấy thêm Quốc gia/ISP/ASN cho IP unique")
    ap.add_argument("-o", "--output", default="proxy_report")
    args = ap.parse_args()

    try:
        _, gateway = core.parse_proxy(args.proxy, args.scheme)
    except ValueError as e:
        sys.exit(str(e))

    print(f"Gateway   : {gateway}")
    print(f"Request   : {args.requests}  |  Đồng thời: {args.concurrency}  "
          f"|  Giao thức: {args.scheme}")
    print("Bắt đầu lấy mẫu exit IP...\n")

    def progress(done, total, _last):
        print(f"\r[{done}/{total}]", end="", flush=True)

    t0 = time.time()
    results = core.sample_ips(args.proxy, args.requests, args.concurrency,
                              args.timeout, args.retries, args.scheme, progress)
    elapsed = time.time() - t0
    print(f"\nHoàn tất lấy mẫu trong {elapsed:.1f}s "
          f"(~{args.requests / elapsed:.1f} req/s)")

    a = core.analyze(results)
    geo = {}
    if args.geo and a.get("ips"):
        geo = enrich_geo(set(a["ips"]), args.timeout)

    print("\n" + report.quality_report(a, gateway))
    if geo:
        print_geo(geo)
    save_outputs(results, geo, args.output)


if __name__ == "__main__":
    main()
