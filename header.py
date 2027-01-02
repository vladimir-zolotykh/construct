#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# PYTHON_ARGCOMPLETE_OK
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Iterator, Self
from itertools import chain
import struct

PointType = tuple[float, float]
PolyType = list[PointType]
PolysType = list[PolyType]
POLYS: PolysType = [
    [(1.0, 2.5), (3.5, 4.0), (2.5, 1.5)],
    [(7.0, 1.2), (5.1, 3.0), (0.5, 7.5), (0.8, 9.0)],
    [(3.4, 6.3), (1.2, 0.5), (4.6, 9.2)],
]


class Field(ABC):
    def __init__(self, offset: int = 0):
        self.offset = offset

    @property
    @abstractmethod
    def fldsize(self):
        pass

    @property
    def _slice(self) -> slice:
        return slice(self.offset, self.offset + self.fldsize)


class FieldFmt(Field):
    def __init__(self, fmt: str, offset: int = 0):
        super().__init__(offset)
        self.fmt = fmt

    @property
    def fldsize(self):
        return struct.calcsize(self.fmt)

    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        tup = struct.unpack_from(self.fmt, instance._buf[self._slice])
        return tup[0] if len(tup) == 1 else tup

    def __set__(self, instance, val):
        instance._buf[self._slice] = struct.pack(self.fmt, val)


class FieldCls(Field):
    def __init__(self, cls: type[Buf], offset: int = 0):
        super().__init__(offset)
        self.cls = cls

    @property
    def fldsize(self):
        return self.cls._size

    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        obj = self.cls.__new__(self.cls)
        obj._buf = instance._buf[self._slice]
        return obj

    def __set__(self, instance, val):
        instance._buf[self._slice] = val._buf


class FieldMeta(type):
    def __new__(mcls, clsname, bases, clsdict):
        offset: int = 0
        for key, val in clsdict.items():
            if key[:2] == "__" and key[-2:] == "__":
                continue
            if isinstance(val, Field):
                val.offset = offset
                offset += val.fldsize
        clsdict["_size"] = offset
        return super().__new__(mcls, clsname, bases, clsdict)


class classproperty:
    def __init__(self, func):
        self.func = func

    def __get__(self, instance, owner):
        return self.func(owner)


class Buf(metaclass=FieldMeta):
    @classproperty
    def clsize(cls):
        return cls._size

    def __init__(self):
        self._buf = bytearray(self.clsize)


class Point(Buf):
    x = FieldFmt("<d")
    y = FieldFmt("<d")

    def __init__(self, x: float, y: float):
        super().__init__()
        self.x = x
        self.y = y

    def __eq__(self, other) -> bool:
        if isinstance(other, type(self)):
            return self.x == other.x and self.y == other.y
        else:
            return NotImplemented

    def __repr__(self):
        return f"{type(self).__name__}({repr(self.x)}, {repr(self.y)})"


class Bbox(Buf):
    p1 = FieldCls(Point)
    p2 = FieldCls(Point)

    def __init__(self, p1: Point, p2: Point):
        super().__init__()
        self.p1 = p1
        self.p2 = p2

    def __eq__(self, other) -> bool:
        if isinstance(other, type(self)):
            return self.p1 == other.p1 and self.p2 == other.p2
        else:
            return NotImplemented

    def __repr__(self) -> str:
        return f"{type(self).__name__}({repr(self.p1)}, {repr(self.p2)})"


class Header(Buf):
    code = FieldFmt("<i")
    bbox = FieldCls(Bbox)
    npolys = FieldFmt("<i")

    def __init__(self, code: int, bbox: Bbox, npolys: int):
        super().__init__()
        self.code = code
        self.bbox = bbox
        self.npolys = npolys

    @classmethod
    def default(cls) -> Self:
        return Header(0x1234, get_bbox(POLYS), len(POLYS))


def get_bbox(polys: PolysType = POLYS) -> tuple[PointType, PointType]:
    return Bbox(
        Point(min(x for x, _ in chain(*polys)), min(y for _, y in chain(*polys))),
        Point(max(x for x, _ in chain(*polys)), max(y for _, y in chain(*polys))),
    )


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
    buf = bytearray(nbytes)
    npolys: int = len(polys)
    ptr: int = 0
    _slice = slice(ptr, ptr + _I.size)
    SLICES.append(repr(_slice))
    buf[_slice] = _I.pack(npolys)
    ptr += _I.size
    for poly in polys:
        npoints: int = len(poly)
        _slice = slice(ptr, ptr + _I.size)
        SLICES.append(repr(_slice))
        buf[_slice] = _I.pack(npoints)
        ptr += _I.size
        for point in poly:
            _slice = slice(ptr, ptr + _DD.size)
            SLICES.append(repr(_slice))
            buf[_slice] = _DD.pack(*point)
            ptr += _DD.size
    print(len(SLICES))
    return buf


def unpack_polys(buf: bytearray) -> PolysType:
    npolys: int = _I.unpack_from(buf[eval(SLICES.pop(0))])[0]
    polys: PolyType = []
    for _ in range(npolys):
        npoints: int = _I.unpack_from(buf[eval(SLICES.pop(0))])[0]
        poly: PolyType = []
        for _ in range(npoints):
            point: PointType = _DD.unpack_from(buf[eval(SLICES.pop(0))])
            poly.append(point)
        polys.append(poly)
    return polys


def test_pack_polys():
    buf: bytearray = pack_polys(POLYS)
    assert POLYS == unpack_polys(buf)


if __name__ == "__main__":
    # print(get_bbox())
    test_pack_polys()
