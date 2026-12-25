import os
import arcade
from arcade.gui import UIManager, UIFlatButton, UIBoxLayout, UIAnchorLayout
from database import Database

SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SKINS = [
    ("X-Перехватчик", os.path.join(BASE_DIR, "assets", "ship_xwing.png")),
    ("Штурмовик", ":resources:images/space_shooter/playerShip1_orange.png"),
    ("Фрегат", ":resources:images/space_shooter/playerShip1_green.png"),
]


class MainMenuView(arcade.View):
    def __init__(self, user_data, db):
        super().__init__()
        self.user = user_data
        self.db = db
        self.manager = UIManager()
        self.skin_index = self.user["skin"] % len(SKINS)
        self.ship_sprite = None

    def on_show_view(self):
        arcade.set_background_color(arcade.color.MIDNIGHT_BLUE)
        self.manager.enable()
        self.manager.clear()
        self.update_preview()

        v_box = UIBoxLayout(space_between=15)

        start_btn = UIFlatButton(text="В БОЙ", width=250, height=50)
        start_btn.on_click = self.start_game
        v_box.add(start_btn)

        skin_btn = UIFlatButton(text="Сменить корабль", width=250, height=45)
        skin_btn.on_click = self.change_skin
        v_box.add(skin_btn)

        stats_btn = UIFlatButton(text="Статистика", width=250, height=45)
        stats_btn.on_click = self.open_stats
        v_box.add(stats_btn)

        help_btn = UIFlatButton(text="Справка", width=250, height=45)
        help_btn.on_click = self.open_help
        v_box.add(help_btn)

        anchor = UIAnchorLayout()
        anchor.add(child=v_box, anchor_x="left", align_x=100, anchor_y="center")
        self.manager.add(anchor)

    def on_hide_view(self):
        self.manager.disable()

    def update_preview(self):
        _, path = SKINS[self.skin_index]
        scale = 0.18 if "assets" in path else 1.2
        self.ship_sprite = arcade.Sprite(path, scale=scale)
        self.ship_sprite.center_x = SCREEN_WIDTH * 0.7
        self.ship_sprite.center_y = SCREEN_HEIGHT * 0.5

    def on_draw(self):
        self.clear()
        self.manager.draw()

        arcade.draw_text("COSMIC ODYSSEY", 100, SCREEN_HEIGHT - 90,
                         arcade.color.CYAN, font_size=36, bold=True)
        arcade.draw_text(f"Пилот: {self.user['login']}", 100, SCREEN_HEIGHT - 130,
                         arcade.color.LIGHT_GRAY, font_size=18)

        if self.ship_sprite:
            arcade.draw_sprite(self.ship_sprite)
            name, _ = SKINS[self.skin_index]
            arcade.draw_text(f"Корабль: {name}", self.ship_sprite.center_x,
                             self.ship_sprite.center_y - 110,
                             arcade.color.WHITE, font_size=18, anchor_x="center")

    def change_skin(self, event):
        self.skin_index = (self.skin_index + 1) % len(SKINS)
        self.user["skin"] = self.skin_index
        self.db.update_skin(self.user["id"], self.skin_index)
        self.update_preview()

    def start_game(self, event):
        from game_view import GameView
        self.window.show_view(GameView(self.user, self.db))

    def open_stats(self, event):
        self.window.show_view(StatsView(self.user, self.db))

    def open_help(self, event):
        self.window.show_view(HelpView(self.user, self.db))


class StatsView(arcade.View):
    def __init__(self, user_data, db):
        super().__init__()
        self.user = user_data
        self.db = db
        self.best_dist = 0
        self.matches = []

    def on_show_view(self):
        arcade.set_background_color(arcade.color.DARK_SLATE_BLUE)
        self.best_dist, self.matches = self.db.get_user_stats(self.user["id"])

    def on_draw(self):
        self.clear()
        arcade.draw_text("СТАТИСТИКА", SCREEN_WIDTH / 2, SCREEN_HEIGHT - 80,
                         arcade.color.GOLD, font_size=32, anchor_x="center", bold=True)
        arcade.draw_text(f"Лучшая дистанция: {self.best_dist} м", SCREEN_WIDTH / 2, SCREEN_HEIGHT - 140,
                         arcade.color.WHITE, font_size=22, anchor_x="center")

        arcade.draw_text("Последние бои:", 120, SCREEN_HEIGHT - 210,
                         arcade.color.CYAN, font_size=20)

        if not self.matches:
            arcade.draw_text("Боев пока не было.", 120, SCREEN_HEIGHT - 260,
                             arcade.color.LIGHT_GRAY, font_size=16)
        else:
            y = SCREEN_HEIGHT - 260
            for idx, (dist, lvl, time_s, kills, date_str) in enumerate(self.matches, 1):
                line = f"{idx}. Ур. {lvl} | Дистанция: {dist} м | Время: {time_s:.1f} с | Врагов: {kills} | ({date_str[:16]})"
                arcade.draw_text(line, 120, y, arcade.color.WHITE, 16)
                y -= 40

        arcade.draw_text("ESC или клик мышью — назад в меню", SCREEN_WIDTH / 2, 50,
                         arcade.color.LIGHT_GRAY, font_size=16, anchor_x="center")

    def on_key_press(self, key, modifiers):
        if key == arcade.key.ESCAPE:
            self.window.show_view(MainMenuView(self.user, self.db))

    def on_mouse_press(self, x, y, button, modifiers):
        self.window.show_view(MainMenuView(self.user, self.db))


class HelpView(arcade.View):
    def __init__(self, user_data, db):
        super().__init__()
        self.user = user_data
        self.db = db

    def on_show_view(self):
        arcade.set_background_color(arcade.color.DARK_SLATE_BLUE)

    def on_draw(self):
        self.clear()
        arcade.draw_text("УПРАВЛЕНИЕ", SCREEN_WIDTH / 2, SCREEN_HEIGHT - 80,
                         arcade.color.CYAN, font_size=32, anchor_x="center", bold=True)

        lines = [
            "Мышь — полет и прицеливание",
            "ЛКМ — выстрел лазером",
            "ПКМ или E — энергетический щит",
            "ПРОБЕЛ или SHIFT — ускорение",
            "",
            "• Каждые 1000 м — новый уровень и улучшение оружия.",
            "• В конце каждого уровня появляется босс.",
            "• После боя создается отчет в .txt файле."
        ]

        y = SCREEN_HEIGHT - 160
        for line in lines:
            arcade.draw_text(line, 120, y, arcade.color.WHITE, 18)
            y -= 42

        arcade.draw_text("ESC или клик мышью — назад в меню", SCREEN_WIDTH / 2, 50,
                         arcade.color.LIGHT_GRAY, font_size=16, anchor_x="center")

    def on_key_press(self, key, modifiers):
        if key == arcade.key.ESCAPE:
            self.window.show_view(MainMenuView(self.user, self.db))

    def on_mouse_press(self, x, y, button, modifiers):
        self.window.show_view(MainMenuView(self.user, self.db))
