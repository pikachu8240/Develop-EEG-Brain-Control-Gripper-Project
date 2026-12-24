"""Excel, CSV and image of one run. They use the same data and the same page design as the PDF run report (report.py)."""
from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

from .report import checks, run_metrics, signal_figure, spans

INK, MUTED, LINE, BAND = "0F172A", "475569", "CBD5E1", "F1F5F9"
RESULT_COLOR = {"PASS": "15803D", "FAIL": "B91C1C", "n/a": "64748B"}
BASIS = ("The EEG recordings and the EEG circuit are real. Without a sensor on a board, the EMG signal, the actuators and the hand are simulated. "
         "The EEG states come from a classifier trained on pseudo-labels, so they are not a clinical measurement.")


def details(d: Dict) -> List[Tuple[str, str]]:
    return [("Report number", d["report_no"]), ("Date and time", d["date"]), ("Device", d["device"]), ("Control signal", d["control"]), ("Data source", d["source"]),
            ("Recording or board", d["recording"]), ("Operator", d["operator"] or "-"), ("Subject code", d["subject"] or "-"), ("EEG sampling rate", f"{d['fs']:.1f} Hz" if len(d["eeg"]) else "-"),
            ("Gains Kp, Ki, Kd", d["gains"]), ("Test conditions", d["conditions"]), ("Software", d["version"])]


def results(d: Dict) -> List[Tuple[str, str, str]]:
    m = d["metrics"]
    rel = [v for _, v in m["release"]]
    return [("Duration", f"{m['duration']:.1f}", "s"), ("Grasps", str(m["grasps"]), ""), ("Time to contact, mean", f"{np.mean(m['close']):.2f}" if m["close"] else "-", "s"),
            ("Peak fingertip force", f"{m['peak_F']:.2f}", "N"), ("Force limit", f"{m['limit']:.2f}", "N"), ("Peak actuator force", f"{m['peak_P']:.1f}", "N"),
            ("Holding time", f"{m['hold']:.1f}", "s"), ("Longest release", f"{max(rel):.2f}" if rel else "-", "s")]


def table(d: Dict) -> Tuple[List[Tuple[str, str]], List[list]]:
    """(name, unit) of every column, and the rows."""
    act = d["actuators"]
    cols = [("Time", "s"), ("Closure", "%"), ("Reference closure", "%"), ("Mean fingertip force", "N"), ("EMG command", "0-1"), ("Supervisor mode", ""), ("EEG state", "")]
    cols += [(f"{q}, {n}", u) for q, u in (("Travel", "mm"), ("Fingertip force", "N"), ("Actuator force", "N"), ("Voltage", "V")) for n in act]
    main = np.column_stack([np.asarray(d[k], float) for k in ("t", "q", "ref", "F", "U")]).round(4).tolist()
    more = np.hstack([np.asarray(d[k], float) for k in "SNPV"]).round(3).tolist()
    return cols, [[*a, mode, state, *b] for a, mode, state, b in zip(main, d["mode"], d["state"], more)]


def _metrics(d: Dict) -> None:
    d["metrics"] = run_metrics(d["t"], d["q"], d["F"], d["N"], d["P"], d["mode"], d["force_limit"], d["force_stall"])


# ----------------------------------------------------------------------------- CSV
def build_csv(path, d: Dict) -> None:
    """Text cannot hold a logo: the head of the report stands above the table in lines that start with "#"."""
    _metrics(d)
    cols, rows = table(d)
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        for line in d["institution"]:
            w.writerow([f"# {line}"])
        w.writerow([f"# {d['title']}"])
        w.writerows([f"# {k}", v] for k, v in details(d))
        w.writerows([f"# {k}" + (f" [{u}]" if u else ""), v] for k, v, u in results(d))
        w.writerows([f"# Check: {c[0]}", c[3], c[2]] for c in checks(d["metrics"]))
        w.writerow([])
        w.writerow([f"{n} [{u}]" if u else n for n, u in cols])
        w.writerows(rows)


# ----------------------------------------------------------------------------- image
def build_image(path, d: Dict, dpi: int = 200) -> None:
    """One A4 page as PNG or JPG: head with logos, details, results, signals."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from PIL import Image
    _metrics(d)
    acc, W, H = d["color"], 8.27, 11.69
    fg = Figure(figsize=(W, H), dpi=dpi, facecolor="white")
    FigureCanvasAgg(fg)
    ax = fg.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")
    text = lambda x, y, s, size=8.0, color=f"#{INK}", **k: ax.text(x, y, s, fontsize=size, color=color, va=k.pop("va", "center"), **k)      # noqa: E731
    L, R = 0.6, W - 0.6
    for i, b in enumerate(d["logos"][:2]):
        im = Image.open(io.BytesIO(b)).convert("RGBA")
        h = 0.78
        w = h * im.width / im.height
        x = L if i == 0 else R - w
        ax.imshow(np.asarray(im), extent=(x, x + w, 0.42 + h, 0.42), aspect="auto", interpolation="lanczos", zorder=3)
    ax.set_xlim(0, W); ax.set_ylim(H, 0)
    for k, line in enumerate(d["institution"]):
        text(W / 2, 0.55 + 0.21 * k, line, 11 if k == 0 else 9, ha="center", weight="bold" if k == 0 else "normal")
    ax.plot([L, R], [1.33, 1.33], color=acc, lw=1.6)
    text(L, 1.60, "Run Report", 17, weight="bold")
    text(L, 1.86, d["title"], 8.6, f"#{MUTED}")
    cells = details(d)
    half, y0, dy = (len(cells) + 1) // 2, 2.12, 0.215
    for i, (k, v) in enumerate(cells):
        x, y = (L if i < half else W / 2 + 0.05), y0 + dy * (i % half)
        if i < half and i % 2 == 0:
            ax.add_patch(_rect(L, y - dy / 2, R - L, dy, f"#{BAND}"))
        text(x + 0.07, y, k, 7.6, weight="bold")
        text(x + 1.38, y, str(v)[:52], 7.6)
    y = y0 + dy * half + 0.10
    res, n = results(d), 4
    tw, th = (R - L) / n, 0.44
    for i, (k, v, u) in enumerate(res):
        x, yy = L + tw * (i % n), y + th * (i // n)
        ax.add_patch(_rect(x + 0.03, yy + 0.03, tw - 0.06, th - 0.06, "#ffffff", f"#{LINE}"))
        text(x + tw / 2, yy + 0.17, f"{v} {u}".strip(), 11.5, acc, ha="center", weight="bold")
        text(x + tw / 2, yy + 0.33, k, 6.8, f"#{MUTED}", ha="center")
    y += 2 * th + 0.12
    for c in checks(d["metrics"]):
        text(L + 0.07, y, f"{c[0]}: {c[1]}", 7.4)
        text(R - 0.75, y, c[2], 7.4, ha="right")
        text(R - 0.07, y, c[3], 7.6, f"#{RESULT_COLOR[c[3]]}", ha="right", weight="bold")
        y += 0.175
    im = Image.open(signal_figure(d, d["color"], dpi))
    room, w = H - 0.95 - y, R - L
    h = w * im.height / im.width
    if h > room:
        h, w = room, room * im.width / im.height
    x = (W - w) / 2
    ax.imshow(np.asarray(im.convert("RGB")), extent=(x, x + w, y + h, y), aspect="auto", interpolation="lanczos")
    ax.set_xlim(0, W); ax.set_ylim(H, 0)
    ax.plot([L, R], [H - 0.78, H - 0.78], color=f"#{LINE}", lw=.8)
    import textwrap
    text(L, H - 0.72, "\n".join(textwrap.wrap(BASIS, 150)), 6.6, f"#{MUTED}", va="top")
    text(L, H - 0.36, f"{d['report_no']}   |   {d['date']}   |   {d['version']}   |   Not a medical device", 6.8, f"#{MUTED}")
    fg.savefig(path, dpi=dpi)


def _rect(x, y, w, h, face, edge="none"):
    from matplotlib.patches import Rectangle
    return Rectangle((x, y), w, h, facecolor=face, edgecolor=edge, lw=.8, zorder=0)


# ----------------------------------------------------------------------------- Excel
def build_xlsx(path, d: Dict) -> None:
    """Sheets: Report (print-ready), Charts (editable Excel charts), Data (every value), Events."""
    from openpyxl import Workbook
    from openpyxl.chart import Reference, ScatterChart, Series
    from openpyxl.drawing.image import Image as XImage
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter as col
    from openpyxl.worksheet.pagebreak import Break
    from PIL import Image
    _metrics(d)
    acc = d["color"].lstrip("#").upper()
    font = lambda size=10, bold=False, color=INK: Font(name="Calibri", size=size, bold=bold, color=color)      # noqa: E731
    fill = lambda c: PatternFill("solid", fgColor=c)      # noqa: E731
    thin, mid, left = Side(style="thin", color=LINE), Alignment(horizontal="center", vertical="center", wrap_text=True), Alignment(vertical="center", wrap_text=True)
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    wb = Workbook()

    def picture(ws, data: bytes, cell: str, height: int) -> None:
        im = Image.open(io.BytesIO(data))
        k = 2 * height / im.height                                   # twice the size on the screen, sharp in print
        if k < 1:
            im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        b = io.BytesIO()
        im.save(b, "PNG")
        b.seek(0)
        x = XImage(b)
        x.width, x.height = round(height * im.width / im.height), height
        ws.add_image(x, cell)

    def head(ws, last: int, name: str, logos: bool = True) -> int:
        """University, title and logos in the first five rows. Returns the next free row."""
        ws.sheet_view.showGridLines = False
        for r, (txt, size, bold, color) in enumerate(((d["institution"][0], 15, True, INK), (d["institution"][1], 11, False, INK), (d["institution"][2], 11, False, INK),
                                                      (d["title"], 12, True, acc), (name, 10, False, MUTED)), 1):
            ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=last)
            c = ws.cell(r, 1, txt)
            c.font, c.alignment = font(size, bold, color), mid
            ws.row_dimensions[r].height = 21
        for k in range(1, last + 1):
            ws.cell(5, k).border = Border(bottom=Side(style="medium", color=acc))
        if logos:
            picture(ws, d["logos"][0], "A1", 88)
            picture(ws, d["logos"][1], f"{col(last)}1", 88)
        ws.page_setup.paperSize, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 9, 1, 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.oddFooter.left.text, ws.oddFooter.center.text, ws.oddFooter.right.text = d["report_no"], "Not a medical device", "Page &P of &N"
        ws.page_margins.left = ws.page_margins.right = 0.4
        return 7

    def title(ws, r: int, txt: str, last: int) -> int:
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=last)
        c = ws.cell(r, 1, txt)
        c.font, c.fill, c.alignment = font(11, True, "FFFFFF"), fill(acc), Alignment(vertical="center", indent=1)
        ws.row_dimensions[r].height = 19
        return r + 1

    # ---- sheet Report
    ws = wb.active
    ws.title = "Report"
    n = 8
    for k in range(1, n + 1):
        ws.column_dimensions[col(k)].width = 16.5
    r = title(ws, head(ws, n, "Run Report"), "Run details", n)
    cells = details(d)
    for i in range(0, len(cells), 2):
        for (k, v), c0 in zip(cells[i:i + 2], (1, 5)):
            a, b = ws.cell(r, c0, k), ws.cell(r, c0 + 1, v)
            ws.merge_cells(start_row=r, start_column=c0 + 1, end_row=r, end_column=c0 + 3)
            a.font, b.font, a.alignment, b.alignment = font(bold=True), font(), left, left
            for q in range(c0, c0 + 4):
                ws.cell(r, q).border = box
            a.fill = fill(BAND)
        ws.row_dimensions[r].height = 17
        r += 1
    r = title(ws, r + 1, "Results", n)
    for k, (name, v, u) in enumerate(results(d), 1):
        a, b = ws.cell(r, k, float(v) if v.replace(".", "", 1).isdigit() else v), ws.cell(r + 1, k, name + (f" [{u}]" if u else ""))
        a.number_format = "0" + ("." + "0" * len(v.split(".")[1]) if "." in v else "")
        a.font, b.font, a.alignment, b.alignment, a.border, b.border = font(15, True, acc), font(9, False, MUTED), mid, mid, box, box
    ws.row_dimensions[r].height, ws.row_dimensions[r + 1].height = 28, 28
    r = title(ws, r + 3, "Acceptance checks", n)

    def row(vals, spans_, header=False, band=False):
        nonlocal r
        c0 = 1
        for v, w in zip(vals, spans_):
            if w > 1:
                ws.merge_cells(start_row=r, start_column=c0, end_row=r, end_column=c0 + w - 1)
            c = ws.cell(r, c0, v)
            c.font, c.alignment = font(bold=header or v in RESULT_COLOR, color=RESULT_COLOR.get(v, INK)), mid if header or isinstance(v, (int, float)) or v in RESULT_COLOR else left
            for q in range(c0, c0 + w):
                ws.cell(r, q).border = box
                if header or band:
                    ws.cell(r, q).fill = fill("E2E8F0" if header else BAND)
            c0 += w
        ws.row_dimensions[r].height = 17
        r += 1
    row(("Check", "Criterion", "Measured", "Result"), (3, 3, 1, 1), True)
    for i, c in enumerate(checks(d["metrics"])):
        row(c, (3, 3, 1, 1), band=i % 2 == 1)
        ws.row_dimensions[r - 1].height = 30 if len(c[2]) > 16 else 17
    r = title(ws, r + 1, "Results per actuator", n)
    N, P, S, V = (np.asarray(d[k], float) for k in "NPSV")
    row(("Actuator", "Stroke [mm]", "Peak travel [mm]", "Peak fingertip [N]", "Peak actuator [N]", "Mean voltage [V]"), (3, 1, 1, 1, 1, 1), True)
    for i, a in enumerate(d["actuators"]):
        row((a, float(d["stroke"][i]), *(round(float(x), 2) for x in (S[:, i].max(), N[:, i].max(), P[:, i].max(), np.abs(V[:, i]).mean()))), (3, 1, 1, 1, 1, 1), band=i % 2 == 1)
    r = title(ws, r + 1, "Time in every supervisor mode", n)
    total: Dict[str, float] = {}
    for a, b, lab in d["metrics"]["modes"]:
        total[lab] = total.get(lab, 0.0) + b - a
    row(("Mode", "Time [s]", "Share [%]"), (4, 2, 2), True)
    for i, (k, v) in enumerate(total.items()):
        row((k, round(v, 1), round(100 * v / max(d["metrics"]["duration"], 1e-9), 1)), (4, 2, 2), band=i % 2 == 1)
    ws.row_breaks.append(Break(id=r))                               # the picture starts on a new page
    r = title(ws, r + 1, "Signals of the run", n)
    pic = signal_figure(d, d["color"], 150).getvalue()
    im = Image.open(io.BytesIO(pic))
    width = 940
    picture(ws, pic, f"A{r}", round(width * im.height / im.width))
    r += int(width * im.height / im.width / 20) + 2
    for txt in (f"Notes: {d['notes'] or 'no operator notes.'}", BASIS):
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=n)
        c = ws.cell(r, 1, txt)
        c.font, c.alignment = font(9, color=MUTED), left
        ws.row_dimensions[r].height = 28
        r += 1
    ws.print_area = f"A1:{col(n)}{r - 1}"

    # ---- sheet Data
    cols, rows = table(d)
    wd = wb.create_sheet("Data")
    last = len(cols)
    r0 = head(wd, 9, "Every value of the run", logos=False)
    step = max(1, len(rows) // 20000)                                # long runs: at most 20000 rows, the CSV has all of them
    rows = rows[::step]
    for k, (name, u) in enumerate(cols, 1):
        for q, txt in ((r0, name), (r0 + 1, f"[{u}]" if u else "")):
            c = wd.cell(q, k, txt)
            c.font, c.fill, c.alignment, c.border = font(10, q == r0, "FFFFFF"), fill(acc), mid, box
        wd.column_dimensions[col(k)].width = 19 if name in ("Supervisor mode", "EEG state") else 14
    wd.row_dimensions[r0].height = 44
    for line in rows:
        wd.append(line)
    wd.freeze_panes = wd.cell(r0 + 2, 2)
    wd.auto_filter.ref = f"A{r0 + 1}:{col(last)}{r0 + 1 + len(rows)}"
    wd.print_title_rows = f"{r0}:{r0 + 1}"
    wd.page_setup.orientation = "landscape"

    # ---- sheet Charts
    wc = wb.create_sheet("Charts", 1)
    for k in range(1, 15):
        wc.column_dimensions[col(k)].width = 11
    at, first, end = head(wc, 14, "Charts of the run (made from the sheet Data)"), r0 + 2, r0 + 1 + len(rows)
    na = len(d["actuators"])
    groups = [("Closure [%], 100 = object touched", [2, 3]), ("Fingertip force of every actuator [N]", range(8 + na, 8 + 2 * na))]
    groups += [("EMG command [0-1]", [5])] if d["control"] != "EEG" else []
    groups += [("Voltage of every actuator [V]", range(8 + 3 * na, 8 + 4 * na))]
    palette = [acc, "7C3AED", "D97706", "2563EB", "BE123C"]
    for name, which in groups:
        ch = ScatterChart()
        ch.title, ch.style, ch.height, ch.width = name, 2, 7.2, 27
        ch.x_axis.title, ch.legend.position = "time [s]", "b"
        ch.x_axis.delete = ch.y_axis.delete = False
        ch.x_axis.scaling.min, ch.x_axis.scaling.max = 0, float(np.ceil(d["t"][-1])) if len(d["t"]) else 1
        ch.x_axis.number_format = "0"
        for i, k in enumerate(which):
            s = Series(Reference(wd, min_col=k, min_row=first, max_row=end), Reference(wd, min_col=1, min_row=first, max_row=end), title=cols[k - 1][0].split(", ")[-1])
            s.marker.symbol, s.smooth = "none", False
            s.graphicalProperties.line.solidFill, s.graphicalProperties.line.width = palette[i % 5], 15000
            ch.series.append(s)
        wc.add_chart(ch, f"A{at}")
        at += 16
    # ---- sheet Events
    we = wb.create_sheet("Events")
    r1 = head(we, 6, "Events of the run", logos=False)
    for k, txt in enumerate(("Time [s]", "Event"), 1):
        c = we.cell(r1, k, txt)
        c.font, c.fill, c.alignment = font(10, True, "FFFFFF"), fill(acc), mid
    for i, (t, e) in enumerate(d["events"], r1 + 1):
        we.cell(i, 1, round(t, 1)).alignment = mid
        we.cell(i, 2, e)
    we.column_dimensions["A"].width, we.column_dimensions["B"].width = 12, 62
    wb.properties.title, wb.properties.creator = f"Run report {d['report_no']}", d["operator"] or d["institution"][0]
    wb.save(path)
