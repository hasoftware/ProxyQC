#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gui.py — Dashboard kiểm tra chất lượng proxy, giao diện Windows 11 Fluent thật
(PySide6 + qfluentwidgets), accent xanh dương Microsoft.

Kiến trúc:
  - FluentWindow: thanh điều hướng Fluent (Tổng quan / Độ sạch IP / Nhật ký).
  - Lõi lấy mẫu (core.py) chạy trong QThread, phát signal về cập nhật UI.
  - Biểu đồ matplotlib (backend QtAgg) nhúng trong CardWidget.

Chạy:  python gui.py
"""

import json
import os
import sys
import threading
import time
from collections import Counter

import numpy as np
import matplotlib
matplotlib.use("QtAgg")
matplotlib.rcParams.update({
    # Segoe UI: Latin/Cyrillic/Việt; Microsoft YaHei: chữ Hán (zh); DejaVu: dự phòng
    "font.sans-serif": ["Segoe UI", "Microsoft YaHei", "DejaVu Sans"],
    "font.family": "sans-serif",
    "axes.unicode_minus": False,
})
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from PySide6.QtCore import QObject, QThread, Signal
from PySide6.QtGui import QColor, QIcon
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
                               QApplication, QTableWidgetItem, QHeaderView,
                               QFileDialog, QFrame)

from qfluentwidgets import (FluentWindow, setTheme, Theme, setThemeColor,
                            FluentIcon as FIF, SimpleCardWidget, LineEdit, SpinBox,
                            DoubleSpinBox, PrimaryPushButton, PushButton, CheckBox,
                            ProgressBar, BodyLabel, CaptionLabel, StrongBodyLabel,
                            TitleLabel, SubtitleLabel, TableWidget, HyperlinkButton,
                            LargeTitleLabel, ScrollArea, ComboBox, TextEdit)

import core
import report
import i18n
from i18n import tr, LANGS

VERSION = "v2.0"
ACCENT = "#0078D4"            # xanh dương Microsoft
# Màu cho biểu đồ matplotlib (khớp Fluent dark)
MPL_BG = "#272727"
MPL_TEXT = "#ffffff"
MPL_MUTED = "#9aa0a6"
MPL_GREY = "#3a3a3a"
MPL_AXIS = "#4a4a4a"
MPL_GREEN = "#2dd4bf"
MPL_RED = "#ff6b6b"


def resource_path(rel):
    """Đường dẫn tài nguyên, chạy được cả khi .py lẫn khi đóng gói .exe."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def app_icon():
    return QIcon(resource_path(os.path.join("img", "app.ico")))


def country_flag(cc):
    if not cc or len(cc) != 2 or not cc.isalpha():
        return cc or "?"
    cc = cc.upper()
    try:
        return chr(0x1F1E6 + ord(cc[0]) - 65) + chr(0x1F1E6 + ord(cc[1]) - 65)
    except Exception:
        return cc


# ----------------------- Biểu đồ matplotlib -----------------------
class ChartsCanvas(FigureCanvas):
    def __init__(self):
        self.fig = Figure(figsize=(5, 4), dpi=100, facecolor=MPL_BG)
        super().__init__(self.fig)
        self.fig.subplots_adjust(left=0.11, right=0.96, top=0.90, bottom=0.13,
                                 hspace=0.7, wspace=0.42)
        self.ax_health = self.fig.add_subplot(2, 2, 1)
        self.ax_lat = self.fig.add_subplot(2, 2, 2)
        self.ax_clean = self.fig.add_subplot(2, 2, 3)
        self.ax_country = self.fig.add_subplot(2, 2, 4)
        self.draw_data(None, None)

    def _reset(self, ax, title):
        ax.clear()
        ax.set_facecolor(MPL_BG)
        ax.set_title(title, color=MPL_MUTED, fontsize=9, fontweight="bold", pad=6)

    def _empty(self, ax, title):
        self._reset(ax, title)
        ax.text(0.5, 0.5, tr("chart_nodata"), color=MPL_MUTED, fontsize=8,
                ha="center", va="center", transform=ax.transAxes)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)

    def _donut(self, ax, title, ok, total, color, legend):
        """Vòng ring bo tròn đầu kiểu Windows progress ring."""
        self._reset(ax, title)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        if not total:
            ax.text(0.5, 0.5, "chưa có dữ liệu", color=MPL_MUTED, fontsize=8,
                    ha="center", va="center", transform=ax.transAxes)
            return
        ax.set_aspect("equal")
        ax.set_xlim(-1.35, 1.35)
        ax.set_ylim(-1.55, 1.25)
        frac = max(0.0, min(1.0, ok / total))
        th = 8
        bg = np.linspace(0, 2 * np.pi, 160)
        ax.plot(np.cos(bg), np.sin(bg), color=MPL_GREY, linewidth=th,
                solid_capstyle="round", zorder=1)
        if frac > 0:
            a0 = np.pi / 2
            arc = np.linspace(a0, a0 - frac * 2 * np.pi, max(2, int(frac * 160)))
            ax.plot(np.cos(arc), np.sin(arc), color=color, linewidth=th,
                    solid_capstyle="round", zorder=2)
        ax.text(0, 0.06, f"{frac * 100:.0f}%", ha="center", va="center",
                color=MPL_TEXT, fontsize=17, fontweight="bold")
        ax.text(0, -1.36, legend, ha="center", va="top", color=MPL_MUTED, fontsize=8)

    def _bars(self, ax, title, labels, vals, color):
        """Cột dọc bo tròn (pill) — đáy phẳng (cắt), đỉnh tròn."""
        self._reset(ax, title)
        if not vals or sum(vals) == 0:
            return self._empty(ax, title)
        n = len(labels)
        mx = max(vals) or 1
        ax.set_xticks(range(n))
        ax.set_xticklabels(labels, color=MPL_MUTED, fontsize=8)
        ax.tick_params(colors=MPL_MUTED, length=0)
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xlim(-0.5, n - 0.5)
        ax.set_ylim(0, mx * 1.3)
        for i, v in enumerate(vals):
            if v <= 0:
                continue
            ax.plot([i, i], [-mx, v], color=color, linewidth=15,
                    solid_capstyle="round", zorder=2)  # đáy bị cắt -> phẳng
            ax.text(i, v + mx * 0.05, str(v), ha="center", va="bottom",
                    color=MPL_TEXT, fontsize=8)

    def _barh(self, ax, title, labels, vals, color):
        """Cột ngang bo tròn (pill) — trái phẳng (cắt), phải tròn."""
        self._reset(ax, title)
        if not labels:
            return self._empty(ax, title)
        n = len(labels)
        mx = max(vals) or 1
        ax.set_yticks(range(n))
        ax.set_yticklabels(labels, color=MPL_TEXT, fontsize=8)
        ax.tick_params(colors=MPL_MUTED, length=0)
        ax.set_xticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xlim(0, mx * 1.24)
        ax.set_ylim(n - 0.5, -0.5)
        for y, v in zip(range(n), vals):
            ax.plot([-mx, v], [y, y], color=color, linewidth=12,
                    solid_capstyle="round", zorder=2)  # trái bị cắt -> phẳng
            ax.text(v + mx * 0.03, y, str(v), va="center", ha="left",
                    color=MPL_MUTED, fontsize=8)

    def draw_data(self, s, rep):
        if s and s.get("done"):
            self._donut(self.ax_health, tr("chart_health"), s["ok"], s["done"], ACCENT,
                        tr("chart_legend_health", ok=f"{s['ok']:,}", err=f"{s['err']:,}"))
            labels = ["<1s", "1-2", "2-4", "4-6", "6s+"]
            self._bars(self.ax_lat, tr("chart_lat"), labels, s["buckets"], ACCENT)
        else:
            self._empty(self.ax_health, tr("chart_health"))
            self._empty(self.ax_lat, tr("chart_lat"))
        if rep:
            clean, n = rep["clean"], rep["i"]
            self._donut(self.ax_clean, tr("chart_clean"), clean, n, MPL_GREEN,
                        tr("chart_legend_clean", clean=clean, dirty=n - clean))
            cc = rep.get("countries", [])
            self._barh(self.ax_country, tr("chart_country"), [c for c, _ in cc],
                       [v for _, v in cc], ACCENT)
        else:
            self._empty(self.ax_clean, tr("chart_clean"))
            self._empty(self.ax_country, tr("chart_country"))
        self.draw_idle()


# ----------------------- Worker chạy trong QThread -----------------------
class Worker(QObject):
    sig_stats = Signal(dict)
    sig_rows = Signal(list)
    sig_enrich = Signal(dict)
    sig_rep = Signal(dict)
    sig_report = Signal(str)
    sig_verdict = Signal(str)
    sig_gateway = Signal(str)
    sig_error = Signal(str)
    sig_done = Signal()

    def __init__(self, cfg, stop_event):
        super().__init__()
        self.cfg = cfg
        self.stop = stop_event

    def run(self):
        cfg = self.cfg
        try:
            _, gateway = core.parse_proxy(cfg["proxy"], cfg["scheme"])
            self.sig_gateway.emit(gateway or "(trực tiếp)")
            start = time.time()
            st = {"seen": set(), "idx": 0, "ok": 0, "err": 0, "dup": 0, "v4": 0,
                  "v6": 0, "lat_sum": 0.0, "subnets": set(), "errs": Counter(),
                  "buckets": [0, 0, 0, 0, 0]}

            def cb(done, total, results):
                new = results[st["idx"]:]
                st["idx"] = len(results)
                rows = []
                for r in new:
                    if r["ip"]:
                        st["ok"] += 1
                        k = core.dedup_key(r["ip"])
                        if k in st["seen"]:
                            st["dup"] += 1
                        else:
                            st["seen"].add(k)
                        st["subnets"].add(core.net_prefix(r["ip"], 24, 48))
                        st["lat_sum"] += r["latency"]
                        ms = r["latency"]
                        bi = (0 if ms < 1000 else 1 if ms < 2000 else
                              2 if ms < 4000 else 3 if ms < 6000 else 4)
                        st["buckets"][bi] += 1
                        v6 = ":" in r["ip"]
                        st["v6" if v6 else "v4"] += 1
                        rows.append((r["ip"], f"{r['latency']:.0f}",
                                     "IPv6" if v6 else "IPv4", True))
                    else:
                        st["err"] += 1
                        st["errs"][r["error"]] += 1
                        rows.append((str(r["error"])[:18], "—", "—", False))
                elapsed = max(time.time() - start, 0.001)
                self.sig_stats.emit({
                    "done": done, "total": total, "ok": st["ok"], "err": st["err"],
                    "unique": len(st["seen"]), "dup": st["dup"],
                    "subnets": len(st["subnets"]), "v4": st["v4"], "v6": st["v6"],
                    "rps": done / elapsed, "elapsed": elapsed,
                    "lat_avg": (st["lat_sum"] / st["ok"]) if st["ok"] else 0,
                    "errs": st["errs"].most_common(3), "buckets": list(st["buckets"]),
                })
                if rows:
                    self.sig_rows.emit(rows)

            results = core.sample_ips(cfg["proxy"], cfg["n"], cfg["c"], cfg["timeout"],
                                      cfg["retries"], cfg["scheme"], progress_cb=cb,
                                      stop_event=self.stop)
            a = core.analyze(results)
            self.sig_report.emit(report.quality_report(a, gateway))
            self.sig_verdict.emit(report.verdict_line(a))
            try:
                with open("proxy_report.json", "w", encoding="utf-8") as f:
                    json.dump({"results": results, "geo": {}}, f, ensure_ascii=False)
            except Exception:
                pass
            if cfg["reputation"] and a.get("ips") and not self.stop.is_set():
                self._reputation(a["ips"])
        except ValueError as e:
            self.sig_error.emit(str(e))
        except Exception as e:
            self.sig_error.emit(f"{type(e).__name__}: {e}")
        finally:
            self.sig_done.emit()

    def _reputation(self, ips):
        import ip_reputation as rep
        seen, uniq = set(), []
        for ip in ips:
            if ip not in seen:
                seen.add(ip)
                uniq.append(ip)
            if len(uniq) >= 100:
                break
        black = pxy = host = mob = 0
        dirty = set()
        zones = Counter()
        countries = Counter()
        for i, ip in enumerate(uniq, 1):
            if self.stop.is_set():
                break
            hits = rep.check_dnsbl(ip)
            fl = rep.check_ipapi(ip)
            if hits:
                black += 1
                zones.update(hits)
                dirty.add(ip)
            if fl and fl["proxy"]:
                pxy += 1
                dirty.add(ip)
            if fl and fl["hosting"]:
                host += 1
                dirty.add(ip)
            if fl and fl["mobile"]:
                mob += 1
            cc = fl.get("countryCode") if fl else None
            if cc:
                countries[cc] += 1
            ip_clean = not hits and not (fl and (fl["proxy"] or fl["hosting"]))
            self.sig_enrich.emit({"ip": ip, "cc": cc or "?", "clean": ip_clean})
            self.sig_rep.emit({"i": i, "total": len(uniq), "clean": i - len(dirty),
                               "black": black, "proxy": pxy, "host": host,
                               "mobile": mob, "zones": zones.most_common(5),
                               "countries": countries.most_common(5)})
            if i % 40 == 0 and i < len(uniq):
                time.sleep(60)


# ----------------------- Thẻ KPI -----------------------
class StatCard(SimpleCardWidget):
    def __init__(self, key):
        super().__init__()
        self.key = key
        self.setFixedHeight(86)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(2)
        self.titleLabel = CaptionLabel(tr(key).upper())
        self.titleLabel.setTextColor(QColor(150, 160, 170), QColor(150, 160, 170))
        self.valueLabel = TitleLabel("–")
        self.subLabel = CaptionLabel("")
        self.subLabel.setTextColor(QColor(130, 140, 150), QColor(130, 140, 150))
        lay.addWidget(self.titleLabel)
        lay.addWidget(self.valueLabel)
        lay.addWidget(self.subLabel)

    def set(self, value, sub=""):
        self.valueLabel.setText(value)
        self.subLabel.setText(sub)

    def retranslate(self):
        self.titleLabel.setText(tr(self.key).upper())


def hline(parent=None):
    f = QFrame(parent)
    f.setFrameShape(QFrame.HLine)
    f.setFixedHeight(1)
    return f


# ----------------------- Trang Tổng quan -----------------------
class DashboardPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        self.setObjectName("dashboardPage")
        self.ip_rows = {}        # ip -> list[row index]
        self.rows_inserted = 0
        self.TABLE_CAP = 1500
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(14)
        self._caps = []   # (CaptionLabel, key) cần dịch lại

        # --- Thẻ cấu hình ---
        cfg = SimpleCardWidget()
        cl = QVBoxLayout(cfg)
        cl.setContentsMargins(18, 16, 18, 16)
        cl.setSpacing(10)
        hdrRow = QHBoxLayout()
        self.cfgTitle = StrongBodyLabel(tr("cfg_title"))
        hdrRow.addWidget(self.cfgTitle)
        hdrRow.addStretch(1)
        self.langLabel = CaptionLabel(tr("lang_label"))
        self.langLabel.setTextColor(QColor(150, 160, 170), QColor(150, 160, 170))
        hdrRow.addWidget(self.langLabel)
        self.langCombo = ComboBox()
        self.langCombo.addItems([name for _, name in LANGS])
        codes = [c for c, _ in LANGS]
        cur = i18n.get_lang()
        self.langCombo.setCurrentIndex(codes.index(cur) if cur in codes else 0)
        self.langCombo.setFixedWidth(132)
        self.langCombo.currentIndexChanged.connect(
            lambda idx: self.win.change_lang(LANGS[idx][0]))
        hdrRow.addWidget(self.langCombo)
        cl.addLayout(hdrRow)

        self.proxyEdit = LineEdit()
        self.proxyEdit.setPlaceholderText("IP:PORT:USER:PASS")
        self.proxyEdit.setClearButtonEnabled(True)
        self.nSpin = SpinBox()
        self.nSpin.setRange(10, 200000)
        self.nSpin.setValue(5000)
        self.cSpin = SpinBox()
        self.cSpin.setRange(1, 500)
        self.cSpin.setValue(50)
        self.tSpin = DoubleSpinBox()
        self.tSpin.setRange(3, 60)
        self.tSpin.setValue(15)

        r1 = QHBoxLayout()
        r1.setSpacing(12)

        def field(key, widget, stretch):
            box = QVBoxLayout()
            box.setSpacing(4)
            cap = CaptionLabel(tr(key))
            cap.setTextColor(QColor(150, 160, 170), QColor(150, 160, 170))
            self._caps.append((cap, key))
            box.addWidget(cap)
            box.addWidget(widget)
            r1.addLayout(box, stretch)

        field("cfg_proxy", self.proxyEdit, 4)
        field("cfg_requests", self.nSpin, 1)
        field("cfg_concurrency", self.cSpin, 1)
        field("cfg_timeout", self.tSpin, 1)
        cl.addLayout(r1)

        r2 = QHBoxLayout()
        r2.setSpacing(14)
        self.retryChk = CheckBox(tr("cfg_retry"))
        self.retryChk.setChecked(True)
        self.repChk = CheckBox(tr("cfg_repcheck"))
        r2.addWidget(self.retryChk)
        r2.addWidget(self.repChk)
        r2.addStretch(1)
        self.startBtn = PrimaryPushButton(FIF.PLAY, tr("btn_start"))
        self.stopBtn = PushButton(FIF.PAUSE, tr("btn_stop"))
        self.saveBtn = PushButton(FIF.SAVE, tr("btn_save"))
        self.stopBtn.setEnabled(False)
        self.saveBtn.setEnabled(False)
        r2.addWidget(self.startBtn)
        r2.addWidget(self.stopBtn)
        r2.addWidget(self.saveBtn)
        cl.addLayout(r2)
        self.progress = ProgressBar()
        cl.addWidget(self.progress)
        root.addWidget(cfg)

        # --- Thẻ KPI ---
        grid = QGridLayout()
        grid.setSpacing(10)
        specs = [("done", "kpi_done"), ("ok", "kpi_ok"), ("unique", "kpi_unique"),
                 ("rps", "kpi_rps"), ("err", "kpi_err"), ("dup", "kpi_dup"),
                 ("subnets", "kpi_subnets"), ("lat", "kpi_lat")]
        self.cards = {}
        for i, (k, tk) in enumerate(specs):
            c = StatCard(tk)
            grid.addWidget(c, i // 4, i % 4)
            self.cards[k] = c
        root.addLayout(grid)

        # --- Biểu đồ + bảng ---
        split = QHBoxLayout()
        split.setSpacing(12)
        chartCard = SimpleCardWidget()
        ccl = QVBoxLayout(chartCard)
        ccl.setContentsMargins(8, 8, 8, 8)
        self.charts = ChartsCanvas()
        ccl.addWidget(self.charts)
        split.addWidget(chartCard, 1)

        tableCard = SimpleCardWidget()
        tcl = QVBoxLayout(tableCard)
        tcl.setContentsMargins(12, 12, 12, 12)
        tcl.setSpacing(6)
        self.tableTitle = StrongBodyLabel(tr("tbl_title"))
        tcl.addWidget(self.tableTitle)
        self.table = TableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(self._headerLabels())
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(TableWidget.NoEditTriggers)
        hdr = self.table.horizontalHeader()
        hdr.setStretchLastSection(False)
        hdr.setSectionResizeMode(1, QHeaderView.Stretch)  # Exit IP co giãn
        # Các cột còn lại đủ rộng cho nội dung/tiêu đề, Exit IP co giãn phần còn lại
        for col, w in [(0, 44), (2, 54), (3, 62), (4, 64), (5, 78)]:
            self.table.setColumnWidth(col, w)
        tcl.addWidget(self.table)
        split.addWidget(tableCard, 1)
        root.addLayout(split, 1)

        # --- Kết luận + trạng thái ---
        bottom = QHBoxLayout()
        self.verdict = SubtitleLabel("")
        self.verdict.setTextColor(QColor(ACCENT), QColor(ACCENT))
        bottom.addWidget(self.verdict)
        bottom.addStretch(1)
        self.statusLabel = CaptionLabel("")
        bottom.addWidget(self.statusLabel)
        root.addLayout(bottom)

    def _headerLabels(self):
        return ["#", tr("tbl_ip"), tr("tbl_ms"), tr("tbl_type"),
                tr("tbl_cc"), tr("tbl_clean")]

    def retranslate(self):
        self.cfgTitle.setText(tr("cfg_title"))
        self.langLabel.setText(tr("lang_label"))
        for cap, key in self._caps:
            cap.setText(tr(key))
        self.retryChk.setText(tr("cfg_retry"))
        self.repChk.setText(tr("cfg_repcheck"))
        self.startBtn.setText(tr("btn_start"))
        self.stopBtn.setText(tr("btn_stop"))
        self.saveBtn.setText(tr("btn_save"))
        self.tableTitle.setText(tr("tbl_title"))
        self.table.setHorizontalHeaderLabels(self._headerLabels())
        for c in self.cards.values():
            c.retranslate()

    def add_rows(self, rows):
        for ip, lat, typ, ok in rows:
            if self.rows_inserted >= self.TABLE_CAP:
                return
            r = self.table.rowCount()
            self.table.insertRow(r)
            seq = self.rows_inserted + 1
            vals = [str(seq), ip, lat, typ, "·" if ok else "—", "·" if ok else "—"]
            for c, v in enumerate(vals):
                item = QTableWidgetItem(v)
                if c == 0:
                    item.setForeground(QColor(150, 160, 170))
                if not ok and c == 1:
                    item.setForeground(QColor(MPL_RED))
                self.table.setItem(r, c, item)
            self.rows_inserted += 1
            if ok:
                self.ip_rows.setdefault(ip, []).append(r)

    def enrich_row(self, info):
        for r in self.ip_rows.get(info["ip"], []):
            self.table.setItem(r, 4, QTableWidgetItem(info["cc"]))
            it = QTableWidgetItem(tr("val_clean") if info["clean"] else tr("val_dirty"))
            it.setForeground(QColor(MPL_GREEN) if info["clean"] else QColor("#fbbf24"))
            self.table.setItem(r, 5, it)


# ----------------------- Trang Độ sạch IP -----------------------
class CleanPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("cleanPage")
        self._last_rep = None
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(14)
        grid = QGridLayout()
        grid.setSpacing(10)
        specs = [("clean", "clean_c_clean"), ("black", "clean_c_black"),
                 ("proxy", "clean_c_proxy"), ("mobile", "clean_c_mobile")]
        self.cards = {}
        for i, (k, tk) in enumerate(specs):
            c = StatCard(tk)
            grid.addWidget(c, 0, i)
            self.cards[k] = c
        root.addLayout(grid)
        card = SimpleCardWidget()
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 14, 16, 14)
        self.cleanTitle = StrongBodyLabel(tr("clean_title"))
        cl.addWidget(self.cleanTitle)
        self.detail = BodyLabel(tr("clean_placeholder"))
        self.detail.setWordWrap(True)
        cl.addWidget(self.detail)
        cl.addStretch(1)
        root.addWidget(card, 1)

    def update_rep(self, s):
        self._last_rep = s
        n = s["i"]
        cp = s["clean"] / n * 100
        self.cards["clean"].set(f"{s['clean']}/{n}", f"{cp:.0f}%")
        self.cards["black"].set(f"{s['black']}", f"{s['black']/n*100:.0f}%")
        self.cards["proxy"].set(f"{s['proxy']}", f"{s['proxy']/n*100:.0f}%")
        self.cards["mobile"].set(f"{s['mobile']}", f"{s['mobile']/n*100:.0f}%")
        lines = [tr("clean_d_checked", n=n, total=s["total"]),
                 tr("clean_d_clean", clean=s["clean"], cp=cp),
                 tr("clean_d_flags", black=s["black"], proxy=s["proxy"],
                    host=s["host"], mobile=s["mobile"])]
        if s["zones"]:
            items = ", ".join(f"{z} ({c})" for z, c in s["zones"])
            lines.append(tr("clean_d_blacklist", items=items))
        if cp >= 80:
            lines.append(tr("clean_v_good"))
        elif cp >= 50:
            lines.append(tr("clean_v_mid"))
        else:
            lines.append(tr("clean_v_bad"))
        self.detail.setText("\n\n".join(lines))

    def retranslate(self):
        self.cleanTitle.setText(tr("clean_title"))
        for c in self.cards.values():
            c.retranslate()
        if self._last_rep:
            self.update_rep(self._last_rep)
        else:
            self.detail.setText(tr("clean_placeholder"))


# ----------------------- Trang Nhật ký -----------------------
class LogPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("logPage")
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        self.text = TextEdit()
        self.text.setReadOnly(True)
        root.addWidget(self.text)

    def append(self, msg):
        self.text.append(msg)


# ----------------------- Trang Giới thiệu -----------------------
class AboutPage(ScrollArea):
    def __init__(self):
        super().__init__()
        self.setObjectName("aboutPage")
        self.setWidgetResizable(True)
        self.setStyleSheet("ScrollArea{border:none;background:transparent;}")
        container = QWidget()
        self.setWidget(container)
        outer = QVBoxLayout(container)
        outer.setContentsMargins(24, 18, 24, 18)

        card = SimpleCardWidget()
        lay = QVBoxLayout(card)
        lay.setContentsMargins(30, 26, 30, 26)
        lay.setSpacing(10)

        lay.addWidget(LargeTitleLabel("Proxy Quality Check"))
        self.verLabel = CaptionLabel(tr("about_ver", ver=VERSION))
        self.verLabel.setTextColor(QColor(150, 160, 170), QColor(150, 160, 170))
        lay.addWidget(self.verLabel)
        lay.addSpacing(8)

        self.qWhat = StrongBodyLabel(tr("about_q_what"))
        lay.addWidget(self.qWhat)
        self.descLabel = BodyLabel(tr("about_desc"))
        self.descLabel.setWordWrap(True)
        lay.addWidget(self.descLabel)
        lay.addWidget(hline())

        self.qCredit = StrongBodyLabel(tr("about_q_credit"))
        lay.addWidget(self.qCredit)
        self.creditLabel = BodyLabel(tr("about_credit"))
        self.creditLabel.setWordWrap(True)
        lay.addWidget(self.creditLabel)

        self.warnLabel = BodyLabel(tr("about_warn"))
        self.warnLabel.setWordWrap(True)
        self.warnLabel.setTextColor(QColor("#fbbf24"), QColor("#fbbf24"))
        lay.addWidget(self.warnLabel)
        lay.addWidget(hline())

        self.qLinks = StrongBodyLabel(tr("about_q_links"))
        lay.addWidget(self.qLinks)
        links = QHBoxLayout()
        links.setSpacing(10)
        self.btnTgHa = HyperlinkButton("https://t.me/hasoftware",
                                       tr("about_link_tg_ha"), self, FIF.SEND)
        self.btnGhHa = HyperlinkButton("https://github.com/hasoftware",
                                       tr("about_link_gh_ha"), self, FIF.GITHUB)
        self.btnTgDev = HyperlinkButton("https://t.me/hoanganhdev",
                                        tr("about_link_tg_dev"), self, FIF.PEOPLE)
        for b in (self.btnTgHa, self.btnGhHa, self.btnTgDev):
            links.addWidget(b)
        links.addStretch(1)
        lay.addLayout(links)
        lay.addStretch(1)
        outer.addWidget(card)
        outer.addStretch(1)

    def retranslate(self):
        self.verLabel.setText(tr("about_ver", ver=VERSION))
        self.qWhat.setText(tr("about_q_what"))
        self.descLabel.setText(tr("about_desc"))
        self.qCredit.setText(tr("about_q_credit"))
        self.creditLabel.setText(tr("about_credit"))
        self.warnLabel.setText(tr("about_warn"))
        self.qLinks.setText(tr("about_q_links"))
        self.btnTgHa.setText(tr("about_link_tg_ha"))
        self.btnGhHa.setText(tr("about_link_gh_ha"))
        self.btnTgDev.setText(tr("about_link_tg_dev"))


# ----------------------- Cửa sổ chính -----------------------
class MainWindow(FluentWindow):
    def __init__(self):
        super().__init__()
        self.stop_event = threading.Event()
        self.thread = None
        self.worker = None
        self._stats = None
        self._rep = None
        self.dash = DashboardPage(self)
        self.clean = CleanPage()
        self.log = LogPage()
        self.about = AboutPage()
        self.nav_items = {
            "overview": self.addSubInterface(self.dash, FIF.SPEED_HIGH, tr("nav_overview")),
            "clean": self.addSubInterface(self.clean, FIF.CERTIFICATE, tr("nav_clean")),
            "about": self.addSubInterface(self.about, FIF.INFO, tr("nav_about")),
            "log": self.addSubInterface(self.log, FIF.DOCUMENT, tr("nav_log")),
        }
        # Sidebar mặc định MỞ RỘNG (không thu gọn). Phải resize TRƯỚC rồi mới
        # expand để nav mở kiểu DOCKED (đẩy nội dung) thay vì overlay đè lên.
        self.navigationInterface.setExpandWidth(232)
        self.navigationInterface.setMinimumExpandWidth(720)
        self.setWindowTitle(
            f"Proxy Quality Check {VERSION}  ·  by HASOFTWARE ft Claude Code")
        self.resize(1300, 840)
        self.navigationInterface.expand(useAni=False)
        self.dash.startBtn.clicked.connect(self.start)
        self.dash.stopBtn.clicked.connect(self.stop)
        self.dash.saveBtn.clicked.connect(self.save)

    def change_lang(self, code):
        i18n.set_lang(code)
        self.retranslate()

    def retranslate(self):
        for key in ("overview", "clean", "about", "log"):
            self.nav_items[key].setText(tr("nav_" + key))
        self.dash.retranslate()
        self.clean.retranslate()
        self.about.retranslate()
        self.dash.charts.draw_data(self._stats, self._rep)

    # ----- điều khiển -----
    def start(self):
        if self.thread and self.thread.isRunning():
            return
        proxy = self.dash.proxyEdit.text().strip()
        cfg = dict(proxy=proxy, n=self.dash.nSpin.value(), c=self.dash.cSpin.value(),
                   timeout=float(self.dash.tSpin.value()), scheme="http",
                   retries=1 if self.dash.retryChk.isChecked() else 0,
                   reputation=self.dash.repChk.isChecked())
        # reset
        self.dash.table.setRowCount(0)
        self.dash.ip_rows = {}
        self.dash.rows_inserted = 0
        self.dash.verdict.setText("")
        self.log.text.clear()
        for c in self.dash.cards.values():
            c.set("–")
        for c in self.clean.cards.values():
            c.set("–")
        self.dash.charts.draw_data(None, None)
        self.dash.progress.setValue(0)
        self.dash.progress.setMaximum(cfg["n"])
        self._stats = None
        self._rep = None
        self.stop_event.clear()
        self.dash.startBtn.setEnabled(False)
        self.dash.stopBtn.setEnabled(True)
        self.dash.saveBtn.setEnabled(False)

        self.thread = QThread()
        self.worker = Worker(cfg, self.stop_event)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.sig_gateway.connect(self.on_gateway)
        self.worker.sig_stats.connect(self.on_stats)
        self.worker.sig_rows.connect(self.dash.add_rows)
        self.worker.sig_enrich.connect(self.dash.enrich_row)
        self.worker.sig_rep.connect(self.on_rep)
        self.worker.sig_report.connect(self.on_report)
        self.worker.sig_verdict.connect(
            lambda v: self.dash.verdict.setText(tr("verdict_prefix") + v))
        self.worker.sig_error.connect(self.on_error)
        self.worker.sig_done.connect(self.on_done)
        self.worker.sig_done.connect(self.thread.quit)
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        self.dash.stopBtn.setEnabled(False)

    def save(self):
        path, _ = QFileDialog.getSaveFileName(self, "Lưu báo cáo", "bao_cao_proxy.txt",
                                              "Text (*.txt)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.log.text.toPlainText())

    # ----- slots -----
    def on_gateway(self, g):
        self._gateway = g
        self.log.append(f"Gateway: {g}\n")

    def on_stats(self, s):
        self._stats = s
        ok_pct = s["ok"] / s["done"] * 100 if s["done"] else 0
        uniq_pct = s["unique"] / s["ok"] * 100 if s["ok"] else 0
        self.dash.cards["done"].set(f"{s['done']:,}", f"/ {s['total']:,}")
        self.dash.cards["ok"].set(f"{s['ok']:,}", f"{ok_pct:.1f}%")
        self.dash.cards["unique"].set(f"{s['unique']:,}", f"{uniq_pct:.1f}% unique")
        self.dash.cards["rps"].set(f"{s['rps']:.1f}")
        self.dash.cards["err"].set(f"{s['err']:,}",
                                   ", ".join(f"{k}={v}" for k, v in s["errs"]))
        self.dash.cards["dup"].set(f"{s['dup']:,}")
        self.dash.cards["subnets"].set(f"{s['subnets']:,}", f"v4={s['v4']} v6={s['v6']}")
        self.dash.cards["lat"].set(f"{s['lat_avg']:.0f} ms")
        self.dash.progress.setValue(s["done"])
        self.dash.statusLabel.setText(
            f"{getattr(self, '_gateway', '')}  ·  {s['elapsed']:.0f}s  ·  "
            f"{s['rps']:.1f} req/s  ·  {s['done']:,}/{s['total']:,}")
        self.dash.charts.draw_data(s, getattr(self, "_rep", None))

    def on_rep(self, s):
        self._rep = s
        self.clean.update_rep(s)
        self.dash.charts.draw_data(getattr(self, "_stats", None), s)

    def on_report(self, text):
        self.log.append(text)

    def on_error(self, msg):
        self.log.append(tr("log_error_prefix") + msg)
        self.dash.verdict.setText(tr("verdict_error"))

    def on_done(self):
        self.dash.startBtn.setEnabled(True)
        self.dash.stopBtn.setEnabled(False)
        self.dash.saveBtn.setEnabled(True)


def main():
    # Để taskbar Windows hiện đúng icon app (không gộp dưới icon python.exe)
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "HASOFTWARE.ProxyQualityCheck")
        except Exception:
            pass
    app = QApplication(sys.argv)
    icon = app_icon()
    app.setWindowIcon(icon)          # icon dưới taskbar
    setTheme(Theme.DARK)
    setThemeColor(ACCENT)
    w = MainWindow()
    w.setWindowIcon(icon)            # icon trên titlebar
    w.show()
    app.exec()


if __name__ == "__main__":
    main()
