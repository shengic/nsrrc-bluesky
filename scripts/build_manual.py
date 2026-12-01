"""Build docs/USER_MANUAL.pdf from the text below and the screenshots in docs/img/.

Usage (repo root, conda env `bluesky`):
    python scripts/make_manual_screenshots.py   # optional: refresh screenshots
    python scripts/build_manual.py
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, Preformatted,
                                SimpleDocTemplate, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from nsrrc_bluesky import __version__  # noqa: E402

IMG = ROOT / "docs" / "img"
OUT = ROOT / "docs" / "USER_MANUAL.pdf"
TODAY = dt.date.today().isoformat()
AUTHOR = "Albert Sheng"

# ---- fonts -------------------------------------------------------------------
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
if (FONT_DIR / "DejaVuSans.ttf").exists():
    pdfmetrics.registerFont(TTFont("Body", FONT_DIR / "DejaVuSans.ttf"))
    pdfmetrics.registerFont(TTFont("Body-Bold", FONT_DIR / "DejaVuSans-Bold.ttf"))
    pdfmetrics.registerFont(TTFont("Mono", FONT_DIR / "DejaVuSansMono.ttf"))
    pdfmetrics.registerFont(TTFont("Mono-Bold", FONT_DIR / "DejaVuSansMono-Bold.ttf"))
    from reportlab.pdfbase.pdfmetrics import registerFontFamily
    registerFontFamily("Body", normal="Body", bold="Body-Bold", italic="Body", boldItalic="Body-Bold")
    registerFontFamily("Mono", normal="Mono", bold="Mono-Bold", italic="Mono", boldItalic="Mono-Bold")
    BODY, BOLD, MONO = "Body", "Body-Bold", "Mono"
else:
    BODY, BOLD, MONO = "Helvetica", "Helvetica-Bold", "Courier"

ACCENT = colors.HexColor("#1f4e79")
LIGHT = colors.HexColor("#eef3f8")
RULE = colors.HexColor("#c8d3df")

ss = getSampleStyleSheet()
S = {
    "title": ParagraphStyle("title", fontName=BOLD, fontSize=26, leading=32, textColor=ACCENT, spaceAfter=6),
    "subtitle": ParagraphStyle("subtitle", fontName=BODY, fontSize=14, leading=18, textColor=colors.HexColor("#444444")),
    "h1": ParagraphStyle("h1", fontName=BOLD, fontSize=17, leading=21, textColor=ACCENT, spaceBefore=14, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName=BOLD, fontSize=13, leading=16, textColor=ACCENT, spaceBefore=10, spaceAfter=5),
    "h3": ParagraphStyle("h3", fontName=BOLD, fontSize=11, leading=14, spaceBefore=8, spaceAfter=3),
    "body": ParagraphStyle("body", fontName=BODY, fontSize=10, leading=14, spaceAfter=6),
    "bullet": ParagraphStyle("bullet", fontName=BODY, fontSize=10, leading=14, leftIndent=14, bulletIndent=4, spaceAfter=3),
    "step": ParagraphStyle("step", fontName=BODY, fontSize=10, leading=14, leftIndent=18, bulletIndent=4, spaceAfter=3),
    "code": ParagraphStyle("code", fontName=MONO, fontSize=8.5, leading=11, backColor=LIGHT, borderColor=RULE,
                           borderWidth=0.5, borderPadding=5, leftIndent=4, spaceBefore=4, spaceAfter=10),
    "caption": ParagraphStyle("caption", fontName=BODY, fontSize=8.5, leading=11, textColor=colors.HexColor("#555555"),
                              alignment=TA_CENTER, spaceBefore=3, spaceAfter=12),
    "note": ParagraphStyle("note", fontName=BODY, fontSize=9.5, leading=13, backColor=colors.HexColor("#fff8e1"),
                           borderColor=colors.HexColor("#f0c060"), borderWidth=0.6, borderPadding=6,
                           leftIndent=4, spaceBefore=6, spaceAfter=12),
    "cell": ParagraphStyle("cell", fontName=BODY, fontSize=8.8, leading=11.5),
    "cellb": ParagraphStyle("cellb", fontName=BOLD, fontSize=8.8, leading=11.5, textColor=colors.white),
    "toc1": ParagraphStyle("toc1", fontName=BOLD, fontSize=10.5, leading=15, leftIndent=0),
    "toc2": ParagraphStyle("toc2", fontName=BODY, fontSize=9.5, leading=13, leftIndent=14),
}

PAGE_W, PAGE_H = A4
MARGIN = 20 * mm
CONTENT_W = PAGE_W - 2 * MARGIN


def P(text, style="body"):
    return Paragraph(text, S[style])


def C(code):
    return Preformatted(code.strip("\n"), S["code"])


def bullets(items):
    return [Paragraph(t, S["bullet"], bulletText="•") for t in items]


def steps(items):
    return [Paragraph(t, S["step"], bulletText=f"{i}.") for i, t in enumerate(items, 1)]


def figure(name, caption, width=CONTENT_W, crop=None):
    path = IMG / f"{name}.png"
    img = PILImage.open(path)
    if crop:
        img = img.crop(crop)
        path = IMG / f"_{name}_crop.png"
        img.save(path)
    w, h = img.size
    width = min(width, CONTENT_W)
    height = width * h / w
    max_h = 150 * mm
    if height > max_h:
        height, width = max_h, max_h * w / h
    return KeepTogether([Image(str(path), width=width, height=height), P(caption, "caption")])


def table(header, rows, widths=None):
    data = [[Paragraph(h, S["cellb"]) for h in header]]
    data += [[Paragraph(str(c), S["cell"]) for c in r] for r in rows]
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.4, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


# ---- document template with TOC + header/footer ------------------------------------
class Manual(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            st = flowable.style.name
            if st in ("h1", "h2") and flowable.getPlainText() != "Contents":
                level = 0 if st == "h1" else 1
                text = flowable.getPlainText()
                key = "sec_" + "".join(ch if ch.isalnum() else "_" for ch in text)[:60]
                self.canv.bookmarkPage(key)
                self.canv.addOutlineEntry(text, key, level=level, closed=False)
                self.notify("TOCEntry", (level, text, self.page, key))


def on_page(canv, doc):
    canv.saveState()
    canv.setFont(BODY, 8)
    canv.setFillColor(colors.HexColor("#666666"))
    if doc.page > 1:
        canv.drawString(MARGIN, PAGE_H - 12 * mm, f"NSRRC Bluesky UI — User Manual (v{__version__})")
        canv.drawRightString(PAGE_W - MARGIN, PAGE_H - 12 * mm, f"Page {doc.page}")
        canv.setStrokeColor(RULE)
        canv.line(MARGIN, PAGE_H - 13.5 * mm, PAGE_W - MARGIN, PAGE_H - 13.5 * mm)
    canv.restoreState()


# ---- content ----------------------------------------------------------------------------
def build():
    story = []

    # title page
    story += [Spacer(1, 55 * mm), P("NSRRC Bluesky UI", "title"),
              P("User Manual", "subtitle"), Spacer(1, 6 * mm),
              P(f"Software version {__version__} &nbsp;&nbsp;|&nbsp;&nbsp; Manual date {TODAY}", "subtitle"),
              Spacer(1, 3 * mm),
              P(f"Author: {AUTHOR}", "subtitle"),
              Spacer(1, 18 * mm),
              P("A Qt desktop application for controlling beamline devices and acquiring data with "
                "Bluesky and ophyd over EPICS Channel Access. This manual is written for beamline "
                "operators and users. Developer documentation lives in the <font face='%s'>docs/</font> "
                "folder of the repository." % MONO),
              Spacer(1, 6 * mm),
              P("Repository: https://github.com/shengic/nsrrc-bluesky"),
              P(f"Written by {AUTHOR}, NSRRC."),
              PageBreak()]

    toc = TableOfContents()
    toc.levelStyles = [S["toc1"], S["toc2"]]
    toc.dotsMinLevel = 0
    story += [P("Contents", "h1"), toc, PageBreak()]

    # 1 ---------------------------------------------------------------------------------
    story += [P("1. Introduction", "h1"),
              P("The NSRRC Bluesky UI is a single window that lets you move beamline positioners, "
                "watch detector readings live, run step scans, and keep every measurement on disk in a "
                "form that is easy to analyse later (HDF5, CSV, and the raw Bluesky documents). "
                "Scans are executed by the Bluesky RunEngine, so the same data model used by other "
                "synchrotrons applies here."),
              P("What you can do with version %s:" % __version__)]
    story += bullets([
        "Move positioners (motors or writable set-points), stop a move, and tweak by a fixed step.",
        "See live values of detectors and monitors.",
        "Run four plan types: a time series (count), a 1-D scan, a 1-D relative scan, and a 2-D grid scan.",
        "Pause, resume, stop, or abort a running plan.",
        "Follow the measurement in a live plot and a live table.",
        "Browse saved runs, re-plot any column against any other, and inspect the run metadata.",
    ])
    story += [P("Devices are described in a YAML file, not in code. When the real beamline PV names "
                "are known they are added to that file and the UI picks them up at the next start "
                "(see section 10). Until then the application ships with a simulated beamline so that "
                "everything in this manual can be tried on a laptop."),
              P("<b>Terminology.</b> A <i>positioner</i> is anything you can move (motor, "
                "temperature set-point). A <i>detector</i> is a value read at every scan point. A "
                "<i>monitor</i> is shown live but is not offered for recording. A <i>run</i> is one "
                "execution of a plan, from the Run button to its end, and is saved as one folder.")]

    # 2 ---------------------------------------------------------------------------------
    story += [P("2. Installation and starting the application", "h1"),
              P("2.1 Requirements", "h2")]
    story += bullets([
        "Linux (tested on Ubuntu under WSL2 with WSLg) with a conda installation.",
        "A conda environment named <font face='%s'>bluesky</font> with Python 3.11, bluesky, ophyd, "
        "pyepics, PySide6, pyqtgraph, h5py and pandas. EPICS Base 7 is installed in the same "
        "environment, which provides the <font face='%s'>softIoc</font>, <font face='%s'>caget</font> "
        "and <font face='%s'>caput</font> tools." % (MONO, MONO, MONO, MONO),
        "Network access to the beamline IOCs (Channel Access, UDP/TCP port 5064) when used at the beamline.",
    ])
    story += [P("2.2 Starting with the simulated beamline", "h2"),
              P("From the repository folder run one command. It starts a small simulated IOC and the "
                "user interface together and stops the IOC again when you close the window:"),
              C("cd ~/nsrrc-bluesky\n./start.sh"),
              P("Equivalent explicit form:"),
              C("conda activate bluesky\npython -m nsrrc_bluesky --sim-ioc"),
              P("The simulator provides two positioners (Sample X, Sample Y), a Gaussian-shaped "
                "detector centred at X = 0 and Y = 0, a second detector that rises linearly with X, "
                "and a heartbeat counter. See Appendix A for the PV names."),
              P("2.3 Starting at the beamline", "h2"),
              P("At the beamline the IOCs are already running, so the simulator flag is omitted and a "
                "beamline-specific configuration file is given instead:"),
              C("conda activate bluesky\npython -m nsrrc_bluesky --config config/<beamline>.yaml"),
              P("2.4 Command line options", "h2"),
              table(["Option", "Meaning"], [
                  ["--config PATH", "Device configuration file. Default: config/devices.yaml (the simulator set-up)."],
                  ["--sim-ioc", "Start the simulated IOC (config/sim_ioc.db) before the UI and stop it at exit. Development only."],
                  ["--log-level LEVEL", "DEBUG, INFO (default), WARNING or ERROR. Log lines go to the terminal and the Log dock."],
              ], widths=[40 * mm, CONTENT_W - 40 * mm]),
              Spacer(1, 4 * mm),
              P("2.5 What happens at start-up", "h2"),
              P("The application reads the configuration, sets the Channel Access address list, connects to "
                "every device with a time-out (5 s by default), and then opens the window. Devices that "
                "cannot be reached are listed under <i>Connection problems</i> in the Devices panel and "
                "are marked <i>disconnected</i>; the rest of the application still works. The Log dock "
                "shows <i>RunEngine ready</i> once the engine thread is up.")]

    # 3 ---------------------------------------------------------------------------------
    story += [P("3. The main window", "h1"),
              figure("01_main_window", "Figure 1. Main window after start-up (simulated beamline)."),
              P("The window has three movable panels (docks) around a central tabbed area:")]
    story += bullets([
        "<b>Devices</b> (left): positioners and live detector values. Section 4.",
        "<b>Scan</b> (right): choose what to record, which plan to run, enter metadata, and control the RunEngine. Sections 5 and 6.",
        "<b>Log</b> (bottom): a running log of what the application and the RunEngine do, including the folder each run was saved to.",
        "<b>Central tabs</b>: <i>Live plot</i>, <i>Live table</i> and <i>Saved runs</i>. Sections 7 and 8.",
    ])
    story += [P("Docks can be dragged to another edge, floated as separate windows, or closed from the "
                "small buttons in their title bar. The status bar at the bottom shows the configuration "
                "file and the data folder in use, and the current RunEngine state while a plan runs. "
                "The <i>File</i> menu offers <i>Show data folder path</i> and <i>Quit</i>.")]

    # 4 ---------------------------------------------------------------------------------
    story += [P("4. Devices panel", "h1"),
              figure("02_device_panel", "Figure 2. Devices panel with two positioners and three read-only values.",
                     width=120 * mm, crop=(0, 0, 600, 285)),
              P("4.1 Positioners", "h2"),
              P("Each positioner occupies two lines:")]
    story += bullets([
        "<b>Readback</b>: the current position with its units, updated live from the IOC.",
        "<b>Set-point box and Move</b>: type a target and press <i>Move</i>. The move runs in the background; the readback follows.",
        "<b>Stop</b>: stops a motor record immediately. For plain set-point PVs there is nothing to stop, so the button has no effect.",
        "<b>tweak</b>: the step size with <b>−</b> and <b>+</b> buttons that move by that step from the current position. The default step comes from the configuration file and can be changed in the box.",
    ])
    story += [P("4.2 Detectors and monitors", "h2"),
              P("Read-only values are listed with their live reading. Entries configured as detectors "
                "also appear as check boxes in the Scan panel; monitors (for example a ring current or a "
                "heartbeat counter) are shown here only."),
              P("4.3 Connection problems", "h2"),
              P("If a PV could not be connected at start-up a third box lists the device name and the "
                "error. Such devices show <i>disconnected</i> instead of a value and are not offered in "
                "scans. Fix the PV name or network setting (section 10) and restart the application.")]

    # 5 ---------------------------------------------------------------------------------
    story += [P("5. Running a measurement", "h1"),
              P("All measurements are started from the Scan panel. The general procedure is:")]
    story += steps([
        "Tick the <b>detectors to record</b>. Every ticked detector is read at every point; the scanned positioners are recorded automatically.",
        "Choose a <b>plan</b> from the drop-down list and fill in its parameters (sections 5.1 to 5.4).",
        "Optionally enter <b>Sample</b>, <b>User</b> and <b>Comment</b>. They are stored in the run metadata and shown in the Saved runs list.",
        "Press <b>Run</b>. The state label changes to <i>running</i>, the live plot and table fill, and the Log dock reports the scan number and, at the end, the folder where the run was saved.",
    ])
    story += [figure("03_scan_panel_1d", "Figure 3. Scan panel prepared for a 1-D scan of Sample X from −5 to 5 in 21 points.",
                     width=105 * mm, crop=(0, 0, 559, 600)),
              P("5.1 Count (time series)", "h2"),
              P("Reads the ticked detectors <i>Points</i> times, waiting <i>Delay</i> seconds between "
                "readings, without moving anything. Use it to watch stability or to collect a time "
                "series. The live plot shows the point number on the x axis."),
              P("5.2 1-D scan", "h2"),
              P("Moves one positioner from <i>Start</i> to <i>Stop</i> in <i>Points</i> equally spaced "
                "steps (absolute positions) and reads the detectors at each step. The positioner stays "
                "at the last position when the scan ends."),
              P("5.3 1-D relative scan", "h2"),
              P("Same as the 1-D scan, but <i>Start</i> and <i>Stop</i> are offsets from the position "
                "the motor has when you press Run. The parameters are taken from the 1-D scan page, so "
                "select <i>1D scan</i> first, set the values, then switch to <i>1D relative scan</i>. "
                "At the end the motor is returned to where it started."),
              P("5.4 2-D grid scan", "h2"),
              P("Scans a <i>slow</i> positioner over its range and, at each slow position, the "
                "<i>fast</i> positioner over its own range. With <i>Snake fast axis</i> ticked the fast "
                "axis alternates direction on every row, which saves travel time. <i>Relative to "
                "current positions</i> makes both ranges offsets from the present positions. "
                "The number of points is slow points × fast points."),
              figure("06_scan_panel_grid", "Figure 4. 2-D grid scan page: 9 × 9 points over Sample X and Sample Y.",
                     width=105 * mm, crop=(0, 0, 559, 600)),
              P("<b>Note.</b> The simulated positioners move instantly, so a simulated grid scan "
                "finishes within a second. Real motors take their real travel time.", "note")]

    # 6 ---------------------------------------------------------------------------------
    story += [P("6. Controlling a running measurement", "h1"),
              P("The buttons under <i>RunEngine</i> are enabled according to the engine state shown "
                "in the label beneath them."),
              table(["Button", "Available when", "Effect"], [
                  ["Run", "idle", "Builds the plan from the current panel settings and starts it."],
                  ["Pause", "running", "Asks the RunEngine to pause at the next safe point (after the current detector read). The state becomes <i>paused</i>."],
                  ["Resume", "paused", "Continues the plan. The RunEngine rewinds to the last checkpoint, so the interrupted point may be measured again and appears twice in the data."],
                  ["Stop (keep data)", "paused", "Ends the plan cleanly. The run is saved with exit status <i>success</i> and the points taken so far."],
                  ["Abort", "paused", "Ends the plan and marks the run as aborted (exit status <i>abort</i>). The data taken so far is still written to disk."],
              ], widths=[28 * mm, 28 * mm, CONTENT_W - 56 * mm]),
              Spacer(1, 4 * mm),
              figure("07_scan_panel_paused", "Figure 5. A paused time series: Resume, Stop and Abort are enabled.",
                     width=95 * mm, crop=(0, 440, 559, 600)),
              P("To stop a running scan, press <b>Pause</b> first and then <b>Stop</b> or <b>Abort</b>. "
                "Pausing does not stop a motor that is already moving to its next position; use the "
                "positioner's <b>Stop</b> button in the Devices panel for that."),
              P("Motors are left where the plan stopped. Relative scans return the motor to its "
                "starting position only when they finish normally.")]

    # 7 ---------------------------------------------------------------------------------
    story += [P("7. Live plot and live table", "h1"),
              figure("04_live_plot_1d", "Figure 6. Live plot of a 1-D scan: both detectors against the scanned motor.",
                     width=120 * mm, crop=(605, 20, 1237, 712)),
              P("The <b>Live plot</b> tab draws one curve per recorded detector as the points arrive. "
                "The <i>x axis</i> drop-down lists the scanned motors, <i>seq_num</i> (the point number) "
                "and the other recorded keys; change it at any time, also after the scan. The scan "
                "number and plan name are shown in the top right corner. The plot is cleared when the "
                "next run starts. Standard pyqtgraph mouse controls apply: drag to pan, scroll wheel to "
                "zoom, right-click for export and axis options."),
              figure("08_live_plot_grid", "Figure 7. The same view during a 9 × 9 grid scan with the point number on the x axis.",
                     width=120 * mm, crop=(605, 20, 1237, 712)),
              figure("05_live_table", "Figure 8. Live table of the 1-D scan.", width=95 * mm, crop=(0, 0, 530, 400)),
              P("The <b>Live table</b> tab lists every point with its sequence number, time stamp, and "
                "all recorded values.")]

    # 8 ---------------------------------------------------------------------------------
    story += [P("8. Saved runs", "h1"),
              figure("09_saved_runs", "Figure 9. Saved runs tab with a grid scan selected.",
                     width=120 * mm, crop=(605, 20, 1237, 712)),
              P("The <b>Saved runs</b> tab lists all runs found in the data folder, newest first, with "
                "scan number, time, plan name, sample and folder name. Select a run to re-plot it: pick "
                "any two columns of the primary table as <i>x</i> and <i>y</i>. The box underneath shows "
                "the run's start document (metadata) as JSON. The list refreshes automatically when a "
                "run finishes; press <i>Refresh</i> to pick up folders copied in from elsewhere.")]

    # 9 ---------------------------------------------------------------------------------
    story += [P("9. Data files", "h1"),
              P("Each run is written when it ends into its own folder under the configured data "
                "directory, grouped by date:"),
              C("""<data_dir>/2026-12-02/scan00007_76fa05af/
    run.h5           HDF5: every stream as datasets; start/stop documents in attributes
    primary.csv      flat table of the primary stream (scalar values only)
    start.json       run metadata: plan, motors, detectors, sample, user, comment, versions
    stop.json        exit status, number of events, reason
    documents.jsonl  every Bluesky document in order (lossless, replayable)"""),
              P("The scan number increases across sessions and the eight-character suffix is the start "
                "of the run's unique id. In <font face='%s'>run.h5</font> each data key of the "
                "<i>primary</i> stream is a one-dimensional dataset of length N (array detectors become "
                "N × … datasets), with <i>time</i> and <i>seq_num</i> alongside and the PV source and "
                "units stored as attributes." % MONO),
              P("9.1 Reading a run in Python", "h2"),
              C("""import pandas as pd, h5py, json, glob

run = sorted(glob.glob("data/*/scan*"))[-1]          # newest run folder
df = pd.read_csv(f"{run}/primary.csv")               # columns: seq_num, time, det, det2, m1, ...
with h5py.File(f"{run}/run.h5") as h5:
    meta = json.loads(h5.attrs["start"])             # same content as start.json
    det = h5["primary/det"][...]
    print(meta["plan_name"], meta.get("sample"), det.shape)"""),
              P("For machine-learning data sets the CSV files are the quickest to load in bulk; "
                "<font face='%s'>documents.jsonl</font> is the complete record if a different "
                "representation is needed later." % MONO),
              P("<b>Notes.</b> A run paused and resumed may contain a repeated point (Bluesky rewinds to "
                "the last checkpoint); <i>seq_num</i> stays monotonic so the duplicate is visible. "
                "Files are written when the run ends, so a crash during a run loses that run's buffered "
                "points. Aborted runs are written with exit status <i>abort</i>.", "note")]

    # 10 --------------------------------------------------------------------------------
    story += [P("10. Configuring devices for a real beamline", "h1"),
              P("Copy <font face='%s'>config/devices.yaml</font> to a beamline-specific file, edit it, "
                "and start the application with <font face='%s'>--config</font>. No code changes are "
                "needed for the device types listed below." % (MONO, MONO)),
              C("""beamline: BL07A                 # stored in every run and shown in the window title
epics:
  ca_addr_list: "10.1.1.255"    # CA gateway / broadcast address(es), space separated
  ca_auto_addr_list: false      # usually false behind NAT (for example WSL2)
data_dir: /data/bl07a/bluesky   # relative paths resolve against the repository root
connect_timeout: 5.0            # seconds per device at start-up

devices:
  - name: theta                 # key used in files and plots (unique, no spaces)
    label: Theta                # shown in the UI
    type: motor                 # motor | setpoint | readback
    pv: BL07A:m1                # motor record prefix, or the PV
    step: 0.01                  # tweak step
    units: deg                  # optional; the motor's own EGU is used if empty
  - name: tempsp
    type: setpoint
    pv: BL07A:T:SP              # written
    readback_pv: BL07A:T:RBV    # optional separate readback
  - name: i0
    type: readback
    pv: BL07A:scaler1.S2
  - name: ring
    type: readback
    pv: SR:Current
    kind: monitor               # shown live, not offered as a scan detector"""),
              table(["type", "EPICS object", "Role in the UI"], [
                  ["motor", "motor record (ophyd EpicsMotor)", "Positioner: readback, set-point, Move, Stop, tweak."],
                  ["setpoint", "writable PV, optional readback PV (ophyd EpicsSignal)", "Positioner; Stop has no effect."],
                  ["readback", "read-only PV (ophyd EpicsSignalRO)", "Detector check box, or monitor when kind: monitor."],
              ], widths=[22 * mm, 60 * mm, CONTENT_W - 82 * mm]),
              Spacer(1, 4 * mm),
              P("<b>Channel Access address.</b> If the application runs on a machine that cannot "
                "receive UDP broadcasts from the IOC subnet (WSL2, VPN, a different VLAN), set "
                "<font face='%s'>ca_addr_list</font> to the CA gateway or IOC host address and keep "
                "<font face='%s'>ca_auto_addr_list: false</font>. Check connectivity first from a "
                "terminal with the same setting:" % (MONO, MONO)),
              C("export EPICS_CA_ADDR_LIST=10.1.1.255 EPICS_CA_AUTO_ADDR_LIST=NO\ncaget BL07A:m1.RBV"),
              P("Scalers, area detectors and an energy (monochromator) positioner are planned device "
                "types; see <font face='%s'>docs/ROADMAP.md</font>." % MONO)]

    # 11 --------------------------------------------------------------------------------
    story += [P("11. Troubleshooting", "h1"),
              table(["Symptom", "Cause and fix"], [
                  ["A device shows <i>disconnected</i>; the log says it could not connect within the time-out.",
                   "IOC not running, wrong PV name, or wrong CA address. Test with caget using the same EPICS_CA_ADDR_LIST. For the simulator, start with --sim-ioc."],
                  ["Nothing happens after Run; the state stays idle.",
                   "Check the Log dock for an error building the plan (for example no detector ticked or a disconnected motor selected)."],
                  ["Pause, Resume or Stop seem stuck.",
                   "Resume, Stop and Abort are accepted only while the state is <i>paused</i>. Wait for the current point to finish. If the engine is wedged, close and reopen the application; the scan counter is kept."],
                  ["Live plot stays empty while the table fills.",
                   "The chosen x-axis key is not in this stream. Pick another entry in the x-axis list."],
                  ["Beamline PVs unreachable from WSL2.",
                   "WSL2 sits behind NAT and does not receive broadcasts. Set ca_addr_list to the gateway or IOC address and ca_auto_addr_list to false."],
                  ["The window does not appear on WSL2.",
                   "WSLg must be active (WAYLAND_DISPLAY or DISPLAY set). As a fallback start with QT_QPA_PLATFORM=xcb."],
                  ["'Virtual circuit disconnect' is printed when closing.",
                   "Harmless: the simulated IOC was stopped while the UI was still connected."],
                  ["Simulator will not start; 'softIoc' not found.",
                   "Activate the conda environment bluesky first, or use ./start.sh which does so."],
              ], widths=[60 * mm, CONTENT_W - 60 * mm])]

    # Appendices ----------------------------------------------------------------------------
    story += [P("Appendix A. Simulated beamline", "h1"),
              P("The simulator is a plain EPICS soft IOC loaded from "
                "<font face='%s'>config/sim_ioc.db</font>. Its devices are defined in "
                "<font face='%s'>config/devices.yaml</font>." % (MONO, MONO)),
              table(["PV", "Record", "In the UI", "Meaning"], [
                  ["TEST:m1", "ao", "Sample X", "Positioner, mm, instant move"],
                  ["TEST:m2", "ao", "Sample Y", "Positioner, mm, instant move"],
                  ["TEST:det", "calc", "Detector", "2-D Gaussian of (X, Y), peak 100 at the origin, plus noise"],
                  ["TEST:det2", "calc", "Detector 2", "5·X + 50 plus noise"],
                  ["TEST:counter", "calc", "Heartbeat counter", "Monitor that increments every 0.5 s"],
              ], widths=[30 * mm, 18 * mm, 36 * mm, CONTENT_W - 84 * mm]),
              Spacer(1, 4 * mm),
              P("To run the simulator on its own (for example to use caget/caput while the UI runs "
                "without --sim-ioc), start it in a second terminal and keep its standard input open:"),
              C("conda activate bluesky\n(sleep 36000 | scripts/run_sim_ioc.sh &)"),
              P("Appendix B. Further documentation", "h1"),
              table(["File", "Content"], [
                  ["README.md", "Overview and quick start."],
                  ["docs/DEVICES.md", "Full device configuration reference."],
                  ["docs/DATA_FORMAT.md", "Exact layout of run.h5, primary.csv and the JSON files."],
                  ["docs/TROUBLESHOOTING.md", "Extended troubleshooting table."],
                  ["docs/ARCHITECTURE.md, docs/DEVELOPMENT.md", "For developers: threads, components, tests, how to add devices and plans."],
                  ["docs/ROADMAP.md", "Open items, including the information still needed from the beamline."],
                  ["CHANGELOG.md", "Version history."],
              ], widths=[60 * mm, CONTENT_W - 60 * mm]),
              Spacer(1, 4 * mm),
              P("This manual is generated by <font face='%s'>scripts/build_manual.py</font>; the "
                "screenshots come from <font face='%s'>scripts/make_manual_screenshots.py</font>, which "
                "drives the real application against the simulator." % (MONO, MONO))]

    doc = Manual(str(OUT), pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
                 topMargin=MARGIN, bottomMargin=MARGIN,
                 title="NSRRC Bluesky UI — User Manual", author=AUTHOR, subject=f"Version {__version__}")
    doc.multiBuild(story, onFirstPage=on_page, onLaterPages=on_page)
    for f in IMG.glob("_*_crop.png"):
        f.unlink()
    print("wrote", OUT)


if __name__ == "__main__":
    build()
