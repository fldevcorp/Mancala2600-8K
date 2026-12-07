"""Writes src/tables.asm: the pictures for every count 0-72 (73 = blank), one table per pixel row,
so the screen routine can look a count up without arithmetic."""
from pathlib import Path

DIGITS = ('75557', '26227', '71747', '71717', '55711', '74717', '74757', '71111', '75757', '75717')
DOTS = (2, 0, 5, 0, 2)
SOME = (0, 0b00011000, 0b11000011, 0b11011011)     # 0-3 pebbles in a row
COUNTS = range(73)


def two(n, r):
    return int(DIGITS[n // 10][r]) << 5 | int(DIGITS[n % 10][r]) << 1


def pebbles(n, row):
    level = 3 - row                                 # row 0 is the top of the pile
    return SOME[max(0, min(3, min(n, 12) - level * 3))]


def number(n, r):
    if n == 0:
        return DOTS[r] << 2
    return two(n, r) if n > 9 else int(DIGITS[n][r]) << 2


def table(name, values):
    lines = [name]
    for i in range(0, len(values), 12):
        lines.append('        .byte ' + ','.join(f'${v:02X}' for v in values[i:i + 12]))
    return '\n'.join(lines) + '\n'


def main():
    out = ['; made by tools/gentables.py; do not edit\n        align 256\n']
    for r in range(4):
        if r == 3:
            out.append('        align 256\n')
        out.append(table(f'PebRow{r}', [pebbles(n, r) for n in COUNTS] + [0]))
    for name, picture in (('NumRow', number), ('StoreRow', two)):
        for r in range(5):
            if r in (0, 3):
                out.append('        align 256\n')
            out.append(table(f'{name}{r}', [picture(n, r) for n in COUNTS] + [0]))
    Path(__file__).resolve().parent.parent.joinpath('src', 'tables.asm').write_text(''.join(out))


if __name__ == '__main__':
    main()
