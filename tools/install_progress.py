"""A small text progress bar for the player installer (standard library only).

In a console window (cmd, PowerShell, a terminal) it redraws one line:

      Loading screens [############------------------]  40%  100/250  about 2 min left

When the output is not a console (redirected to a file, a test, a log) or
live drawing is switched off, it prints a plain line every 10% instead, so
logs stay readable.  Set NZQQ_NO_PROGRESS=1 to always use the plain lines.
"""
import os
import shutil
import sys
import time


def live_ok(stream):
    """True when `stream` is an interactive console that understands a carriage return."""
    if os.environ.get("NZQQ_NO_PROGRESS") or os.environ.get("TERM") == "dumb":
        return False
    isatty = getattr(stream, "isatty", None)
    try:
        return bool(isatty and isatty())
    except (OSError, ValueError):
        return False


def _duration(seconds):
    seconds = int(seconds + 0.5)
    if seconds < 60:
        return "%d s" % max(seconds, 1)
    return "%d min" % ((seconds + 30) // 60)


class Bar:
    """Progress over `total` steps.  Call update(done, note) as work goes on and done() at the end.

    Also usable as a callback: bar(done, total, note) adjusts the total and updates.
    """

    def __init__(self, label, total, stream=None, live=None, width=30, clock=time.monotonic):
        self.label = label
        self.total = max(int(total), 0)
        self.stream = stream if stream is not None else sys.stdout
        self.live = live_ok(self.stream) if live is None else live
        self.width = width
        self.clock = clock
        self.start = clock()
        self.n = 0
        self.note = ""
        self._last_line_step = 0   # plain mode: last 10% step printed
        self._last_draw = None     # live mode: (percent, time) of last redraw
        self._drawn_len = 0
        self._closed = False

    # --- public API ---------------------------------------------------
    def update(self, n, note=None):
        if self._closed:
            return
        self.n = max(0, min(int(n), self.total)) if self.total else max(0, int(n))
        if note is not None:
            self.note = note
        if self.live:
            self._redraw()
        else:
            self._line()

    def advance(self, k=1, note=None):
        self.update(self.n + k, note)

    def __call__(self, n, total=None, note=None):
        if total is not None:
            self.total = max(int(total), 0)
        self.update(n, note)

    def done(self):
        """Finish the bar: a live bar is drawn full and the line ended."""
        if self._closed:
            return
        self._closed = True
        if self.live and self._drawn_len:
            self.n = self.total
            self.note = ""
            self._redraw(force=True)
            self._write("\n")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if exc[0] is None:
            self.done()
        else:  # keep the partial bar on screen, but end its line so the error is readable
            self._closed = True
            if self.live and self._drawn_len:
                self._write("\n")
        return False

    # --- drawing ------------------------------------------------------
    def percent(self):
        return int(self.n * 100 / self.total) if self.total else 100

    def eta(self):
        """Rough time left, or '' while there is too little to go on."""
        elapsed = self.clock() - self.start
        if not self.total or self.n <= 0 or self.n >= self.total or elapsed < 3:
            return ""
        if self.n * 20 < self.total:  # under 5%: a guess would jump around
            return ""
        return "about %s left" % _duration(elapsed * (self.total - self.n) / self.n)

    def text(self):
        filled = self.width * self.n // self.total if self.total else self.width
        bar = "#" * filled + "-" * (self.width - filled)
        parts = ["  %s [%s] %3d%%" % (self.label, bar, self.percent())]
        if self.total:
            parts.append("%d/%d" % (self.n, self.total))
        for extra in (self.eta(), self.note):
            if extra:
                parts.append(extra)
        return "  ".join(parts)

    def _redraw(self, force=False):
        now = self.clock()
        pct = self.percent()
        if not force and self._last_draw is not None:
            last_pct, last_t = self._last_draw
            if pct == last_pct and now - last_t < 0.25:
                return
        self._last_draw = (pct, now)
        line = self.text()
        cols = shutil.get_terminal_size((80, 24)).columns
        line = line[: max(cols - 1, 20)]  # a wrapped line cannot be redrawn with \r
        pad = " " * max(self._drawn_len - len(line), 0)
        self._write("\r" + line + pad)
        self._drawn_len = len(line)

    def _line(self):
        step = self.percent() // 10 * 10
        if step <= self._last_line_step:
            return
        self._last_line_step = step
        msg = "  %s: %d%%" % (self.label, self.percent())
        if self.total:
            msg += " (%d/%d)" % (self.n, self.total)
        if self.note:
            msg += " - " + self.note
        self._write(msg + "\n")

    def _write(self, s):
        try:
            self.stream.write(s)
            self.stream.flush()
        except (OSError, ValueError, UnicodeEncodeError):
            pass  # progress is decoration; never fail the install for it
