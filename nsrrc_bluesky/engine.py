"""RunEngine worker: owns a RunEngine in its own thread and relays documents to Qt."""
from __future__ import annotations

import logging
import queue
import threading
import traceback
from pathlib import Path

from bluesky import RunEngine
from bluesky.utils import DuringTask, PersistentDict, RunEngineInterrupted
from PySide6.QtCore import QObject, Signal

log = logging.getLogger(__name__)


class EngineWorker(QObject):
    """Owns the RunEngine. Commands arrive via a queue; results leave as Qt signals.

    The QObject itself stays in the GUI thread (so its signals are queued to the GUI
    event loop no matter which thread emits them); ``run()`` executes on a plain
    Python thread started by :func:`start_engine_thread`.
    """

    document = Signal(str, dict)          # (name, doc) for every Bluesky document
    state_changed = Signal(str)           # idle | running | paused
    plan_finished = Signal(list, str)     # (run uids, error message or "")
    message = Signal(str)                 # human-readable log lines

    def __init__(self, data_dir: Path, beamline: str, extra_callbacks=()):
        super().__init__()
        self._data_dir = Path(data_dir)
        self._beamline = beamline
        self._extra_callbacks = list(extra_callbacks)
        self._cmds: queue.Queue = queue.Queue()
        self._re: RunEngine | None = None
        self._ready = threading.Event()

    # ---- called from the GUI thread ----------------------------------------
    def submit(self, plan, description: str = "plan"):
        self._cmds.put(("plan", plan, description))

    def request_pause(self, defer=False):
        if self._re is not None and self._re.state == "running":
            self._re.request_pause(defer=defer)   # thread-safe by design

    def resume(self):
        self._cmds.put(("resume", None, None))

    def abort(self):
        self._cmds.put(("abort", None, None))

    def stop(self):
        self._cmds.put(("stop", None, None))

    def halt(self):
        self._cmds.put(("halt", None, None))

    def shutdown(self):
        self._cmds.put(("quit", None, None))

    @property
    def state(self) -> str:
        return self._re.state if self._re is not None else "idle"

    def wait_ready(self, timeout=10.0) -> bool:
        return self._ready.wait(timeout)

    # ---- runs inside the worker thread --------------------------------------
    def run(self):
        self._data_dir.mkdir(parents=True, exist_ok=True)
        md = PersistentDict(str(self._data_dir / ".re_metadata"))
        md.setdefault("beamline", self._beamline)
        # No SIGINT handler (not the main thread); plain blocking DuringTask so the
        # worker never pumps Qt events.
        self._re = RunEngine(md, context_managers=[], during_task=DuringTask())
        self._re.subscribe(lambda name, doc: self.document.emit(name, dict(doc)))
        for cb in self._extra_callbacks:
            self._re.subscribe(cb)
        self._re.state_hook = lambda new, old: self.state_changed.emit(new)
        self._ready.set()
        self.message.emit("RunEngine ready")

        while True:
            cmd, payload, desc = self._cmds.get()
            if cmd == "quit":
                break
            if cmd == "plan":
                self._run_plan(payload, desc)
            elif cmd in ("resume", "abort", "stop", "halt"):
                self._control(cmd)
            else:
                log.warning("unknown command %s", cmd)
        self.message.emit("RunEngine worker stopped")

    def _run_plan(self, plan, desc):
        if self._re.state != "idle":
            self.message.emit(f"Cannot start {desc}: RunEngine is {self._re.state}")
            return
        self.message.emit(f"Starting {desc}")
        self._execute(lambda: self._re(plan))

    def _control(self, cmd):
        if self._re.state != "paused":
            self.message.emit(f"'{cmd}' ignored: RunEngine is {self._re.state}, not paused")
            return
        self.message.emit(f"RunEngine {cmd}")
        self._execute(getattr(self._re, cmd))

    def _execute(self, fn):
        try:
            uids = list(fn() or [])
            if self._re.state == "paused":
                self.message.emit("RunEngine paused. Resume, Stop (keep data) or Abort.")
                return
            self.plan_finished.emit(uids, "")
        except RunEngineInterrupted:
            # paused: RE(plan) raises this when a pause request is honoured
            self.message.emit("RunEngine paused. Resume, Stop (keep data) or Abort.")
        except Exception as exc:  # noqa: BLE001
            log.error("plan failed:\n%s", traceback.format_exc())
            self.plan_finished.emit([], f"{type(exc).__name__}: {exc}")


def start_engine_thread(worker: EngineWorker) -> threading.Thread:
    thread = threading.Thread(target=worker.run, name="RunEngineWorker", daemon=True)
    thread.start()
    return thread
