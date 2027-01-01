"""
Boutons des volants / boîtiers, lus en mode PARTAGÉ (Raw Input de Windows).

Pourquoi : SDL (pygame) ouvre les volants DirectInput en accès EXCLUSIF, même en arrière-plan.
Un seul programme peut l'avoir : si Apex le prend avant le jeu, le jeu perd le retour de force.
Raw Input lit les rapports HID sans rien réserver (comme SimHub ou Crew Chief) : le jeu garde tout.

Compatibilité : les boutons déjà choisis gardent leur « guid » au format SDL ; on compare
le fabricant et le modèle (VID/PID) contenus dedans, et le numéro de bouton (même ordre que DirectInput).
"""

from __future__ import annotations

import sys
import threading

HID_BUTTONS = 0x09  # page HID « Button »


def make_guid(vid: int, pid: int) -> str:
    """Identifiant au format SDL (USB, VID, PID), pour que les anciens réglages restent valables."""
    b = bytes([0x03, 0, 0, 0, vid & 0xFF, vid >> 8, 0, 0, pid & 0xFF, pid >> 8, 0, 0, 0, 0, 0, 0])
    return b.hex()


def guid_vidpid(guid: str | None) -> tuple[int, int] | None:
    """VID/PID d'un guid SDL (None si le guid n'en contient pas)."""
    try:
        b = bytes.fromhex(guid or "")
    except ValueError:
        return None
    if len(b) != 16:
        return None
    vid, pid = b[4] | b[5] << 8, b[8] | b[9] << 8
    if not vid or b[6] or b[7] or b[10] or b[11]:  # guid « nom » (CRC), pas un VID/PID
        return None
    return vid, pid


def same_device(binding_guid: str | None, dev_guid: str) -> bool:
    if binding_guid == dev_guid:
        return True
    a, b = guid_vidpid(binding_guid), guid_vidpid(dev_guid)
    return a is not None and a == b


class Device:
    """État des boutons d'un périphérique : un ensemble de boutons appuyés par numéro de rapport HID."""

    def __init__(self, guid: str, name: str, nbuttons: int, usage_min: int = 1):
        self.guid, self.name, self.nbuttons, self.usage_min = guid, name, nbuttons, usage_min
        self._by_report: dict[int, set[int]] = {}

    def update(self, report_id: int, usages) -> list[int]:
        """Nouveaux boutons d'un rapport ; renvoie ceux qui viennent d'être appuyés (index à partir de 0)."""
        now = {u - self.usage_min for u in usages if u >= self.usage_min}
        old = self._by_report.get(report_id, set())
        self._by_report[report_id] = now
        before = set().union(*(v for k, v in self._by_report.items() if k != report_id)) | old
        return sorted(now - before)

    def pressed(self) -> set[int]:
        return set().union(*self._by_report.values()) if self._by_report else set()


class Reader:
    """Lit tous les volants/manettes en arrière-plan (Windows). Ailleurs : ne fait rien."""

    def __init__(self, log=print):
        self.log = log
        self.devices: dict[int, Device] = {}
        self._edges: list[tuple[str, int]] = []
        self._lock = threading.Lock()
        self.ok = False
        self.ready = threading.Event()  # posé quand la lecture a démarré (ok) ou échoué
        if sys.platform == "win32":
            threading.Thread(target=self._run, daemon=True, name="joyin").start()

    # ------------------------------------------------------------ lecture (fil principal)
    def pressed(self) -> list[tuple[str, str, int]]:
        with self._lock:
            return [(d.guid, d.name, b) for d in self.devices.values() for b in d.pressed()]

    def is_pressed(self, guid: str, button: int) -> bool:
        with self._lock:
            return any(same_device(guid, d.guid) and button in d.pressed() for d in self.devices.values())

    def pop_edges(self) -> list[tuple[str, int]]:
        """Appuis depuis le dernier appel (même très brefs, déjà relâchés)."""
        with self._lock:
            out, self._edges = self._edges, []
        return out

    # ------------------------------------------------------------ Windows (Raw Input)
    def _run(self) -> None:
        try:
            self._win_loop()
        except Exception as e:
            self.log(f"  Lecture partagée des boutons impossible ({e!r}).")
        finally:
            self.ready.set()

    def _win_loop(self) -> None:  # pragma: no cover - Windows seulement
        import ctypes
        from ctypes import wintypes as w

        u32, k32, hid = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("kernel32"), ctypes.WinDLL("hid")
        LRESULT = ctypes.c_ssize_t
        WNDPROC = ctypes.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)

        class WNDCLASSW(ctypes.Structure):
            _fields_ = [
                ("style", w.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                ("hInstance", w.HINSTANCE), ("hIcon", w.HICON), ("hCursor", w.HANDLE), ("hbrBackground", w.HBRUSH),
                ("lpszMenuName", w.LPCWSTR), ("lpszClassName", w.LPCWSTR),
            ]  # fmt: skip

        class RAWINPUTDEVICE(ctypes.Structure):
            _fields_ = [("usUsagePage", w.USHORT), ("usUsage", w.USHORT), ("dwFlags", w.DWORD), ("hwndTarget", w.HWND)]

        class RAWINPUTHEADER(ctypes.Structure):
            _fields_ = [("dwType", w.DWORD), ("dwSize", w.DWORD), ("hDevice", w.HANDLE), ("wParam", w.WPARAM)]

        class RID_DEVICE_INFO_HID(ctypes.Structure):
            _fields_ = [
                ("dwVendorId", w.DWORD), ("dwProductId", w.DWORD), ("dwVersionNumber", w.DWORD),
                ("usUsagePage", w.USHORT), ("usUsage", w.USHORT),
            ]  # fmt: skip

        class RID_DEVICE_INFO(ctypes.Structure):
            _fields_ = [
                ("cbSize", w.DWORD),
                ("dwType", w.DWORD),
                ("hid", RID_DEVICE_INFO_HID),
                ("_pad", ctypes.c_byte * 8),
            ]  # 32 octets comme Windows

        class HIDP_CAPS(ctypes.Structure):
            _fields_ = [("Usage", w.USHORT), ("UsagePage", w.USHORT), ("InputReportByteLength", w.USHORT),
                        ("OutputReportByteLength", w.USHORT), ("FeatureReportByteLength", w.USHORT),
                        ("Reserved", w.USHORT * 17), ("NumberLinkCollectionNodes", w.USHORT),
                        ("NumberInputButtonCaps", w.USHORT), ("NumberInputValueCaps", w.USHORT),
                        ("NumberInputDataIndices", w.USHORT), ("NumberOutputButtonCaps", w.USHORT),
                        ("NumberOutputValueCaps", w.USHORT), ("NumberOutputDataIndices", w.USHORT),
                        ("NumberFeatureButtonCaps", w.USHORT), ("NumberFeatureValueCaps", w.USHORT),
                        ("NumberFeatureDataIndices", w.USHORT)]  # fmt: skip

        class HIDP_BUTTON_CAPS(ctypes.Structure):
            _fields_ = [("UsagePage", w.USHORT), ("ReportID", ctypes.c_ubyte), ("IsAlias", ctypes.c_ubyte),
                        ("BitField", w.USHORT), ("LinkCollection", w.USHORT), ("LinkUsage", w.USHORT),
                        ("LinkUsagePage", w.USHORT), ("IsRange", ctypes.c_ubyte), ("IsStringRange", ctypes.c_ubyte),
                        ("IsDesignatorRange", ctypes.c_ubyte), ("IsAbsolute", ctypes.c_ubyte), ("ReportCount", w.USHORT),
                        ("Reserved2", w.USHORT), ("Reserved", w.ULONG * 9), ("UsageMin", w.USHORT), ("UsageMax", w.USHORT),
                        ("_rest", w.USHORT * 6)]  # fmt: skip

        WM_INPUT, WM_INPUT_DEVICE_CHANGE = 0x00FF, 0x00FE
        RID_INPUT, RIDI_PREPARSEDDATA, RIDI_DEVICENAME, RIDI_DEVICEINFO = 0x10000003, 0x20000005, 0x20000007, 0x2000000B
        RIM_TYPEHID, RIDEV_INPUTSINK, RIDEV_DEVNOTIFY = 2, 0x100, 0x2000
        HIDP_OK, HidP_Input = 0x00110000, 0
        u32.DefWindowProcW.restype = LRESULT
        u32.DefWindowProcW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        u32.GetRawInputData.argtypes = [w.HANDLE, w.UINT, ctypes.c_void_p, ctypes.POINTER(w.UINT), w.UINT]
        u32.GetRawInputDeviceInfoW.argtypes = [w.HANDLE, w.UINT, ctypes.c_void_p, ctypes.POINTER(w.UINT)]
        u32.CreateWindowExW.restype = w.HWND
        u32.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                        ctypes.c_int, w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]  # fmt: skip
        u32.RegisterRawInputDevices.argtypes = [ctypes.c_void_p, w.UINT, w.UINT]
        u32.GetMessageW.argtypes = [ctypes.POINTER(w.MSG), w.HWND, w.UINT, w.UINT]
        k32.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
        k32.CloseHandle.argtypes = [w.HANDLE]
        hid.HidD_GetProductString.argtypes = [w.HANDLE, ctypes.c_void_p, w.ULONG]
        hid.HidP_GetCaps.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        hid.HidP_GetButtonCaps.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(w.USHORT), ctypes.c_void_p]
        hid.HidP_MaxUsageListLength.argtypes = [ctypes.c_int, w.USHORT, ctypes.c_void_p]
        k32.CreateFileW.restype = w.HANDLE
        k32.GetModuleHandleW.restype = w.HMODULE
        u32.RegisterClassW.restype = w.ATOM
        hid.HidP_GetUsages.argtypes = [ctypes.c_int, w.USHORT, w.USHORT, ctypes.POINTER(w.USHORT), ctypes.POINTER(w.ULONG),
                                       ctypes.c_void_p, ctypes.c_void_p, w.ULONG]  # fmt: skip
        hid.HidP_GetUsages.restype = ctypes.c_long
        prep: dict[int, tuple] = {}  # handle -> (preparsed buffer, a des n° de rapport, taille max liste)

        def info(h):
            n = w.UINT(0)
            u32.GetRawInputDeviceInfoW(h, RIDI_PREPARSEDDATA, None, ctypes.byref(n))
            buf = ctypes.create_string_buffer(n.value or 1)
            if u32.GetRawInputDeviceInfoW(h, RIDI_PREPARSEDDATA, buf, ctypes.byref(n)) in (-1, 0xFFFFFFFF):
                return None
            caps = HIDP_CAPS()
            if hid.HidP_GetCaps(buf, ctypes.byref(caps)) != HIDP_OK or not caps.NumberInputButtonCaps:
                return None
            nb = w.USHORT(caps.NumberInputButtonCaps)
            bc = (HIDP_BUTTON_CAPS * nb.value)()
            hid.HidP_GetButtonCaps(HidP_Input, bc, ctypes.byref(nb), buf)
            btn = [c for c in bc[: nb.value] if c.UsagePage == HID_BUTTONS]
            if not btn:
                return None
            lo = min(c.UsageMin for c in btn)  # UsageMin = Usage quand ce n'est pas une plage
            hi = max(c.UsageMax if c.IsRange else c.UsageMin for c in btn)
            di = RID_DEVICE_INFO(cbSize=ctypes.sizeof(RID_DEVICE_INFO))
            n = w.UINT(ctypes.sizeof(di))
            u32.GetRawInputDeviceInfoW(h, RIDI_DEVICEINFO, ctypes.byref(di), ctypes.byref(n))
            vid, pid = di.hid.dwVendorId & 0xFFFF, di.hid.dwProductId & 0xFFFF
            name = f"{vid:04X}:{pid:04X}"
            n = w.UINT(0)
            u32.GetRawInputDeviceInfoW(h, RIDI_DEVICENAME, None, ctypes.byref(n))
            path = ctypes.create_unicode_buffer(n.value + 1)
            if u32.GetRawInputDeviceInfoW(h, RIDI_DEVICENAME, path, ctypes.byref(n)) > 0:
                f = k32.CreateFileW(path.value, 0, 3, None, 3, 0, None)  # accès 0 : on ne réserve rien
                if f and f != w.HANDLE(-1).value:
                    s = ctypes.create_unicode_buffer(128)
                    if hid.HidD_GetProductString(w.HANDLE(f), s, ctypes.sizeof(s)) and s.value.strip():
                        name = s.value.strip()
                    k32.CloseHandle(w.HANDLE(f))
            maxlen = hid.HidP_MaxUsageListLength(HidP_Input, HID_BUTTONS, buf) or (hi - lo + 1)
            has_ids = any(c.ReportID for c in btn)
            return Device(make_guid(vid, pid), name, hi - lo + 1, lo), (buf, has_ids, maxlen)

        def add(h):
            r = info(h)
            if r is None:
                prep[h] = None
                return
            dev, prep[h] = r
            with self._lock:
                self.devices[h] = dev
            self.log(f"  Manette détectée : {dev.name} ({dev.nbuttons} boutons)")

        def on_input(lp):
            n = w.UINT(0)
            hs = ctypes.sizeof(RAWINPUTHEADER)
            u32.GetRawInputData(lp, RID_INPUT, None, ctypes.byref(n), hs)
            raw = ctypes.create_string_buffer(n.value)
            if u32.GetRawInputData(lp, RID_INPUT, raw, ctypes.byref(n), hs) != n.value:
                return
            hdr = RAWINPUTHEADER.from_buffer_copy(raw)
            if hdr.dwType != RIM_TYPEHID:
                return
            h = hdr.hDevice or 0
            if h not in prep:
                add(h)
            if not prep.get(h):
                return
            buf, has_ids, maxlen = prep[h]
            size, count = int.from_bytes(raw[hs : hs + 4], "little"), int.from_bytes(raw[hs + 4 : hs + 8], "little")
            data = raw.raw[hs + 8 : hs + 8 + size * count]
            for i in range(count):
                rep = data[i * size : (i + 1) * size]
                ul = (w.USHORT * maxlen)()
                ln = w.ULONG(maxlen)
                rb = ctypes.create_string_buffer(rep, len(rep))
                if hid.HidP_GetUsages(HidP_Input, HID_BUTTONS, 0, ul, ctypes.byref(ln), buf, rb, len(rep)) != HIDP_OK:
                    continue  # rapport sans boutons (n° de rapport différent)
                with self._lock:
                    dev = self.devices.get(h)
                    if dev is None:
                        return
                    for b in dev.update(rep[0] if has_ids else 0, ul[: ln.value]):
                        self._edges.append((dev.guid, b))
                    del self._edges[:-64]

        @WNDPROC
        def proc(hwnd, msg, wp, lp):
            try:
                if msg == WM_INPUT:
                    on_input(lp)
                elif msg == WM_INPUT_DEVICE_CHANGE:
                    h = lp or 0
                    if wp == 1 and h not in prep:
                        add(h)
                    elif wp == 2:
                        prep.pop(h, None)
                        with self._lock:
                            self.devices.pop(h, None)
            except Exception as e:
                self.log(f"  Boutons du volant : {e!r}")
            return u32.DefWindowProcW(hwnd, msg, wp, lp)

        self._proc = proc  # garder la fonction en vie
        hinst = k32.GetModuleHandleW(None)
        wc = WNDCLASSW(lpfnWndProc=proc, hInstance=hinst, lpszClassName="ApexRadioJoy")
        u32.RegisterClassW(ctypes.byref(wc))
        hwnd = u32.CreateWindowExW(0, "ApexRadioJoy", None, 0, 0, 0, 0, 0, w.HWND(-3), None, hinst, None)  # HWND_MESSAGE
        if not hwnd:
            raise OSError(ctypes.get_last_error(), "CreateWindowExW")
        flags = RIDEV_INPUTSINK | RIDEV_DEVNOTIFY  # en arrière-plan aussi, et branchements/débranchements
        rids = (RAWINPUTDEVICE * 3)(*(RAWINPUTDEVICE(0x01, u, flags, hwnd) for u in (0x04, 0x05, 0x08)))
        if not u32.RegisterRawInputDevices(rids, 3, ctypes.sizeof(RAWINPUTDEVICE)):
            raise OSError(ctypes.get_last_error(), "RegisterRawInputDevices")
        self.ok = True
        self.ready.set()
        msg = w.MSG()
        while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            u32.TranslateMessage(ctypes.byref(msg))
            u32.DispatchMessageW(ctypes.byref(msg))
