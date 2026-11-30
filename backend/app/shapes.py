CANVAS_SIZE = 200
COLOR_COUNT = 16
MAX_TEXT_LENGTH = 12

GLYPH_WIDTH = 3
GLYPH_HEIGHT = 5
GLYPH_ADVANCE = GLYPH_WIDTH + 1

Offsets = list[tuple[int, int]]


def bitmap_offsets(rows: list[str]) -> Offsets:
    return [(dx, dy) for dy, row in enumerate(rows) for dx, cell in enumerate(row) if cell == "#"]


SHAPES: dict[str, Offsets] = {
    "heart": bitmap_offsets([
        ".##.##.",
        "#######",
        "#######",
        ".#####.",
        "..###..",
        "...#...",
    ]),
    "star": bitmap_offsets([
        "...#...",
        "...#...",
        "#######",
        ".#####.",
        "..###..",
        ".##.##.",
        ".#...#.",
    ]),
    "smile": bitmap_offsets([
        ".#####.",
        "#.....#",
        "#.#.#.#",
        "#.....#",
        "#.###.#",
        "#.....#",
        ".#####.",
    ]),
    "block": [(dx, dy) for dy in range(5) for dx in range(5)],
    # 가로줄을 먼저, 세로줄을 나중에 그린다
    "cross": [(step, 4) for step in range(9)] + [(4, step) for step in range(9) if step != 4],
}

# 글자당 15비트: 위에서 아래로 5행, 행마다 왼쪽에서 오른쪽으로 3칸
GLYPHS = {
    "A": "010101111101101", "B": "110101110101110", "C": "011100100100011",
    "D": "110101101101110", "E": "111100110100111", "F": "111100110100100",
    "G": "011100101101011", "H": "101101111101101", "I": "111010010010111",
    "J": "001001001101010", "K": "101101110101101", "L": "100100100100111",
    "M": "101111111101101", "N": "110101101101101", "O": "010101101101010",
    "P": "110101110100100", "Q": "010101101110011", "R": "110101110101101",
    "S": "011100010001110", "T": "111010010010010", "U": "101101101101111",
    "V": "101101101101010", "W": "101101111111101", "X": "101101010101101",
    "Y": "101101010010010", "Z": "111001010100111",
    "0": "111101101101111", "1": "010110010010111", "2": "110001010100111",
    "3": "110001010001110", "4": "101101111001001", "5": "111100110001110",
    "6": "011100111101111", "7": "111001010010010", "8": "111101111101111",
    "9": "111101111001110", " ": "000000000000000",
}


def text_offsets(text: str) -> Offsets:
    # 글자 단위로 그린다: 첫 글자의 모든 행을 끝낸 뒤 다음 글자로 넘어간다
    return [
        (char_idx * GLYPH_ADVANCE + bit_idx % GLYPH_WIDTH, bit_idx // GLYPH_WIDTH)
        for char_idx, char in enumerate(text)
        for bit_idx, bit in enumerate(GLYPHS[char])
        if bit == "1"
    ]


def stamp_pixels(shape: str, origin_x: int, origin_y: int, text: str | None = None) -> Offsets:
    """캔버스 안에 들어오는 픽셀 좌표를 그리는 순서대로 돌려준다."""
    offsets = text_offsets(text or "") if shape == "text" else SHAPES[shape]
    return [
        (origin_x + dx, origin_y + dy)
        for dx, dy in offsets
        if 0 <= origin_x + dx < CANVAS_SIZE and 0 <= origin_y + dy < CANVAS_SIZE
    ]


if __name__ == "__main__":
    assert all(len(bits) == GLYPH_WIDTH * GLYPH_HEIGHT and set(bits) <= {"0", "1"} for bits in GLYPHS.values())
    assert len(SHAPES["cross"]) == 17 and len(set(SHAPES["cross"])) == 17
    assert text_offsets("I") == [(0, 0), (1, 0), (2, 0), (1, 1), (1, 2), (1, 3), (0, 4), (1, 4), (2, 4)]
    assert text_offsets(" L")[0] == (4, 0)
    assert stamp_pixels("block", 198, 198) == [(198, 198), (199, 198), (198, 199), (199, 199)]
    assert stamp_pixels("block", -10, -10) == []
    print("ok")
