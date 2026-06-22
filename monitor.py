#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
monitor.py — Giám sát chất lượng pool theo THỜI GIAN + ước lượng pool có CI.

Mỗi lần chạy: lấy mẫu N exit IP, in tóm tắt và ghi 1 dòng vào history.csv
(kèm timestamp). Chạy định kỳ để phát hiện pool xuống cấp.

Cách dùng:
    python monitor.py -p "host:port:user:pass" -n 20000 -c 80   # 1 lần, mẫu lớn
    python monitor.py -p "host:port:user:pass" -n 5000 --loop 30 # lặp mỗi 30'
"""

import argparse
import csv
import datetime
import os
import sys
import time

import core

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def _pct(part, whole):
    return (part / whole * 100) if whole else 0.0


def run_once(args):
    started = datetime.datetime.now()
    print(f"\n=== {started:%Y-%m-%d %H:%M:%S} | mẫu {args.requests} request ===")

    def progress(done, total, _last):
        if not args.quiet:
            print(f"\r[{done}/{total}]", end="", flush=True)

    t0 = time.time()
    results = core.sample_ips(args.proxy, args.requests, args.concurrency,
                              args.timeout, args.retries, args.scheme, progress)
    elapsed = time.time() - t0
    if not args.quiet:
        print()
    a = core.analyze(results)
    if not a.get("ips"):
        print("Không thu được IP nào.")
        return None

    lp = a.get("lincoln_petersen")
    cci = a.get("chao1_ci")
    b = a.get("birthday")

    print(f"Thu thập   : {a['ok']}/{a['total']} OK "
          f"({_pct(a['ok'], a['total']):.1f}%), lỗi {a['err']} "
          f"| {elapsed:.0f}s (~{a['total']/elapsed:.1f} req/s)")
    if a["errors"]:
        top = list(a["errors"].items())[:3]
        print("  Lỗi phổ biến: " + ", ".join(f"{k}={v}" for k, v in top))
    print(f"Đa dạng    : {a['unit_unique']}/{a['unit_total']} "
          f"({_pct(a['unit_unique'], a['unit_total']):.2f}%), trùng {a['dup']} "
          f"| subnet: {a['subnets']} | IPv4={a['n_v4']}")
    print(f"Độ trễ ms  : trung vị={a['lat_median']:.0f} "
          f"trung bình={a['lat_avg']:.0f} p95={a['lat_p95']:.0f} "
          f"lớn nhất={a['lat_max']:.0f}")
    print("Kích thước pool:")
    if lp:
        print(f"  Lincoln-Petersen : ~{lp[0]:,.0f}  (CI95 {lp[2]:,.0f} – {lp[3]:,.0f})")
    else:
        print("  Lincoln-Petersen : chưa đủ trùng lặp (tăng -n)")
    if cci:
        print(f"  Chao1            : ~{a['chao1']:,.0f}  (CI95 {cci[0]:,.0f} – {cci[1]:,.0f})")
    else:
        print(f"  Chao1            : ~{a['chao1']:,.0f}")
    if b:
        print(f"  Birthday         : ~{b[0]:,.0f}  ({b[1]} va chạm)")
    else:
        print("  Birthday         : 0 va chạm -> pool lớn hơn nhiều số mẫu")

    row = {
        "timestamp": started.isoformat(timespec="seconds"),
        "n": a["total"], "ok": a["ok"], "err": a["err"],
        "ok_pct": round(_pct(a["ok"], a["total"]), 2),
        "unique": a["unit_unique"],
        "uniq_pct": round(_pct(a["unit_unique"], a["unit_total"]), 3),
        "dup": a["dup"], "subnets": a["subnets"], "ipv4": a["n_v4"],
        "lat_median": round(a["lat_median"]), "lat_p95": round(a["lat_p95"]),
        "pool_lp": round(lp[0]) if lp else "",
        "pool_lp_lo": round(lp[2]) if lp else "",
        "pool_lp_hi": round(lp[3]) if lp else "",
        "pool_chao": round(a["chao1"]),
        "collisions": b[1] if b else 0,
        "req_per_s": round(a["total"] / elapsed, 1),
    }
    write_history(args.history, row)
    print(f"Đã ghi lịch sử -> {args.history}")
    return row


def write_history(path, row):
    exists = os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        if not exists:
            w.writeheader()
        w.writerow(row)


def main():
    ap = argparse.ArgumentParser(
        description="Giám sát chất lượng pool theo thời gian + pool CI.")
    ap.add_argument("-p", "--proxy", required=True)
    ap.add_argument("-n", "--requests", type=int, default=5000)
    ap.add_argument("-c", "--concurrency", type=int, default=50)
    ap.add_argument("--scheme", choices=["http", "https", "socks5"],
                    default="http")
    ap.add_argument("--retries", type=int, default=1)
    ap.add_argument("--timeout", type=float, default=15.0)
    ap.add_argument("--loop", type=int, default=0,
                    help="Chạy lặp mỗi N phút (0 = chạy 1 lần)")
    ap.add_argument("--history", default="history.csv")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    if args.loop <= 0:
        run_once(args)
        return
    print(f"Chế độ lặp: mỗi {args.loop} phút. Nhấn Ctrl+C để dừng.")
    while True:
        try:
            run_once(args)
        except Exception as e:
            print(f"Lỗi lần chạy này: {type(e).__name__}: {e}")
        time.sleep(args.loop * 60)


if __name__ == "__main__":
    main()
