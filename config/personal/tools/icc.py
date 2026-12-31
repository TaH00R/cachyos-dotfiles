"""Writes a colour profile: a standard screen, plus a correction for each colour."""

import struct


def fixed(value):
    return struct.pack(">i", round(value * 65536))


def xyz(*values):
    return b"XYZ \0\0\0\0" + b"".join(map(fixed, values))


def srgb(x):
    return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4


def curve():
    points = [round(srgb(i / 1023) * 65535) for i in range(1024)]
    return b"curv\0\0\0\0" + struct.pack(">I1024H", 1024, *points)


def text(value):
    data = value.encode("ascii") + b"\0"
    return b"desc\0\0\0\0" + struct.pack(">I", len(data)) + data + bytes(4 + 4 + 2 + 1 + 67)


def ramp(gamma, top):
    """What to send to the screen for each level: brighter middle tones for gamma above 1."""
    return [round(top * (i / 255) ** (1 / gamma) * 65535) for i in range(256)]


def profile(gammas, tops, name="Personal calibration"):
    """gammas and tops are for red, green and blue; 1 leaves a colour as it is."""
    correction = b"vcgt\0\0\0\0" + struct.pack(">IHHH", 0, 3, 256, 2) \
        + b"".join(struct.pack(">256H", *ramp(g, t)) for g, t in zip(gammas, tops))
    shape = curve()
    tags = [(b"desc", text(name)), (b"cprt", b"text\0\0\0\0Public domain\0"), (b"wtpt", xyz(0.9642, 1.0, 0.8249)),
            (b"rXYZ", xyz(0.43607, 0.22249, 0.01392)), (b"gXYZ", xyz(0.38515, 0.71687, 0.09708)),
            (b"bXYZ", xyz(0.14307, 0.06061, 0.7141)), (b"rTRC", shape), (b"gTRC", shape), (b"bTRC", shape), (b"vcgt", correction)]
    table, body, start = b"", b"", 128 + 4 + 12 * len(tags)
    places = {}
    for key, data in tags:
        if data not in places:
            places[data] = start + len(body)
            body += data + bytes(-len(data) % 4)
        table += key + struct.pack(">II", places[data], len(data))
    size = start + len(body)
    head = struct.pack(">I4sI4s4s4s", size, b"lcms", 0x02400000, b"mntr", b"RGB ", b"XYZ ") \
        + struct.pack(">6H", 2026, 1, 1, 0, 0, 0) + b"acsp" + bytes(28) + fixed(0.9642) + fixed(1.0) + fixed(0.8249)
    return head.ljust(128, b"\0") + struct.pack(">I", len(tags)) + table + body
