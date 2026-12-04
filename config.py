"""Глобальные параметры и конфигурация игры «Астероиды»."""

from math import ceil

# Параметры окна и производительности
WINDOW_WIDTH = 900
WINDOW_HEIGHT = 650
RENDER_FPS = 60  # Верхний предел частоты отрисовки
UPDATE_HZ = 60  # Число шагов физики в секунду
MAX_FRAME_TIME_MS = 250  # Ограничение догоняющих обновлений после зависания
WINDOW_TITLE = "Астероиды — Лабораторная работа №3.4"

# Игровые правила
INITIAL_LIVES = 3
INITIAL_SCORE = 0
MAX_ASTEROIDS = 12
ASTEROID_SPAWN_INTERVAL_MS = 1800  # Интервал появления астероидов (мс)
ASTEROID_SPAWN_INTERVAL_STEPS = ceil(ASTEROID_SPAWN_INTERVAL_MS * UPDATE_HZ / 1000)
SAFE_SPAWN_RADIUS = 130  # Минимальное расстояние от корабля до нового астероида
RESPAWN_PROTECTION_STEPS = ceil(0.9 * UPDATE_HZ)  # Щит действует 0,9 секунды

# Параметры динамического фона
BG_SCROLL_SPEED = 0.8  # Скорость движения слоя влево (px/шаг)
BG_LAYER_ALPHA = 76  # Непрозрачность динамического фона (0–255)
BG_ASTEROID_COUNT = 28
BG_ASTEROID_MIN_RADIUS = 6  # Радиусы фоновых астероидов (px)
BG_ASTEROID_MAX_RADIUS = 16

# Параметры корабля
SHIP_RADIUS = 22
SHIP_NOSE_OFFSET = 20  # Расстояние от центра корабля до носа (px)
SHIP_FLAME_OFFSET = 28  # Расстояние от центра до края пламени (px)
SHIP_ROTATION_SPEED = 4.5  # Скорость вращения (градусов за шаг)
SHIP_THRUST = 0.25  # Ускорение при включённом двигателе (px/шаг²)
SHIP_MAX_SPEED = 8.5  # Максимальная скорость корабля (px/шаг)
SHIP_FRICTION = 0.985  # Доля скорости, сохраняющаяся за шаг без двигателя
SHIP_STOP_THRESHOLD = 0.05  # Порог полной остановки (px/шаг)
SHIP_SHIELD_RADIUS = 29  # Радиус видимого защитного кольца (px)

# Параметры ракет
MISSILE_RADIUS = 4
MISSILE_SPEED = 11.0  # Постоянная скорость полёта ракеты (px/шаг)
# Время жизни выбрано так, чтобы ракета пролетала ~75% малой стороны экрана
MISSILE_LIFETIME_STEPS = int(min(WINDOW_WIDTH, WINDOW_HEIGHT) * 0.75 / MISSILE_SPEED)
MISSILE_COOLDOWN_MS = 220  # Задержка между выстрелами (мс)
MISSILE_COOLDOWN_STEPS = ceil(MISSILE_COOLDOWN_MS * UPDATE_HZ / 1000)
MISSILE_INPUT_BUFFER_MS = 100  # Время, в течение которого игра запоминает нажатие
MISSILE_INPUT_BUFFER_STEPS = ceil(MISSILE_INPUT_BUFFER_MS * UPDATE_HZ / 1000)

# Параметры астероидов
ASTEROID_RADIUS = 28
ASTEROID_MIN_SPEED = 1.2  # Диапазон линейных скоростей (px/шаг)
ASTEROID_MAX_SPEED = 3.5
ASTEROID_MIN_ANGLE_VEL = -3.0  # Диапазон угловых скоростей (градусов/шаг)
ASTEROID_MAX_ANGLE_VEL = 3.0

# Параметры тайловой анимации взрыва
EXPLOSION_FRAMES = 12  # Количество кадров в тайлсете
EXPLOSION_TILE_SIZE = 72  # Размер одного тайла (px)
EXPLOSION_STEPS_PER_FRAME = 2  # Длительность одного кадра анимации в шагах

# Размеры прямоугольника заставки
SPLASH_WIDTH = 420
SPLASH_HEIGHT = 200

# Цветовая палитра (RGB)
COLOR_BG = (8, 10, 24)
COLOR_WHITE = (240, 245, 255)
COLOR_ACCENT = (70, 190, 255)
COLOR_FLAME = (255, 130, 30)
