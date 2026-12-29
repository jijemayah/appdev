"""The window, the input, the sound and the stack of scenes."""

from functools import lru_cache

import pygame

from .. import paths, save
from ..content import Content
from . import ui

KEYS = {
    "up": (pygame.K_UP, pygame.K_w),
    "down": (pygame.K_DOWN, pygame.K_s),
    "left": (pygame.K_LEFT, pygame.K_a),
    "right": (pygame.K_RIGHT, pygame.K_d),
    "confirm": (pygame.K_z, pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER, pygame.K_e),
    "cancel": (pygame.K_x, pygame.K_BACKSPACE),
    "notebook": (pygame.K_c, pygame.K_TAB),
    "pause": (pygame.K_ESCAPE, pygame.K_p),
}


class Input:
    """What the player did this frame. Tests build these by hand."""

    def __init__(self, pressed=(), held=(), typed="", raw=()):
        self.pressed, self.held = set(pressed), set(held)
        self.typed, self.raw = typed, set(raw)

    def __contains__(self, action):
        return action in self.pressed


class Audio:
    def __init__(self, settings):
        self.settings = settings
        self.ready = pygame.mixer.get_init() is not None
        self.sounds, self.current = {}, None
        if self.ready:
            for path in paths.assets("audio").glob("*.wav"):
                if path.stat().st_size < 150_000:
                    self.sounds[path.stem] = pygame.mixer.Sound(str(path))
            self.apply_volume()

    def apply_volume(self):
        if self.ready:
            pygame.mixer.music.set_volume(self.settings["music"] / 10 * 0.6)
            for sound in self.sounds.values():
                sound.set_volume(self.settings["sound"] / 10)

    def play(self, name):
        if self.ready and name in self.sounds:
            self.sounds[name].play()

    def music(self, name):
        if name == self.current:
            return
        self.current = name
        if not self.ready:
            return
        if name is None:
            pygame.mixer.music.fadeout(500)
            return
        pygame.mixer.music.load(str(paths.assets("audio", f"{name}.wav")))
        pygame.mixer.music.play(-1, fade_ms=600)


@lru_cache(maxsize=None)
def image(*parts, scale=1):
    picture = pygame.image.load(str(paths.assets("images", *parts))).convert_alpha()
    if scale != 1:
        picture = pygame.transform.scale(
            picture, (picture.get_width() * scale, picture.get_height() * scale))
    return picture


@lru_cache(maxsize=None)
def frame(name, col, row, w, h, scale=2):
    """One frame of a sprite sheet, scaled up."""
    sheet = image("sprites", f"{name}.png")
    return pygame.transform.scale(sheet.subsurface((col * w, row * h, w, h)), (w * scale, h * scale))


class Scene:
    opaque = True            # False: the scene below is still visible behind this one

    def update(self, dt, inp):
        pass

    def draw(self, surface):
        pass


class App:
    FADE = 0.22

    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        self.settings = save.load_settings()
        headless = pygame.display.get_driver() == "dummy"
        self.screen = pygame.display.set_mode(
            (ui.W, ui.H), 0 if headless else pygame.SCALED | pygame.RESIZABLE)
        pygame.display.set_caption("Pahina 404")
        pygame.display.set_icon(image("icon.png"))
        pygame.mouse.set_visible(False)
        if self.settings["fullscreen"] and not headless:
            pygame.display.toggle_fullscreen()
        self.content = Content()
        self.audio = Audio(self.settings)
        self.memory = save.load_memory()
        self.scenes = []
        self.running = True
        self.fade, self.fade_dir, self.fade_action = 0.0, 0, None

    # ---- scenes
    @property
    def top(self):
        return self.scenes[-1] if self.scenes else None

    def push(self, scene):
        self.scenes.append(scene)

    def pop(self, scene=None):
        """Remove a scene. Pass the scene itself so that a scene can never close another."""
        if scene is None:
            self.scenes.pop()
        elif scene in self.scenes:
            self.scenes.remove(scene)

    def replace_all(self, scene):
        self.scenes = [scene]

    def transition(self, action):
        """Fade out, run the action, fade in. Input waits until it is done."""
        if self.fade_dir == 0:
            self.fade_dir, self.fade_action = 1, action

    @property
    def busy(self):
        return self.fade_dir != 0

    # ---- one frame
    def update(self, dt, inp):
        if self.fade_dir:
            self.fade += self.fade_dir * dt / self.FADE
            if self.fade_dir > 0 and self.fade >= 1:
                self.fade, self.fade_dir = 1.0, -1
                action, self.fade_action = self.fade_action, None
                action()
            elif self.fade_dir < 0 and self.fade <= 0:
                self.fade, self.fade_dir = 0.0, 0
            inp = Input()
        if self.top:
            self.top.update(dt, inp)

    def draw(self):
        first = len(self.scenes) - 1
        while first > 0 and not self.scenes[first].opaque:
            first -= 1
        for scene in self.scenes[max(0, first):]:
            scene.draw(self.screen)
        if self.fade > 0:
            veil = pygame.Surface(self.screen.get_size())
            veil.fill(ui.NIGHT)
            veil.set_alpha(int(255 * min(1, self.fade)))
            self.screen.blit(veil, (0, 0))

    # ---- the real loop
    def read_input(self):
        pressed, typed, raw = set(), "", set()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                    continue
                raw.add(pygame.key.name(event.key))
                if event.unicode and event.unicode.isprintable():
                    typed += event.unicode
                for action, keys in KEYS.items():
                    if event.key in keys:
                        pressed.add(action)
        down = pygame.key.get_pressed()
        held = {action for action, keys in KEYS.items() if any(down[k] for k in keys)}
        return Input(pressed, held, typed, raw)

    def toggle_fullscreen(self):
        self.settings["fullscreen"] = not self.settings["fullscreen"]
        save.save_settings(self.settings)
        if pygame.display.get_driver() != "dummy":
            pygame.display.toggle_fullscreen()

    def run(self):
        clock = pygame.time.Clock()
        while self.running and self.scenes:
            dt = min(clock.tick(60) / 1000, 0.05)
            self.update(dt, self.read_input())
            self.draw()
            pygame.display.flip()
        pygame.quit()
