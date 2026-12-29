"""Fonts, colours, panels and typed text."""

from functools import lru_cache

import pygame

from .. import paths

W, H = 640, 360

INK = (43, 36, 64)
NIGHT = (24, 20, 42)
PAPER = (244, 233, 208)
CREAM = (255, 247, 228)
GOLD = (255, 201, 92)
CORAL = (255, 130, 106)
MUTED = (166, 154, 190)
FRAME = (92, 82, 126)                       # behind portraits, so dark hair stays visible
GREEN = (140, 214, 150)
MARK = (255, 236, 120)

TEXT_SPEEDS = (28, 50, 95, 10_000)          # letters per second
SPEED_NAMES = ("Slow", "Normal", "Fast", "Instant")


@lru_cache(maxsize=None)
def font(name="body", size=16):
    file = {"body": "VT323.ttf", "title": "PixelifySans.ttf"}[name]
    return pygame.font.Font(str(paths.assets("fonts", file)), size)


@lru_cache(maxsize=1500)
def _rendered(text, color, name, size):
    # The body font is smoothed: without it, M looks like N at this size, and people read a lot here.
    return font(name, size).render(text, name == "body", color)


def text(surface, string, pos, color=CREAM, size=16, name="body", center=False, alpha=None):
    image = _rendered(string, tuple(color), name, size)
    if alpha is not None:
        image = image.copy()
        image.set_alpha(alpha)
    x, y = pos
    if center:
        x -= image.get_width() // 2
    surface.blit(image, (x, y))
    return image.get_width()


@lru_cache(maxsize=800)
def wrap(string, width, size=16, name="body"):
    """Split text into lines that fit. Never loses a word, even a very long one."""
    f = font(name, size)
    lines, line = [], ""
    for word in string.split(" "):
        trial = f"{line} {word}" if line else word
        if f.size(trial)[0] <= width:
            line = trial
            continue
        if line:
            lines.append(line)
        while f.size(word)[0] > width:
            cut = len(word)
            while cut > 1 and f.size(word[:cut])[0] > width:
                cut -= 1
            lines.append(word[:cut])
            word = word[cut:]
        line = word
    lines.append(line)
    return tuple(lines)


def paragraph(surface, string, pos, width, color=CREAM, size=16, gap=1):
    """Draw wrapped text. Returns the y just below it."""
    x, y = pos
    step = font("body", size).get_linesize() + gap
    for line in wrap(string, width, size):
        text(surface, line, (x, y), color, size)
        y += step
    return y


def panel(surface, box, fill=NIGHT, edge=CREAM, alpha=242):
    """A box with cut corners, like a library card."""
    r = pygame.Rect(box)
    layer = pygame.Surface(r.size, pygame.SRCALPHA)
    w, h = r.size
    shape = [(4, 0), (w - 5, 0), (w - 1, 4), (w - 1, h - 5), (w - 5, h - 1), (4, h - 1), (0, h - 5), (0, 4)]
    pygame.draw.polygon(layer, (*fill, alpha), shape)
    pygame.draw.polygon(layer, edge, shape, 2)
    surface.blit(layer, r.topleft)


def dim(surface, amount=140):
    veil = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    veil.fill((12, 8, 24, amount))
    surface.blit(veil, (0, 0))


def cursor(surface, x, y, t):
    """A small ribbon that points at the selected option."""
    x += int(t * 3) % 2
    pygame.draw.polygon(surface, CORAL, [(x, y + 3), (x + 8, y + 3), (x + 5, y + 7), (x + 8, y + 11), (x, y + 11)])


class Typer:
    """Text that appears letter by letter, in pages of a few lines."""

    def __init__(self, string, width, lines_per_page, speed, size=16):
        rows = wrap(string, width, size)
        self.pages = [rows[i:i + lines_per_page] for i in range(0, len(rows), lines_per_page)]
        self.page, self.shown, self.speed, self.size = 0, 0.0, speed, size

    @property
    def rows(self):
        return self.pages[self.page]

    @property
    def total(self):
        return sum(len(r) for r in self.rows)

    @property
    def page_done(self):
        return self.shown >= self.total

    @property
    def last_page(self):
        return self.page == len(self.pages) - 1

    def update(self, dt):
        """Returns True when a new letter appeared (for the voice blip)."""
        if self.page_done:
            return False
        before = int(self.shown)
        self.shown = min(self.total, self.shown + dt * self.speed)
        return int(self.shown) // 3 != before // 3

    def press(self):
        """Finish the page, go to the next one, or return True when everything was read."""
        if not self.page_done:
            self.shown = self.total
            return False
        if not self.last_page:
            self.page += 1
            self.shown = 0
            return False
        return True

    def draw(self, surface, pos, color=CREAM, jitter=0, t=0, center=False):
        left = int(self.shown)
        x, y = pos
        step = font("body", self.size).get_linesize() + 1
        for i, row in enumerate(self.rows):
            part = row[:max(0, left)]
            left -= len(row)
            if part:
                dx = ((int(t * 24) + i) % 3 - 1) * jitter
                px = x - font("body", self.size).size(row)[0] // 2 if center else x
                text(surface, part, (px + dx, y), color, self.size)
            y += step
