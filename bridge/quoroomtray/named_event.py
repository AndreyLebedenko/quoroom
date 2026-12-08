import ctypes
from ctypes import wintypes

WAIT_OBJECT_0 = 0x00000000
WAIT_TIMEOUT = 0x00000102
MILLISECONDS_PER_SECOND = 1000


def _kernel32():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateEventW.argtypes = [
        wintypes.LPVOID,
        wintypes.BOOL,
        wintypes.BOOL,
        wintypes.LPCWSTR,
    ]
    kernel32.CreateEventW.restype = wintypes.HANDLE
    kernel32.SetEvent.argtypes = [wintypes.HANDLE]
    kernel32.SetEvent.restype = wintypes.BOOL
    kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    return kernel32


class NamedEvent:
    def __init__(self, handle: int, kernel32):
        self._handle = handle
        self._kernel32 = kernel32

    def set(self) -> None:
        if not self._kernel32.SetEvent(self._handle):
            raise ctypes.WinError(ctypes.get_last_error())

    def wait(self, seconds: float) -> bool:
        outcome = self._kernel32.WaitForSingleObject(
            self._handle, int(seconds * MILLISECONDS_PER_SECOND)
        )
        if outcome == WAIT_OBJECT_0:
            return True
        if outcome == WAIT_TIMEOUT:
            return False
        raise ctypes.WinError(ctypes.get_last_error())

    def close(self) -> None:
        if self._handle:
            self._kernel32.CloseHandle(self._handle)
            self._handle = 0


def open_named_event(name: str) -> NamedEvent:
    kernel32 = _kernel32()
    handle = kernel32.CreateEventW(None, False, False, name)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    return NamedEvent(handle, kernel32)


def raise_named_event(name: str) -> None:
    event = open_named_event(name)
    try:
        event.set()
    finally:
        event.close()
