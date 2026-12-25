import math
import random
import arcade
from datetime import datetime
from menu_views import SCREEN_WIDTH, SCREEN_HEIGHT, SKINS

LEVEL_COLORS = [
    (10, 15, 35),
    (35, 10, 45),
    (45, 15, 15),
    (10, 40, 35),
]


class Laser(arcade.SpriteSolidColor):
    def __init__(self, start_x, start_y, target_x, target_y, speed=17, damage=1, color=arcade.color.CYAN, spread=0.0):
        super().__init__(width=4, height=30, color=color)
        self.center_x = start_x
        self.center_y = start_y
        self.damage = damage

        dx = target_x - start_x
        dy = target_y - start_y
        angle_rad = math.atan2(dy, dx) + math.radians(spread)

        self.change_x = math.cos(angle_rad) * speed
        self.change_y = math.sin(angle_rad) * speed
        self.angle = 90 - math.degrees(angle_rad)

    def update(self, delta_time=1 / 60):
        self.center_x += self.change_x
        self.center_y += self.change_y
        if (self.bottom > SCREEN_HEIGHT + 50 or self.top < -50 or
                self.right < -50 or self.left > SCREEN_WIDTH + 50):
            self.remove_from_sprite_lists()


class EnemyBullet(arcade.SpriteSolidColor):
    def __init__(self, x, y, speed_x, speed_y):
        super().__init__(width=4, height=22, color=arcade.color.RED_ORANGE)
        self.center_x = x
        self.center_y = y
        self.change_x = speed_x
        self.change_y = speed_y
        angle_rad = math.atan2(speed_y, speed_x)
        self.angle = 90 - math.degrees(angle_rad)

    def update(self, delta_time=1 / 60):
        self.center_x += self.change_x
        self.center_y += self.change_y
        if self.top < -50 or self.bottom > SCREEN_HEIGHT + 50:
            self.remove_from_sprite_lists()


class Enemy(arcade.Sprite):
    def __init__(self, enemy_type, x, y, level=1):
        self.enemy_type = enemy_type
        self.shoot_timer = 0.0
        bonus = (level - 1) * 0.25

        if enemy_type == "scout":
            super().__init__(":resources:images/space_shooter/playerShip1_green.png", 0.5)
            self.hp = 1
            self.speed_y = -3.8 - bonus
        elif enemy_type == "fighter":
            super().__init__(":resources:images/space_shooter/playerShip1_orange.png", 0.6)
            self.hp = 2 + (level // 4)
            self.speed_y = -2.3 - bonus
        elif enemy_type == "tank":
            super().__init__(":resources:images/space_shooter/meteorGrey_big1.png", 0.8)
            self.hp = 4 + (level // 2)
            self.speed_y = -1.3 - (bonus * 0.4)
        elif enemy_type == "boss":
            super().__init__(":resources:images/space_shooter/playerShip1_orange.png", 1.5)
            self.hp = 15 + level * 7
            self.max_hp = self.hp
            self.speed_y = -1.0
            self.change_x = 2.5 + (level * 0.25)

        self.center_x = x
        self.center_y = y
        self.angle = 180

    def update(self, delta_time=1 / 60):
        self.center_y += self.speed_y

        if self.enemy_type == "boss":
            if self.center_y <= SCREEN_HEIGHT - 120:
                self.center_y = SCREEN_HEIGHT - 120
            self.center_x += self.change_x
            if self.right > SCREEN_WIDTH - 40 or self.left < 40:
                self.change_x *= -1
        elif self.top < 0:
            self.remove_from_sprite_lists()


class Bonus(arcade.Sprite):
    def __init__(self, bonus_type, x, y):
        self.bonus_type = bonus_type
        img = ":resources:images/items/gemRed.png" if bonus_type == "hp" else ":resources:images/items/gemBlue.png"
        super().__init__(img, scale=0.55)
        self.center_x = x
        self.center_y = y
        self.change_y = -1.8

    def update(self, delta_time=1 / 60):
        self.center_y += self.change_y
        if self.top < 0:
            self.remove_from_sprite_lists()


class GameView(arcade.View):
    def __init__(self, user_data, db):
        super().__init__()
        self.user = user_data
        self.db = db

        self.player_list = arcade.SpriteList()
        self.enemy_list = arcade.SpriteList()
        self.player_bullets = arcade.SpriteList()
        self.enemy_bullets = arcade.SpriteList()
        self.bonus_list = arcade.SpriteList()

        _, skin_img = SKINS[self.user["skin"] % len(SKINS)]
        ship_scale = 0.085 if "assets" in skin_img else 0.7
        self.player = arcade.Sprite(skin_img, scale=ship_scale)
        self.player.center_x = SCREEN_WIDTH // 2
        self.player.center_y = 100
        self.player_list.append(self.player)

        self.mouse_x = self.player.center_x
        self.mouse_y = self.player.center_y + 100

        self.stars = [
            [random.randint(0, SCREEN_WIDTH), random.randint(0, SCREEN_HEIGHT), random.randint(1, 3), random.uniform(1.5, 4.5)]
            for _ in range(70)
        ]

        self.hp = 100
        self.energy = 100.0
        self.shield_active = False
        self.boost_active = False
        self.is_shooting = False
        self.reload_time = 0.0

        self.distance = 0.0
        self.level = 1
        self.banner_timer = 2.5
        self.survival_time = 0.0
        self.kills = {"scout": 0, "fighter": 0, "tank": 0, "boss": 0}

        self.next_wave = 450
        self.next_boss = 950
        self.spawn_timer = 0.0

        self.laser_snd = self.load_snd(":resources:sounds/laser1.wav")
        self.hit_snd = self.load_snd(":resources:sounds/hurt3.wav")
        self.shield_snd = self.load_snd(":resources:sounds/upgrade1.wav")
        self.lvl_snd = self.load_snd(":resources:sounds/coin1.wav")
        self.music = self.load_snd(":resources:music/funkyrobot.mp3")

        self.music_player = None
        if self.music:
            self.music_player = arcade.play_sound(self.music, volume=0.25, loop=True)

    def load_snd(self, path):
        try:
            return arcade.load_sound(path)
        except Exception:
            return None

    def play_snd(self, snd):
        if snd:
            arcade.play_sound(snd)

    def on_draw(self):
        self.clear()

        color_idx = (self.level - 1) % len(LEVEL_COLORS)
        arcade.set_background_color(LEVEL_COLORS[color_idx])

        for x, y, size, _ in self.stars:
            arcade.draw_circle_filled(x, y, size, arcade.color.WHITE)

        self.player_list.draw()
        self.enemy_list.draw()
        self.player_bullets.draw()
        self.enemy_bullets.draw()
        self.bonus_list.draw()

        arcade.draw_circle_outline(self.mouse_x, self.mouse_y, 10, arcade.color.CYAN, 1)

        if self.shield_active:
            arcade.draw_circle_outline(
                self.player.center_x, self.player.center_y, 55, arcade.color.CYAN, 3
            )

        for enemy in self.enemy_list:
            if enemy.enemy_type == "boss":
                bar_w = 300 * max(0, enemy.hp / enemy.max_hp)
                left = SCREEN_WIDTH / 2 - 150
                arcade.draw_lrbt_rectangle_filled(left, left + bar_w, SCREEN_HEIGHT - 38, SCREEN_HEIGHT - 22, arcade.color.RED)
                arcade.draw_text(f"БОСС УРОВНЯ {self.level}", SCREEN_WIDTH / 2, SCREEN_HEIGHT - 18, arcade.color.WHITE, 12, anchor_x="center")

        arcade.draw_text(f"УРОВЕНЬ: {self.level}", SCREEN_WIDTH - 170, SCREEN_HEIGHT - 35, arcade.color.GOLD, 20, bold=True)
        arcade.draw_text(f"Дистанция: {int(self.distance)} м", 20, SCREEN_HEIGHT - 30, arcade.color.WHITE, 16)
        arcade.draw_text(f"Прочность: {self.hp}%", 20, SCREEN_HEIGHT - 60, arcade.color.LIGHT_GREEN, 16)
        arcade.draw_text(f"Энергия: {int(self.energy)}%", 20, SCREEN_HEIGHT - 90, arcade.color.CYAN, 16)

        if self.banner_timer > 0:
            arcade.draw_text(
                f"УРОВЕНЬ {self.level}", SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 + 40,
                arcade.color.GOLD, 44, anchor_x="center", bold=True
            )
            w_info = "Оружие: Стандарт" if self.level == 1 else ("Оружие: Двойной луч" if self.level == 2 else "Оружие: Тройной луч")
            arcade.draw_text(
                w_info, SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2 - 10,
                arcade.color.CYAN, 20, anchor_x="center"
            )

    def on_update(self, delta_time):
        self.survival_time += delta_time

        if self.banner_timer > 0:
            self.banner_timer -= delta_time

        dist_speed = 75
        star_mult = 1.0

        if self.boost_active and self.energy > 0:
            dist_speed = 160
            star_mult = 2.8
            self.energy -= 12 * delta_time
        else:
            self.boost_active = False

        if self.shield_active and self.energy > 0:
            self.energy -= 10 * delta_time
        else:
            self.shield_active = False

        if not self.boost_active and not self.shield_active and self.energy < 100:
            self.energy = min(100.0, self.energy + 18 * delta_time)

        self.distance += dist_speed * delta_time

        new_lvl = int(self.distance // 1000) + 1
        if new_lvl > self.level:
            self.level = new_lvl
            self.banner_timer = 2.5
            self.hp = min(100, self.hp + 30)
            self.play_snd(self.lvl_snd)

        for star in self.stars:
            star[1] -= star[3] * star_mult
            if star[1] < 0:
                star[1] = SCREEN_HEIGHT
                star[0] = random.randint(0, SCREEN_WIDTH)

        dx = self.mouse_x - self.player.center_x
        dy = self.mouse_y - self.player.center_y

        self.player.center_x += max(-4.5, min(4.5, dx * 0.04))
        self.player.center_y += max(-3.5, min(3.5, dy * 0.03))

        self.player.center_x = max(40, min(SCREEN_WIDTH - 40, self.player.center_x))
        self.player.center_y = max(40, min(SCREEN_HEIGHT * 0.45, self.player.center_y))

        if abs(dx) > 5 or abs(dy) > 5:
            angle_rad = math.atan2(dy, dx)
            self.player.angle = 90 - math.degrees(angle_rad)

        if self.reload_time > 0:
            self.reload_time -= delta_time
        if self.is_shooting and self.reload_time <= 0:
            self.shoot()
            self.reload_time = 0.16

        self.spawn_enemies(delta_time)

        self.enemy_list.update()
        self.player_bullets.update()
        self.enemy_bullets.update()
        self.bonus_list.update()

        for enemy in self.enemy_list:
            enemy.shoot_timer += delta_time
            if enemy.enemy_type == "fighter" and enemy.shoot_timer >= 2.8:
                enemy.shoot_timer = 0
                self.enemy_bullets.append(EnemyBullet(enemy.center_x, enemy.bottom, 0, -5.5))
            elif enemy.enemy_type == "boss" and enemy.shoot_timer >= 1.6:
                enemy.shoot_timer = 0
                for vx in (-2.0, 0, 2.0):
                    self.enemy_bullets.append(EnemyBullet(enemy.center_x, enemy.bottom, vx, -6.0))

        self.check_hits()

    def shoot(self):
        self.play_snd(self.laser_snd)
        px, py = self.player.center_x, self.player.center_y
        tx, ty = self.mouse_x, self.mouse_y

        if abs(tx - px) < 3 and abs(ty - py) < 3:
            ty += 100

        if self.level == 1:
            self.player_bullets.append(Laser(px, py, tx, ty, speed=17, damage=1, color=arcade.color.CYAN))
        elif self.level == 2:
            self.player_bullets.append(Laser(px, py, tx, ty, speed=18, damage=1, color=arcade.color.ELECTRIC_BLUE, spread=-4))
            self.player_bullets.append(Laser(px, py, tx, ty, speed=18, damage=1, color=arcade.color.ELECTRIC_BLUE, spread=4))
        else:
            self.player_bullets.append(Laser(px, py, tx, ty, speed=19, damage=2, color=arcade.color.SPRING_GREEN, spread=0))
            self.player_bullets.append(Laser(px, py, tx, ty, speed=19, damage=1, color=arcade.color.CYAN, spread=-7))
            self.player_bullets.append(Laser(px, py, tx, ty, speed=19, damage=1, color=arcade.color.CYAN, spread=7))

    def spawn_enemies(self, delta_time):
        if self.distance >= self.next_boss:
            self.next_boss += 1000
            self.next_wave += 500
            boss = Enemy("boss", SCREEN_WIDTH // 2, SCREEN_HEIGHT + 50, self.level)
            self.enemy_list.append(boss)
            return

        if self.distance >= self.next_wave:
            self.next_wave += 500
            for i in range(4):
                x = 180 + i * 210
                enemy = Enemy(random.choice(["scout", "fighter"]), x, SCREEN_HEIGHT + 40, self.level)
                self.enemy_list.append(enemy)
            return

        self.spawn_timer += delta_time
        delay = max(0.85, 2.3 - (self.level * 0.15))
        if self.spawn_timer >= delay:
            self.spawn_timer = 0
            kind = random.choices(["scout", "fighter", "tank"], weights=[55, 30, 15])[0]
            enemy = Enemy(kind, random.randint(60, SCREEN_WIDTH - 60), SCREEN_HEIGHT + 30, self.level)
            self.enemy_list.append(enemy)

    def check_hits(self):
        for bullet in self.player_bullets:
            hits = arcade.check_for_collision_with_list(bullet, self.enemy_list)
            for enemy in hits:
                bullet.remove_from_sprite_lists()
                enemy.hp -= bullet.damage
                if enemy.hp <= 0:
                    self.kills[enemy.enemy_type] += 1
                    if enemy.enemy_type == "boss":
                        self.bonus_list.append(Bonus("hp", enemy.center_x - 25, enemy.center_y))
                        self.bonus_list.append(Bonus("energy", enemy.center_x + 25, enemy.center_y))
                    elif random.random() < 0.55:
                        b_type = random.choice(["hp", "energy"])
                        self.bonus_list.append(Bonus(b_type, enemy.center_x, enemy.center_y))
                    enemy.remove_from_sprite_lists()

        for bullet in arcade.check_for_collision_with_list(self.player, self.enemy_bullets):
            bullet.remove_from_sprite_lists()
            if not self.shield_active:
                self.hp -= 6
                self.play_snd(self.hit_snd)

        for enemy in arcade.check_for_collision_with_list(self.player, self.enemy_list):
            if enemy.enemy_type != "boss":
                enemy.remove_from_sprite_lists()
            if not self.shield_active:
                self.hp -= 10
                self.play_snd(self.hit_snd)

        for bonus in arcade.check_for_collision_with_list(self.player, self.bonus_list):
            if bonus.bonus_type == "hp":
                self.hp = min(100, self.hp + 35)
            else:
                self.energy = min(100.0, self.energy + 50)
            bonus.remove_from_sprite_lists()

        if self.hp <= 0:
            self.finish_game()

    def on_mouse_motion(self, x, y, dx, dy):
        self.mouse_x = x
        self.mouse_y = y

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        self.mouse_x = x
        self.mouse_y = y

    def on_mouse_press(self, x, y, button, modifiers):
        self.mouse_x = x
        self.mouse_y = y
        if button == arcade.MOUSE_BUTTON_LEFT:
            self.is_shooting = True
            if self.reload_time <= 0:
                self.shoot()
                self.reload_time = 0.16
        elif button == arcade.MOUSE_BUTTON_RIGHT and self.energy > 15:
            self.shield_active = not self.shield_active
            if self.shield_active:
                self.play_snd(self.shield_snd)

    def on_mouse_release(self, x, y, button, modifiers):
        if button == arcade.MOUSE_BUTTON_LEFT:
            self.is_shooting = False

    def on_key_press(self, key, modifiers):
        if key in (arcade.key.SPACE, arcade.key.LSHIFT, arcade.key.RSHIFT) and self.energy > 15:
            self.boost_active = True
        elif key == arcade.key.E and self.energy > 15:
            self.shield_active = not self.shield_active
            if self.shield_active:
                self.play_snd(self.shield_snd)

    def on_key_release(self, key, modifiers):
        if key in (arcade.key.SPACE, arcade.key.LSHIFT, arcade.key.RSHIFT):
            self.boost_active = False

    def finish_game(self):
        if self.music_player:
            arcade.stop_sound(self.music_player)

        total_kills = sum(self.kills.values())
        self.db.save_match(self.user["id"], self.distance, self.level, self.survival_time, total_kills)

        filename = f"report_{self.user['login']}_{datetime.now().strftime('%H%M%S')}.txt"
        report_text = (
            f"=== ОТЧЕТ О ПОЛЕТЕ: {self.user['login']} ===\n"
            f"Достигнутый уровень: {self.level}\n"
            f"Пройденная дистанция: {int(self.distance)} м\n"
            f"Время выживания: {self.survival_time:.1f} сек.\n"
            f"Уничтожено врагов: {total_kills}\n"
            f"  - Разведчики: {self.kills['scout']}\n"
            f"  - Истребители: {self.kills['fighter']}\n"
            f"  - Тяжелые корабли: {self.kills['tank']}\n"
            f"  - Боссы: {self.kills['boss']}\n"
        )
        with open(filename, "w", encoding="utf-8") as f:
            f.write(report_text)

        self.window.show_view(GameOverView(self.user, self.db, report_text, filename))


class GameOverView(arcade.View):
    def __init__(self, user_data, db, report_text, filename):
        super().__init__()
        self.user = user_data
        self.db = db
        self.report_text = report_text
        self.filename = filename

    def on_show_view(self):
        arcade.set_background_color(arcade.color.BLACK)

    def on_draw(self):
        self.clear()
        arcade.draw_text("КОРАБЛЬ УНИЧТОЖЕН", SCREEN_WIDTH / 2, SCREEN_HEIGHT - 80,
                         arcade.color.RED, 34, anchor_x="center", bold=True)

        y = SCREEN_HEIGHT - 160
        for line in self.report_text.split("\n"):
            arcade.draw_text(line, 250, y, arcade.color.WHITE, 18)
            y -= 35

        arcade.draw_text(f"Отчет сохранен: {self.filename}", SCREEN_WIDTH / 2, 130,
                         arcade.color.LIGHT_GREEN, 16, anchor_x="center")
        arcade.draw_text("Кликните мышью или нажмите ENTER для возврата в меню", SCREEN_WIDTH / 2, 70,
                         arcade.color.CYAN, 18, anchor_x="center")

    def on_key_press(self, key, modifiers):
        if key == arcade.key.ENTER:
            from menu_views import MainMenuView
            self.window.show_view(MainMenuView(self.user, self.db))

    def on_mouse_press(self, x, y, button, modifiers):
        from menu_views import MainMenuView
        self.window.show_view(MainMenuView(self.user, self.db))
