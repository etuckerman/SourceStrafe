"""SourceStrafe overlay for CS:S (Windows).

External, read-only practice overlay:
  - reads your speed by OCR from a small screen region (your speedometer),
  - reads your own raw mouse and keyboard input (Raw Input, passive, no hooks),
  - draws a click-through, always-on-top window.

It never opens, reads or writes the game process, never injects anything,
and never sends input. Run CS:S in windowed or borderless windowed mode
(-windowed -noborder), or the overlay and the screen capture won't work.

Hotkeys: F8 show/hide overlay, F10 quit.
"""
import asyncio, collections, ctypes, ctypes.wintypes as wt, json, math, os, re, statistics, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
CFG_PATH = os.path.join(HERE, "config.json")
DEFAULT_CFG = {
    "sens": 0.56,            # in-game sensitivity
    "m_yaw": 0.022,
    "tickrate": 66.6667,
    "nulls": True,           # newest of A/D wins, like your null-bind config
    "speed_region": {"dx": 0, "dy": 80, "w": 180, "h": 44},   # speedometer box, relative to screen centre (px)
    "overlay": {"dy": 140, "w": 420, "h": 150},               # overlay box below the crosshair (px)
    "min_speed": 250,
}

def load_cfg():
    cfg = json.loads(json.dumps(DEFAULT_CFG))
    if os.path.exists(CFG_PATH):
        with open(CFG_PATH, encoding="utf-8") as f:
            user = json.load(f)
        for k, v in user.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    else:
        with open(CFG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    return cfg

CFG = load_cfg()
now = time.perf_counter

# ---------------------------------------------------------------- shared state
class State:
    def __init__(self):
        self.lock = threading.Lock()
        self.keys = {"A": False, "D": False}
        self.last_strafe = None
        self.mouse = collections.deque(maxlen=4000)      # (t, dx)
        self.speed = None; self.speed_t = 0.0; self.ocr_text = ""
        self.visible = True; self.quit = False
        # switch timing
        self.last_up = {}; self.last_pressed = None; self.pending_overlap = None
        self.gaps = collections.deque(maxlen=200)          # (t, ms) +dead / -overlap
        # mouse reversal / key sync timing
        self.mdir = 0; self.mlast = 0.0; self.mcand = 0; self.mcand_t = 0.0; self.mcand_sum = 0
        self.pend_rev = None; self.last_press = {"A": None, "D": None}
        self.offsets = collections.deque(maxlen=200)       # (t, ms) - early / + late
        # rolling per-tick-ish samples
        self.samples = collections.deque(maxlen=3000)      # (t, ratio, synced)
S = State()

def side_now():
    a, d = S.keys["A"], S.keys["D"]
    if a and d:
        return (-1 if S.last_strafe == "A" else 1) if CFG["nulls"] else 0
    return (1 if d else 0) - (1 if a else 0)

def on_key(name, down, t):
    with S.lock:
        if down and S.keys[name]:
            return  # auto-repeat
        S.keys[name] = down
        other = "D" if name == "A" else "A"
        if down:
            S.last_strafe = name
            if S.keys[other]:
                S.pending_overlap = (other, name, t)
            elif S.last_pressed == other and other in S.last_up and t - S.last_up[other] < 0.4:
                S.gaps.append((t, (t - S.last_up[other]) * 1000))
            S.last_pressed = name
            r = S.pend_rev
            if r and r["key"] == name and t - r["t_start"] <= 0.12:
                S.offsets.append((t, sync_offset(t, r) * 1000)); S.pend_rev = None
                S.last_press[name] = (t, True)
            else:
                S.last_press[name] = (t, False)
        else:
            S.last_up[name] = t
            p = S.pending_overlap
            if p and p[0] == name:
                S.gaps.append((t, -(t - p[2]) * 1000)); S.pending_overlap = None
            elif p and p[1] == name:
                S.pending_overlap = None

def sync_offset(tp, r):
    if tp < r["t_stop"]: return tp - r["t_stop"]
    if tp > r["t_start"]: return tp - r["t_start"]
    return 0.0

def on_mouse(dx, t):
    if dx == 0: return
    with S.lock:
        S.mouse.append((t, dx))
        s = 1 if dx > 0 else -1
        if s == S.mdir:
            S.mlast = t; S.mcand = 0; return
        if S.mcand != s:
            S.mcand = s; S.mcand_t = t; S.mcand_sum = 0
        S.mcand_sum += abs(dx)
        if S.mcand_sum >= 4:
            t_stop, t_start, old = S.mlast, S.mcand_t, S.mdir
            S.mdir = s; S.mlast = t; S.mcand = 0
            if old != 0 and t_start - t_stop < 0.3 and (S.speed or 0) >= CFG["min_speed"]:
                key = "D" if s > 0 else "A"
                r = {"t_stop": t_stop, "t_start": t_start, "key": key}
                p = S.last_press[key]
                if p and not p[1] and p[0] >= t_stop - 0.12:
                    S.last_press[key] = (p[0], True)
                    S.offsets.append((t, sync_offset(p[0], r) * 1000))
                else:
                    S.pend_rev = r

# ---------------------------------------------------------------- raw input (passive)
user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
WM_INPUT = 0x00FF; RIDEV_INPUTSINK = 0x00000100; RID_INPUT = 0x10000003
RIM_TYPEMOUSE = 0; RIM_TYPEKEYBOARD = 1; RI_KEY_BREAK = 1
VK = {0x41: "A", 0x44: "D"}; VK_F8 = 0x77; VK_F10 = 0x79
LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)

class RAWINPUTDEVICE(ctypes.Structure):
    _fields_ = [("usUsagePage", wt.USHORT), ("usUsage", wt.USHORT), ("dwFlags", wt.DWORD), ("hwndTarget", wt.HWND)]
class RAWINPUTHEADER(ctypes.Structure):
    _fields_ = [("dwType", wt.DWORD), ("dwSize", wt.DWORD), ("hDevice", wt.HANDLE), ("wParam", wt.WPARAM)]
class RAWMOUSE(ctypes.Structure):
    _fields_ = [("usFlags", wt.USHORT), ("_pad", wt.USHORT), ("usButtonFlags", wt.USHORT), ("usButtonData", wt.USHORT),
                ("ulRawButtons", wt.ULONG), ("lLastX", wt.LONG), ("lLastY", wt.LONG), ("ulExtraInformation", wt.ULONG)]
class RAWKEYBOARD(ctypes.Structure):
    _fields_ = [("MakeCode", wt.USHORT), ("Flags", wt.USHORT), ("Reserved", wt.USHORT), ("VKey", wt.USHORT),
                ("Message", wt.UINT), ("ExtraInformation", wt.ULONG)]
class _RIU(ctypes.Union):
    _fields_ = [("mouse", RAWMOUSE), ("keyboard", RAWKEYBOARD)]
class RAWINPUT(ctypes.Structure):
    _fields_ = [("header", RAWINPUTHEADER), ("data", _RIU)]
class WNDCLASSW(ctypes.Structure):
    _fields_ = [("style", wt.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON), ("hCursor", wt.HANDLE), ("hbrBackground", wt.HBRUSH),
                ("lpszMenuName", wt.LPCWSTR), ("lpszClassName", wt.LPCWSTR)]

user32.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]; user32.DefWindowProcW.restype = LRESULT
user32.GetRawInputData.argtypes = [wt.HANDLE, wt.UINT, ctypes.c_void_p, ctypes.POINTER(wt.UINT), wt.UINT]
user32.GetRawInputData.restype = wt.UINT
user32.CreateWindowExW.restype = wt.HWND
user32.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                   ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID]

def _wndproc(hwnd, msg, wparam, lparam):
    if msg == WM_INPUT:
        t = now()
        size = wt.UINT(0)
        user32.GetRawInputData(lparam, RID_INPUT, None, ctypes.byref(size), ctypes.sizeof(RAWINPUTHEADER))
        buf = ctypes.create_string_buffer(size.value)
        if user32.GetRawInputData(lparam, RID_INPUT, buf, ctypes.byref(size), ctypes.sizeof(RAWINPUTHEADER)) == size.value:
            ri = ctypes.cast(buf, ctypes.POINTER(RAWINPUT)).contents
            if ri.header.dwType == RIM_TYPEMOUSE:
                if not (ri.data.mouse.usFlags & 1):          # relative movement only
                    on_mouse(ri.data.mouse.lLastX, t)
            elif ri.header.dwType == RIM_TYPEKEYBOARD:
                kb = ri.data.keyboard; down = not (kb.Flags & RI_KEY_BREAK)
                if kb.VKey in VK:
                    on_key(VK[kb.VKey], down, t)
                elif kb.VKey == VK_F8 and down:
                    S.visible = not S.visible
                elif kb.VKey == VK_F10 and down:
                    S.quit = True
    return user32.DefWindowProcW(hwnd, msg, wparam, lparam)
_WNDPROC_REF = WNDPROC(_wndproc)

def raw_input_thread():
    hinst = kernel32.GetModuleHandleW(None)
    wc = WNDCLASSW(); wc.lpfnWndProc = _WNDPROC_REF; wc.hInstance = hinst; wc.lpszClassName = "SourceStrafeRawInput"
    user32.RegisterClassW(ctypes.byref(wc))
    hwnd = user32.CreateWindowExW(0, wc.lpszClassName, "SourceStrafeRawInput", 0, 0, 0, 0, 0, None, None, hinst, None)
    devs = (RAWINPUTDEVICE * 2)(RAWINPUTDEVICE(0x01, 0x02, RIDEV_INPUTSINK, hwnd),   # mouse
                                RAWINPUTDEVICE(0x01, 0x06, RIDEV_INPUTSINK, hwnd))   # keyboard
    if not user32.RegisterRawInputDevices(devs, 2, ctypes.sizeof(RAWINPUTDEVICE)):
        print("RegisterRawInputDevices failed:", ctypes.get_last_error()); S.quit = True; return
    msg = wt.MSG()
    while not S.quit and user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        user32.TranslateMessage(ctypes.byref(msg)); user32.DispatchMessageW(ctypes.byref(msg))

# ---------------------------------------------------------------- speed OCR (screen capture only)
def ocr_thread(calibrate=False):
    import mss
    from PIL import Image, ImageOps
    from winsdk.windows.media.ocr import OcrEngine
    from winsdk.windows.graphics.imaging import SoftwareBitmap, BitmapPixelFormat
    from winsdk.windows.storage.streams import DataWriter
    engine = OcrEngine.try_create_from_user_profile_languages()
    if engine is None:
        print("Windows OCR is not available for your display language. Add English in Windows language settings."); S.quit = True; return
    loop = asyncio.new_event_loop()
    num = re.compile(r"\d{1,4}")
    with mss.mss() as sct:
        mon = sct.monitors[1]
        r = CFG["speed_region"]
        box = {"left": int(mon["left"] + mon["width"] / 2 + r["dx"] - r["w"] / 2),
               "top": int(mon["top"] + mon["height"] / 2 + r["dy"] - r["h"] / 2), "width": int(r["w"]), "height": int(r["h"])}
        last_dbg = 0
        while not S.quit:
            t0 = now()
            shot = sct.grab(box)
            img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
            g = ImageOps.grayscale(img).resize((img.width * 3, img.height * 3), Image.LANCZOS)
            g = g.point(lambda p: 0 if p > 150 else 255)                     # light HUD text -> black on white
            rgba = g.convert("RGBA")
            data = bytearray(rgba.tobytes("raw", "BGRA"))
            w_ = DataWriter(); w_.write_bytes(data)
            bmp = SoftwareBitmap.create_copy_from_buffer(w_.detach_buffer(), BitmapPixelFormat.BGRA8, rgba.width, rgba.height)
            text = loop.run_until_complete(engine.recognize_async(bmp)).text
            clean = text.replace(" ", "")
            fixed = text.replace("O", "0").replace("o", "0")          # keep spaces so "00:41.2 2210" stays two numbers
            mv = (re.search(r"vel\s*:?\s*(\d{1,4})", fixed, re.I)              # cl_showpos "vel: 1234.56"
                  or re.search(r"(?<![\d.:])(\d{1,4})(?:\.\d+)?\s*u\s*/?\s*s", fixed, re.I)   # "1234 u/s"
                  or re.search(r"(?:speed|spd)\D{0,3}(\d{1,4})", fixed, re.I))       # "Speed: 1234"
            m = mv or num.search(fixed)
            with S.lock:
                S.ocr_text = text
                if m:
                    S.speed = int(m.group(1) if mv else m.group()); S.speed_t = now()
            if calibrate and now() - last_dbg > 1.0:
                img.save(os.path.join(HERE, "speed_region.png")); g.save(os.path.join(HERE, "speed_region_ocr.png"))
                print(f"OCR read: {text!r} -> speed {S.speed}"); last_dbg = now()
            time.sleep(max(0.0, 0.05 - (now() - t0)))

# ---------------------------------------------------------------- maths
def window_deg(v):
    # Half-width of the gain window at speed v (150 aa, 66.67 tick): asin(30/v).
    return math.degrees(math.asin(min(1.0, 30.0 / max(v, 30.0))))

def optimal_turn_deg_s(v):
    # At 150 aa the gain window is centred on your velocity; holding it means turning at atan(30/v) per tick.
    return math.degrees(math.atan(30.0 / max(v, 1.0))) * CFG["tickrate"]

def mouse_rate_deg_s(t, window=0.015):
    k = CFG["sens"] * CFG["m_yaw"]
    s = 0
    for tm, dx in reversed(S.mouse):
        if t - tm > window: break
        s += dx
    return -s * k / window   # positive = turning left (matches A)

# ---------------------------------------------------------------- overlay window
def run_overlay():
    import tkinter as tk
    try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception: pass
    root = tk.Tk(); root.overrideredirect(True); root.attributes("-topmost", True)
    KEY = "#010101"; root.config(bg=KEY); root.attributes("-transparentcolor", KEY)
    ow, oh = CFG["overlay"]["w"], CFG["overlay"]["h"]
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{ow}x{oh}+{int(sw/2-ow/2)}+{int(sh/2+CFG['overlay']['dy'])}")
    cv = tk.Canvas(root, width=ow, height=oh, bg=KEY, highlightthickness=0); cv.pack()
    root.update_idletasks()
    hwnd = user32.GetParent(root.winfo_id())
    GWL_EXSTYLE = -20
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, user32.GetWindowLongW(hwnd, GWL_EXSTYLE) | 0x80000 | 0x20 | 0x80 | 0x08000000)
    ema = {"r": 1.0}
    GREEN, ORANGE, RED, WHITE, DIM = "#3ecf8e", "#f5b041", "#ef5b5b", "#eef1f3", "#8d969e"

    def draw():
        if S.quit:
            root.destroy(); return
        cv.delete("all")
        if not S.visible:
            root.after(50, draw); return
        t = now()
        with S.lock:
            v = S.speed if (S.speed and t - S.speed_t < 0.5) else None
            side = side_now(); rate = mouse_rate_deg_s(t)
            gaps = [g for tg, g in S.gaps if t - tg < 15]; offs = [o for to, o in S.offsets if t - to < 15]
            last_gap = S.gaps[-1] if S.gaps else None; last_off = S.offsets[-1] if S.offsets else None
        # angle gauge. At 150 aa every tick that gains speed leaves your velocity exactly on the window edge,
        # so this tick's angle = 1 - (turn this tick / window). Same gauge as the browser trainer.
        bx, by, bw, bh = 20, 18, ow - 40, 18
        cv.create_rectangle(bx, by, bx + bw, by + bh, outline="#2e343a", fill="#000000")
        cv.create_rectangle(bx + bw / 3, by, bx + 2 * bw / 3, by + bh, outline="", fill="#163a2b")   # gain window
        cv.create_line(bx + bw / 2, by - 4, bx + bw / 2, by + bh + 4, fill=WHITE, width=2)
        label, col = "", DIM
        if v and v >= CFG["min_speed"] and side != 0:
            turn_tick = rate / CFG["tickrate"] * (-side)          # degrees turned this tick towards the key side
            ratio = turn_tick / window_deg(v)
            ema["r"] = ema["r"] * 0.5 + ratio * 0.5
            rr = ema["r"]; ang = 1.0 - rr                          # + lagging (too slow), - ahead (too fast)
            eff = 0.0 if rr <= 0 else 1 - (1 - rr) ** 2
            with S.lock: S.samples.append((t, rr, rr > 0))
            x = bx + bw * max(0.0, min(1.0, 0.5 + ang / 6))
            col = GREEN if abs(ang) < 1 else (ORANGE if ang > 0 else RED)
            cv.create_rectangle(x - 4, by - 2, x + 4, by + bh + 2, outline="", fill=col)
            if rr <= 0: label = "DESYNC / not turning: no gain"
            elif abs(ang) < 0.35: label = f"On angle  {eff*100:.0f}%"
            elif abs(ang) < 1: label = f"In window  {eff*100:.0f}%"
            else: label = "Turn faster (no gain)" if ang > 0 else "Turn slower (losing speed)"
        cv.create_text(ow / 2, by + bh + 14, text=label or (f"{v} u/s" if v else "no speed read (check config / --calibrate)"), fill=col if label else DIM, font=("Segoe UI", 11, "bold"))
        # timing row
        y2 = by + bh + 44
        if last_gap and t - last_gap[0] < 3:
            g = last_gap[1]; c = RED if g > 1 else ORANGE if g < -1 else GREEN
            cv.create_text(ow * 0.27, y2, text=f"switch {g:+.0f} ms", fill=c, font=("Segoe UI", 12, "bold"))
        if last_off and t - last_off[0] < 3:
            o = last_off[1]; c = GREEN if abs(o) <= 7.5 else ORANGE
            cv.create_text(ow * 0.73, y2, text=f"key vs turn {o:+.0f} ms", fill=c, font=("Segoe UI", 12, "bold"))
        # rolling 15 s summary
        with S.lock:
            samp = [s for s in S.samples if t - s[0] < 15]
        if samp:
            inwin = 100 * sum(1 for s in samp if 0 < s[1] < 2) / len(samp)
            med = 100 * statistics.median(s[1] for s in samp)
            parts = [f"in window {inwin:.0f}%", f"turn {med:.0f}% of optimal"]
            if gaps: parts.append(f"dead air {100*sum(1 for g in gaps if g > 1)/len(gaps):.0f}%")
            if offs: parts.append(f"key/turn {statistics.median(offs):+.0f} ms")
            cv.create_text(ow / 2, y2 + 30, text="last 15 s:  " + "   ".join(parts), fill=DIM, font=("Segoe UI", 10))
        if v: cv.create_text(ow - 8, oh - 10, text=f"{v} u/s", fill=DIM, font=("Segoe UI", 9), anchor="e")
        root.after(16, draw)
    draw(); root.mainloop()

def main():
    if sys.platform != "win32":
        print("This overlay runs on Windows only."); return
    calibrate = "--calibrate" in sys.argv
    threading.Thread(target=raw_input_thread, daemon=True).start()
    threading.Thread(target=ocr_thread, args=(calibrate,), daemon=True).start()
    print("SourceStrafe overlay running. F8 show/hide, F10 quit." + (" Calibrating: see speed_region.png" if calibrate else ""))
    run_overlay()

if __name__ == "__main__":
    main()
