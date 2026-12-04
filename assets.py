"""Генерация графических ресурсов и нарезка тайлсета для анимации."""

import math
import random

import pygame

import config


def create_static_background():
    """Создает неподвижный космический фон со звездами."""
    surface = pygame.Surface((config.WINDOW_WIDTH, config.WINDOW_HEIGHT))
    surface.fill(config.COLOR_BG)

    rng = random.Random(42)  # Фиксированный seed для стабильной звездной карты
    for _ in range(140):
        x = rng.randint(0, config.WINDOW_WIDTH - 1)
        y = rng.randint(0, config.WINDOW_HEIGHT - 1)
        radius = rng.choice([1, 1, 1, 2])
        brightness = rng.randint(130, 255)
        pygame.draw.circle(surface, (brightness, brightness, 255), (x, y), radius)

    return surface


def create_dynamic_background():
    """Создает полупрозрачный слой далеких астероидов для скроллинга влево."""
    surface = pygame.Surface(
        (config.WINDOW_WIDTH, config.WINDOW_HEIGHT), pygame.SRCALPHA
    )
    rng = random.Random(99)

    # Оставляем место для вершин, чтобы фигуры не обрезались на стыке слоёв.
    margin = math.ceil(config.BG_ASTEROID_MAX_RADIUS * 1.05) + 1
    color = (100, 128, 180, config.BG_LAYER_ALPHA)
    for _ in range(config.BG_ASTEROID_COUNT):
        cx = rng.randrange(margin, config.WINDOW_WIDTH - margin)
        cy = rng.randrange(margin, config.WINDOW_HEIGHT - margin)
        radius = rng.randint(config.BG_ASTEROID_MIN_RADIUS, config.BG_ASTEROID_MAX_RADIUS)
        points = _make_polygon_points(cx, cy, radius, 8, rng)
        pygame.draw.polygon(surface, color, points)

    return surface


def create_ship_sprites():
    """Возвращает спрайты корабля с выключенным и включённым двигателем."""
    extent = max(config.SHIP_RADIUS, config.SHIP_NOSE_OFFSET, config.SHIP_FLAME_OFFSET)
    size = 2 * extent + 4
    center = size // 2

    def draw_hull(surf):
        # Корабль ориентирован носом вправо (угол 0 градусов)
        hull = [
            (center + config.SHIP_NOSE_OFFSET, center),
            (center - 16, center - 14),
            (center - 10, center),
            (center - 16, center + 14),
        ]
        pygame.draw.polygon(surf, (215, 225, 240), hull)
        pygame.draw.polygon(surf, config.COLOR_ACCENT, hull, 2)
        # Кабина пилота
        pygame.draw.circle(surf, config.COLOR_ACCENT, (center + 2, center), 4)

    idle_surf = pygame.Surface((size, size), pygame.SRCALPHA)
    draw_hull(idle_surf)

    thrust_surf = pygame.Surface((size, size), pygame.SRCALPHA)
    # Пламя двигателя рисуется под корпусом
    outer_flame = [
        (center - 11, center - 7),
        (center - config.SHIP_FLAME_OFFSET, center),
        (center - 11, center + 7),
    ]
    inner_flame = [
        (center - 11, center - 4),
        (center - 21, center),
        (center - 11, center + 4),
    ]
    pygame.draw.polygon(thrust_surf, config.COLOR_FLAME, outer_flame)
    pygame.draw.polygon(thrust_surf, (255, 240, 130), inner_flame)
    draw_hull(thrust_surf)

    return idle_surf, thrust_surf


def create_ship_shield():
    """Рисует защитное кольцо, видимое во время возрождения."""
    radius = config.SHIP_SHIELD_RADIUS
    size = 2 * radius + 2
    shield = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.circle(
        shield, (*config.COLOR_ACCENT, 175), shield.get_rect().center, radius, width=2
    )
    return shield


def create_asteroid_sprite():
    """Создает спрайт астероида неправильной формы с кратерами."""
    size = config.ASTEROID_RADIUS * 2 + 8
    center = size // 2
    surface = pygame.Surface((size, size), pygame.SRCALPHA)

    rng = random.Random(7)
    points = _make_polygon_points(center, center, config.ASTEROID_RADIUS, 11, rng)
    pygame.draw.polygon(surface, (115, 108, 102), points)
    pygame.draw.polygon(surface, (175, 168, 160), points, 2)

    # Несколько кратеров для заметности вращения астероида
    pygame.draw.circle(surface, (82, 77, 73), (center - 7, center - 6), 6)
    pygame.draw.circle(surface, (82, 77, 73), (center + 8, center + 5), 4)
    pygame.draw.circle(surface, (82, 77, 73), (center - 3, center + 10), 3)

    return surface


def create_missile_sprite():
    """Создает спрайт ракеты."""
    size = config.MISSILE_RADIUS * 2 + 4
    center = size // 2
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.circle(surface, (255, 80, 80), (center, center), config.MISSILE_RADIUS)
    pygame.draw.circle(surface, (255, 230, 180), (center, center), 2)
    return surface


def create_explosion_tilesheet():
    """Создает горизонтальный тайлсет (спрайт-лист) для анимации взрыва."""
    tile = config.EXPLOSION_TILE_SIZE
    frames = config.EXPLOSION_FRAMES
    sheet = pygame.Surface((tile * frames, tile), pygame.SRCALPHA)

    for i in range(frames):
        progress = i / (frames - 1)
        cx = i * tile + tile // 2
        cy = tile // 2
        alpha = int(255 * (1.0 - progress))

        # Ударная волна
        wave_radius = int(6 + progress * (tile // 2 - 4))
        pygame.draw.circle(
            sheet, (255, 160, 50, alpha), (cx, cy), wave_radius, width=3
        )

        # Ядро вспышки
        core_radius = max(1, int((1.0 - progress * 0.7) * (tile // 3)))
        core_color = (255, int(240 * (1.0 - progress * 0.6)), 80, alpha)
        pygame.draw.circle(sheet, core_color, (cx, cy), core_radius)

        # Разлетающиеся искры
        for angle_deg in range(0, 360, 45):
            rad = math.radians(angle_deg + i * 7)
            dist = progress * (tile // 2 - 6)
            sx = int(cx + math.cos(rad) * dist)
            sy = int(cy + math.sin(rad) * dist)
            pygame.draw.circle(sheet, (255, 220, 120, alpha), (sx, sy), 2)

    return sheet


def slice_tilesheet(sheet, frame_count, tile_size):
    """Разрезает горизонтальный тайлсет на список отдельных кадров."""
    frames = []
    for i in range(frame_count):
        rect = pygame.Rect(i * tile_size, 0, tile_size, tile_size)
        frames.append(sheet.subsurface(rect).copy())
    return frames


def create_panel(title, subtitle, hint="", *, title_size=44):
    """Создаёт центральную панель с заголовком и подсказками."""
    surface = pygame.Surface(
        (config.SPLASH_WIDTH, config.SPLASH_HEIGHT), pygame.SRCALPHA
    )
    rect = surface.get_rect()

    pygame.draw.rect(surface, (15, 22, 48, 225), rect, border_radius=16)
    pygame.draw.rect(surface, config.COLOR_ACCENT, rect, width=3, border_radius=16)

    title_font = pygame.font.SysFont("arial", title_size, bold=True)
    sub_font = pygame.font.SysFont("arial", 19)
    title_text = title_font.render(title, True, config.COLOR_WHITE)
    sub_text = sub_font.render(subtitle, True, config.COLOR_ACCENT)

    surface.blit(title_text, title_text.get_rect(center=(rect.centerx, 62)))
    surface.blit(sub_text, sub_text.get_rect(center=(rect.centerx, 122)))
    if hint:
        hint_font = pygame.font.SysFont("arial", 15)
        hint_text = hint_font.render(hint, True, (185, 195, 215))
        surface.blit(hint_text, hint_text.get_rect(center=(rect.centerx, 166)))
    return surface


def _make_polygon_points(cx, cy, base_radius, vertices, rng):
    """Вспомогательная функция для генерации вершин неровного многоугольника."""
    points = []
    for i in range(vertices):
        angle = (2 * math.pi * i) / vertices
        r = base_radius * rng.uniform(0.75, 1.05)
        points.append((cx + math.cos(angle) * r, cy + math.sin(angle) * r))
    return points


class GameAssets:
    """Контейнер, хранящий все загруженные/сгенерированные ресурсы игры."""

    def __init__(self):
        self.static_bg = create_static_background()
        self.dynamic_bg = create_dynamic_background()
        self.ship_idle, self.ship_thrust = create_ship_sprites()
        self.ship_shield = create_ship_shield()
        self.asteroid = create_asteroid_sprite()
        self.missile = create_missile_sprite()
        self.splash = create_panel(
            "АСТЕРОИДЫ",
            "Нажмите здесь, чтобы начать",
            "← → вращение   |   ↑ двигатель   |   Пробел — выстрел",
        )
        self.pause_panel = create_panel("ПАУЗА", "Esc — продолжить")
        self.game_over_panel = create_panel(
            "ИГРА ОКОНЧЕНА", "Нажмите, чтобы сыграть снова", title_size=34
        )

        tilesheet = create_explosion_tilesheet()
        self.explosion_frames = slice_tilesheet(
            tilesheet, config.EXPLOSION_FRAMES, config.EXPLOSION_TILE_SIZE
        )
