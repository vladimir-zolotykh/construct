#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# PYTHON_ARGCOMPLETE_OK
import struct
from header import PointType, PolyType, PolysType, POLYS


_I = struct.Struct("<i")
_DD = struct.Struct("<dd")


def calcsize(polys: PolysType = POLYS) -> tuple[int, list[slice]]:
    slices: list[slice] = []
    ptr: int = 0
    slices.append(slice(ptr, ptr + _I.size))
    ptr += _I.size  # <npolys>
    for poly in polys:
        slices.append(slice(ptr, ptr + _I.size))
        ptr += _I.size  # <npoints>
        for point in poly:
            slices.append(slice(ptr, ptr + _DD.size))
            ptr += _DD.size  # tuple[float, float]
    return ptr, slices


SLICES: list[slice] = []


def pack_polys(polys: PolysType = POLYS) -> bytearray:
    nbytes, slices = calcsize(polys)
    slices = iter(slices)
    buf = bytearray(nbytes)
    npolys: int = len(polys)
    ptr: int = 0
    # _slice = slice(ptr, ptr + _I.size)
    _slice = next(slices)
    SLICES.append(repr(_slice))
    buf[_slice] = _I.pack(npolys)
    ptr += _I.size
    for poly in polys:
        npoints: int = len(poly)
        # _slice = slice(ptr, ptr + _I.size)
        _slice = next(slices)
        SLICES.append(repr(_slice))
        buf[_slice] = _I.pack(npoints)
        ptr += _I.size
        for point in poly:
            # _slice = slice(ptr, ptr + _DD.size)
            _slice = next(slices)
            SLICES.append(repr(_slice))
            buf[_slice] = _DD.pack(*point)
            ptr += _DD.size
    return buf


def unpack_polys(buf: bytearray) -> PolysType:
    nbytes, slices = calcsize(POLYS)
    slices = iter(slices)
    # npolys: int = _I.unpack_from(buf[eval(SLICES.pop(0))])[0]
    npolys: int = _I.unpack_from(buf[next(slices)])[0]
    polys: PolyType = []
    for _ in range(npolys):
        # npoints: int = _I.unpack_from(buf[eval(SLICES.pop(0))])[0]
        npoints: int = _I.unpack_from(buf[next(slices)])[0]
        poly: PolyType = []
        for _ in range(npoints):
            # point: PointType = _DD.unpack_from(buf[eval(SLICES.pop(0))])
            point: PointType = _DD.unpack_from(buf[next(slices)])
            poly.append(point)
        polys.append(poly)
    return polys


def test_pack_polys():
    buf: bytearray = pack_polys(POLYS)
    assert POLYS == unpack_polys(buf)


if __name__ == "__main__":
    test_pack_polys()
