"""System-wide Windows global hotkey listener for Ctrl + double Spacebar."""

import logging
import os
import threading
import time
from PySide6 import QtCore

logger = logging.getLogger(__name__)


class GlobalCtrlDoubleSpaceListener(QtCore.QObject):
    """Listen globally on Windows for Ctrl + double Spacebar and emit triggered."""

    triggered = QtCore.Signal()

    def __init__(self, parent=None, interval_sec: float = 0.45):
        super().__init__(parent)
        self._interval_sec = interval_sec
        self._thread = None
        self._thread_id = None
        self._stop_event = threading.Event()
        self._hook_proc_ref = None

    def start(self):
        if os.name != "nt" or self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run_hook_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop_event.set()
        if os.name == "nt" and self._thread_id:
            try:
                import ctypes
                ctypes.windll.user32.PostThreadMessageW(self._thread_id, 0x0012, 0, 0)  # WM_QUIT
            except Exception:
                pass

    def _run_hook_loop(self):
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            self._thread_id = kernel32.GetCurrentThreadId()

            WH_KEYBOARD_LL = 13
            WM_KEYDOWN = 0x0100
            WM_SYSKEYDOWN = 0x0104
            VK_SPACE = 0x20
            VK_CONTROL = 0x11

            class KBDLLHOOKSTRUCT(ctypes.Structure):
                _fields_ = [
                    ("vkCode", wintypes.DWORD),
                    ("scanCode", wintypes.DWORD),
                    ("flags", wintypes.DWORD),
                    ("time", wintypes.DWORD),
                    ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG)),
                ]

            HOOKPROC = ctypes.WINFUNCTYPE(
                ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM
            )
            user32.CallNextHookEx.argtypes = [
                wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM
            ]
            user32.CallNextHookEx.restype = ctypes.c_ssize_t

            last_ts = [0.0]
            space_down = [False]

            def _low_level_proc(nCode, wParam, lParam):
                if nCode >= 0:
                    kb = ctypes.cast(lParam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                    if kb.vkCode == VK_SPACE:
                        if wParam in (WM_KEYDOWN, WM_SYSKEYDOWN):
                            if not space_down[0]:
                                space_down[0] = True
                                ctrl_held = bool(user32.GetAsyncKeyState(VK_CONTROL) & 0x8000)
                                if ctrl_held:
                                    now = time.monotonic()
                                    if now - last_ts[0] <= self._interval_sec:
                                        last_ts[0] = 0.0
                                        self.triggered.emit()
                                    else:
                                        last_ts[0] = now
                        else:
                            space_down[0] = False
                return user32.CallNextHookEx(None, nCode, wParam, lParam)

            self._hook_proc_ref = HOOKPROC(_low_level_proc)
            hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._hook_proc_ref, None, 0)
            if not hook:
                logger.warning("Failed to install global keyboard hook.")
                return

            msg = wintypes.MSG()
            while not self._stop_event.is_set():
                ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if ret <= 0:
                    break
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))

            user32.UnhookWindowsHookEx(hook)
        except Exception as exc:
            logger.warning("Global hotkey listener stopped: %s", exc)
