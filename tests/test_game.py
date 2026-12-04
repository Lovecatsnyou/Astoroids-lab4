"""Проверки игровой логики Pygame без открытия окна."""

import os
import unittest
from collections import defaultdict
from random import Random
from unittest.mock import patch

import pygame

import config
from entities import Asteroid
from main import AsteroidsGame


class GameTests(unittest.TestCase):
    """Проверяет события, симуляцию и переходы между состояниями игры."""

    def setUp(self):
        drivers = {"SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}
        environment = patch.dict(os.environ, drivers)
        environment.start()
        self.addCleanup(environment.stop)
        self.addCleanup(pygame.quit)

        self.game = AsteroidsGame()
        pygame.event.clear()
        self.keys = defaultdict(bool)
        keyboard = patch("pygame.key.get_pressed", return_value=self.keys)
        keyboard.start()
        self.addCleanup(keyboard.stop)

    def send(self, event_type, **attributes):
        """Передаёт событие через очередь Pygame."""
        pygame.event.post(pygame.event.Event(event_type, attributes))
        self.assertTrue(self.game.handle_events())

    def step(self, count):
        """Выполняет заданное количество шагов физики."""
        for _ in range(count):
            self.game.update()

    def stationary_asteroid(self, x, y):
        """Создаёт неподвижный астероид для проверки столкновений."""
        asteroid = Asteroid(x, y, self.game.assets.asteroid)
        asteroid.vx = asteroid.vy = 0.0
        return asteroid

    def test_fixed_timing_at_different_render_rates(self):
        game = self.game
        self.keys[pygame.K_UP] = True
        results = []
        for frame_times in ([50] * 36, [16, 17, 17] * 36, [8, 8, 9] * 72):
            game.start_game()
            with patch("main.random", Random(42)):
                for elapsed in frame_times:
                    game.advance(elapsed)
            self.assertEqual(len(game.asteroids), 1)
            ship = game.ship
            results.append((game.round_step, ship.x, ship.y, ship.vx, ship.vy))
        self.assertEqual(results[0][0], config.ASTEROID_SPAWN_INTERVAL_STEPS)
        self.assertEqual(results[0], results[1])
        self.assertEqual(results[0], results[2])

    def test_tap_during_cooldown_and_held_fire(self):
        game = self.game
        cooldown = config.MISSILE_COOLDOWN_STEPS
        game.start_game()
        self.send(pygame.KEYDOWN, key=pygame.K_SPACE)
        self.step(cooldown - 1)
        self.assertEqual(len(game.missiles), 1)

        self.send(pygame.KEYDOWN, key=pygame.K_SPACE)
        self.step(2)
        self.assertEqual(len(game.missiles), 2)

        game.start_game()
        self.keys[pygame.K_SPACE] = True
        self.step(cooldown + 1)
        self.assertEqual(len(game.missiles), 2)
        self.keys.clear()
        self.step(cooldown)
        self.assertEqual(len(game.missiles), 2)

    def test_last_missile_step_can_hit_across_edge(self):
        game = self.game
        game.start_game()
        missile = game.ship.shoot(game.assets.missile)
        missile.x, missile.y = config.WINDOW_WIDTH - 2, 100
        missile.vx, missile.vy = config.MISSILE_SPEED, 0
        missile.lifetime = 1
        game.missiles = [missile]
        game.asteroids = [self.stationary_asteroid(1, 100)]

        self.step(1)

        self.assertEqual(game.score, 1)
        self.assertEqual(len(game.explosions), 1)
        self.assertFalse(game.missiles)
        self.assertFalse(game.asteroids)

    def test_respawn_protection_expires_at_fixed_step(self):
        game = self.game
        game.start_game()
        ship = game.ship
        game.asteroids = [self.stationary_asteroid(ship.x, ship.y) for _ in range(2)]

        self.step(1)
        self.assertTrue(ship.is_protected)
        self.assertEqual(game.lives, config.INITIAL_LIVES - 1)
        self.step(config.RESPAWN_PROTECTION_STEPS - 1)
        self.assertEqual(game.lives, config.INITIAL_LIVES - 1)
        self.assertEqual(len(game.asteroids), 1)

        self.step(1)
        self.assertEqual(game.lives, config.INITIAL_LIVES - 2)
        self.assertFalse(game.asteroids)

    def test_focus_pause_freezes_simulation_and_discards_queued_shot(self):
        game = self.game
        game.start_game()
        game.ship.reset(protected=True)
        game.advance(20)
        self.send(pygame.KEYDOWN, key=pygame.K_SPACE)
        self.send(pygame.WINDOWFOCUSLOST)
        self.send(pygame.WINDOWFOCUSGAINED)
        self.send(pygame.KEYDOWN, key=pygame.K_SPACE)

        game.advance(10_000)

        self.assertTrue(game.is_paused)
        self.assertEqual(game.round_step, 1)
        self.assertEqual(game.ship.protection_steps, config.RESPAWN_PROTECTION_STEPS - 1)
        self.send(pygame.KEYDOWN, key=pygame.K_ESCAPE)
        game.advance(14)
        self.assertEqual(game.round_step, 2)
        self.assertFalse(game.is_paused)
        self.assertFalse(game.missiles)

    def test_last_collision_finishes_animation_before_restart(self):
        game = self.game
        click = pygame.MOUSEBUTTONDOWN
        self.send(click, button=1, pos=(0, 0))
        self.assertFalse(game.is_playing)
        self.send(click, button=1, pos=game.splash_rect.center)
        game.score = 7

        with patch.object(game, "spawn_asteroid"):
            for remaining in reversed(range(config.INITIAL_LIVES)):
                game.asteroids = [self.stationary_asteroid(game.ship.x, game.ship.y)]
                self.step(1)
                self.assertTrue(game.is_playing)
                self.assertEqual(game.lives, remaining)
                self.step(config.RESPAWN_PROTECTION_STEPS)
            game.asteroids = [self.stationary_asteroid(game.ship.x, game.ship.y)]
            self.step(1)

        self.assertFalse(game.is_playing)
        self.assertIsNone(game.menu_panel)
        self.send(click, button=1, pos=game.splash_rect.center)
        self.assertFalse(game.is_playing)
        self.step(config.EXPLOSION_STEPS_PER_FRAME * config.EXPLOSION_FRAMES)
        self.assertIs(game.menu_panel, game.assets.game_over_panel)
        self.assertEqual(game.score, 7)
        self.send(click, button=1, pos=(0, 0))
        self.assertFalse(game.is_playing)

        self.send(click, button=1, pos=game.splash_rect.center)
        self.assertTrue(game.is_playing)
        self.assertEqual(game.score, config.INITIAL_SCORE)
        self.assertEqual(game.lives, config.INITIAL_LIVES)
        self.assertFalse(game.ship.is_protected)
