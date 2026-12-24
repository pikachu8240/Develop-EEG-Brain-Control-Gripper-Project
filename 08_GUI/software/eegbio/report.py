"""Run report (PDF, A4): identification, summary, acceptance checks, signals, device views, results per actuator, event log, sign-off."""
from __future__ import annotations

import io
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

STOP_MODES = ("OPEN", "E-STOP", "SIGNAL-LOST", "WATCHDOG", "DROWSY-RELEASE", "SENSOR-FAULT")
MODE_COLOR = {"GRASP": "#ccfbf1", "GRASP-FORCE-LIMIT": "#99f6e4", "E-STOP": "#fecaca", "SIGNAL-LOST": "#fed7aa", "WATCHDOG": "#fde68a",
              "DROWSY-RELEASE": "#ddd6fe", "SENSOR-FAULT": "#fca5a5"}


def spans(t: np.ndarray, labels: Sequence[str]) -> List[Tuple[float, float, str]]:
    """Join equal neighbours: [(start, end, label), ...]."""
    out = []
    for ti, lab in zip(t, labels):
        if out and out[-1][2] == lab:
            out[-1][1] = float(ti)
        else:
            if out:
                out[-1][1] = float(ti)
            out.append([float(ti), float(ti), lab])
    return [tuple(s) for s in out]


def run_metrics(t, q, F, N, P, mode, force_limit: float, force_stall) -> Dict[str, object]:
    """Numbers of one run. q closure [%], F mean fingertip force [N], N and P force per actuator (fingertip, actuator) [N]."""
    t, q, F, N, P = (np.asarray(a, float) for a in (t, q, F, N, P))
    m: Dict[str, object] = {"duration": float(t[-1] - t[0]) if t.size else 0.0, "peak_q": float(q.max()) if q.size else 0.0,
                            "peak_F": float(N.max()) if N.size else 0.0, "peak_P": float(P.max()) if P.size else 0.0, "limit": force_limit}
    sp = spans(t, mode)
    close, release = [], []
    for a, b, lab in sp:
        i = np.where((t >= a) & (t <= b))[0]
        if lab.startswith("GRASP") and i.size and N[i[0]].max() < 0.1:
            hit = np.where(N[i[0]:, :].max(axis=1) >= 0.1)[0]
            if hit.size and t[i[0] + hit[0]] - a < 10:
                close.append(float(t[i[0] + hit[0]] - a))
        if lab in STOP_MODES and i.size and N[i[0]].max() >= 0.1:
            free = np.where(N[i[0]:, :].max(axis=1) < 0.1)[0]
            if free.size:
                release.append((lab, float(t[i[0] + free[0]] - a)))
    hold = F > 0.1 * max(F.max() if F.size else 0.0, 1e-9)
    m.update(close=close, release=release, hold=float(np.count_nonzero(hold) * np.median(np.diff(t))) if t.size > 1 else 0.0,
             mean_hold=float(F[hold].mean()) if hold.any() else 0.0, modes=sp, final_open=bool(q.size and N[-1].max() < 0.1),
             grasps=len(close), stall=float(np.min(force_stall)))
    return m


def checks(m: Dict[str, object]) -> List[Tuple[str, str, str, str]]:
    """Acceptance checks: (check, criterion, measured, result)."""
    rows = []

    def add(name, crit, value, ok):
        rows.append((name, crit, value, "n/a" if ok is None else "PASS" if ok else "FAIL"))
    lim = m["limit"]
    add("Fingertip force, every finger", f"at most {1.10 * lim:.2f} N (limit {lim:.2f} N + 10 %)", f"{m['peak_F']:.2f} N", m["peak_F"] <= 1.10 * lim)
    add("Actuator force", f"below the stall force, {m['stall']:.1f} N", f"{m['peak_P']:.1f} N", m["peak_P"] < m["stall"])
    r = [v for _, v in m["release"]]
    add("Release after a stop or open command", "no force within 3.0 s", f"{max(r):.2f} s (longest of {len(r)})" if r else "no release in this run", max(r) <= 3.0 if r else None)
    add("Hand state at the end of the run", "no force on the object", "open" if m["final_open"] else "still holding", m["final_open"])
    return rows


def signal_figure(d, color, dpi: int = 170) -> io.BytesIO:
    """EEG, EMG, closure, fingertip force and voltage of the run as PNG; the background colour is the supervisor mode."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    t, N, S = np.asarray(d["t"], float), np.asarray(d["N"], float), np.asarray(d["V"], float)
    emg = d["control"] != "EEG"
    eeg = len(d["eeg"]) > 1
    n = 3 + int(eeg) + int(emg)
    fg = Figure(figsize=(7.1, 1.32 * n + 0.35), dpi=dpi)
    FigureCanvasAgg(fg)
    ax = list(fg.subplots(n, 1, sharex=True))
    for a in ax:
        for a0, a1, lab in d["metrics"]["modes"]:
            if lab in MODE_COLOR:
                a.axvspan(a0, a1, color=MODE_COLOR[lab], lw=0, zorder=0)
        a.grid(alpha=.35, lw=.5)
        a.tick_params(labelsize=7)
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
    it = iter(ax)
    if eeg:
        a = next(it)
        a.plot(np.arange(len(d["eeg"])) / d["fs"], d["eeg"], lw=.5, color="#111827")
        a.set_ylabel("EEG [V]", fontsize=7.5)
    if emg:
        a = next(it)
        a.plot(t, d["U"], lw=.9, color="#b45309")
        a.axhline(d["emg_on"], color="#15803d", ls=":", lw=.8); a.axhline(d["emg_off"], color="#b91c1c", ls=":", lw=.8)
        a.set_ylabel("EMG [0-1]", fontsize=7.5)
    a = next(it)
    a.plot(t, np.clip(d["ref"], 0, 100), "--", color="#475569", lw=.8, label="reference"); a.plot(t, np.clip(d["q"], 0, 100), color=color, lw=1.1, label="measured")   # 100 % = object touched
    a.axhline(100, color="#94a3b8", ls=":", lw=.8)
    a.set_ylabel("closure [%]", fontsize=7.5); a.set_ylim(-5, 125); a.legend(fontsize=6.5, ncol=2, loc="upper right", framealpha=.8)
    a = next(it)
    cols = ("#0f766e", "#7c3aed", "#d97706", "#2563eb", "#be123c")
    for i, name in enumerate(d["actuators"]):
        a.plot(t, N[:, i], lw=.9, color=cols[i % 5], label=name)
    a.axhline(d["metrics"]["limit"], color="#b91c1c", ls=":", lw=.9)
    a.set_ylabel("fingertip [N]", fontsize=7.5); a.legend(fontsize=6.5, ncol=5, loc="upper right", framealpha=.8)
    a.set_ylim(0, max(1.45 * d["metrics"]["limit"], 1.3 * float(N.max()) if N.size else 0))
    a = next(it)
    for i in range(S.shape[1]):
        a.plot(t, S[:, i], lw=.7, color=cols[i % 5])
    a.set_ylabel("voltage [V]", fontsize=7.5); a.set_xlabel("time [s]", fontsize=7.5)
    if t.size:
        a.set_xlim(t[0], t[-1])
    fg.align_ylabels(ax)
    fg.tight_layout(pad=.4, h_pad=.5)
    b = io.BytesIO()
    fg.savefig(b, dpi=dpi)
    b.seek(0)
    return b


def _crop_pair(files: Sequence[Path]) -> List[io.BytesIO]:
    """Same crop for both device views, without the white margin."""
    from PIL import Image, ImageChops
    ims = [Image.open(f).convert("RGB") for f in files]
    bb = [ImageChops.difference(m, Image.new("RGB", m.size, "white")).point(lambda v: 255 * (v > 12)).getbbox() or (0, 0, *m.size) for m in ims]
    box = (min(b[0] for b in bb), min(b[1] for b in bb), max(b[2] for b in bb), max(b[3] for b in bb))
    out = []
    for m in ims:
        b = io.BytesIO()
        m.crop(box).save(b, "PNG")
        b.seek(0)
        out.append(b)
    return out


def build_report(path, d: Dict[str, object], opt: Optional[Dict[str, bool]] = None) -> Dict[str, object]:
    """Write the PDF. `d` keys: report_no, date, title, institution (list), logos [png bytes, png bytes], color, device, control, source, recording,
    operator, subject, notes, version, gains, fs, t, q, ref, F, N, P, S, V, U, mode, state, eeg, emg_on, emg_off, actuators, stroke, force_limit,
    force_stall, views (2 image paths or None), events [(time, text)], conditions."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas as pdfcanvas
    from reportlab.platypus import BaseDocTemplate, Frame, Image, KeepTogether, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle

    opt = {"plots": True, "cad": True, "events": True, "sign": True, "logos": True, **(opt or {})}
    m = d["metrics"] = run_metrics(d["t"], d["q"], d["F"], d["N"], d["P"], d["mode"], d["force_limit"], d["force_stall"])
    W, H = A4
    L = 18 * mm
    BW = W - 2 * L
    INK, MUT, LINE, HEAD = (colors.HexColor(c) for c in ("#0f172a", "#475569", "#cbd5e1", "#e8eef4"))
    ACC = colors.HexColor(d["color"])
    esc = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;")      # noqa: E731
    body = ParagraphStyle("b", fontName="Helvetica", fontSize=9, leading=12.5, textColor=INK)
    cell = ParagraphStyle("c", parent=body, fontSize=8.3, leading=10.4)
    bold = ParagraphStyle("cb", parent=cell, fontName="Helvetica-Bold")
    cap = ParagraphStyle("cap", parent=body, fontSize=8.2, leading=10.5, textColor=MUT, spaceBefore=2, spaceAfter=7)
    h1 = ParagraphStyle("h1", parent=body, fontName="Helvetica-Bold", fontSize=11.5, leading=15, spaceBefore=9, spaceAfter=4)
    num = {"t": 0, "f": 0, "s": 0}

    def head(txt):
        num["s"] += 1
        return Paragraph(f"{num['s']}&nbsp;&nbsp;{txt}", h1)

    def caption(kind, txt):
        num[kind] += 1
        return Paragraph(f"<b>{'Table' if kind == 't' else 'Figure'} {num[kind]}.</b> {txt}", cap)

    def grid(rows, widths, header=True, key=False, extra=()):
        data = [[c if not isinstance(c, str) else Paragraph(esc(c), bold if (header and r == 0) or (key and k % 2 == 0) else cell) for k, c in enumerate(row)] for r, row in enumerate(rows)]
        tb = Table(data, colWidths=[BW * w for w in widths], repeatRows=int(header))
        st = [("LINEBELOW", (0, 0), (-1, -1), .4, LINE), ("LINEABOVE", (0, 0), (-1, 0), .9, INK), ("LINEBELOW", (0, -1), (-1, -1), .9, INK),
              ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 2.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6), ("LEFTPADDING", (0, 0), (-1, -1), 5)]
        if header:
            st += [("BACKGROUND", (0, 0), (-1, 0), HEAD), ("LINEBELOW", (0, 0), (-1, 0), .7, INK)]
        tb.setStyle(TableStyle(st + list(extra)))
        return tb

    # ---- page frame: header on every page, footer with page x of y
    class Numbered(pdfcanvas.Canvas):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self._pages = []

        def showPage(self):
            self._pages.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            for st in self._pages:
                self.__dict__.update(st)
                self.setFont("Helvetica", 7.8); self.setFillColor(MUT)
                self.drawRightString(W - L, 10.5 * mm, f"Page {self._pageNumber} of {len(self._pages)}")
                super().showPage()
            super().save()

    def frame(c, doc):
        c.saveState()
        top = H - 12 * mm
        if doc.page == 1:
            hh = 17 * mm
            if opt["logos"]:
                for k, b in enumerate(d["logos"][:2]):
                    ir = ImageReader(io.BytesIO(b)); iw, ih = ir.getSize(); w = hh * iw / ih
                    c.drawImage(ir, L if k == 0 else W - L - w, top - hh, w, hh, mask="auto")
            c.setFillColor(INK); c.setFont("Helvetica-Bold", 10.5)
            for k, s in enumerate(d["institution"]):
                c.setFont("Helvetica-Bold" if k == 0 else "Helvetica", 10.5 if k == 0 else 9)
                c.drawCentredString(W / 2, top - 11 - 12.5 * k, s)
            y = top - hh - 3 * mm
        else:
            c.setFont("Helvetica", 8); c.setFillColor(MUT)
            c.drawString(L, top - 6, d["title"]); c.drawRightString(W - L, top - 6, d["report_no"])
            y = top - 10
        c.setStrokeColor(ACC); c.setLineWidth(1.2); c.line(L, y, W - L, y)
        c.setStrokeColor(LINE); c.setLineWidth(.5); c.line(L, 14.5 * mm, W - L, 14.5 * mm)
        c.setFont("Helvetica", 7.8); c.setFillColor(MUT)
        c.drawString(L, 10.5 * mm, f"{d['report_no']}   |   {d['date']}   |   Not a medical device")
        c.restoreState()

    doc = BaseDocTemplate(str(path), pagesize=A4, title=f"Run report {d['report_no']}", author=d["operator"] or "-", subject=d["title"])
    doc.addPageTemplates([PageTemplate("first", [Frame(L, 17 * mm, BW, H - 34 * mm - 17 * mm, 0, 0, 0, 0)], onPage=frame, autoNextPageTemplate="next"),
                          PageTemplate("next", [Frame(L, 17 * mm, BW, H - 18 * mm - 17 * mm, 0, 0, 0, 0)], onPage=frame)])
    el = [Paragraph("Run Report", ParagraphStyle("T", parent=body, fontName="Helvetica-Bold", fontSize=19, leading=23, spaceBefore=4)),
          Paragraph(esc(d["title"]), ParagraphStyle("T2", parent=body, fontSize=10.5, leading=14, textColor=MUT, spaceAfter=6))]
    el += [grid([["Report number", d["report_no"], "Date and time", d["date"]], ["Device", d["device"], "Control signal", d["control"]],
                 ["Data source", d["source"], "Recording or board", d["recording"]], ["Operator", d["operator"] or "-", "Subject code", d["subject"] or "-"],
                 ["EEG sampling rate", f"{d['fs']:.1f} Hz" if len(d["eeg"]) else "-", "Gains Kp, Ki, Kd", d["gains"]], ["Test conditions", d["conditions"], "Software", d["version"]]],
                (.15, .37, .17, .31), header=False, key=True)]

    # ---- 1 summary
    ck = checks(m)
    bad = [c for c in ck if c[3] == "FAIL"]
    tile = lambda v, s: [Paragraph(v, ParagraphStyle("k", parent=body, fontName="Helvetica-Bold", fontSize=15, leading=18, alignment=TA_CENTER, textColor=ACC)),  # noqa: E731
                         Paragraph(s, ParagraphStyle("k2", parent=body, fontSize=7.8, leading=9.5, alignment=TA_CENTER, textColor=MUT))]
    rel = [v for _, v in m["release"]]
    tiles = Table([[tile(f"{m['duration']:.1f} s", "duration"), tile(str(m["grasps"]), "grasps"), tile(f"{np.mean(m['close']):.2f} s" if m["close"] else "-", "time to contact (mean)"),
                    tile(f"{m['peak_F']:.2f} N", "peak fingertip force"), tile(f"{max(rel):.2f} s" if rel else "-", "longest release")]], colWidths=[BW / 5] * 5)
    tiles.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), .6, LINE), ("INNERGRID", (0, 0), (-1, -1), .6, LINE), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    n_ok = sum(c[3] == "PASS" for c in ck)
    txt = (f"The run lasted {m['duration']:.1f} s. The device made {m['grasps']} grasp{'s' if m['grasps'] != 1 else ''} and held the object for {m['hold']:.1f} s in total, "
           f"with a mean fingertip force of {m['mean_hold']:.2f} N. The highest force on one finger was {m['peak_F']:.2f} N, for a set limit of {m['limit']:.2f} N. "
           + (f"All {n_ok} applicable checks passed." if not bad else f"{len(bad)} check{'s' if len(bad) > 1 else ''} failed: {', '.join(c[0].lower() for c in bad)}."))
    el += [head("Summary"), Paragraph(txt, body), Spacer(1, 6), tiles]
    # ---- 2 checks
    col = {"PASS": colors.HexColor("#15803d"), "FAIL": colors.HexColor("#b91c1c"), "n/a": MUT}
    rows = [["Check", "Criterion", "Measured", "Result"]] + [[a, b, c, Paragraph(r, ParagraphStyle("r", parent=bold, textColor=col[r]))] for a, b, c, r in ck]
    el += [KeepTogether([head("Acceptance checks"), grid(rows, (.30, .36, .23, .11)), caption("t", "Checks made on this run.")])]
    # ---- 3 results per actuator
    N, P, S, V = (np.asarray(d[k], float) for k in "NPSV")
    rows = [["Actuator", "Peak travel [mm]", "Stroke [mm]", "Peak fingertip force [N]", "Peak actuator force [N]", "Mean |voltage| [V]"]]
    rows += [[name, f"{S[:, i].max():.1f}", f"{d['stroke'][i]:.0f}", f"{N[:, i].max():.2f}", f"{P[:, i].max():.1f}", f"{np.abs(V[:, i]).mean():.2f}"] for i, name in enumerate(d["actuators"])] if S.size else []
    el += [KeepTogether([head("Results per actuator"), grid(rows, (.22, .15, .13, .18, .17, .15)), caption("t", "Peak values of every actuator.")])]
    tot = lambda sp: {lab: sum(b - a for a, b, x in sp if x == lab) for lab in dict.fromkeys(x for _, _, x in sp)}      # noqa: E731
    mt, st_ = tot(m["modes"]), tot([s for s in spans(np.asarray(d["t"], float), d["state"])])
    pct = lambda v: f"{v:.1f} s  ({100 * v / max(m['duration'], 1e-9):.0f} %)"      # noqa: E731
    a_, b_ = [(k, pct(v)) for k, v in mt.items()], [(k if k != "-" else "no decision yet", pct(v)) for k, v in st_.items()] if d["control"] != "EMG" else []
    rows = [["Supervisor mode", "Time", "EEG state", "Time"]] + [[*(a_[i] if i < len(a_) else ("", "")), *(b_[i] if i < len(b_) else ("", ""))] for i in range(max(len(a_), len(b_)))]
    if b_:
        tb, note = grid(rows, (.27, .23, .27, .23)), "Time in every supervisor mode and EEG state."
    else:
        tb, note = grid([r[:2] for r in rows], (.5, .5)), "Time in every supervisor mode."
    el += [KeepTogether([tb, caption("t", note)])]
    # ---- 4 signals, 5 device views
    if opt["plots"] and len(d["t"]) > 2:
        b = signal_figure(d, d["color"])
        iw, ih = ImageReader(b).getSize(); b.seek(0)
        used = [k for k in MODE_COLOR if k in mt]
        names = {"#ccfbf1": "light green", "#99f6e4": "green", "#fecaca": "red", "#fed7aa": "orange", "#fde68a": "yellow", "#ddd6fe": "violet", "#fca5a5": "dark red"}
        leg = "Background: " + ", ".join(f"{names[MODE_COLOR[k]]} = {k}" for k in used) + "." if used else ""
        el += [PageBreak(), head("Signals of the run"), Image(b, width=BW, height=BW * ih / iw),
               caption("f", f"Signals of the whole run. Red dotted line: force limit. {leg}" + (" The EMG signal is simulated." if d["control"] != "EEG" and not d.get("emg_real") else ""))]
    if opt["cad"] and d.get("views"):
        v = _crop_pair(d["views"])
        iw, ih = ImageReader(v[0]).getSize(); v[0].seek(0)
        hh = min(58 * mm, .46 * BW * ih / iw); ww = hh * iw / ih
        tb = Table([[Image(v[0], width=ww, height=hh), Image(v[1], width=ww, height=hh)], [Paragraph("(a) open", ParagraphStyle("x", parent=cell, alignment=TA_CENTER)),
                    Paragraph(f"(b) largest closure of this run, {min(m['peak_q'], 100):.0f} %", ParagraphStyle("x", parent=cell, alignment=TA_CENTER))]], colWidths=[BW / 2] * 2)
        tb.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        el += [KeepTogether([head("Device"), tb, caption("f", f"Device from the CAD model. A closure of 100 % is the first contact with the object. After the contact the fingers press; the largest fingertip force was {100 * m['peak_F'] / m['limit']:.0f} % of the force limit.")])]
    # ---- 6 events, notes, sign-off
    if opt["events"] and d["events"]:
        ev = d["events"][-60:]
        half = (len(ev) + 1) // 2
        rows = [["Time [s]", "Event", "Time [s]", "Event"]] + [[f"{ev[i][0]:.1f}", ev[i][1], *((f"{ev[i + half][0]:.1f}", ev[i + half][1]) if i + half < len(ev) else ("", ""))] for i in range(half)]
        note = f"Events of the run{' (last 60)' if len(d['events']) > 60 else ''}."
        el += [KeepTogether([head("Event log"), grid(rows, (.11, .39, .11, .39)), caption("t", note)])]
    basis = ("The EEG recordings and the EEG circuit are real. Without a sensor on a board, the EMG signal, the actuators and the hand are simulated with the CAD and data-sheet values of the project. "
             "The EEG states come from a classifier trained on pseudo-labels, so they are not a clinical measurement.")
    el += [KeepTogether([head("Notes"), Paragraph(esc(d["notes"]) if d["notes"] else "No operator notes.", body), Spacer(1, 4), Paragraph("<b>Basis of the results.</b> " + basis, body)])]
    if opt["sign"]:
        sg = Table([["Prepared by", "", "Reviewed by", ""], [d["operator"] or "", "", d.get("reviewer", ""), ""], ["Signature and date", "", "Signature and date", ""]],
                   colWidths=[BW * .44, BW * .06, BW * .44, BW * .06], rowHeights=[14, 34, 14])
        sg.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "Helvetica", 8.3), ("TEXTCOLOR", (0, 0), (-1, 0), MUT), ("TEXTCOLOR", (0, 2), (-1, 2), MUT), ("VALIGN", (0, 1), (-1, 1), "TOP"),
                                ("FONT", (0, 1), (-1, 1), "Helvetica-Bold", 9), ("LINEBELOW", (0, 1), (0, 1), .7, INK), ("LINEBELOW", (2, 1), (2, 1), .7, INK), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
        el += [Spacer(1, 12), KeepTogether([sg])]
    doc.build(el, canvasmaker=Numbered)
    return m
