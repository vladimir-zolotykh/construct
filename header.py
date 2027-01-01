#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# PYTHON_ARGCOMPLETE_OK
from __future__ import annotations
from typing import Self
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


class Field:
    def __init__(self, offset: int = 0):
        self.offset = offset


class FieldFmt(Field):
    def __init__(self, fmt: str, offset: int = 0):
        super().__init__(offset)
        self.fmt = fmt

    @property
    def size(self):
        return struct.calcsize(self.fmt)

    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        _slice = slice(self.offset, self.offset + self.size)
        tup = struct.unpack_from(self.fmt, instance._buf[_slice])
        return tup[0] if len(tup) == 1 else tup

    def __set__(self, instance, val):
        _slice = slice(self.offset, self.offset + self.size)
        instance._buf[_slice] = struct.pack(self.fmt, val)


class FieldCls(Field):
    def __init__(self, cls: type[Buf], offset: int = 0):
        super().__init__(offset)
        self.cls = cls

    @property
    def size(self):
        return self.cls._size

    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        _slice = slice(self.offset, self.offset + self.size)
        obj = self.cls.__new__(self.cls)
        obj._buf = instance._buf[_slice]
        return obj

    def __set__(self, instance, val):
        _slice = slice(self.offset, self.offset + self.size)
        instance._buf[_slice] = val._buf


class FieldMeta(type):
    def __new__(mcls, clsname, bases, clsdict):
        offset: int = 0
        for key, val in clsdict.items():
            if key[:2] == "__" and key[-2:] == "__":
                continue
            if isinstance(val, Field):
                val.offset = offset
                offset += val.size
        clsdict["_size"] = offset
        return super().__new__(mcls, clsname, bases, clsdict)


class Buf(metaclass=FieldMeta):
    _buf: bytes | memoryview = None

    def __init__(self, buf: bytes | memoryview):
        self._buf = buf


class Point(Buf):
    x = FieldFmt("<d")
    y = FieldFmt("<d")

    def __init__(self, x: float, y: float):
        self._buf = bytearray(self._size)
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
        self._buf = bytearray(self._size)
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
        self._buf = bytearray(self._size)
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


def test_header():
    h = Header.default()
    assert h.code == 0x1234
    assert h.bbox == get_bbox(POLYS)
    assert h.npolys == len(POLYS)
    buf = bytearray(Header._size)
    buf[0:4] = struct.pack("<i", 0x1234)
    # fmt: off
    buf[4:4+32] = get_bbox(POLYS)._buf  # noqa: E226
    buf[4+32:4+32+4] = struct.pack("<i", len(POLYS))  # noqa: E226
    # fmt: on
    assert buf == h._buf


if __name__ == "__main__":
    print(get_bbox())


def test_bbox_simple():
    assert str(get_bbox()) == "Bbox(Point(0.5, 0.5), Point(7.0, 9.2))"


def test_point_buf():
    p = Point(3.4, 6.7)
    assert str(p) == "Point(3.4, 6.7)"
    buf = bytearray(16)
    buf[0:8] = struct.pack("<d", 3.4)
    buf[8:16] = struct.pack("<d", 6.7)
    assert p._buf == buf


def test_bbox_buf():
    bb = Bbox(Point(0.5, 0.5), Point(7.0, 9.2))
    assert str(bb) == "Bbox(Point(0.5, 0.5), Point(7.0, 9.2))"
    buf = bytearray(32)
    p1 = Point(0.5, 0.5)
    buf[0:16] = p1._buf
    p2 = Point(7.0, 9.2)
    buf[16:32] = p2._buf
    assert buf == bb._buf
