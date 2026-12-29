"""Walking around: Tiled maps, camera, collisions, doors, bookmarks and conversations."""

import math
from collections import deque

import pygame
import pytmx
from pytmx.util_pygame import load_pygame

from .. import paths, rules, save
from ..scramble import scramble
from ..script import check
from . import ui
from .app import Scene, frame, image
from .dialogue import DialogueScene

SCALE = 2
TILE = 16 * SCALE
SPEED = 132                       # pixels per second
FACING_ROW = {"down": 0, "up": 1, "left": 2, "right": 3}
STEP = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
OPPOSITE = {"up": "down", "down": "up", "left": "right", "right": "left"}
SMALL_SPRITES = ("page", "crumbs", "cat")


class Entity:
    def __init__(self, obj):
        p = obj.properties
        self.name, self.kind = obj.name, obj.type
        self.rect = pygame.Rect(obj.x * SCALE, obj.y * SCALE, obj.width * SCALE, obj.height * SCALE)
        self.scene = p.get("scene", "")
        self.sprite = p.get("sprite", "")
        self.facing = self.home_facing = p.get("facing", "down")
        self.show_if = p.get("show_if", "")
        self.solid = bool(p.get("solid", False))
        self.target, self.spawn = p.get("target", ""), p.get("spawn", "")

    @property
    def body(self):
        """The part you bump into: a person is a bit smaller than the tile."""
        if self.kind == "npc" and self.rect.w == TILE:
            return pygame.Rect(self.rect.x + 5, self.rect.y + 12, TILE - 10, TILE - 13)
        return self.rect


class WorldScene(Scene):
    def __init__(self, app, state, spawn=None):
        self.app, self.state = app, state
        self.time = 0.0
        self.shake = 0.0
        self.toasts = []                 # [text, colour, seconds left]
        self.load_area(state.area, spawn)

    # ---- maps
    def load_area(self, area, spawn=None):
        self.state.area = area
        tmx = load_pygame(str(paths.data("maps", f"{area}.tmx")))
        self.size = (tmx.width * TILE, tmx.height * TILE)
        small = pygame.Surface((tmx.width * 16, tmx.height * 16), pygame.SRCALPHA)
        over = small.copy()
        self.solids, self.entities, self.spawns = [], [], {}
        for layer in tmx.layers:
            if isinstance(layer, pytmx.TiledTileLayer):
                target = over if layer.name == "over" else small
                for x, y, tile in layer.tiles():
                    target.blit(tile, (x * 16, y * 16))
            elif layer.name == "collision":
                self.solids = [pygame.Rect(o.x * SCALE, o.y * SCALE, o.width * SCALE, o.height * SCALE)
                               for o in layer]
            elif layer.name == "entities":
                for obj in layer:
                    if obj.type == "spawn":
                        center = (obj.x * SCALE + TILE / 2, obj.y * SCALE + TILE / 2 + 6)
                        self.spawns[obj.name] = (center, obj.properties.get("facing", "down"))
                    else:
                        self.entities.append(Entity(obj))
        self.ground = pygame.transform.scale(small, self.size).convert()
        self.over = pygame.transform.scale(over, self.size).convert_alpha()
        if spawn or not self.state.pos:
            default = "start" if "start" in self.spawns else "from_hall"
            (x, y), self.state.facing = self.spawns[spawn or default]
            self.state.pos = [x, y]
        self.body = pygame.FRect(0, 0, 20, 14)
        self.body.center = self.state.pos
        self.walk = 0.0
        self.moving = False
        self.trail = deque([tuple(self.body.center)] * 24, maxlen=24)
        self.armed = False               # doors and bookmarks wait until you step off them
        self.banner = 2.6
        self.camera = pygame.Vector2(self.camera_target())
        self.app.audio.music(self.app.content.areas[area]["music"])

    def visible(self, entity):
        return check(entity.show_if, self.state, self.app.memory)

    def blockers(self):
        return self.solids + [e.body for e in self.entities if e.solid and self.visible(e)]

    # ---- moving
    def move(self, dx, dy, blockers):
        for axis, amount in (("x", dx), ("y", dy)):
            if not amount:
                continue
            setattr(self.body, axis, getattr(self.body, axis) + amount)
            for i in self.body.collidelistall(blockers):
                hit = blockers[i]
                if axis == "x":
                    if amount > 0:
                        self.body.right = hit.left
                    else:
                        self.body.left = hit.right
                elif amount > 0:
                    self.body.bottom = hit.top
                else:
                    self.body.top = hit.bottom

    def update(self, dt, inp):
        self.time += dt
        self.state.playtime += dt
        self.shake = max(0, self.shake - dt)
        self.banner = max(0, self.banner - dt)
        self.collect_notices()
        for toast in self.toasts:
            toast[2] -= dt
        self.toasts = [t for t in self.toasts if t[2] > 0]
        for e in self.entities:          # people look back at what they were doing
            e.facing = e.home_facing

        direction = pygame.Vector2(("right" in inp.held) - ("left" in inp.held),
                                   ("down" in inp.held) - ("up" in inp.held))
        self.moving = direction.length_squared() > 0
        if self.moving:
            if direction.x and self.state.facing not in ("left", "right") and not direction.y:
                self.state.facing = "right" if direction.x > 0 else "left"
            elif direction.y and not direction.x:
                self.state.facing = "down" if direction.y > 0 else "up"
            elif direction.x:
                self.state.facing = "right" if direction.x > 0 else "left"
            before = tuple(self.body.center)
            direction.scale_to_length(SPEED * dt)
            self.move(direction.x, direction.y, self.blockers())
            if tuple(self.body.center) != before:
                self.walk += dt
                self.trail.append(tuple(self.body.center))
            self.state.pos = list(self.body.center)
        self.camera += (pygame.Vector2(self.camera_target()) - self.camera) * min(1, dt * 9)

        if self.touch():
            return
        if "confirm" in inp:
            target = self.interact_target()
            if target:
                if target.kind == "npc" and target.name != "bigngat":
                    target.facing = OPPOSITE[self.state.facing]
                self.talk(target.scene)
        elif "notebook" in inp:
            from .menus import NotebookScene
            self.app.push(NotebookScene(self.app, self.state))
        elif "pause" in inp:
            from .menus import PauseScene
            self.app.push(PauseScene(self.app, self.state))

    def touch(self):
        """Doors and bookmarks react when you walk into them."""
        touching = None
        for e in self.entities:
            if e.kind == "door":
                zone = e.rect.inflate(0, 16) if e.rect.y < self.size[1] // 2 else e.rect
            elif e.kind == "bookmark":
                zone = e.rect.inflate(-8, -8)
            else:
                continue
            if self.body.colliderect(zone):
                touching = e
        if touching is None:
            self.armed = True
            return False
        if not self.armed:
            return False
        self.armed = False
        if touching.kind == "bookmark":
            self.app.audio.play("clue")
            self.talk(touching.scene)
        else:
            self.enter(touching)
        return True

    def enter(self, door):
        area = self.app.content.areas[door.target]
        s = self.state
        if s.lv < area["lv"]:
            self.app.audio.play("wrong")
            self.talk([
                ["", scramble(area["sign"], door.target)],
                ["", f"The letters will not hold still. (This door needs LV {area['lv']}. You are LV {s.lv}.)"],
            ])
            return
        if area["needs"] and not s.has(area["needs"]):
            self.talk([["", area["sign"]], ["", area["wait"]]])
            return
        self.app.audio.play("door")
        self.app.transition(lambda: self.load_area(door.target, door.spawn))

    def interact_target(self):
        dx, dy = STEP[self.state.facing]
        cx, cy = self.body.center
        probe = pygame.Rect(0, 0, 26 if dy else 34, 34 if dy else 26)
        probe.center = (cx + dx * 22, cy + dy * 22)
        best, best_distance = None, 1e9
        for e in self.entities:
            if e.kind in ("door", "bookmark") or not self.visible(e):
                continue
            if probe.colliderect(e.rect) or self.body.colliderect(e.rect):
                ex = min(max(cx, e.rect.left), e.rect.right)
                ey = min(max(cy, e.rect.top), e.rect.bottom)
                distance = math.hypot(cx - ex, cy - ey) - (4 if e.kind == "npc" else 0)
                if distance < best_distance:
                    best, best_distance = e, distance
        return best

    # ---- conversations
    def talk(self, scene):
        dialogue = DialogueScene(self.app, self, scene)
        self.app.push(dialogue)          # first, so that puzzles open on top of it
        dialogue.step(None)

    def effect(self, step):
        """Special steps in dialogue files: {"fx": ...}"""
        name = step["fx"]
        if name == "sfx":
            self.app.audio.play(step["name"])
        elif name == "shake":
            self.shake = 0.6
        elif name == "music":
            self.app.audio.music(step["name"])
        elif name == "save":
            self.state.pos = list(self.body.center)
            save.save_game(self.state)
            self.app.audio.play("save")
        elif name == "ending":
            self.finish()
        else:
            raise ValueError(f"unknown effect {name}")

    def finish(self):
        from .story_scenes import EndingScene
        s = self.state
        ending = rules.decide_ending(s.lv, s.trust, len(s.pages), len(self.app.content.pages))
        self.app.memory = save.record_ending(ending)
        if ending == rules.BLANK_PAGE:
            save.clear_game()            # everyone is forgotten, including this run
        self.app.transition(lambda: self.app.replace_all(EndingScene(self.app, ending, s)))

    def collect_notices(self):
        colors = {"level": ui.GOLD, "clue": ui.CREAM, "exp": ui.GREEN, "page": ui.PAPER, "item": ui.CORAL}
        sounds = {"level": "level", "clue": "clue", "page": "page", "item": "item"}
        while self.state.notices:
            kind, message = self.state.notices.pop(0)
            self.toasts.append([message, colors[kind], 4.2])
            if kind in sounds:
                self.app.audio.play(sounds[kind])

    # ---- drawing
    def camera_target(self):
        x = self.body.centerx - ui.W / 2
        y = self.body.centery - 16 - ui.H / 2
        w, h = self.size
        x = max(0, min(w - ui.W, x)) if w > ui.W else (w - ui.W) / 2
        y = max(0, min(h - ui.H, y)) if h > ui.H else (h - ui.H) / 2
        return x, y

    def ngat_follows(self):
        s = self.state
        return s.has("met_ngat") and (not s.has("ch4_done") or s.has("ngat_small"))

    def draw(self, surface):
        surface.fill(ui.NIGHT)
        ox, oy = round(self.camera.x), round(self.camera.y)
        if self.shake > 0:
            ox += int(math.sin(self.time * 70) * 5 * self.shake)
            oy += int(math.cos(self.time * 57) * 4 * self.shake)
        surface.blit(self.ground, (-ox, -oy))

        things = []                      # (feet y, picture, x, y)
        for e in self.entities:
            if not e.sprite or not self.visible(e):
                continue
            r = e.rect
            if e.kind == "bookmark":
                pic = frame("bookmark", int(self.time * 4) % 4, 0, 16, 24)
                things.append((r.bottom, pic, r.x, r.bottom - 48))
            elif e.sprite == "bigngat":
                pic = image("sprites", "bigngat.png", scale=2)
                breath = int(math.sin(self.time * 1.6) * 2)
                things.append((r.bottom, pic, r.centerx - 64, r.bottom - 116 + breath))
            elif e.sprite in SMALL_SPRITES:
                pic = image("sprites", f"{e.sprite}.png", scale=2)
                lift = int(abs(math.sin(self.time * 2)) * 3) if e.sprite == "page" else 0
                things.append((r.bottom - (30 if e.sprite != "cat" else 0), pic, r.x, r.bottom - 32 - lift))
            else:
                pic = frame(e.sprite, 0, FACING_ROW[e.facing], 16, 24)
                things.append((r.bottom - 3, pic, r.x, r.bottom - 50))
        step = (0, 1, 0, 2)[int(self.walk * 8) % 4] if self.moving and self.app.top is self else 0
        cx, bottom = self.body.centerx, self.body.bottom
        pic = frame("player", step, FACING_ROW[self.state.facing], 16, 24)
        things.append((bottom, pic, cx - 16, bottom - 46))
        if self.ngat_follows():
            nx, ny = self.trail[0]
            tx, ty = self.trail[4]
            look = ("right" if tx > nx else "left") if abs(tx - nx) > abs(ty - ny) else (
                "up" if ty < ny else "down")
            pic = frame("ngat", int(self.time * 3) % 2, FACING_ROW[look], 16, 16)
            things.append((ny + 6, pic, nx - 16, ny - 22))
        for _, pic, x, y in sorted(things, key=lambda t: t[0]):
            surface.blit(pic, (round(x) - ox, round(y) - oy))
        surface.blit(self.over, (-ox, -oy))
        if self.app.top is self:
            self.draw_prompt(surface, ox, oy)
        self.draw_hud(surface)

    def draw_prompt(self, surface, ox, oy):
        target = self.interact_target()
        if target:
            x = target.rect.centerx - ox
            y = target.rect.top - oy - (26 if target.kind == "npc" else 14) + int(math.sin(self.time * 5) * 2)
            y = max(4, y)
            ui.panel(surface, (x - 9, y - 6, 18, 18), ui.INK, ui.GOLD)
            ui.text(surface, "Z", (x - 3, y - 6), ui.GOLD)

    def draw_hud(self, surface):
        s = self.state
        ui.panel(surface, (8, 8, 116, 30), ui.NIGHT, ui.MUTED, 215)
        ui.text(surface, f"LV {s.lv}", (16, 12), ui.GOLD)
        progress = 1 if s.lv >= rules.MAX_LV else (s.exp % rules.EXP_PER_LV) / rules.EXP_PER_LV
        pygame.draw.rect(surface, ui.INK, (62, 19, 54, 7))
        pygame.draw.rect(surface, ui.GREEN, (62, 19, int(54 * progress), 7))
        y = 10
        for message, color, left in self.toasts[-5:]:
            width = ui.font().size(message)[0] + 20
            slide = int(max(0, left - 4.0) * 200)
            ui.panel(surface, (ui.W - width - 8 + slide, y, width, 22), ui.NIGHT, color, 225)
            ui.text(surface, message, (ui.W - width + 2 + slide, y + 2), color)
            y += 25
        if self.banner > 0 and self.app.top is self:
            goal = self.app.content.objective(s)
            alpha = int(255 * min(1, self.banner))
            band = pygame.Surface((ui.W, 64))
            band.fill(ui.NIGHT)
            band.set_alpha(int(alpha * 0.75))
            surface.blit(band, (0, 56))
            ui.text(surface, self.app.content.areas[s.area]["name"], (ui.W // 2, 60), ui.CREAM, 32,
                    "title", center=True, alpha=alpha)
            if goal:
                ui.text(surface, goal["chapter"], (ui.W // 2, 98), ui.GOLD, 16, center=True, alpha=alpha)
