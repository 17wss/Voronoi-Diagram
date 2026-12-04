import ctypes
import os
import sys
from typing import List, Optional

_DLL = None
_DLL_LOAD_ATTEMPTED = False


def _find_dll_path() -> Optional[str]:
    candidates = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(os.path.join(meipass, "lib", "voronoi_core.dll"))
        candidates.append(os.path.join(meipass, "voronoi_core.dll"))
    here = os.path.dirname(os.path.abspath(__file__))
    candidates.append(os.path.join(here, "voronoi_core.dll"))
    for p in candidates:
        if os.path.isfile(p):
            return p
    return None


def _get_dll():
    global _DLL, _DLL_LOAD_ATTEMPTED
    if _DLL_LOAD_ATTEMPTED:
        return _DLL
    _DLL_LOAD_ATTEMPTED = True
    dll_path = _find_dll_path()
    if not dll_path:
        return None
    try:
        lib = ctypes.CDLL(dll_path)
        lib.compute_voronoi_c.argtypes = [
            ctypes.POINTER(ctypes.c_double),
            ctypes.c_int,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.POINTER(ctypes.POINTER(ctypes.c_double)),
            ctypes.POINTER(ctypes.c_int),
        ]
        lib.compute_voronoi_c.restype = ctypes.c_int
        lib.free_voronoi_buffer.argtypes = [ctypes.POINTER(ctypes.c_double)]
        lib.free_voronoi_buffer.restype = None
        _DLL = lib
    except OSError:
        _DLL = None
    return _DLL


def is_cpp_available() -> bool:
    return _get_dll() is not None


def compute_voronoi_cpp(points, xmin: float = 0.0, ymin: float = 0.0, xmax: float = 600.0, ymax: float = 600.0):
    from .voronoi import Edge

    lib = _get_dll()
    if lib is None:
        return None

    n = len(points)
    if n <= 1:
        return []

    arr = (ctypes.c_double * (2 * n))()
    for i, p in enumerate(points):
        arr[2 * i] = p.x
        arr[2 * i + 1] = p.y

    out_ptr = ctypes.POINTER(ctypes.c_double)()
    out_cnt = ctypes.c_int(0)

    rc = lib.compute_voronoi_c(
        arr, n,
        float(xmin), float(ymin), float(xmax), float(ymax),
        ctypes.byref(out_ptr), ctypes.byref(out_cnt)
    )
    if rc != 0:
        return None

    try:
        m = out_cnt.value
        edges: List[Edge] = []
        for i in range(m):
            base = 4 * i
            edges.append(Edge(out_ptr[base], out_ptr[base + 1], out_ptr[base + 2], out_ptr[base + 3]))
        return edges
    finally:
        if out_ptr:
            lib.free_voronoi_buffer(out_ptr)
