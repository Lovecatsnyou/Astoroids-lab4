"""Иерархия игровых объектов: корабль, астероид, ракета и анимация взрыва."""

import math
import random

import pygame

import config


def wrapped_distance(x1, y1, x2, y2):
    """Возвращает кратчайшее расстояние между точками на торе."""
    dx = abs(x1 - x2) % config.WINDOW_WIDTH
    dy = abs(y1 - y2) % config.WINDOW_HEIGHT
    return math.hypot(
        min(dx, config.WINDOW_WIDTH - dx),
        min(dy, config.WINDOW_HEIGHT - dy),
    )


def _draw_wrapped(surface, image, x, y):
    """Рисует спрайт и его видимые части у противоположных краёв."""
    width, height = config.WINDOW_WIDTH, config.WINDOW_HEIGHT
    rect = image.get_rect(center=(int(x % width), int(y % height)))
    offsets_x = [0]
    offsets_y = [0]
    if rect.left < 0:
        offsets_x.append(width)
    if rect.right > width:
        offsets_x.append(-width)
    if rect.top < 0:
        offsets_y.append(height)
    if rect.bottom > height:
        offsets_y.append(-height)

    for offset_x in offsets_x:
        for offset_y in offsets_y:
            surface.blit(image, rect.move(offset_x, offset_y))


class SpaceObject:
    """Базовый класс для всех движущихся объектов на тороидальном поле."""

    def __init__(self, x, y, vx, vy, radius, image, angle=0.0, angle_vel=0.0):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.radius = radius
        self.image = image
        self.angle = float(angle)
        self.angle_vel = float(angle_vel)

    def update(self):
        """Обновляет координаты и угол объекта с учетом тороидального поля."""
        self.x = (self.x + self.vx) % config.WINDOW_WIDTH
        self.y = (self.y + self.vy) % config.WINDOW_HEIGHT
        self.angle = (self.angle + self.angle_vel) % 360.0

    def draw(self, surface):
        """Отрисовывает повёрнутый спрайт с учётом границ поля."""
        rotated = pygame.transform.rotate(self.image, self.angle)
        _draw_wrapped(surface, rotated, self.x, self.y)

    def collides_with(self, other):
        """Проверяет круговую коллизию с другим объектом."""
        distance = wrapped_distance(self.x, self.y, other.x, other.y)
        return distance < (self.radius + other.radius)


class Ship(SpaceObject):
    """Космический корабль игрока с инерцией, сопротивлением среды и стрельбой."""

    def __init__(self, idle_image, thrust_image, shield_image):
        self.idle_image = idle_image
        self.thrust_image = thrust_image
        self.shield_image = shield_image
        self.is_thrusting = False
        self.protection_steps = 0
        super().__init__(
            x=config.WINDOW_WIDTH / 2,
            y=config.WINDOW_HEIGHT / 2,
            vx=0.0,
            vy=0.0,
            radius=config.SHIP_RADIUS,
            image=idle_image,
            angle=90.0,  # При старте нос направлен вверх
        )

    def reset(self, *, protected=False):
        """Возвращает корабль в центр экрана и при возрождении включает щит."""
        self.x = config.WINDOW_WIDTH / 2
        self.y = config.WINDOW_HEIGHT / 2
        self.vx = 0.0
        self.vy = 0.0
        self.angle = 90.0
        self.is_thrusting = False
        self.image = self.idle_image
        self.protection_steps = config.RESPAWN_PROTECTION_STEPS if protected else 0

    @property
    def is_protected(self):
        """Показывает, действует ли щит после возрождения."""
        return self.protection_steps > 0

    def draw(self, surface):
        """Рисует корабль и защитное кольцо, пока действует щит."""
        super().draw(surface)
        if self.is_protected:
            _draw_wrapped(surface, self.shield_image, self.x, self.y)

    def rotate(self, direction):
        """Вращает корабль: direction = 1 (влево) или -1 (вправо)."""
        self.angle = (self.angle + direction * config.SHIP_ROTATION_SPEED) % 360.0

    def set_thrust(self, active):
        """Включает или выключает двигатель и меняет спрайт корабля."""
        self.is_thrusting = active
        self.image = self.thrust_image if active else self.idle_image

    def update(self):
        """Применяет ускорение двигателя или замедление от сопротивления среды."""
        self.protection_steps = max(0, self.protection_steps - 1)
        if self.is_thrusting:
            rad = math.radians(self.angle)
            self.vx += math.cos(rad) * config.SHIP_THRUST
            self.vy -= math.sin(rad) * config.SHIP_THRUST

            # Ограничение максимальной скорости
            speed = math.hypot(self.vx, self.vy)
            if speed > config.SHIP_MAX_SPEED:
                scale = config.SHIP_MAX_SPEED / speed
                self.vx *= scale
                self.vy *= scale
        else:
            self.vx *= config.SHIP_FRICTION
            self.vy *= config.SHIP_FRICTION
            if math.hypot(self.vx, self.vy) < config.SHIP_STOP_THRESHOLD:
                self.vx = 0.0
                self.vy = 0.0

        super().update()

    def shoot(self, missile_image):
        """Создает ракету, вылетающую из носа корабля по его текущей ориентации."""
        rad = math.radians(self.angle)
        dir_x = math.cos(rad)
        dir_y = -math.sin(rad)

        nose_x = (self.x + dir_x * config.SHIP_NOSE_OFFSET) % config.WINDOW_WIDTH
        nose_y = (self.y + dir_y * config.SHIP_NOSE_OFFSET) % config.WINDOW_HEIGHT
        vx = dir_x * config.MISSILE_SPEED
        vy = dir_y * config.MISSILE_SPEED

        return Missile(nose_x, nose_y, vx, vy, missile_image)


class Asteroid(SpaceObject):
    """Астероид со случайной линейной и угловой скоростью."""

    def __init__(self, x, y, image):
        move_angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(config.ASTEROID_MIN_SPEED, config.ASTEROID_MAX_SPEED)
        vx = math.cos(move_angle) * speed
        vy = math.sin(move_angle) * speed
        angle_vel = random.uniform(
            config.ASTEROID_MIN_ANGLE_VEL, config.ASTEROID_MAX_ANGLE_VEL
        )
        super().__init__(
            x=x,
            y=y,
            vx=vx,
            vy=vy,
            radius=config.ASTEROID_RADIUS,
            image=image,
            angle=random.uniform(0, 360),
            angle_vel=angle_vel,
        )


class Missile(SpaceObject):
    """Ракета с постоянной скоростью и ограниченным временем жизни."""

    def __init__(self, x, y, vx, vy, image):
        super().__init__(
            x=x,
            y=y,
            vx=vx,
            vy=vy,
            radius=config.MISSILE_RADIUS,
            image=image,
        )
        self.lifetime = config.MISSILE_LIFETIME_STEPS

    def update(self):
        """Двигает ракету и уменьшает оставшееся время жизни."""
        super().update()
        self.lifetime -= 1

    @property
    def is_expired(self):
        """Возвращает True, если время жизни ракеты истекло."""
        return self.lifetime <= 0


class Explosion:
    """Тайловая покадровая анимация взрыва на месте уничтоженного астероида."""

    def __init__(self, x, y, frames):
        self.x = x
        self.y = y
        self.frames = frames
        self.frame_index = 0
        self.tick_counter = 0

    def update(self):
        """Переключает кадры тайлсета с заданной задержкой."""
        self.tick_counter += 1
        if self.tick_counter >= config.EXPLOSION_STEPS_PER_FRAME:
            self.tick_counter = 0
            self.frame_index += 1

    def draw(self, surface):
        """Отрисовывает текущий кадр анимации взрыва."""
        if not self.is_finished:
            frame = self.frames[self.frame_index]
            _draw_wrapped(surface, frame, self.x, self.y)

    @property
    def is_finished(self):
        """Возвращает True, когда проиграны все кадры тайлсета."""
        return self.frame_index >= len(self.frames)
