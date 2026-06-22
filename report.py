# -*- coding: utf-8 -*-
"""
report.py — Định dạng báo cáo, đa ngôn ngữ qua i18n.
Nhận dict kết quả từ core.analyze(), trả về chuỗi nhiều dòng.
"""

from i18n import tr


def _pct(part, whole):
    return (part / whole * 100) if whole else 0.0


def quality_report(a, gateway=None):
    L = []
    add = L.append
    add("=" * 60)
    add(" " + tr("r_h1"))
    add("=" * 60)

    add("\n" + tr("r_s1"))
    add(f"  {tr('r_total')}: {a['total']}")
    add(f"  {tr('r_ok')}: {a['ok']} ({_pct(a['ok'], a['total']):.1f}%)")
    add(f"  {tr('r_err')}: {a['err']} ({_pct(a['err'], a['total']):.1f}%)")
    for reason, c in list(a.get("errors", {}).items())[:5]:
        add(f"      - {reason}: {c}")

    if not a.get("ips"):
        add("\n" + tr("r_noip"))
        return "\n".join(L)

    add("  " + tr("r_latency", mn=f"{a['lat_min']:.0f}", md=f"{a['lat_median']:.0f}",
                  av=f"{a['lat_avg']:.0f}", p95=f"{a['lat_p95']:.0f}",
                  mx=f"{a['lat_max']:.0f}"))

    add("\n" + tr("r_s2"))
    add(f"  {tr('r_iptype')}: IPv4={a['n_v4']}  IPv6={a['n_v6']}")
    add(f"  {tr('r_fullunique')}: {a['full_unique']} / {len(a['ips'])} "
        f"({_pct(a['full_unique'], len(a['ips'])):.1f}%)")
    add(f"  {tr('r_unitunique')}: {a['unit_unique']} / {a['unit_total']} "
        f"({_pct(a['unit_unique'], a['unit_total']):.2f}%)")
    add(f"  {tr('r_dup')}: {a['dup']} ({_pct(a['dup'], a['unit_total']):.2f}%)")
    add(f"  {tr('r_subnets')}: {a['subnets']}")
    if a["repeated"]:
        add("  " + tr("r_repeated"))
        for ip, c in a["repeated"][:8]:
            add(f"      - {ip}: {c} {tr('r_times')}")
    else:
        add("  " + tr("r_norepeat"))

    add("\n" + tr("r_s3"))
    if gateway and gateway in set(a["ips"]):
        add("  " + tr("r_warn_gw", gw=gateway))
    if a["unit_unique"] == 1:
        add("  " + tr("r_warn_one"))
    else:
        add("  " + tr("r_rotate_ok", n=a["unit_unique"]))

    add("\n" + tr("r_s4"))
    lp = a.get("lincoln_petersen")
    if lp:
        add("  " + tr("r_lp", n=f"{lp[0]:,.0f}", lo=f"{lp[2]:,.0f}", hi=f"{lp[3]:,.0f}"))
    else:
        add("  " + tr("r_lp_no"))
    chao, cci = a.get("chao1"), a.get("chao1_ci")
    if cci:
        add("  " + tr("r_chao", n=f"{chao:,.0f}", lo=f"{cci[0]:,.0f}", hi=f"{cci[1]:,.0f}"))
    else:
        add("  " + tr("r_chao_pt", n=f"{chao:,.0f}"))
    b = a.get("birthday")
    if b:
        add("  " + tr("r_birthday", n=f"{b[0]:,.0f}", c=b[1]))
    else:
        add("  " + tr("r_birthday_no"))

    add("\n" + tr("r_s5"))
    curve = a.get("curve", [])
    for req_count, uniq in curve:
        bar = "#" * int(_pct(uniq, a["unit_unique"]) / 2)
        add("  " + tr("r_curve_row", req=req_count, uniq=uniq) + "  " + bar)
    if len(curve) >= 2:
        if curve[-1][1] - curve[-2][1] <= 0:
            add("  " + tr("r_curve_flat"))
        else:
            add("  " + tr("r_curve_rising"))

    add("\n" + "=" * 60)
    return "\n".join(L)


def verdict_line(a):
    if not a.get("ips"):
        return tr("v_noip")
    uniq = _pct(a["unit_unique"], a["unit_total"])
    if uniq >= 99:
        return tr("v_excellent", p=uniq)
    if uniq >= 90:
        return tr("v_good", p=uniq)
    if uniq >= 50:
        return tr("v_mid", p=uniq)
    return tr("v_poor", p=uniq)
