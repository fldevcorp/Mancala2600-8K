"""Headless Atari 2600 harness (adapted from P.E.G.S.): runs the ROM so tests can press buttons,
read RAM and look at the picture. Models only what this game uses: F8 cartridge, RAM, RIOT timer
and ports, WSYNC, VSYNC, fire buttons."""
import bisect
import re
from pathlib import Path
from py65.devices.mpu6502 import MPU

ROOT = Path(__file__).resolve().parent.parent

# TIA registers the picture model follows
VBLANK, NUSIZ0, NUSIZ1, COLUP0, COLUP1, COLUPF, CTRLPF, PF1 = 1, 4, 5, 6, 7, 8, 0x0A, 0x0E
RESP0, RESP1, RESBL, GRP0, GRP1, ENABL = 0x10, 0x11, 0x14, 0x1B, 0x1C, 0x1F
HMP0, HMP1, HMBL, HMOVE, HMCLR = 0x20, 0x21, 0x24, 0x2A, 0x2B
AUDV0 = 0x19

# screen layout, in scanlines from the first visible line. Row 0 is the top row of pits.
XS = (36, 52, 68, 84, 100, 116)         # left edge of each column
ROW_APART = 65
MARK_LINE, PEBBLE_LINE, DIGIT_LINE, CURSOR_LINE = 36, 42, 73, 87
STORE_LINE = {13: (8, 16), 6: (163, 96)}        # store -> (first line, left pixel)

FONT = ('75557', '26227', '71747', '71717', '55711', '74717', '74757', '71111', '75757', '75717')
DOTS = (2, 0, 5, 0, 2)
PILES = {0: 0, 0b00011000: 1, 0b11000011: 2, 0b11011011: 3}


def glyph(d):
    return [int(c) for c in FONT[d]]


# 5 rows of 8 bits -> what a pit's number reads as
NUMBERS = {tuple([0] * 5): None, tuple(r << 2 for r in DOTS): 'dots'}
NUMBERS.update({tuple(r << 2 for r in glyph(n)): n for n in range(1, 10)})
NUMBERS.update({tuple(a << 5 | b << 1 for a, b in zip(glyph(n // 10), glyph(n % 10))): n
                for n in range(10, 73)})
STORES = {tuple(a << 5 | b << 1 for a, b in zip(glyph(n // 10), glyph(n % 10))): n for n in range(73)}


class VCS:
    def __init__(self, rom=ROOT / 'bin' / 'mancala.bin', sym=ROOT / 'bin' / 'mancala.sym', bank=1):
        self.rom = Path(rom).read_bytes()
        self.sym = {m[1]: int(m[2], 16) for m in
                    re.finditer(r'^(\S+)\s+([0-9a-f]{4})', Path(sym).read_text(), re.M)}
        self.ram, self.bank = bytearray(128), bank
        self.buttons, self.hard_left, self.hard_right = set(), False, False
        self.paddle = [None, None]      # scanlines each paddle takes to charge; None = not plugged in
        self.released = None            # cycle the paddle capacitors were let go
        self.timer = (0, 0, 1)          # value, start cycle, interval
        self.lines, self.frame_start, self.vsync = [], None, False
        self.stack_low = 0xFF           # lowest RAM address a subroutine call has used
        self.slack, self.waited = 255, -1   # fewest timer ticks (64 cycles) left after game logic
        self.wsync = False
        self.tia, self.written = {}, []         # register values; writes of the instruction running
        self.pos = {'p0': 0, 'p1': 0, 'bl': 0}
        self.log, self.start_regs, self.picture = [], ({}, {}), None
        self.mpu = MPU(memory=self)
        self.mpu.pc = self[0xFFFC] | self[0xFFFD] << 8

    def __getitem__(self, a):
        a &= 0x1FFF
        if a & 0x1000:
            off = a & 0xFFF
            if off in (0xFF8, 0xFF9):
                self.bank = off - 0xFF8
            return self.rom[self.bank * 4096 + off]
        if a & 0x80:
            return self._io(a) if a & 0x200 else self.ram[a & 0x7F]
        return self._input(a & 0x0F)

    def _input(self, reg):
        if reg in (0x08, 0x09):         # INPT0/1, the two paddles of the left port
            lines = self.paddle[reg - 8]
            charged = (lines is not None and self.released is not None
                       and self.mpu.processorCycles - self.released >= lines * 76)
            return 0x80 if charged else 0
        if reg == 0x0C:                 # INPT4, fire button of joystick 1
            return 0 if 'fire' in self.buttons else 0x80
        if reg == 0x0D:                 # INPT5, joystick 2
            return 0 if 'p2fire' in self.buttons else 0x80
        return 0

    def __setitem__(self, a, v):
        a &= 0x1FFF
        if a & 0x1000:
            off = a & 0xFFF
            if off in (0xFF8, 0xFF9):
                self.bank = off - 0xFF8
        elif a & 0x80:
            if not a & 0x200:
                self.ram[a & 0x7F] = v
            elif a & 0x14 == 0x14:      # TIM1T, TIM8T, TIM64T, T1024T
                self.timer = (v, self.mpu.processorCycles, (1, 8, 64, 1024)[a & 3])
        elif a & 0x3F == 0x02:          # WSYNC: the CPU stops until the line ends (see run)
            self.wsync = True
        elif a & 0x3F != 0x00:
            if a & 0x3F == VBLANK:      # bit 7 holds the paddle capacitors empty
                if v & 0x80:
                    self.released = None
                elif self.released is None:
                    self.released = self.mpu.processorCycles
            self.written.append((a & 0x3F, v))
        else:                           # VSYNC: a new frame starts on the rising edge
            on = bool(v & 2)
            if on and not self.vsync:
                now = self.mpu.processorCycles
                if self.frame_start is not None:
                    self.lines.append(round((now - self.frame_start) / 76))
                self.frame_start = now
                self.sync_line, self.next_sync = getattr(self, 'next_sync', 0), now // 76
                self.picture = (self.start_regs, self.log)
                self.log, self.start_regs = [], (dict(self.tia), dict(self.pos))
            self.vsync = on

    def _io(self, a):
        r = a & 0x07
        if a & 0x04:                    # INTIM
            v, start, step = self.timer
            t = self.mpu.processorCycles - start
            ticks = (t + step - 1) // step      # the real timer first counts down right after the write
            return v - ticks if ticks <= v else (0xFF - (t - v * step - 1)) & 0xFF
        if r == 0:                      # SWCHA, both joysticks, active low
            bits = {'up': 0x10, 'down': 0x20, 'right': 0x80, 'left': 0x40, 'p2right': 0x08, 'p2left': 0x04,
                    'pfire0': 0x80, 'pfire1': 0x40}     # paddle buttons share the wires
            down = 0
            for k, m in bits.items():
                if k in self.buttons:
                    down |= m
            return 0xFF & ~down
        if r == 2:                      # SWCHB, console switches
            v = 0x0B | (0x40 if self.hard_left else 0) | (0x80 if self.hard_right else 0)
            return v & ~(('reset' in self.buttons) | ('select' in self.buttons) << 1)
        return 0

    def run(self, frames=1):
        target = len(self.lines) + frames
        for _ in range(frames * 40000):
            if (self.mpu.pc, self.bank) == (self.sym.get('WaitOS'), 1) and self.waited != len(self.lines):
                self.waited, left = len(self.lines), self._io(0x284)
                self.slack = min(self.slack, left if left < 128 else 0)
            op = self[self.mpu.pc]
            if self.mpu.instruct[op].__name__ == 'inst_not_implemented':
                raise RuntimeError(f'unsupported opcode {op:02x} at {self.mpu.pc:04x}')
            self.mpu.step()
            if op == 0x20 and self.mpu.sp >= 0x80:      # JSR
                self.stack_low = min(self.stack_low, self.mpu.sp + 1)
            if self.written:
                self._apply_writes()
            if self.wsync:
                self.wsync = False
                self.mpu.processorCycles += -self.mpu.processorCycles % 76
            if len(self.lines) >= target:
                return
        raise RuntimeError('ROM stopped producing frames')

    def peek(self, name, i=0):
        return self.ram[(self.sym[name] + i) & 0x7F]

    def poke(self, name, value, i=0):
        self.ram[(self.sym[name] + i) & 0x7F] = value

    def hold(self, *buttons):
        self.buttons = set(buttons)

    def release(self):
        self.buttons = set()

    def press(self, *buttons):
        self.hold(*buttons)
        self.run(3)
        self.release()
        self.run(3)

    # ---- picture model: what the TV would show, built from the video chip writes

    def _apply_writes(self):
        clock = self.mpu.processorCycles * 3            # a write lands as its instruction ends
        pixel = clock % 228 - 68
        for reg, v in self.written:
            if reg == RESP0:
                self.pos['p0'] = max(3, pixel + 5)
            elif reg == RESP1:
                self.pos['p1'] = max(3, pixel + 5)
            elif reg == RESBL:
                self.pos['bl'] = max(2, pixel + 4)
            elif reg == HMOVE:
                for name, hm in (('p0', HMP0), ('p1', HMP1), ('bl', HMBL)):
                    nibble = self.tia.get(hm, 0) >> 4
                    self.pos[name] = (self.pos[name] - (nibble - 16 if nibble > 7 else nibble)) % 160
                self.log.append((clock, 'bl', self.pos['bl']))
            elif reg == HMCLR:
                self.tia[HMP0] = self.tia[HMP1] = self.tia[HMBL] = 0
            else:
                self.tia[reg] = v
                self.log.append((clock, reg, v))
        self.written = []

    def _scan(self):
        """The last complete frame as visible lines of 160 pixels: None, or (what, color) with
        what in 'p0', 'p1', 'bl', 'pf'. The ball may move during a frame; the sprites may not."""
        (regs, positions), log = self.picture
        top = next(c for c, r, v in log if r == VBLANK and not v & 2) // 228
        history = {}
        for clock, reg, v in log:
            history.setdefault(reg, ([], []))
            history[reg][0].append(clock)
            history[reg][1].append(v)

        def at(reg, clock, default=None):
            clocks, values = history.get(reg, ((), ()))
            i = bisect.bisect_right(clocks, clock)
            return values[i - 1] if i else regs.get(reg, 0) if default is None else default

        screen = []
        for line in range(192):
            row = []
            for x in range(160):
                c = (top + line) * 228 + 68 + x
                pixel = None
                for name, grp, color, nusiz in (('p0', GRP0, COLUP0, NUSIZ0), ('p1', GRP1, COLUP1, NUSIZ1)):
                    d = x - self.pos[name]
                    if 0 <= d < 40 and d % 16 < 8 and at(nusiz, c) & 7 == 3 and at(grp, c) & 0x80 >> d % 16:
                        pixel = (name, at(color, c))
                if pixel is None and at(ENABL, c) & 2:
                    ball = at('bl', c, positions.get('bl', 0))
                    if 0 <= x - ball < 1 << (at(CTRLPF, c) >> 4 & 3):
                        pixel = ('bl', at(COLUPF, c))
                if pixel is None:
                    half = x - 16 if x < 80 else x - 96
                    if 0 <= half < 32 and at(PF1, c) & 0x80 >> half // 4:
                        pixel = ('pf', at(COLUPF, c))
                row.append(pixel)
            screen.append(row)
        return screen

    def picture_line(self):
        """Scanline, counted from the start of vertical sync, where the picture begins."""
        _, log = self.picture
        on = next(c for c, r, v in log if r == VBLANK and not v & 2)
        return on // 228 - self.sync_line

    def screen(self):
        if getattr(self, '_cached', None) != len(self.lines):
            self._cached, self._screen = len(self.lines), self._scan()
        return self._screen

    def register(self, reg):
        return self.tia.get(reg, 0)

    # ---- what this game shows

    def _sprite_bits(self, line, column):
        """(8 bits, hues) of one column on one scanline, sprites only."""
        bits, hues = 0, set()
        for k in range(8):
            pixel = self.screen()[line][XS[column] + k]
            if pixel and pixel[0] in ('p0', 'p1'):
                bits |= 0x80 >> k
                hues.add(pixel[1] & 0xF0)
        return bits, hues

    def pit(self, i):
        """(pebbles, number, hue) of board pit i. number: int, 'dots' (empty) or None (blank)."""
        row, column = (0, 12 - i) if i > 6 else (1, i)
        base = row * ROW_APART
        pebbles, hues = 0, set()
        for level in range(4):
            shapes = set()
            for k in range(4):
                bits, h = self._sprite_bits(base + PEBBLE_LINE + level * 5 + k, column)
                shapes.add(bits)
                hues |= h
            assert len(shapes) == 1, ('pebble row not even', i, level, shapes)
            pebbles += PILES[shapes.pop()]
        rows = []
        for r in range(5):
            first, h = self._sprite_bits(base + DIGIT_LINE + 2 * r, column)
            second, _ = self._sprite_bits(base + DIGIT_LINE + 2 * r + 1, column)
            assert first == second, ('digit scanline pairs differ', i, r)
            rows.append(first)
            hues |= h
        assert len(hues) <= 1, ('two hues in one pit', i, hues)
        return pebbles, NUMBERS[tuple(rows)], next(iter(hues), None)

    def store(self, i):
        """(number, color) of store 6 or 13, (None, None) when blank."""
        top, left = STORE_LINE[i]
        rows, colors = [], set()
        for r in range(5):
            line = self.screen()[top + r * 4 + 1]
            bits = 0
            for b in range(8):
                pixels = line[left + b * 4:left + b * 4 + 4]
                lit = [p for p in pixels if p and p[0] == 'pf']
                assert len(lit) in (0, 4), ('store block cut', i, r, b, pixels)
                if lit:
                    bits |= 0x80 >> b
                    colors |= {p[1] for p in lit}
            rows.append(bits)
        if not any(rows):
            return None, None
        return STORES[tuple(rows)], colors.pop()

    def _balls(self, first, count, width, inset):
        found = []
        for row in range(2):
            for i in range(count):
                line = self.screen()[row * ROW_APART + first + i]
                xs = [x for x, p in enumerate(line) if p and p[0] == 'bl']
                if xs:
                    assert len(xs) == width and xs[0] - inset in XS, ('ball not on a column', row, xs)
                    column = XS.index(xs[0] - inset)
                    found.append((12 - column if row == 0 else column, line[xs[0]][1]))
        pits = {p for p, _ in found}
        assert len(pits) <= 1, ('more than one bar', found)
        return found[0] if found else None

    def cursor(self):
        """The pit the cursor bar is under, or None."""
        bar = self._balls(CURSOR_LINE, 3, 8, 0)
        return None if bar is None else bar[0]

    def marker(self):
        """(pit, color) of the landing square, or None."""
        return self._balls(MARK_LINE, 4, 4, 2)
