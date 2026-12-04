"""Главный модуль игры «Астероиды»: игровой цикл, события и рендеринг."""

import random

import pygame

import config
from assets import GameAssets
from entities import Asteroid, Explosion, Ship, wrapped_distance


class AsteroidsGame:
    """Контроллер игры, объединяющий логику, события и отрисовку."""

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode(
            (config.WINDOW_WIDTH, config.WINDOW_HEIGHT)
        )
        pygame.display.set_caption(config.WINDOW_TITLE)
        self.clock = pygame.time.Clock()
        self.hud_font = pygame.font.SysFont("arial", 24, bold=True)

        self.assets = GameAssets()
        self.splash_rect = self.assets.splash.get_rect(
            center=(config.WINDOW_WIDTH // 2, config.WINDOW_HEIGHT // 2)
        )

        # Состояние игры
        self.is_playing = False
        self.is_paused = False
        self.score = config.INITIAL_SCORE
        self.lives = config.INITIAL_LIVES
        self.bg_scroll_x = 0.0
        self.update_accumulator = 0
        self.round_step = 0
        self.next_shot_step = 0
        self.shot_buffer_until = -1

        # Игровые сущности
        self.ship = Ship(
            self.assets.ship_idle, self.assets.ship_thrust, self.assets.ship_shield
        )
        self.asteroids = []
        self.missiles = []
        self.explosions = []

    def start_game(self):
        """Запускает новую игровую сессию после щелчка по заставке."""
        self.is_playing = True
        self.is_paused = False
        self.score = config.INITIAL_SCORE
        self.lives = config.INITIAL_LIVES
        self.asteroids.clear()
        self.missiles.clear()
        self.explosions.clear()
        self.ship.reset()
        self.round_step = 0
        self.next_shot_step = 0
        self.shot_buffer_until = -1

    def end_game(self):
        """Завершает партию и оставляет взрывы до окончания анимации."""
        self.is_playing = False
        self.is_paused = False
        self.asteroids.clear()
        self.missiles.clear()

    @property
    def menu_panel(self):
        """Возвращает видимую панель меню, если по ней можно начать партию."""
        if self.is_playing or self.explosions:
            return None
        if self.lives == 0:
            return self.assets.game_over_panel
        return self.assets.splash

    def set_paused(self, paused):
        """Переключает паузу и сбрасывает отложенный выстрел."""
        self.is_paused = paused
        self.shot_buffer_until = -1

    def spawn_asteroid(self):
        """Создаёт астероид в случайной точке на безопасном расстоянии от корабля."""
        if not self.is_playing or len(self.asteroids) >= config.MAX_ASTEROIDS:
            return

        for _ in range(20):
            x = random.random() * config.WINDOW_WIDTH
            y = random.random() * config.WINDOW_HEIGHT
            distance = wrapped_distance(x, y, self.ship.x, self.ship.y)
            if distance >= config.SAFE_SPAWN_RADIUS:
                self.asteroids.append(Asteroid(x, y, self.assets.asteroid))
                return

    def handle_events(self):
        """Обрабатывает запуск партии, выстрел, паузу и закрытие окна."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if (
                    self.splash_rect.collidepoint(event.pos)
                    and self.menu_panel is not None
                ):
                    self.start_game()

            elif event.type == pygame.WINDOWFOCUSLOST and self.is_playing:
                self.set_paused(True)

            elif event.type == pygame.KEYDOWN and self.is_playing:
                if event.key == pygame.K_ESCAPE:
                    self.set_paused(not self.is_paused)
                elif event.key == pygame.K_SPACE and not self.is_paused:
                    self.shot_buffer_until = (
                        self.round_step + config.MISSILE_INPUT_BUFFER_STEPS
                    )

        return True

    def apply_controls(self):
        """Применяет управление и выпускает ракету, когда пусковая готова."""
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT]:
            self.ship.rotate(1)
        if keys[pygame.K_RIGHT]:
            self.ship.rotate(-1)

        self.ship.set_thrust(keys[pygame.K_UP])

        wants_shot = keys[pygame.K_SPACE] or self.round_step <= self.shot_buffer_until
        if wants_shot and self.round_step >= self.next_shot_step:
            self.missiles.append(self.ship.shoot(self.assets.missile))
            self.next_shot_step = self.round_step + config.MISSILE_COOLDOWN_STEPS
            self.shot_buffer_until = -1

    def update(self):
        """Выполняет один шаг симуляции."""
        # Бесшовный скроллинг полупрозрачного фона влево
        self.bg_scroll_x -= config.BG_SCROLL_SPEED
        if self.bg_scroll_x <= -config.WINDOW_WIDTH:
            self.bg_scroll_x += config.WINDOW_WIDTH

        for explosion in self.explosions:
            explosion.update()
        self.explosions = [e for e in self.explosions if not e.is_finished]

        if not self.is_playing:
            return

        self.round_step += 1
        self.apply_controls()

        if self.round_step % config.ASTEROID_SPAWN_INTERVAL_STEPS == 0:
            self.spawn_asteroid()

        self.ship.update()

        for asteroid in self.asteroids:
            asteroid.update()

        for missile in self.missiles:
            missile.update()
        self.check_collisions()
        self.missiles = [m for m in self.missiles if not m.is_expired]

    def advance(self, elapsed_ms):
        """Обновляет игру по прошедшему времени и сохраняет остаток шага."""
        if self.is_paused:
            return

        elapsed_ms = min(elapsed_ms, config.MAX_FRAME_TIME_MS)
        # Масштабируем миллисекунды, чтобы считать дробные шаги без округления.
        self.update_accumulator += elapsed_ms * config.UPDATE_HZ
        while self.update_accumulator >= 1000:
            self.update()
            self.update_accumulator -= 1000

    def check_collisions(self):
        """Проверяет столкновения ракет и корабля с астероидами."""
        # 1. Столкновение ракет с астероидами
        remaining_asteroids = []
        hit_missiles = set()

        for asteroid in self.asteroids:
            destroyed = False
            for idx, missile in enumerate(self.missiles):
                if idx not in hit_missiles and asteroid.collides_with(missile):
                    hit_missiles.add(idx)
                    destroyed = True
                    self.score += 1
                    self.explosions.append(
                        Explosion(asteroid.x, asteroid.y, self.assets.explosion_frames)
                    )
                    break
            if not destroyed:
                remaining_asteroids.append(asteroid)

        self.asteroids = remaining_asteroids
        self.missiles = [
            m for idx, m in enumerate(self.missiles) if idx not in hit_missiles
        ]

        # 2. Столкновение корабля с астероидами
        if self.ship.is_protected:
            return

        for i, asteroid in enumerate(self.asteroids):
            if self.ship.collides_with(asteroid):
                self.explosions.append(
                    Explosion(asteroid.x, asteroid.y, self.assets.explosion_frames)
                )
                self.asteroids.pop(i)
                if self.lives == 0:
                    self.end_game()
                else:
                    self.lives -= 1
                    self.ship.reset(protected=True)
                break

    def draw(self):
        """Отрисовывает фон, все игровые объекты, HUD и заставку."""
        # 1. Неподвижный и динамический фоны
        self.screen.blit(self.assets.static_bg, (0, 0))
        scroll_x = int(self.bg_scroll_x)
        self.screen.blit(self.assets.dynamic_bg, (scroll_x, 0))
        self.screen.blit(self.assets.dynamic_bg, (scroll_x + config.WINDOW_WIDTH, 0))

        # 2. Игровые объекты (прорисовываются только во время игры)
        if self.is_playing:
            for missile in self.missiles:
                missile.draw(self.screen)
            for asteroid in self.asteroids:
                asteroid.draw(self.screen)
            self.ship.draw(self.screen)
        for explosion in self.explosions:
            explosion.draw(self.screen)

        panel = self.assets.pause_panel if self.is_paused else self.menu_panel
        if panel is not None:
            self.screen.blit(panel, self.splash_rect)

        # 3. HUD: жизни и очки (всегда на экране)
        lives_surf = self.hud_font.render(
            f"Жизни: {self.lives}", True, config.COLOR_WHITE
        )
        score_surf = self.hud_font.render(
            f"Очки: {self.score}", True, config.COLOR_WHITE
        )
        self.screen.blit(lives_surf, (20, 18))
        self.screen.blit(
            score_surf,
            score_surf.get_rect(topright=(config.WINDOW_WIDTH - 20, 18)),
        )

        pygame.display.flip()

    def run(self):
        """Запускает главный цикл приложения."""
        while True:
            elapsed_ms = self.clock.tick(config.RENDER_FPS)
            was_paused = self.is_paused
            if not self.handle_events():
                break
            if not was_paused:
                self.advance(elapsed_ms)
            self.draw()

        pygame.quit()


if __name__ == "__main__":
    game = AsteroidsGame()
    game.run()
