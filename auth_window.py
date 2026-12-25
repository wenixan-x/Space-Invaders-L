from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont


class AuthDialog(QDialog):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.user_data = None
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Вход в игру")
        self.setFixedSize(380, 260)

        self.setStyleSheet("""
            QDialog {
                background-color: #12182b;
                color: #ffffff;
            }
            QLineEdit {
                background-color: #1e2742;
                border: 1px solid #3b4d80;
                border-radius: 5px;
                padding: 8px;
                color: #ffffff;
                font-size: 14px;
            }
            QLineEdit:focus {
                border: 1px solid #00d2ff;
            }
            QPushButton {
                background-color: #2b5876;
                color: white;
                border-radius: 5px;
                padding: 8px 15px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3a7bd5;
            }
        """)

        layout = QVBoxLayout()
        layout.setSpacing(12)
        layout.setContentsMargins(25, 20, 25, 20)

        title = QLabel("COSMIC ODYSSEY")
        title.setFont(QFont("Arial", 18, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #00d2ff; margin-bottom: 5px;")
        layout.addWidget(title)

        self.login_input = QLineEdit()
        self.login_input.setPlaceholderText("Логин")
        layout.addWidget(self.login_input)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Пароль")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.password_input)

        btn_layout = QHBoxLayout()

        self.login_btn = QPushButton("Войти")
        self.login_btn.clicked.connect(self.on_login)
        btn_layout.addWidget(self.login_btn)

        self.reg_btn = QPushButton("Регистрация")
        self.reg_btn.setStyleSheet("background-color: #2e3b55;")
        self.reg_btn.clicked.connect(self.on_register)
        btn_layout.addWidget(self.reg_btn)

        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def on_login(self):
        login = self.login_input.text().strip()
        password = self.password_input.text().strip()

        if not login or not password:
            QMessageBox.warning(self, "Ошибка", "Введите логин и пароль")
            return

        user = self.db.login_user(login, password)
        if user:
            self.user_data = user
            self.accept()
        else:
            QMessageBox.critical(self, "Ошибка", "Неверный логин или пароль")

    def on_register(self):
        login = self.login_input.text().strip()
        password = self.password_input.text().strip()

        if len(login) < 3 or len(password) < 4:
            QMessageBox.warning(self, "Ошибка", "Логин от 3 символов, пароль от 4")
            return

        ok, msg = self.db.register_user(login, password)
        if ok:
            QMessageBox.information(self, "Готово", f"{msg}\nТеперь можно войти.")
        else:
            QMessageBox.warning(self, "Ошибка", msg)
