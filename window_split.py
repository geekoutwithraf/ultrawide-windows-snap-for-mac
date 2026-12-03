"""Auto-split a column: drop a window into the bottom half of a column and the full-height window already
showing there shrinks to the top half, so neither covers the other. Works alongside Rectangle.
Windows sent to the top never shrink anything.

It also handles the drop itself: drag a window down to the bottom of a landscape screen (the Dock strip counts) and
it takes the bottom half of the left, middle or right column, whichever the pointer is in. Rectangle's own bottom
snap areas are switched off for landscape screens so the two don't fight.

Install with ./install.sh, remove with ./uninstall.sh. Needs pyobjc and Accessibility permission.

Only windows snapped to a bottom-half spot trigger it, and only the frontmost window in that column is resized.
Portrait screens are left alone.
"""
import time

import ApplicationServices as AX
import Quartz
from AppKit import (NSApplication, NSBackingStoreBuffered, NSColor, NSScreen, NSWindow,
                    NSWindowCollectionBehaviorCanJoinAllSpaces, NSWindowCollectionBehaviorIgnoresCycle)
from Foundation import NSDate, NSRunLoop

TICK = 0.15     # seconds between checks
DRAG_TICK = 0.03    # same, while the mouse button is down
BOTTOM = 240    # height of the snap area, in points up from the bottom of the screen (the Dock strip always counts)
SNAP = 12       # how close (points) a window must be to a half-height spot to count as snapped
COLUMN = 40     # how closely the window underneath must line up with the column
OPTS = Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements


def windows() -> list:
    """Normal app windows, front to back: (id, pid, app, (x, y, w, h)) in top-left coordinates."""
    out = []
    for w in Quartz.CGWindowListCopyWindowInfo(OPTS, Quartz.kCGNullWindowID) or []:
        b = w["kCGWindowBounds"]
        if w.get("kCGWindowLayer") != 0 or w.get("kCGWindowAlpha", 1) < 0.05 or b["Width"] < 200 or b["Height"] < 150:
            continue
        if w.get("kCGWindowOwnerName") == "SiriNCService":   # invisible system helper
            continue
        out.append((w["kCGWindowNumber"], w["kCGWindowOwnerPID"], w.get("kCGWindowOwnerName"),
                    (b["X"], b["Y"], b["Width"], b["Height"])))
    return out


def areas() -> list:
    """Usable area (no menu bar or Dock) of each landscape screen, top-left coordinates."""
    screens = NSScreen.screens()
    if not screens:
        return []
    top = screens[0].frame().size.height
    out = []
    for s in screens:
        v = s.visibleFrame()
        if v.size.width > v.size.height:
            out.append((v.origin.x, top - v.origin.y - v.size.height, v.size.width, v.size.height))
    return out


def in_bottom_half(r: tuple, area: tuple) -> bool:
    """True if r is snapped to the bottom half of the screen's height."""
    x, y, w, h = r
    ax, ay, aw, ah = area
    return (ax - SNAP <= x and x + w <= ax + aw + SNAP and abs(h - ah / 2) <= SNAP and w <= aw * 0.9
            and abs(y + h - (ay + ah)) <= SNAP)


def ax_value(el, name):
    err, v = AX.AXUIElementCopyAttributeValue(el, name, None)
    return v if err == 0 else None


def set_frame(pid: int, old: tuple, new: tuple) -> bool:
    """Find the app's window that sits at `old` and move it to `new`."""
    app = AX.AXUIElementCreateApplication(pid)
    AX.AXUIElementSetMessagingTimeout(app, 1.0)
    for win in ax_value(app, "AXWindows") or []:
        p, s = ax_value(win, "AXPosition"), ax_value(win, "AXSize")
        if p is None or s is None:
            continue
        _, p = AX.AXValueGetValue(p, AX.kAXValueCGPointType, None)
        _, s = AX.AXValueGetValue(s, AX.kAXValueCGSizeType, None)
        if max(abs(p.x - old[0]), abs(p.y - old[1]), abs(s.width - old[2]), abs(s.height - old[3])) > 4:
            continue
        pos = AX.AXValueCreate(AX.kAXValueCGPointType, Quartz.CGPointMake(new[0], new[1]))
        size = AX.AXValueCreate(AX.kAXValueCGSizeType, Quartz.CGSizeMake(new[2], new[3]))
        AX.AXUIElementSetAttributeValue(win, "AXSize", size)
        AX.AXUIElementSetAttributeValue(win, "AXPosition", pos)
        return AX.AXUIElementSetAttributeValue(win, "AXSize", size) == 0
    return False


def split(dropped: tuple, wins: list) -> None:
    did, _, dapp, d = dropped
    for area in areas():
        if not in_bottom_half(d, area):
            continue
        _, ay, _, ah = area
        for wid, pid, app, r in wins:                       # front to back
            if wid == did or abs(r[0] - d[0]) > COLUMN or abs(r[2] - d[2]) > COLUMN:
                continue                                    # not in this column
            if abs(r[1] - ay) > COLUMN or abs(r[3] - ah) > COLUMN:
                return                                      # column is already split: nothing to do
            h = ah - d[3]
            ok = set_frame(pid, r, (d[0], ay, d[2], h))
            print(time.strftime("%H:%M:%S"), f"{dapp} -> bottom half; {app} -> top half: {'ok' if ok else 'FAILED'}", flush=True)
            return


def bottom_cell(x: float, y: float):
    """Bottom-half spot of the column the pointer is in, if it is at the bottom of a landscape screen."""
    top = NSScreen.screens()[0].frame().size.height
    for s in NSScreen.screens():
        f, v = s.frame(), s.visibleFrame()
        fy = top - f.origin.y - f.size.height           # top-left coordinates
        if f.size.width <= f.size.height or not (f.origin.x <= x < f.origin.x + f.size.width and fy <= y <= fy + f.size.height):
            continue
        ax, ay, aw, ah = v.origin.x, top - v.origin.y - v.size.height, v.size.width, v.size.height
        if y < min(ay + ah, fy + f.size.height - BOTTOM):
            return None
        col = min(2, max(0, int((x - ax) / (aw / 3))))
        left, right = round(ax + aw * col / 3), round(ax + aw * (col + 1) / 3)
        h = int(ah / 2)
        return (left, ay + ah - h, right - left, h)
    return None


class Preview:
    """Shaded box showing where the window will land."""
    def __init__(self):
        w = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(((0, 0), (10, 10)), 0, NSBackingStoreBuffered, False)
        w.setOpaque_(False)
        w.setBackgroundColor_(NSColor.colorWithSRGBRed_green_blue_alpha_(0.0, 0.6, 0.9, 0.35))
        w.setHasShadow_(False)
        w.setIgnoresMouseEvents_(True)
        w.setLevel_(3)
        w.setCollectionBehavior_(NSWindowCollectionBehaviorCanJoinAllSpaces | NSWindowCollectionBehaviorIgnoresCycle)
        w.setReleasedWhenClosed_(False)
        self.w, self.cell = w, None

    def show(self, cell):
        if cell == self.cell:
            return
        self.cell = cell
        if cell is None:
            self.w.orderOut_(None)
            return
        top = NSScreen.screens()[0].frame().size.height
        x, y, w, h = cell
        self.w.setFrame_display_(((x, top - y - h), (w, h)), True)
        self.w.orderFrontRegardless()


def pointer() -> tuple:
    p = Quartz.CGEventGetLocation(Quartz.CGEventCreate(None))
    return p.x, p.y


def mouse_down() -> bool:
    return Quartz.CGEventSourceButtonState(Quartz.kCGEventSourceStateCombinedSessionState, Quartz.kCGMouseButtonLeft)


def wait(sec: float) -> None:
    NSRunLoop.currentRunLoop().runUntilDate_(NSDate.dateWithTimeIntervalSinceNow_(sec))


def follow_drag(preview: Preview) -> None:
    """Runs while the mouse button is down. If a window is being dragged by its top, preview and do bottom drops."""
    last = {w[0]: w[3] for w in windows()}
    dragged = None
    while mouse_down():
        wait(DRAG_TICK)
        x, y = pointer()
        if dragged is None:
            now = windows()
            for wid, _, _, r in now:
                o = last.get(wid)       # moved without changing size, with the pointer on its top strip = a drag
                if o and o[:2] != r[:2] and o[2:] == r[2:] and r[0] <= x <= r[0] + r[2] and -20 <= y - r[1] <= 100:
                    dragged = wid
                    break
            last = {w[0]: w[3] for w in now}
        if dragged is not None:
            preview.show(bottom_cell(x, y))
    cell = bottom_cell(*pointer()) if dragged is not None else None
    preview.show(None)
    if cell is None:
        return
    wait(0.12)                          # let the app finish its own move
    for wid, pid, app, r in windows():
        if wid == dragged:
            ok = set_frame(pid, r, cell)
            print(time.strftime("%H:%M:%S"), f"{app} dropped at the bottom: {'ok' if ok else 'FAILED'}", flush=True)


def main() -> None:
    NSApplication.sharedApplication().setActivationPolicy_(1)   # background helper: no Dock icon
    if not AX.AXIsProcessTrustedWithOptions({AX.kAXTrustedCheckOptionPrompt: True}):    # asks the first time
        print("No Accessibility permission: windows can't be resized", flush=True)
    seen = {w[0]: w[3] for w in windows()}      # last settled position of each window
    preview = Preview()
    pending = {}                                # moved windows, waiting to hold still
    while True:
        wait(TICK)
        if mouse_down():
            follow_drag(preview)
            continue
        wins = windows()
        seen = {w[0]: seen.get(w[0], w[3]) for w in wins}   # new windows start as "not moved"
        for w in wins:
            wid, r = w[0], w[3]
            if r == seen[wid]:
                pending.pop(wid, None)
            elif pending.get(wid) != r:
                pending[wid] = r                # moved: act once it has held still for a tick
            else:
                pending.pop(wid)
                seen[wid] = r
                split(w, wins)
                break                           # positions changed; re-read before handling another


if __name__ == "__main__":
    main()
