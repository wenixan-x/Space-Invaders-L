import sys
import arcade
from PyQt6.QtWidgets import QApplication, QDialog

from database import Database
from auth_window import AuthDialog
from menu_views import MainMenuView, SCREEN_WIDTH, SCREEN_HEIGHT


def main():
    db = Database("space_game.db")

    qt_app = QApplication(sys.argv)
    auth_dialog = AuthDialog(db)

    if auth_dialog.exec() == QDialog.DialogCode.Accepted and auth_dialog.user_data:
        user_data = auth_dialog.user_data
        auth_dialog.close()
        del auth_dialog
        del qt_app

        window = arcade.Window(SCREEN_WIDTH, SCREEN_HEIGHT, "Cosmic Odyssey")
        menu_view = MainMenuView(user_data, db)
        window.show_view(menu_view)
        arcade.run()
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
