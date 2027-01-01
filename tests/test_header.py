import struct
from header import Point, Bbox, Header, POLYS, get_bbox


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
