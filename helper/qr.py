"""Draws a QR code: up to 106 bytes, error correction L, versions 1 to 5. That's all the phone page's address needs."""

ROOM = (19, 34, 55, 80, 108)  # bytes of data in each version
CHECK = (7, 10, 15, 20, 26)  # and of error correction


def times(a, b):
    """Multiply in the QR code's field, GF(256)."""
    out = 0
    while b:
        if b & 1:
            out ^= a
        a = a << 1 ^ (0x11D if a & 128 else 0)
        b >>= 1
    return out


def check(data, n):
    """The Reed-Solomon bytes that let a camera read a damaged code."""
    poly, root = [1], 1
    for _ in range(n):
        poly = [a ^ times(b, root) for a, b in zip(poly + [0], [0] + poly)]
        root = times(root, 2)
    rest = list(data) + [0] * n
    for i in range(len(data)):
        first = rest[i]
        for j, p in enumerate(poly):
            rest[i + j] ^= times(p, first)
    return rest[-n:]


def draw(text):
    """Rows of "0" and "1", without the white margin."""
    data = text.encode()
    version = next(v for v, room in enumerate(ROOM) if len(data) + 2 <= room)
    bits = f"0100{len(data):08b}" + "".join(f"{b:08b}" for b in data) + "0000"
    raw = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    raw += [(0xEC, 0x11)[i % 2] for i in range(ROOM[version] - len(raw))]
    size = 21 + 4 * version
    grid = [[None] * size for _ in range(size)]

    def put(x, y, on):
        if 0 <= x < size and 0 <= y < size:
            grid[y][x] = int(on)

    for cx, cy in (3, 3), (size - 4, 3), (3, size - 4):  # the three big corners
        for dx in range(-4, 5):
            for dy in range(-4, 5):
                put(cx + dx, cy + dy, max(abs(dx), abs(dy)) not in (2, 4))
    if version:  # and the small one
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                put(size - 7 + dx, size - 7 + dy, max(abs(dx), abs(dy)) != 1)
    for i in range(8, size - 8):
        put(i, 6, i % 2 == 0)
        put(6, i, i % 2 == 0)
    form = 0b111011111000100  # level L, mask 0
    for i in range(15):
        on = form >> i & 1
        put(8, i if i < 6 else i + 1 if i < 8 else size - 15 + i, on)
        put(size - 1 - i if i < 8 else 7 if i == 8 else 14 - i, 8, on)
    put(8, size - 8, 1)

    stream = iter("".join(f"{b:08b}" for b in raw + check(raw, CHECK[version])))
    up = True
    for right in [*range(size - 1, 6, -2), 5, 3, 1]:  # two columns at a time, up then down
        for y in range(size - 1, -1, -1) if up else range(size):
            for x in (right, right - 1):
                if grid[y][x] is None:
                    grid[y][x] = int(next(stream, "0")) ^ ((x + y) % 2 == 0)
        up = not up
    return ["".join(map(str, row)) for row in grid]
