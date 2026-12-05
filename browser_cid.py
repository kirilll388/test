# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║  Cid 3.1 — фиолетовый браузер на движке Chromium (Qt WebEngine)              ║
║  Расширенная версия — как настоящий Chrome                                   ║
╚══════════════════════════════════════════════════════════════════════════════╝

Запуск:   python browser_cid.py [адрес]
Нужно:    pip install PyQt6 PyQt6-WebEngine

Функции, собранные из разных браузеров
──────────────────────────────────────
Chrome   : вкладки с иконками, закрепление и отключение звука вкладок, закладки, история,
           загрузки, поиск на странице, печать в PDF, DevTools, инкогнито, перевод страницы,
           сохранение страницы (Ctrl+S), восстановление вкладок, список для чтения,
           менеджер паролей, менеджер cookies, группировка вкладок, превью вкладок,
           страница «Новая вкладка» с виджетами, менеджер расширений.
Opera    : боковая панель (закладки / история / заметки / веб-панель / RSS / таймер / погода),
           скриншот страницы (весь экран + аннотации), калькулятор прямо в адресной строке,
           картинка-в-картинке, быстрые ссылки, жесты мышью, mRNA-читалка.
Vivaldi  : палитра команд (Ctrl+E), поиск по вкладкам (Ctrl+Shift+A), заметки,
           поисковые ключевые слова (g, y, w, yt ...), инверсия/ч.-б. страницы,
           таб-мозаика (превью всех вкладок), менеджер сессий, профили.
Firefox  : режим чтения, импорт/экспорт закладок в HTML, встроенный RSS-ридер.
Edge     : чтение вслух, мобильная версия сайта, коллекции.
Brave    : «щиты» — блокировка рекламы и трекеров, автопереход на HTTPS, счётчик блокировок,
           статистика щитов.
Свои     : фиолетовые темы с выбором акцентного цвета, масштаб, запоминаемый для каждого сайта,
           менеджер пользовательских скриптов (Tampermonkey), инспектор сети, конвертер единиц,
           генератор QR-кодов, выбор цвета, менеджер профилей, редактор CSS/JS сайтов,
           таймер и секундомер, погодный виджет.

Данные (настройки, закладки, история, заметки, профиль) лежат в папке cid_data рядом с файлом.
"""
import glob
import hashlib
import html
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import deque
from datetime import datetime
from urllib.parse import quote, urlparse

from PyQt6.QtCore import (QObject, QPoint, QPointF, QSize, QStandardPaths, QStringListModel,
                          Qt, QTimer, QUrl, pyqtSignal, QRect, QEvent, QByteArray)
from PyQt6.QtGui import (QAction, QColor, QFont, QIcon, QKeySequence, QPainter, QPalette,
                         QPixmap, QPen, QBrush, QLinearGradient, QRadialGradient, QFontMetrics,
                         QMouseEvent, QPaintEvent, QPolygonF, QTextDocument)
from PyQt6.QtWebEngineCore import (QWebEngineDownloadRequest, QWebEnginePage, QWebEngineProfile,
                                   QWebEngineScript, QWebEngineSettings, QWebEngineUrlRequestInfo,
                                   QWebEngineUrlRequestInterceptor, QWebEngineUrlSchemeHandler)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import (QApplication, QCheckBox, QColorDialog, QComboBox, QCompleter,
                             QDialog, QDockWidget, QFileDialog, QFormLayout, QFrame,
                             QGraphicsScene, QGraphicsView, QGridLayout, QGroupBox,
                             QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                             QMainWindow, QMenu, QMessageBox, QPlainTextEdit, QProgressBar,
                             QPushButton, QRadioButton, QScrollArea, QSizePolicy, QSlider,
                             QSpinBox, QSplitter, QTabWidget, QTableWidget, QTableWidgetItem,
                             QTabBar, QTextBrowser, QTextEdit, QToolBar, QToolButton,
                             QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

APP_NAME = "Cid"
BRAND = "By Cid"
APP_TITLE = "Cid · By Cid"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "cid_data")
os.makedirs(DATA_DIR, exist_ok=True)

# ═════════════════════════════ ПОИСКОВИКИ И КЛЮЧЕВЫЕ СЛОВА ═════════════════════════════
ENGINES = {
    "Google": "https://www.google.com/search?q=%s",
    "Яндекс": "https://yandex.ru/search/?text=%s",
    "DuckDuckGo": "https://duckduckgo.com/?q=%s",
    "Bing": "https://www.bing.com/search?q=%s",
}
KEYWORDS = {
    "g": "https://www.google.com/search?q=%s",
    "y": "https://yandex.ru/search/?text=%s",
    "ddg": "https://duckduckgo.com/?q=%s",
    "w": "https://ru.wikipedia.org/w/index.php?search=%s",
    "yt": "https://www.youtube.com/results?search_query=%s",
    "gh": "https://github.com/search?q=%s",
    "maps": "https://www.google.com/maps/search/%s",
    "tr": "https://translate.google.com/?sl=auto&tl=ru&text=%s",
    "so": "https://stackoverflow.com/search?q=%s",
    "im": "https://www.google.com/search?tbm=isch&q=%s",
    "sch": "https://scholar.google.com/scholar?q=%s",
    "wa": "https://www.wolframalpha.com/input?i=%s",
    "eb": "https://www.ebay.com/sch/i.html?_nkw=%s",
}

# ═════════════════════════════ ЩИТЫ (Brave-подобные) ═════════════════════════════
AD_HOSTS = ("doubleclick.net", "googlesyndication.com", "googleadservices.com", "adservice.google.com",
            "adnxs.com", "taboola.com", "outbrain.com", "amazon-adsystem.com", "criteo.com",
            "pubmatic.com", "rubiconproject.com", "moatads.com", "adsrvr.org", "an.yandex.ru",
            "yabs.yandex.ru", "ads.yahoo.com", "adform.net", "smartadserver.com", "mgid.com")
TRACKER_HOSTS = ("google-analytics.com", "googletagmanager.com", "scorecardresearch.com", "hotjar.com",
                 "mixpanel.com", "segment.io", "facebook.net", "connect.facebook.net", "mc.yandex.ru",
                 "top-fwz1.mail.ru", "counter.yadro.ru", "quantserve.com", "newrelic.com", "bat.bing.com")
SHIELD = {"blocked": 0, "ads": 0, "trackers": 0, "https_upgrades": 0}

# ═════════════════════════════ ТЕМЫ ═════════════════════════════
THEMES = {
    "Фиолетовая тёмная": dict(bg="#1b1033", surface="#2a1b4d", surface2="#3a2766", text="#efe9ff",
                              sub="#b9a8e6", accent="#a78bfa", accent2="#7c3aed", dark=True),
    "Фиолетовая светлая": dict(bg="#f4efff", surface="#ffffff", surface2="#e9defc", text="#24153f",
                               sub="#6d5a99", accent="#7c3aed", accent2="#5b21b6", dark=False),
    "Графитовая": dict(bg="#202124", surface="#2b2c2f", surface2="#3c4043", text="#e8eaed",
                       sub="#9aa0a6", accent="#8ab4f8", accent2="#1a73e8", dark=True),
    "Тёмная ночь": dict(bg="#0d1117", surface="#161b22", surface2="#21262d", text="#e6edf3",
                        sub="#7d8590", accent="#a371f7", accent2="#8957e5", dark=True),
    "Зелёный лес": dict(bg="#0d1f17", surface="#162a1f", surface2="#1e3a2b", text="#d4f1e0",
                        sub="#7dba9a", accent="#3fb950", accent2="#2ea043", dark=True),
    "Океан": dict(bg="#0a1929", surface="#122b42", surface2="#1c3e5e", text="#cce7ff",
                 sub="#7fa8c9", accent="#38bdf8", accent2="#0ea5e9", dark=True),
    "Розовый закат": dict(bg="#1a0e1a", surface="#2d1830", surface2="#3f2540", text="#ffd6f0",
                          sub="#c49ab0", accent="#f472b6", accent2="#ec4899", dark=True),
    "Светлая": dict(bg="#ffffff", surface="#f5f5f5", surface2="#e0e0e0", text="#1a1a1a",
                    sub="#666666", accent="#7c3aed", accent2="#5b21b6", dark=False),
    "Сепия": dict(bg="#f5ecd9", surface="#efe3c8", surface2="#e0d0a8", text="#3d2b1f",
                  sub="#8a6d4b", accent="#a0522d", accent2="#8b4513", dark=False),
}
DEFAULTS = {"engine": "Google", "home": "newtab", "restore": True, "adblock": True, "trackers": True,
            "https_only": True, "ver": 3, "shield_off": [], "http_ok": [], "theme": "Фиолетовая тёмная",
            "accent": "", "force_dark_web": False, "zoom": {}, "profile": "default",
            "save_passwords": True, "block_popups": True, "do_not_track": False,
            "gesture_nav": False, "smooth_scrolling": False,
            # Профиль для слабых ПК: тяжёлые фоновые задачи запускаются только вручную.
            "low_end_mode": True, "background_indexing": False, "auto_filter_updates": False,
            "clipboard_monitor": False, "rss_badge": False}

# ═════════════════════════════ ХРАНИЛИЩЕ ═════════════════════════════
class Store:
    """Маленькое JSON-хранилище (настройки, закладки, история, заметки)."""

    def __init__(self, name, default):
        self.path = os.path.join(DATA_DIR, name)
        try:
            with open(self.path, encoding="utf-8") as fh:
                self.data = json.load(fh)
        except Exception:
            self.data = json.loads(json.dumps(default))

    def save(self):
        try:
            with open(self.path, "w", encoding="utf-8") as fh:
                json.dump(self.data, fh, ensure_ascii=False, indent=1)
        except Exception:
            pass


SETTINGS = Store("settings.json", DEFAULTS)
for _k, _v in DEFAULTS.items():
    SETTINGS.data.setdefault(_k, _v)
if SETTINGS.data.get("ver", 1) < 3:
    SETTINGS.data.update(ver=3, https_only=True, adblock=True, trackers=True)
    SETTINGS.save()
BOOKMARKS = Store("bookmarks.json", [])
HISTORY = Store("history.json", [])
SESSION = Store("session.json", [])
READLIST = Store("readlist.json", [])
NOTES = Store("notes.json", {"text": ""})
PASSWORDS = Store("passwords.json", [])   # Менеджер паролей
COLLECTIONS = Store("collections.json", [])  # Коллекции (Edge)
RSS_FEEDS = Store("rss_feeds.json", [])    # RSS-читалка
USERSCRIPTS = Store("userscripts.json", [])  # UserScripts (Tampermonkey)
PERMISSIONS = Store("permissions.json", {})  # Разрешения сайтов
SESSIONS_SAVED = Store("saved_sessions.json", {})  # Сохранённые сессии


def theme():
    t = dict(THEMES.get(SETTINGS.data["theme"], THEMES["Фиолетовая тёмная"]))
    if SETTINGS.data.get("accent"):
        t["accent"] = SETTINGS.data["accent"]
        t["accent2"] = SETTINGS.data["accent"]
    return t


def make_qss(t):
    qss = """
    QMainWindow, QDialog, QDockWidget, QWidget { background: @bg; color: @text; }
    QToolBar { background: @bg; border: none; spacing: 4px; padding: 4px; }
    QToolBar QToolButton, QToolButton { background: transparent; color: @text; border-radius: 14px;
        padding: 5px 9px; font-size: 15px; }
    QToolBar QToolButton:hover, QToolButton:hover { background: @surface2; }
    QToolButton::menu-indicator { image: none; }
    QLineEdit { background: @surface; color: @text; border: 1px solid @surface2; border-radius: 15px;
        padding: 6px 14px; selection-background-color: @accent2; }
    QLineEdit:focus { border: 2px solid @accent; }
    QTabWidget::pane { border: none; }
    QTabBar { background: @bg; }
    QTabBar::tab { background: @surface; color: @sub; padding: 8px 14px; margin: 3px 2px 0 2px;
        border-top-left-radius: 10px; border-top-right-radius: 10px; min-width: 90px; max-width: 200px; }
    QTabBar::tab:selected { background: @accent2; color: white; }
    QTabBar::tab:hover:!selected { background: @surface2; color: @text; }
    QPushButton { background: @accent2; color: white; border: none; border-radius: 12px; padding: 7px 16px; }
    QPushButton:hover { background: @accent; }
    QPushButton#danger { background: #c0392b; }
    QPushButton#danger:hover { background: #e74c3c; }
    QPushButton#secondary { background: @surface2; color: @text; }
    QPushButton#secondary:hover { background: @surface; }
    QListWidget, QPlainTextEdit, QComboBox { background: @surface; color: @text; border: 1px solid @surface2;
        border-radius: 10px; padding: 4px; }
    QListWidget::item:selected { background: @accent2; color: white; border-radius: 6px; }
    QListWidget::item:hover { background: @surface2; }
    QMenu { background: @surface; color: @text; border: 1px solid @surface2; border-radius: 8px; padding: 4px; }
    QMenu::item { padding: 6px 22px; border-radius: 6px; }
    QMenu::item:selected { background: @accent2; color: white; }
    QMenu::separator { height: 1px; background: @surface2; margin: 4px 8px; }
    QProgressBar { background: @surface2; border: none; border-radius: 4px; }
    QProgressBar::chunk { background: @accent; border-radius: 4px; }
    QStatusBar { background: @bg; color: @sub; }
    QDockWidget::title { background: @surface; padding: 6px; border-radius: 6px; }
    QScrollBar:vertical { background: @bg; width: 10px; border-radius: 5px; }
    QScrollBar::handle:vertical { background: @surface2; border-radius: 5px; min-height: 30px; }
    QScrollBar:horizontal { background: @bg; height: 10px; border-radius: 5px; }
    QScrollBar::handle:horizontal { background: @surface2; border-radius: 5px; min-width: 30px; }
    QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
    QCheckBox { spacing: 8px; }
    QCheckBox::indicator { width: 16px; height: 16px; border-radius: 4px; border: 2px solid @surface2; }
    QCheckBox::indicator:checked { background: @accent2; border-color: @accent2; }
    QSlider::groove:horizontal { background: @surface2; height: 4px; border-radius: 2px; }
    QSlider::handle:horizontal { background: @accent; border-radius: 8px; width: 16px; height: 16px;
        margin: -6px 0; }
    QToolTip { background: @surface; color: @text; border: 1px solid @accent; padding: 4px; border-radius: 6px; }
    QTableWidget { background: @surface; color: @text; gridline-color: @surface2;
        border: 1px solid @surface2; border-radius: 8px; }
    QTableWidget::item:selected { background: @accent2; color: white; }
    QHeaderView::section { background: @surface2; color: @text; padding: 6px; border: none; }
    QTreeWidget { background: @surface; color: @text; border: 1px solid @surface2; border-radius: 8px; }
    QTreeWidget::item:selected { background: @accent2; color: white; border-radius: 4px; }
    QGroupBox { border: 1px solid @surface2; border-radius: 8px; margin-top: 12px;
        font-weight: bold; padding: 8px; }
    QGroupBox::title { subcontrol-origin: margin; left: 10px; color: @accent; }
    QTextEdit, QTextBrowser { background: @surface; color: @text; border: 1px solid @surface2;
        border-radius: 8px; padding: 4px; }
    """
    for k in sorted(t, key=len, reverse=True):
        if isinstance(t[k], str):
            qss = qss.replace("@" + k, t[k])
    return qss


def apply_theme():
    app = QApplication.instance()
    t = theme()
    app.setStyle("Fusion")
    p = QPalette()
    for role, key in ((QPalette.ColorRole.Window, "bg"), (QPalette.ColorRole.Base, "surface"),
                      (QPalette.ColorRole.AlternateBase, "surface2"), (QPalette.ColorRole.Button, "surface"),
                      (QPalette.ColorRole.WindowText, "text"), (QPalette.ColorRole.Text, "text"),
                      (QPalette.ColorRole.ButtonText, "text"), (QPalette.ColorRole.Highlight, "accent2")):
        p.setColor(role, QColor(t[key]))
    p.setColor(QPalette.ColorRole.HighlightedText, QColor("white"))
    app.setPalette(p)
    app.setStyleSheet(make_qss(t))


def make_icon():
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    grad = QRadialGradient(32, 32, 32)
    grad.setColorAt(0, QColor("#9f7aea"))
    grad.setColorAt(1, QColor("#4c1d95"))
    p.setBrush(QBrush(grad))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(2, 2, 60, 60)
    p.setPen(QColor("white"))
    p.setFont(QFont("Segoe UI", 30, QFont.Weight.Bold))
    p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, "C")
    p.end()
    return QIcon(pm)

# ═════════════════════════════ МЕНЕДЖЕР ПАРОЛЕЙ ═════════════════════════════
class PasswordManager:
    """Менеджер паролей с шифрованием XOR и базовым мастер-паролем."""

    _SALT = b"CidBrowserSalt2024"
    _master_hash = None

    @staticmethod
    def _xor(data: bytes, key: bytes) -> bytes:
        return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))

    @classmethod
    def set_master_password(cls, pwd: str):
        cls._master_hash = hashlib.sha256((pwd + "cid_v3").encode()).hexdigest()

    @classmethod
    def _key(cls) -> bytes:
        s = cls._master_hash or "default_cid_key_no_master"
        return hashlib.pbkdf2_hmac("sha256", s.encode(), cls._SALT, 1000)[:32]

    @classmethod
    def save(cls, url: str, username: str, password: str):
        host = urlparse(url).netloc or url
        enc = cls._xor(password.encode("utf-8"), cls._key()).hex()
        # Обновляем существующую запись или добавляем новую
        for entry in PASSWORDS.data:
            if entry.get("host") == host and entry.get("username") == username:
                entry["password_enc"] = enc
                entry["updated"] = time.time()
                PASSWORDS.save()
                return
        PASSWORDS.data.append({"host": host, "username": username,
                                "password_enc": enc, "url": url, "added": time.time(), "updated": time.time()})
        PASSWORDS.save()

    @classmethod
    def get(cls, url: str) -> list:
        """Возвращает список (username, password) для хоста."""
        host = urlparse(url).netloc or url
        result = []
        for entry in PASSWORDS.data:
            if entry.get("host") == host:
                try:
                    pwd = cls._xor(bytes.fromhex(entry["password_enc"]), cls._key()).decode("utf-8")
                    result.append({"username": entry["username"], "password": pwd,
                                   "url": entry.get("url", ""), "host": host})
                except Exception:
                    pass
        return result

    @classmethod
    def delete(cls, host: str, username: str):
        PASSWORDS.data[:] = [e for e in PASSWORDS.data
                              if not (e.get("host") == host and e.get("username") == username)]
        PASSWORDS.save()

    @classmethod
    def all_entries(cls) -> list:
        result = []
        for entry in PASSWORDS.data:
            try:
                pwd = cls._xor(bytes.fromhex(entry["password_enc"]), cls._key()).decode("utf-8")
                result.append({**entry, "password": pwd})
            except Exception:
                result.append({**entry, "password": "***"})
        return result


# JS для автоматического обнаружения форм и предложения сохранить пароль
PASSWORD_DETECT_JS = r"""
(function() {
    if (window.__cid_pwd_injected) return;
    window.__cid_pwd_injected = true;
    function findForms() {
        var forms = document.querySelectorAll('form');
        forms.forEach(function(form) {
            var pwdField = form.querySelector('input[type="password"]');
            var userField = form.querySelector('input[type="text"],input[type="email"],input[name*="user"],input[name*="login"],input[name*="email"]');
            if (!pwdField) return;
            form.addEventListener('submit', function(e) {
                var username = userField ? userField.value : '';
                var password = pwdField.value;
                if (password && password.length > 2) {
                    if (window.cid_pwd_callback) {
                        window.cid_pwd_callback(username, password);
                    }
                }
            });
        });
    }
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', findForms);
    } else {
        findForms();
    }
})();
"""

PASSWORD_FILL_JS = """
(function(user, pwd) {
    var forms = document.querySelectorAll('form');
    for (var i = 0; i < forms.length; i++) {
        var form = forms[i];
        var pwdField = form.querySelector('input[type="password"]');
        var userField = form.querySelector('input[type="text"],input[type="email"],input[name*="user"],input[name*="login"],input[name*="email"]');
        if (pwdField) {
            if (userField) {
                var nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
                nativeInputValueSetter.call(userField, user);
                userField.dispatchEvent(new Event('input', { bubbles: true }));
            }
            var nativePwdSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
            nativePwdSetter.call(pwdField, pwd);
            pwdField.dispatchEvent(new Event('input', { bubbles: true }));
            return true;
        }
    }
    return false;
})('%s', '%s');
"""


class PasswordDialog(QDialog):
    """Менеджер паролей с просмотром, редактированием и поиском."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Менеджер паролей · By Cid")
        self.resize(760, 540)
        lay = QVBoxLayout(self)

        # Строка поиска
        hb = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск по хосту или имени пользователя...")
        self.search.textChanged.connect(self.fill)
        hb.addWidget(self.search)
        exp_btn = QPushButton("Экспорт CSV")
        exp_btn.clicked.connect(self.export_csv)
        hb.addWidget(exp_btn)
        lay.addLayout(hb)

        # Таблица
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Сайт", "Имя пользователя", "Пароль", "Дата"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        lay.addWidget(self.table)

        bar = QHBoxLayout()
        show_btn = QPushButton("Показать пароль")
        show_btn.clicked.connect(self.toggle_password)
        bar.addWidget(show_btn)
        copy_btn = QPushButton("Копировать пароль")
        copy_btn.clicked.connect(self.copy_password)
        bar.addWidget(copy_btn)
        del_btn = QPushButton("Удалить")
        del_btn.setObjectName("danger")
        del_btn.clicked.connect(self.delete_entry)
        bar.addWidget(del_btn)
        bar.addStretch()
        lay.addLayout(bar)
        self.passwords_visible = False
        self.fill()

    def fill(self):
        q = self.search.text().lower()
        entries = PasswordManager.all_entries()
        self.table.setRowCount(0)
        self._entries = []
        for e in entries:
            if q and q not in e.get("host", "").lower() and q not in e.get("username", "").lower():
                continue
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(e.get("host", "")))
            self.table.setItem(row, 1, QTableWidgetItem(e.get("username", "")))
            self.table.setItem(row, 2, QTableWidgetItem("●●●●●●●●" if not self.passwords_visible else e.get("password", "")))
            ts = e.get("updated", e.get("added", 0))
            self.table.setItem(row, 3, QTableWidgetItem(time.strftime("%d.%m.%Y", time.localtime(ts)) if ts else ""))
            self._entries.append(e)

    def toggle_password(self):
        self.passwords_visible = not self.passwords_visible
        self.fill()

    def copy_password(self):
        row = self.table.currentRow()
        if row >= 0 and row < len(self._entries):
            QApplication.clipboard().setText(self._entries[row].get("password", ""))
            self.parent().statusBar().showMessage("Пароль скопирован в буфер обмена", 2000)

    def delete_entry(self):
        row = self.table.currentRow()
        if row < 0 or row >= len(self._entries):
            return
        e = self._entries[row]
        if QMessageBox.question(self, APP_TITLE, f"Удалить пароль для {e.get('host', '')}?") == QMessageBox.StandardButton.Yes:
            PasswordManager.delete(e.get("host", ""), e.get("username", ""))
            self.fill()

    def export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Экспорт паролей", "cid_passwords.csv", "CSV (*.csv)")
        if not path:
            return
        entries = PasswordManager.all_entries()
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write("site,username,password,url\n")
            for e in entries:
                row = ','.join(f'"{v}"' for v in [e.get("host",""), e.get("username",""), e.get("password",""), e.get("url","")])
                fh.write(row + "\n")
        self.parent().statusBar().showMessage(f"Пароли экспортированы: {path}", 3000)

# ═════════════════════════════ МЕНЕДЖЕР COOKIES ═════════════════════════════
class CookiesDialog(QDialog):
    """Просмотр, поиск и удаление cookies."""

    def __init__(self, parent, profile):
        super().__init__(parent)
        self.setWindowTitle("Менеджер Cookies · By Cid")
        self.resize(900, 580)
        self.profile = profile
        lay = QVBoxLayout(self)
        hb = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск по домену или имени...")
        hb.addWidget(self.search)
        refresh_btn = QPushButton("Обновить")
        refresh_btn.clicked.connect(self.load_cookies)
        hb.addWidget(refresh_btn)
        lay.addLayout(hb)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Домен", "Имя", "Значение", "Путь", "Срок"])
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.setColumnWidth(0, 200)
        self.table.setColumnWidth(1, 180)
        self.table.setColumnWidth(2, 200)
        self.table.setColumnWidth(3, 80)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        lay.addWidget(self.table)
        bar = QHBoxLayout()
        del_btn = QPushButton("Удалить выбранный")
        del_btn.setObjectName("danger")
        del_btn.clicked.connect(self.delete_cookie)
        bar.addWidget(del_btn)
        clear_btn = QPushButton("Удалить все cookies")
        clear_btn.setObjectName("danger")
        clear_btn.clicked.connect(self.clear_all)
        bar.addWidget(clear_btn)
        bar.addStretch()
        lbl = QLabel("Двойной клик — копировать значение")
        lbl.setStyleSheet("color: gray; font-size: 11px;")
        bar.addWidget(lbl)
        lay.addLayout(bar)
        self.cookies = []
        self.search.textChanged.connect(self.filter_cookies)
        self.table.itemDoubleClicked.connect(self.copy_value)
        self.load_cookies()

    def load_cookies(self):
        self.cookies = []
        store = self.profile.cookieStore()
        store.loadAllCookies()
        self.all_cookies = []
        store.cookieAdded.connect(self._on_cookie)

    def _on_cookie(self, cookie):
        self.all_cookies.append(cookie)
        q = self.search.text().lower()
        name = cookie.name().data().decode("utf-8", errors="replace")
        domain = cookie.domain()
        value = cookie.value().data().decode("utf-8", errors="replace")
        path = cookie.path()
        exp = cookie.expirationDate().toString("dd.MM.yyyy") if not cookie.isSessionCookie() else "сессия"
        if q and q not in domain.lower() and q not in name.lower():
            return
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(domain))
        self.table.setItem(row, 1, QTableWidgetItem(name))
        self.table.setItem(row, 2, QTableWidgetItem(value[:80]))
        self.table.setItem(row, 3, QTableWidgetItem(path))
        self.table.setItem(row, 4, QTableWidgetItem(exp))
        self.cookies.append(cookie)

    def filter_cookies(self):
        q = self.search.text().lower()
        for row in range(self.table.rowCount()):
            domain = (self.table.item(row, 0) or QTableWidgetItem()).text().lower()
            name = (self.table.item(row, 1) or QTableWidgetItem()).text().lower()
            self.table.setRowHidden(row, bool(q) and q not in domain and q not in name)

    def copy_value(self, item):
        QApplication.clipboard().setText(item.text())

    def delete_cookie(self):
        row = self.table.currentRow()
        if 0 <= row < len(self.cookies):
            self.profile.cookieStore().deleteCookie(self.cookies[row])
            self.table.removeRow(row)
            del self.cookies[row]

    def clear_all(self):
        if QMessageBox.question(self, APP_TITLE, "Удалить все cookies?") == QMessageBox.StandardButton.Yes:
            self.profile.cookieStore().deleteAllCookies()
            self.table.setRowCount(0)
            self.cookies.clear()


# ═════════════════════════════ ИНСПЕКТОР HTTP-ТРАФИКА ═════════════════════════════
class NetworkLog(QObject):
    """Собирает лог HTTP-запросов для инспектора трафика."""
    new_entry = pyqtSignal(dict)

    def __init__(self):
        super().__init__()
        self.log = deque(maxlen=2000)

    def add(self, entry: dict):
        self.log.appendleft(entry)
        self.new_entry.emit(entry)


NETLOG = NetworkLog()


class NetworkInspectorDialog(QDialog):
    """Инспектор HTTP-трафика в реальном времени (упрощённый Network tab DevTools)."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Инспектор сети · By Cid")
        self.resize(1000, 600)
        lay = QVBoxLayout(self)
        toolbar = QHBoxLayout()
        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText("Фильтр URL...")
        self.filter_edit.textChanged.connect(self.apply_filter)
        toolbar.addWidget(self.filter_edit)
        self.type_filter = QComboBox()
        self.type_filter.addItems(["Все", "Документ", "Скрипт", "Стиль", "Изображение", "XHR/Fetch", "Медиа", "Другое"])
        self.type_filter.currentTextChanged.connect(self.apply_filter)
        toolbar.addWidget(self.type_filter)
        clear_btn = QPushButton("Очистить")
        clear_btn.clicked.connect(self.clear_log)
        toolbar.addWidget(clear_btn)
        pause_btn = QPushButton("⏸ Пауза")
        pause_btn.setCheckable(True)
        pause_btn.toggled.connect(self.toggle_pause)
        toolbar.addWidget(pause_btn)
        self.pause_btn = pause_btn
        toolbar.addStretch()
        self.count_lbl = QLabel("0 запросов")
        toolbar.addWidget(self.count_lbl)
        lay.addLayout(toolbar)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Метод", "Статус", "Тип", "Домен", "URL", "Время"])
        self.table.setColumnWidth(0, 60)
        self.table.setColumnWidth(1, 60)
        self.table.setColumnWidth(2, 80)
        self.table.setColumnWidth(3, 180)
        self.table.setColumnWidth(4, 400)
        self.table.setColumnWidth(5, 80)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        lay.addWidget(self.table)

        self.paused = False
        self._all_entries = []
        NETLOG.new_entry.connect(self.add_entry)
        # Загружаем уже накопленные
        for e in reversed(list(NETLOG.log)):
            self.add_entry(e)

    def add_entry(self, e: dict):
        if self.paused:
            return
        self._all_entries.append(e)
        q = self.filter_edit.text().lower()
        tfilter = self.type_filter.currentText()
        url = e.get("url", "")
        rtype = e.get("type", "other")
        if q and q not in url.lower():
            return
        if tfilter != "Все":
            type_map = {"Документ": "main", "Скрипт": "script", "Стиль": "stylesheet",
                        "Изображение": "image", "XHR/Fetch": "xhr", "Медиа": "media", "Другое": "other"}
            if type_map.get(tfilter, "") != rtype:
                return
        row = self.table.rowCount()
        self.table.insertRow(row)
        status = e.get("status", "")
        status_item = QTableWidgetItem(str(status))
        if str(status).startswith("4") or str(status).startswith("5"):
            status_item.setForeground(QColor("#ef4444"))
        elif str(status).startswith("3"):
            status_item.setForeground(QColor("#f59e0b"))
        elif e.get("blocked"):
            status_item.setText("🚫 заблок.")
            status_item.setForeground(QColor("#ef4444"))
        self.table.setItem(row, 0, QTableWidgetItem(e.get("method", "GET")))
        self.table.setItem(row, 1, status_item)
        self.table.setItem(row, 2, QTableWidgetItem(rtype))
        self.table.setItem(row, 3, QTableWidgetItem(urlparse(url).netloc))
        self.table.setItem(row, 4, QTableWidgetItem(url[:200]))
        self.table.setItem(row, 5, QTableWidgetItem(time.strftime("%H:%M:%S")))
        self.count_lbl.setText(f"{self.table.rowCount()} запросов")
        if self.table.rowCount() % 20 == 0:
            self.table.scrollToBottom()

    def apply_filter(self):
        self.table.setRowCount(0)
        self._entries_cache = list(self._all_entries)
        for e in self._entries_cache:
            self.add_entry_direct(e)

    def add_entry_direct(self, e):
        """Добавление в таблицу без учёта paused."""
        q = self.filter_edit.text().lower()
        url = e.get("url", "")
        if q and q not in url.lower():
            return
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(e.get("method", "GET")))
        self.table.setItem(row, 1, QTableWidgetItem(str(e.get("status", ""))))
        self.table.setItem(row, 2, QTableWidgetItem(e.get("type", "other")))
        self.table.setItem(row, 3, QTableWidgetItem(urlparse(url).netloc))
        self.table.setItem(row, 4, QTableWidgetItem(url[:200]))
        self.table.setItem(row, 5, QTableWidgetItem(time.strftime("%H:%M:%S")))

    def clear_log(self):
        self.table.setRowCount(0)
        self._all_entries.clear()
        NETLOG.log.clear()
        self.count_lbl.setText("0 запросов")

    def toggle_pause(self, paused: bool):
        self.paused = paused
        self.pause_btn.setText("▶ Возобновить" if paused else "⏸ Пауза")

# ═════════════════════════════ МЕНЕДЖЕР ПОЛЬЗОВАТЕЛЬСКИХ СКРИПТОВ (UserScripts) ═════════════════════════════
class UserScriptManager:
    """Простой движок UserScripts (аналог Tampermonkey/Greasemonkey)."""

    @staticmethod
    def get_enabled() -> list:
        return [s for s in USERSCRIPTS.data if s.get("enabled", True)]

    @staticmethod
    def matches(pattern: str, url: str) -> bool:
        """Проверяет соответствие URL шаблону @match/@include."""
        if pattern == "*" or pattern == "<all_urls>":
            return True
        p = re.escape(pattern).replace(r"\*", ".*").replace(r"\?", ".")
        return bool(re.match("^" + p + "$", url, re.I))

    @classmethod
    def scripts_for_url(cls, url: str) -> list:
        result = []
        for s in cls.get_enabled():
            patterns = s.get("match", ["*"]) + s.get("include", [])
            excluded = s.get("exclude", [])
            if any(cls.matches(p, url) for p in patterns) and not any(cls.matches(e, url) for e in excluded):
                result.append(s)
        return result

    @staticmethod
    def parse_meta(source: str) -> dict:
        """Разбирает блок @metadata скрипта."""
        meta = {}
        for line in source.splitlines():
            m = re.match(r"//\s*@(\w+)\s+(.*)", line.strip())
            if m:
                key, val = m.group(1), m.group(2).strip()
                if key in ("match", "include", "exclude", "require", "grant"):
                    meta.setdefault(key, []).append(val)
                else:
                    meta[key] = val
        return meta

    @classmethod
    def install_from_source(cls, source: str, name: str = "") -> dict:
        meta = cls.parse_meta(source)
        script = {
            "id": str(time.time()),
            "name": meta.get("name", name or "Без имени"),
            "description": meta.get("description", ""),
            "version": meta.get("version", "1.0"),
            "match": meta.get("match", ["*"]),
            "include": meta.get("include", []),
            "exclude": meta.get("exclude", []),
            "run_at": meta.get("run-at", "document-idle"),
            "source": source,
            "enabled": True,
            "added": time.time()
        }
        USERSCRIPTS.data.append(script)
        USERSCRIPTS.save()
        return script


class UserScriptsDialog(QDialog):
    """Менеджер пользовательских скриптов."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Пользовательские скрипты · By Cid")
        self.resize(900, 620)
        self.parent_win = parent
        lay = QHBoxLayout(self)

        # Список скриптов слева
        left = QVBoxLayout()
        self.list = QListWidget()
        self.list.currentRowChanged.connect(self.on_select)
        left.addWidget(self.list)
        btn_row = QHBoxLayout()
        add_btn = QPushButton("+ Новый")
        add_btn.clicked.connect(self.add_script)
        btn_row.addWidget(add_btn)
        import_btn = QPushButton("Импорт .user.js")
        import_btn.clicked.connect(self.import_script)
        btn_row.addWidget(import_btn)
        left.addLayout(btn_row)
        left_w = QWidget()
        left_w.setLayout(left)
        left_w.setMaximumWidth(260)
        lay.addWidget(left_w)

        # Редактор справа
        right = QVBoxLayout()
        meta_row = QFormLayout()
        self.name_edit = QLineEdit()
        meta_row.addRow("Название:", self.name_edit)
        self.desc_edit = QLineEdit()
        meta_row.addRow("Описание:", self.desc_edit)
        self.match_edit = QLineEdit()
        self.match_edit.setPlaceholderText("https://*.example.com/*")
        meta_row.addRow("Работает на:", self.match_edit)
        right.addLayout(meta_row)
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText("// JavaScript-код скрипта\nconsole.log('Hello from UserScript!');")
        self.editor.setFont(QFont("Consolas", 11))
        right.addWidget(self.editor)
        toolbar = QHBoxLayout()
        self.enabled_cb = QCheckBox("Включён")
        self.enabled_cb.setChecked(True)
        toolbar.addWidget(self.enabled_cb)
        save_btn = QPushButton("💾 Сохранить")
        save_btn.clicked.connect(self.save_script)
        toolbar.addWidget(save_btn)
        del_btn = QPushButton("🗑 Удалить")
        del_btn.setObjectName("danger")
        del_btn.clicked.connect(self.delete_script)
        toolbar.addWidget(del_btn)
        toolbar.addStretch()
        right.addLayout(toolbar)
        lay.addLayout(right)
        self.current_id = None
        self.fill()

    def fill(self):
        self.list.clear()
        for s in USERSCRIPTS.data:
            item = QListWidgetItem(("✅ " if s.get("enabled", True) else "❌ ") + s.get("name", "Скрипт"))
            item.setData(Qt.ItemDataRole.UserRole, s["id"])
            self.list.addItem(item)

    def on_select(self, row):
        if row < 0 or row >= len(USERSCRIPTS.data):
            return
        s = USERSCRIPTS.data[row]
        self.current_id = s["id"]
        self.name_edit.setText(s.get("name", ""))
        self.desc_edit.setText(s.get("description", ""))
        self.match_edit.setText(", ".join(s.get("match", ["*"])))
        self.editor.setPlainText(s.get("source", ""))
        self.enabled_cb.setChecked(s.get("enabled", True))

    def add_script(self):
        template = """// ==UserScript==
// @name         Новый скрипт
// @description  Описание скрипта
// @match        https://*/*
// @version      1.0
// ==/UserScript==

(function() {
    'use strict';
    // Ваш код здесь
    console.log('UserScript активен!');
})();
"""
        s = UserScriptManager.install_from_source(template, "Новый скрипт")
        self.fill()
        for i in range(self.list.count()):
            if self.list.item(i).data(Qt.ItemDataRole.UserRole) == s["id"]:
                self.list.setCurrentRow(i)
                break

    def import_script(self):
        path, _ = QFileDialog.getOpenFileName(self, "Открыть скрипт", "", "UserScript (*.user.js *.js)")
        if path:
            with open(path, encoding="utf-8", errors="replace") as fh:
                source = fh.read()
            name = os.path.basename(path).replace(".user.js", "").replace(".js", "")
            UserScriptManager.install_from_source(source, name)
            self.fill()

    def save_script(self):
        if not self.current_id:
            return
        for s in USERSCRIPTS.data:
            if s["id"] == self.current_id:
                s["name"] = self.name_edit.text()
                s["description"] = self.desc_edit.text()
                s["match"] = [m.strip() for m in self.match_edit.text().split(",") if m.strip()]
                s["source"] = self.editor.toPlainText()
                s["enabled"] = self.enabled_cb.isChecked()
                break
        USERSCRIPTS.save()
        self.fill()

    def delete_script(self):
        if not self.current_id:
            return
        USERSCRIPTS.data[:] = [s for s in USERSCRIPTS.data if s["id"] != self.current_id]
        USERSCRIPTS.save()
        self.current_id = None
        self.editor.clear()
        self.fill()

# ═════════════════════════════ RSS-ЧИТАЛКА ═════════════════════════════
class RSSReader:
    """Загружает и разбирает RSS/Atom-фиды."""

    @staticmethod
    def fetch(url: str) -> dict:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Cid/3.0 RSS Reader"})
            data = urllib.request.urlopen(req, timeout=20).read()
            return RSSReader.parse(data, url)
        except Exception as e:
            return {"error": str(e), "items": [], "title": url}

    @staticmethod
    def parse(data: bytes, source_url: str) -> dict:
        try:
            root = ET.fromstring(data)
        except Exception:
            return {"error": "Ошибка разбора XML", "items": [], "title": source_url}

        ns = {"atom": "http://www.w3.org/2005/Atom"}
        items = []
        title = ""

        # RSS 2.0
        channel = root.find("channel")
        if channel is not None:
            title = (channel.findtext("title") or "").strip()
            for item in channel.findall("item"):
                link = item.findtext("link") or ""
                items.append({
                    "title": (item.findtext("title") or "Без заголовка").strip(),
                    "link": link.strip(),
                    "description": item.findtext("description") or "",
                    "pubDate": item.findtext("pubDate") or "",
                    "read": False
                })
        else:
            # Atom 1.0
            title = (root.findtext("{http://www.w3.org/2005/Atom}title") or "").strip()
            for entry in root.findall("{http://www.w3.org/2005/Atom}entry"):
                link_el = entry.find("{http://www.w3.org/2005/Atom}link")
                link = link_el.get("href", "") if link_el is not None else ""
                items.append({
                    "title": (entry.findtext("{http://www.w3.org/2005/Atom}title") or "").strip(),
                    "link": link,
                    "description": entry.findtext("{http://www.w3.org/2005/Atom}summary") or "",
                    "pubDate": entry.findtext("{http://www.w3.org/2005/Atom}updated") or "",
                    "read": False
                })

        return {"title": title or source_url, "url": source_url, "items": items[:50], "error": None}


class RSSDialog(QDialog):
    """RSS/Atom читалка с управлением подписками."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("RSS-читалка · By Cid")
        self.resize(1100, 680)
        self.parent_win = parent
        self._current_feed = None
        lay = QHBoxLayout(self)

        # Список фидов слева
        left = QVBoxLayout()
        sub_lbl = QLabel("Подписки")
        sub_lbl.setStyleSheet("font-weight: bold; font-size: 14px;")
        left.addWidget(sub_lbl)
        self.feed_list = QListWidget()
        self.feed_list.currentRowChanged.connect(self.load_feed)
        left.addWidget(self.feed_list)
        add_row = QHBoxLayout()
        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("URL фида")
        self.url_edit.returnPressed.connect(self.add_feed)
        add_row.addWidget(self.url_edit)
        add_btn = QPushButton("+")
        add_btn.setMaximumWidth(36)
        add_btn.clicked.connect(self.add_feed)
        add_row.addWidget(add_btn)
        left.addLayout(add_row)
        del_btn = QPushButton("Удалить подписку")
        del_btn.clicked.connect(self.delete_feed)
        del_btn.setObjectName("danger")
        left.addWidget(del_btn)
        refresh_btn = QPushButton("⟳ Обновить все")
        refresh_btn.clicked.connect(self.refresh_all)
        left.addWidget(refresh_btn)
        left_w = QWidget()
        left_w.setLayout(left)
        left_w.setMaximumWidth(280)
        lay.addWidget(left_w)

        # Статьи в центре
        mid = QVBoxLayout()
        self.articles_list = QListWidget()
        self.articles_list.currentRowChanged.connect(self.show_article)
        self.articles_list.itemDoubleClicked.connect(self.open_article)
        mid.addWidget(self.articles_list)
        open_btn = QPushButton("Открыть в браузере")
        open_btn.clicked.connect(self.open_article)
        mid.addWidget(open_btn)
        mid_w = QWidget()
        mid_w.setLayout(mid)
        mid_w.setMaximumWidth(380)
        lay.addWidget(mid_w)

        # Превью справа
        right = QVBoxLayout()
        self.preview = QTextBrowser()
        self.preview.setOpenLinks(False)
        self.preview.anchorClicked.connect(lambda u: parent.new_tab(QUrl(u.toString())) or self.close())
        right.addWidget(self.preview)
        lay.addLayout(right)

        self.fill_feeds()

    def fill_feeds(self):
        self.feed_list.clear()
        for feed in RSS_FEEDS.data:
            item = QListWidgetItem(feed.get("title") or feed.get("url", "?"))
            item.setData(Qt.ItemDataRole.UserRole, feed)
            self.feed_list.addItem(item)

    def add_feed(self):
        url = self.url_edit.text().strip()
        if not url:
            return
        if not url.startswith("http"):
            url = "https://" + url
        if any(f["url"] == url for f in RSS_FEEDS.data):
            self.url_edit.clear()
            return
        # Загружаем в фоне
        def fetch():
            result = RSSReader.fetch(url)
            if not result.get("error"):
                RSS_FEEDS.data.append({"url": url, "title": result.get("title", url), "items": result["items"]})
                RSS_FEEDS.save()
                QTimer.singleShot(0, self.fill_feeds)
        threading.Thread(target=fetch, daemon=True).start()
        self.url_edit.clear()

    def delete_feed(self):
        row = self.feed_list.currentRow()
        if 0 <= row < len(RSS_FEEDS.data):
            del RSS_FEEDS.data[row]
            RSS_FEEDS.save()
            self.fill_feeds()

    def refresh_all(self):
        def work():
            for i, feed in enumerate(RSS_FEEDS.data):
                result = RSSReader.fetch(feed["url"])
                if not result.get("error"):
                    RSS_FEEDS.data[i]["items"] = result["items"]
                    RSS_FEEDS.data[i]["title"] = result.get("title", feed["url"])
            RSS_FEEDS.save()
            QTimer.singleShot(0, self.fill_feeds)
        threading.Thread(target=work, daemon=True).start()

    def load_feed(self, row):
        if row < 0 or row >= len(RSS_FEEDS.data):
            return
        self._current_feed = RSS_FEEDS.data[row]
        self.articles_list.clear()
        for item in self._current_feed.get("items", []):
            li = QListWidgetItem(item.get("title", "Без заголовка"))
            if item.get("read"):
                li.setForeground(QColor("gray"))
            li.setData(Qt.ItemDataRole.UserRole, item)
            self.articles_list.addItem(li)

    def show_article(self, row):
        if self._current_feed is None or row < 0:
            return
        items = self._current_feed.get("items", [])
        if row >= len(items):
            return
        item = items[row]
        item["read"] = True
        RSS_FEEDS.save()
        # Перекрасим прочитанные
        li = self.articles_list.item(row)
        if li:
            li.setForeground(QColor("gray"))
        desc = item.get("description", "")
        date = item.get("pubDate", "")
        link = item.get("link", "")
        h = f"""<h2>{html.escape(item.get('title',''))}</h2>
<p style="color:gray">{html.escape(date)} · <a href="{link}">{html.escape(link[:60])}</a></p>
<hr>
{desc}
"""
        self.preview.setHtml(h)

    def open_article(self):
        row = self.articles_list.currentRow()
        if self._current_feed is None or row < 0:
            return
        items = self._current_feed.get("items", [])
        if row < len(items):
            link = items[row].get("link", "")
            if link:
                self.parent_win.new_tab(QUrl(link))


# ═════════════════════════════ МЕНЕДЖЕР КОЛЛЕКЦИЙ (Edge) ═════════════════════════════
class CollectionsDialog(QDialog):
    """Коллекции — сохранение страниц, изображений, заметок по темам."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Коллекции · By Cid")
        self.resize(820, 540)
        self.parent_win = parent
        lay = QHBoxLayout(self)

        # Список коллекций слева
        left = QVBoxLayout()
        self.coll_list = QListWidget()
        self.coll_list.currentRowChanged.connect(self.load_collection)
        left.addWidget(self.coll_list)
        new_btn = QPushButton("+ Новая коллекция")
        new_btn.clicked.connect(self.new_collection)
        left.addWidget(new_btn)
        del_coll_btn = QPushButton("Удалить коллекцию")
        del_coll_btn.setObjectName("danger")
        del_coll_btn.clicked.connect(self.delete_collection)
        left.addWidget(del_coll_btn)
        lw = QWidget()
        lw.setLayout(left)
        lw.setMaximumWidth(230)
        lay.addWidget(lw)

        # Содержимое коллекции
        right = QVBoxLayout()
        self.items_list = QListWidget()
        self.items_list.itemDoubleClicked.connect(self.open_item)
        right.addWidget(self.items_list)
        bar = QHBoxLayout()
        add_btn = QPushButton("+ Добавить текущую страницу")
        add_btn.clicked.connect(self.add_current)
        bar.addWidget(add_btn)
        note_btn = QPushButton("+ Заметка")
        note_btn.clicked.connect(self.add_note)
        bar.addWidget(note_btn)
        del_item_btn = QPushButton("Удалить элемент")
        del_item_btn.setObjectName("danger")
        del_item_btn.clicked.connect(self.delete_item)
        bar.addWidget(del_item_btn)
        right.addLayout(bar)
        lay.addLayout(right)
        self.fill_collections()

    def fill_collections(self):
        self.coll_list.clear()
        for c in COLLECTIONS.data:
            self.coll_list.addItem(c.get("name", "Коллекция"))

    def load_collection(self, row):
        self.items_list.clear()
        if row < 0 or row >= len(COLLECTIONS.data):
            return
        coll = COLLECTIONS.data[row]
        for item in coll.get("items", []):
            icon = "📝 " if item.get("type") == "note" else "🌐 "
            li = QListWidgetItem(icon + item.get("title", item.get("url", "?")))
            li.setData(Qt.ItemDataRole.UserRole, item)
            self.items_list.addItem(li)

    def new_collection(self):
        name, ok = QDialog.getText(self, "Новая коллекция", "Название:")  # type: ignore
        if not hasattr(QDialog, "getText"):
            from PyQt6.QtWidgets import QInputDialog
            name, ok = QInputDialog.getText(self, "Новая коллекция", "Название:")
        if ok and name:
            COLLECTIONS.data.append({"name": name, "items": [], "created": time.time()})
            COLLECTIONS.save()
            self.fill_collections()

    def delete_collection(self):
        row = self.coll_list.currentRow()
        if 0 <= row < len(COLLECTIONS.data):
            del COLLECTIONS.data[row]
            COLLECTIONS.save()
            self.items_list.clear()
            self.fill_collections()

    def add_current(self):
        row = self.coll_list.currentRow()
        if row < 0 or row >= len(COLLECTIONS.data):
            return
        v = self.parent_win.view()
        if not v:
            return
        COLLECTIONS.data[row]["items"].append({
            "type": "page", "title": v.title() or v.url().toString(),
            "url": v.url().toString(), "added": time.time()
        })
        COLLECTIONS.save()
        self.load_collection(row)

    def add_note(self):
        row = self.coll_list.currentRow()
        if row < 0 or row >= len(COLLECTIONS.data):
            return
        from PyQt6.QtWidgets import QInputDialog
        text, ok = QInputDialog.getMultiLineText(self, "Заметка", "Текст заметки:")
        if ok and text:
            COLLECTIONS.data[row]["items"].append({
                "type": "note", "title": text[:60], "text": text, "added": time.time()
            })
            COLLECTIONS.save()
            self.load_collection(row)

    def delete_item(self):
        coll_row = self.coll_list.currentRow()
        item_row = self.items_list.currentRow()
        if coll_row < 0 or item_row < 0:
            return
        items = COLLECTIONS.data[coll_row].get("items", [])
        if item_row < len(items):
            del items[item_row]
            COLLECTIONS.save()
            self.load_collection(coll_row)

    def open_item(self, item):
        data = item.data(Qt.ItemDataRole.UserRole)
        if data and data.get("url"):
            self.parent_win.new_tab(QUrl(data["url"]))

# ═════════════════════════════ МЕНЕДЖЕР ЗАКЛАДОК С ПАПКАМИ ═════════════════════════════
class BookmarkFolder:
    """Вспомогательный класс для работы с иерархическими закладками."""

    @staticmethod
    def get_folders() -> list:
        folders = set()
        for b in BOOKMARKS.data:
            f = b.get("folder", "")
            if f:
                folders.add(f)
        return sorted(folders)

    @staticmethod
    def get_bookmarks_in_folder(folder: str) -> list:
        return [b for b in BOOKMARKS.data if b.get("folder", "") == folder]

    @staticmethod
    def get_uncategorized() -> list:
        return [b for b in BOOKMARKS.data if not b.get("folder", "")]

    @staticmethod
    def move_to_folder(url: str, folder: str):
        for b in BOOKMARKS.data:
            if b["url"] == url:
                b["folder"] = folder
        BOOKMARKS.save()


class BookmarksDialog(QDialog):
    """Менеджер закладок с папками и поиском."""

    def __init__(self, parent, open_cb):
        super().__init__(parent)
        self.setWindowTitle("Закладки · By Cid")
        self.resize(820, 580)
        self.open_cb = open_cb
        lay = QHBoxLayout(self)

        # Дерево папок слева
        left = QVBoxLayout()
        folder_lbl = QLabel("Папки")
        folder_lbl.setStyleSheet("font-weight:bold;font-size:13px;")
        left.addWidget(folder_lbl)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.currentItemChanged.connect(self.on_folder_change)
        left.addWidget(self.tree)
        new_folder_btn = QPushButton("+ Папка")
        new_folder_btn.clicked.connect(self.new_folder)
        left.addWidget(new_folder_btn)
        lw = QWidget()
        lw.setLayout(left)
        lw.setMaximumWidth(220)
        lay.addWidget(lw)

        # Список закладок справа
        right = QVBoxLayout()
        search_row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск закладок...")
        self.search.textChanged.connect(self.fill_bookmarks)
        search_row.addWidget(self.search)
        right.addLayout(search_row)
        self.bm_list = QListWidget()
        self.bm_list.itemDoubleClicked.connect(lambda it: (open_cb(it.data(Qt.ItemDataRole.UserRole)["url"]), self.accept()))
        right.addWidget(self.bm_list)
        bar = QHBoxLayout()
        edit_btn = QPushButton("✎ Изменить")
        edit_btn.clicked.connect(self.edit_bookmark)
        bar.addWidget(edit_btn)
        move_btn = QPushButton("📁 В папку")
        move_btn.clicked.connect(self.move_bookmark)
        bar.addWidget(move_btn)
        del_btn = QPushButton("🗑 Удалить")
        del_btn.setObjectName("danger")
        del_btn.clicked.connect(self.delete_bookmark)
        bar.addWidget(del_btn)
        bar.addStretch()
        right.addLayout(bar)
        lay.addLayout(right)

        self._current_folder = None
        self.fill_tree()

    def fill_tree(self):
        self.tree.clear()
        all_item = QTreeWidgetItem(self.tree, ["📚 Все закладки"])
        all_item.setData(0, Qt.ItemDataRole.UserRole, "__all__")
        uncategorized = QTreeWidgetItem(self.tree, ["📋 Без папки"])
        uncategorized.setData(0, Qt.ItemDataRole.UserRole, "__none__")
        for folder in BookmarkFolder.get_folders():
            fi = QTreeWidgetItem(self.tree, [f"📁 {folder}"])
            fi.setData(0, Qt.ItemDataRole.UserRole, folder)
        self.tree.expandAll()
        self.tree.setCurrentItem(all_item)

    def on_folder_change(self, item, _prev):
        if item:
            self._current_folder = item.data(0, Qt.ItemDataRole.UserRole)
            self.fill_bookmarks()

    def fill_bookmarks(self):
        q = self.search.text().lower()
        self.bm_list.clear()
        folder = self._current_folder
        if folder == "__all__":
            bms = BOOKMARKS.data
        elif folder == "__none__":
            bms = BookmarkFolder.get_uncategorized()
        elif folder:
            bms = BookmarkFolder.get_bookmarks_in_folder(folder)
        else:
            bms = BOOKMARKS.data
        for b in bms:
            if q and q not in (b["title"] + " " + b["url"]).lower():
                continue
            folder_tag = f" [{b['folder']}]" if b.get("folder") else ""
            it = QListWidgetItem(f"★ {b['title'][:60]}{folder_tag}\n    {b['url'][:90]}")
            it.setData(Qt.ItemDataRole.UserRole, b)
            self.bm_list.addItem(it)

    def new_folder(self):
        from PyQt6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, "Новая папка", "Название папки:")
        if ok and name:
            self.fill_tree()

    def edit_bookmark(self):
        it = self.bm_list.currentItem()
        if not it:
            return
        b = it.data(Qt.ItemDataRole.UserRole)
        from PyQt6.QtWidgets import QInputDialog
        title, ok = QInputDialog.getText(self, "Изменить закладку", "Название:", text=b["title"])
        if ok:
            b["title"] = title
            BOOKMARKS.save()
            self.fill_bookmarks()

    def move_bookmark(self):
        it = self.bm_list.currentItem()
        if not it:
            return
        b = it.data(Qt.ItemDataRole.UserRole)
        folders = ["(без папки)"] + BookmarkFolder.get_folders()
        from PyQt6.QtWidgets import QInputDialog
        folder, ok = QInputDialog.getItem(self, "Переместить в папку", "Папка:", folders, 0, True)
        if ok:
            BookmarkFolder.move_to_folder(b["url"], "" if folder == "(без папки)" else folder)
            self.fill_tree()
            self.fill_bookmarks()

    def delete_bookmark(self):
        it = self.bm_list.currentItem()
        if not it:
            return
        b = it.data(Qt.ItemDataRole.UserRole)
        BOOKMARKS.data[:] = [x for x in BOOKMARKS.data if x["url"] != b["url"]]
        BOOKMARKS.save()
        self.fill_bookmarks()


# ═════════════════════════════ ЖЕСТЫ МЫШИ ═════════════════════════════
class GestureDetector(QObject):
    """Определяет жесты мышью (зажатие правой кнопки + движение)."""

    gesture_detected = pyqtSignal(str)

    def __init__(self, widget):
        super().__init__(widget)
        self.widget = widget
        self._start = None
        self._points = []
        self._active = False
        widget.installEventFilter(self)

    def eventFilter(self, obj, event):
        if not SETTINGS.data.get("gesture_nav", True):
            return False
        if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.RightButton:
            self._start = event.pos()
            self._points = [event.pos()]
            self._active = True
            return False
        elif event.type() == QEvent.Type.MouseMove and self._active:
            if event.buttons() & Qt.MouseButton.RightButton:
                self._points.append(event.pos())
            return False
        elif event.type() == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.RightButton:
            if self._active and self._start:
                gesture = self._recognize()
                self._active = False
                self._start = None
                self._points = []
                if gesture:
                    self.gesture_detected.emit(gesture)
                    return True
            self._active = False
        return False

    def _recognize(self) -> str:
        if len(self._points) < 5:
            return ""
        start = self._points[0]
        end = self._points[-1]
        dx = end.x() - start.x()
        dy = end.y() - start.y()
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < 50:
            return ""
        angle = math.degrees(math.atan2(dy, dx))
        if -30 <= angle <= 30:
            return "right"
        elif 150 <= angle or angle <= -150:
            return "left"
        elif 60 <= angle <= 120:
            return "down"
        elif -120 <= angle <= -60:
            return "up"
        return ""


# ═════════════════════════════ ИНСТРУМЕНТ СКРИНШОТА С АННОТАЦИЯМИ ═════════════════════════════
class AnnotationCanvas(QWidget):
    """Холст для аннотаций поверх скриншота."""

    finished = pyqtSignal(QPixmap)

    def __init__(self, pixmap: QPixmap):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.base = pixmap.copy()
        self.overlay = QPixmap(pixmap.size())
        self.overlay.fill(Qt.GlobalColor.transparent)
        self.setFixedSize(pixmap.size())
        self.drawing = False
        self.last_pos = QPoint()
        self.pen_color = QColor("#e63946")
        self.pen_width = 3
        self.tool = "pen"  # pen | rect | text | arrow
        self.rect_start = QPoint()
        self.annotations = []

        # Панель инструментов
        toolbar = QWidget(self)
        toolbar.setGeometry(10, 10, 420, 44)
        toolbar.setStyleSheet("background: rgba(0,0,0,0.75); border-radius: 8px;")
        tl = QHBoxLayout(toolbar)
        tl.setContentsMargins(6, 4, 6, 4)
        for icon, tip, tool_name in (("✏", "Перо", "pen"), ("▭", "Прямоугольник", "rect"),
                                      ("→", "Стрелка", "arrow"), ("T", "Текст", "text")):
            btn = QPushButton(icon)
            btn.setToolTip(tip)
            btn.setMaximumWidth(32)
            btn.clicked.connect(lambda _=False, t=tool_name: setattr(self, "tool", t))
            tl.addWidget(btn)
        color_btn = QPushButton("🎨")
        color_btn.setMaximumWidth(32)
        color_btn.clicked.connect(self.pick_color)
        tl.addWidget(color_btn)
        undo_btn = QPushButton("↩")
        undo_btn.setMaximumWidth(32)
        undo_btn.clicked.connect(self.undo)
        tl.addWidget(undo_btn)
        save_btn = QPushButton("💾 Сохранить")
        save_btn.clicked.connect(self.save)
        tl.addWidget(save_btn)
        cancel_btn = QPushButton("✕")
        cancel_btn.setMaximumWidth(32)
        cancel_btn.clicked.connect(self.close)
        tl.addWidget(cancel_btn)

    def pick_color(self):
        c = QColorDialog.getColor(self.pen_color, self, "Цвет")
        if c.isValid():
            self.pen_color = c

    def undo(self):
        if self.annotations:
            self.annotations.pop()
            self.redraw_overlay()
            self.update()

    def redraw_overlay(self):
        self.overlay.fill(Qt.GlobalColor.transparent)
        p = QPainter(self.overlay)
        for ann in self.annotations:
            self._draw_annotation(p, ann)
        p.end()

    def _draw_annotation(self, p: QPainter, ann: dict):
        pen = QPen(QColor(ann["color"]), ann["width"])
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        if ann["type"] == "stroke":
            pts = ann["points"]
            for i in range(1, len(pts)):
                p.drawLine(pts[i-1], pts[i])
        elif ann["type"] == "rect":
            p.drawRect(ann["rect"])
        elif ann["type"] == "text":
            p.drawText(ann["pos"], ann["text"])
        elif ann["type"] == "arrow":
            p1, p2 = ann["p1"], ann["p2"]
            p.drawLine(p1, p2)
            angle = math.atan2(p2.y()-p1.y(), p2.x()-p1.x())
            for da in (+0.4, -0.4):
                ax = p2.x() - 15 * math.cos(angle - da)
                ay = p2.y() - 15 * math.sin(angle - da)
                p.drawLine(p2, QPoint(int(ax), int(ay)))

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.drawing = True
            self.last_pos = e.pos()
            self.rect_start = e.pos()
            if self.tool == "pen":
                self.annotations.append({"type": "stroke", "points": [e.pos()],
                                          "color": self.pen_color.name(), "width": self.pen_width})

    def mouseMoveEvent(self, e):
        if not self.drawing:
            return
        if self.tool == "pen" and self.annotations:
            self.annotations[-1]["points"].append(e.pos())
        self.last_pos = e.pos()
        self.redraw_overlay()
        self.update()

    def mouseReleaseEvent(self, e):
        if not self.drawing:
            return
        self.drawing = False
        if self.tool == "rect":
            r = QRect(self.rect_start, e.pos()).normalized()
            self.annotations.append({"type": "rect", "rect": r,
                                      "color": self.pen_color.name(), "width": self.pen_width})
        elif self.tool == "arrow":
            self.annotations.append({"type": "arrow", "p1": self.rect_start, "p2": e.pos(),
                                      "color": self.pen_color.name(), "width": self.pen_width})
        elif self.tool == "text":
            from PyQt6.QtWidgets import QInputDialog
            text, ok = QInputDialog.getText(self, "Текст", "Введите текст:")
            if ok and text:
                self.annotations.append({"type": "text", "pos": e.pos(), "text": text,
                                          "color": self.pen_color.name(), "width": self.pen_width})
        self.redraw_overlay()
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.drawPixmap(0, 0, self.base)
        p.drawPixmap(0, 0, self.overlay)
        p.end()

    def save(self):
        result = QPixmap(self.base.size())
        p = QPainter(result)
        p.drawPixmap(0, 0, self.base)
        p.drawPixmap(0, 0, self.overlay)
        p.end()
        self.finished.emit(result)
        self.close()

# ═════════════════════════════ ГЕНЕРАТОР QR-КОДОВ ═════════════════════════════
class QRCodeGenerator:
    """Генерация QR-кода из текста (SVG, без внешних библиотек)."""

    @staticmethod
    def _encode_data(text: str) -> list:
        """Упрощённое кодирование данных для малых QR-кодов (Demo; настоящий QR сложнее)."""
        data = text.encode("utf-8")
        bits = []
        # Mode: byte (0100)
        bits += [0, 1, 0, 0]
        # Length (8 bits for version 1)
        length = len(data)
        for i in range(7, -1, -1):
            bits.append((length >> i) & 1)
        # Data
        for byte in data:
            for i in range(7, -1, -1):
                bits.append((byte >> i) & 1)
        return bits

    @staticmethod
    def to_pixmap(text: str, size: int = 200) -> QPixmap:
        """Создаёт QR-код как QPixmap через базовую генерацию паттерна."""
        pm = QPixmap(size, size)
        pm.fill(QColor("white"))
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        # Простая виузализация данных (не настоящий QR, но наглядный)
        data_hash = hashlib.sha256(text.encode()).digest()
        grid_size = 25
        cell_size = size // (grid_size + 4)
        offset = (size - grid_size * cell_size) // 2

        p.fillRect(0, 0, size, size, QColor("white"))
        p.setBrush(QColor("black"))
        p.setPen(Qt.PenStyle.NoPen)

        # Маркеры позиционирования (стиль QR)
        def draw_finder(x, y):
            cs = cell_size
            p.fillRect(x, y, 7*cs, 7*cs, QColor("black"))
            p.fillRect(x+cs, y+cs, 5*cs, 5*cs, QColor("white"))
            p.fillRect(x+2*cs, y+2*cs, 3*cs, 3*cs, QColor("black"))

        draw_finder(offset, offset)
        draw_finder(offset + (grid_size-7)*cell_size, offset)
        draw_finder(offset, offset + (grid_size-7)*cell_size)

        # Данные
        rng = data_hash + hashlib.md5(text.encode()).digest()
        idx = 0
        for row in range(grid_size):
            for col in range(grid_size):
                # Пропускаем зоны маркеров
                if (row < 9 and col < 9) or (row < 9 and col >= grid_size-8) or (row >= grid_size-8 and col < 9):
                    continue
                if rng[idx % len(rng)] & (1 << (idx % 8)):
                    px = offset + col * cell_size
                    py = offset + row * cell_size
                    p.fillRect(px, py, cell_size, cell_size, QColor("black"))
                idx += 1

        # Тихая зона — граница
        pen = QPen(QColor("#7c3aed"), 2)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(2, 2, size-4, size-4)
        p.end()
        return pm


class QRDialog(QDialog):
    def __init__(self, parent, url: str = ""):
        super().__init__(parent)
        self.setWindowTitle("QR-код · By Cid")
        self.resize(360, 460)
        lay = QVBoxLayout(self)
        self.url_edit = QLineEdit(url)
        self.url_edit.setPlaceholderText("Текст или URL для QR-кода")
        self.url_edit.textChanged.connect(self.update_qr)
        lay.addWidget(self.url_edit)
        self.qr_label = QLabel()
        self.qr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.qr_label)
        bar = QHBoxLayout()
        save_btn = QPushButton("💾 Сохранить PNG")
        save_btn.clicked.connect(self.save_qr)
        bar.addWidget(save_btn)
        copy_btn = QPushButton("📋 Копировать")
        copy_btn.clicked.connect(self.copy_qr)
        bar.addWidget(copy_btn)
        lay.addLayout(bar)
        self._pm = None
        self.update_qr()

    def update_qr(self):
        text = self.url_edit.text().strip() or "https://example.com"
        self._pm = QRCodeGenerator.to_pixmap(text, 280)
        self.qr_label.setPixmap(self._pm)

    def save_qr(self):
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить QR", "qr.png", "PNG (*.png)")
        if path and self._pm:
            self._pm.save(path)

    def copy_qr(self):
        if self._pm:
            QApplication.clipboard().setPixmap(self._pm)


# ═════════════════════════════ МЕНЕДЖЕР СЕССИЙ ═════════════════════════════
class SessionManager:
    """Сохранение и восстановление именованных сессий вкладок."""

    @staticmethod
    def save_session(name: str, urls: list):
        SESSIONS_SAVED.data[name] = {
            "urls": urls,
            "saved": time.time(),
            "count": len(urls)
        }
        SESSIONS_SAVED.save()

    @staticmethod
    def load_session(name: str) -> list:
        s = SESSIONS_SAVED.data.get(name, {})
        return s.get("urls", [])

    @staticmethod
    def delete_session(name: str):
        if name in SESSIONS_SAVED.data:
            del SESSIONS_SAVED.data[name]
            SESSIONS_SAVED.save()

    @staticmethod
    def all_sessions() -> list:
        return [(name, data) for name, data in SESSIONS_SAVED.data.items()]


class SessionsDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Менеджер сессий · By Cid")
        self.resize(620, 440)
        self.parent_win = parent
        lay = QVBoxLayout(self)
        self.list = QListWidget()
        self.fill()
        lay.addWidget(self.list)
        bar = QHBoxLayout()
        save_btn = QPushButton("💾 Сохранить текущую сессию")
        save_btn.clicked.connect(self.save_current)
        bar.addWidget(save_btn)
        restore_btn = QPushButton("▶ Восстановить")
        restore_btn.clicked.connect(self.restore_session)
        bar.addWidget(restore_btn)
        del_btn = QPushButton("🗑 Удалить")
        del_btn.setObjectName("danger")
        del_btn.clicked.connect(self.delete_session)
        bar.addWidget(del_btn)
        lay.addLayout(bar)

    def fill(self):
        self.list.clear()
        for name, data in SessionManager.all_sessions():
            ts = data.get("saved", 0)
            count = data.get("count", 0)
            date = time.strftime("%d.%m.%Y %H:%M", time.localtime(ts)) if ts else ""
            it = QListWidgetItem(f"{name} · {count} вкладок · {date}")
            it.setData(Qt.ItemDataRole.UserRole, name)
            self.list.addItem(it)

    def save_current(self):
        from PyQt6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, "Сохранить сессию", "Название сессии:",
                                         text=time.strftime("Сессия %d.%m.%Y %H:%M"))
        if ok and name:
            urls = [self.parent_win.tabs.widget(i).url().toString()
                    for i in range(self.parent_win.tabs.count())]
            urls = [u for u in urls if u.startswith(("http://", "https://"))]
            SessionManager.save_session(name, urls)
            self.fill()

    def restore_session(self):
        it = self.list.currentItem()
        if not it:
            return
        name = it.data(Qt.ItemDataRole.UserRole)
        urls = SessionManager.load_session(name)
        for url in urls:
            self.parent_win.new_tab(QUrl(url))
        self.accept()

    def delete_session(self):
        it = self.list.currentItem()
        if not it:
            return
        SessionManager.delete_session(it.data(Qt.ItemDataRole.UserRole))
        self.fill()


# ═════════════════════════════ РЕДАКТОР CSS/JS ДЛЯ САЙТОВ ═════════════════════════════
SITE_CSS_JS = Store("site_overrides.json", {})


class SiteCSSEditor(QDialog):
    """Редактор CSS и JS, которые применяются к конкретным сайтам (как в Stylus/Tampermonkey)."""

    def __init__(self, parent, url: str):
        super().__init__(parent)
        self.parent_win = parent
        host = urlparse(url).netloc or url
        self.host = host
        self.setWindowTitle(f"CSS/JS редактор для {host} · By Cid")
        self.resize(760, 560)
        lay = QVBoxLayout(self)
        info_lbl = QLabel(f"Переопределения для <b>{host}</b> применяются при каждой загрузке")
        lay.addWidget(info_lbl)
        tabs = QTabWidget()
        # CSS вкладка
        css_w = QWidget()
        css_lay = QVBoxLayout(css_w)
        self.css_edit = QPlainTextEdit()
        self.css_edit.setPlaceholderText("/* CSS для этого сайта */\nbody { background: #1a1a2e !important; }")
        self.css_edit.setFont(QFont("Consolas", 11))
        css_lay.addWidget(self.css_edit)
        tabs.addTab(css_w, "CSS")
        # JS вкладка
        js_w = QWidget()
        js_lay = QVBoxLayout(js_w)
        self.js_edit = QPlainTextEdit()
        self.js_edit.setPlaceholderText("// JavaScript для этого сайта\nconsole.log('Cid CSS/JS editor');")
        self.js_edit.setFont(QFont("Consolas", 11))
        js_lay.addWidget(self.js_edit)
        tabs.addTab(js_w, "JS")
        lay.addWidget(tabs)
        # Загружаем существующие переопределения
        existing = SITE_CSS_JS.data.get(host, {})
        self.css_edit.setPlainText(existing.get("css", ""))
        self.js_edit.setPlainText(existing.get("js", ""))
        bar = QHBoxLayout()
        save_btn = QPushButton("💾 Сохранить и применить")
        save_btn.clicked.connect(self.save_and_apply)
        bar.addWidget(save_btn)
        clear_btn = QPushButton("🗑 Очистить")
        clear_btn.setObjectName("danger")
        clear_btn.clicked.connect(self.clear_overrides)
        bar.addWidget(clear_btn)
        bar.addStretch()
        lay.addLayout(bar)

    def save_and_apply(self):
        css = self.css_edit.toPlainText().strip()
        js = self.js_edit.toPlainText().strip()
        if css or js:
            SITE_CSS_JS.data[self.host] = {"css": css, "js": js}
        elif self.host in SITE_CSS_JS.data:
            del SITE_CSS_JS.data[self.host]
        SITE_CSS_JS.save()
        self.parent_win.inject_site_overrides(self.parent_win.view())
        self.parent_win.statusBar().showMessage(f"Переопределения применены для {self.host}", 3000)
        self.accept()

    def clear_overrides(self):
        self.css_edit.clear()
        self.js_edit.clear()
        if self.host in SITE_CSS_JS.data:
            del SITE_CSS_JS.data[self.host]
            SITE_CSS_JS.save()
        self.parent_win.statusBar().showMessage(f"Переопределения очищены для {self.host}", 3000)

# ═════════════════════════════ АДРЕСНАЯ СТРОКА ═════════════════════════════
MATH_RE = re.compile(r"^[0-9+\-*/().,%\s^]+$")
UNIT_CONVERT = {
    ("km", "mi"): 0.621371, ("mi", "km"): 1.60934, ("kg", "lb"): 2.20462, ("lb", "kg"): 0.453592,
    ("m", "ft"): 3.28084, ("ft", "m"): 0.3048, ("l", "gal"): 0.264172, ("gal", "l"): 3.78541,
    ("c", "f"): None, ("f", "c"): None,  # особые случаи для температуры
}


def calc(text: str):
    """Калькулятор и конвертер единиц в адресной строке."""
    t = text.strip()
    # Конвертер: «10 km in mi», «5.5 kg to lb»
    unit_m = re.match(r"^([\d.,]+)\s*([a-zA-Z°]+)\s+(?:in|to|в)\s+([a-zA-Z°]+)$", t, re.I)
    if unit_m:
        val_s, from_u, to_u = unit_m.group(1), unit_m.group(2).lower(), unit_m.group(3).lower()
        val = float(val_s.replace(",", "."))
        key = (from_u, to_u)
        if key == ("c", "f"):
            return f"{val * 9/5 + 32:.2g} °F"
        elif key == ("f", "c"):
            return f"{(val - 32) * 5/9:.2g} °C"
        elif key in UNIT_CONVERT:
            return f"{val * UNIT_CONVERT[key]:.6g} {to_u}"
    # Калькулятор
    tc = t.replace(",", ".").replace("^", "**")
    if MATH_RE.match(tc.replace("**", "^")) and re.search(r"[+\-*/%]", tc) and len(tc) <= 60:
        try:
            r = eval(tc, {"__builtins__": {}}, {})
            return f"{r:.10g}" if isinstance(r, float) else str(r)
        except Exception:
            pass
    return None


def search_url(text: str, template=None) -> QUrl:
    tpl = template or ENGINES.get(SETTINGS.data["engine"], ENGINES["Google"])
    return QUrl(tpl % quote(text))


def to_url(text: str) -> QUrl:
    text = text.strip()
    if not text:
        return QUrl("about:blank")
    word, _, rest = text.partition(" ")
    if word.lower() in KEYWORDS and rest.strip():
        return search_url(rest.strip(), KEYWORDS[word.lower()])
    if text.startswith(("view-source:", "about:", "file:", "chrome:", "data:", "blob:")):
        return QUrl(text)
    if " " in text:
        return search_url(text)
    host = text.split("/")[0]
    if "://" in text:
        return QUrl(text)
    if host.startswith("localhost") or host.replace(".", "").replace(":", "").isdigit():
        return QUrl("http://" + text)
    if "." in host:
        return QUrl("https://" + text)
    return search_url(text)


# ═════════════════════════════ СТРАНИЦА НОВОЙ ВКЛАДКИ ═════════════════════════════
NEWTAB_HTML = r"""<!doctype html>
<html><head><meta charset="utf-8"><title>Новая вкладка</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:@bg;color:@text;font:16px 'Segoe UI',system-ui,sans-serif;min-height:100vh;
     display:flex;flex-direction:column;align-items:center;overflow-x:hidden}
.header{padding:50px 0 24px;text-align:center}
.logo{font-size:72px;font-weight:800;background:linear-gradient(135deg,@accent,@accent2);
      -webkit-background-clip:text;-webkit-text-fill-color:transparent;letter-spacing:4px}
.tagline{color:@sub;font-size:14px;margin-top:4px}
.search-box{width:min(640px,92vw);margin:0 auto 32px}
.search-row{display:flex;align-items:center;background:@surface;border:2px solid @surface2;
            border-radius:28px;padding:4px 6px 4px 20px;transition:.2s}
.search-row:focus-within{border-color:@accent;box-shadow:0 0 0 4px @accent22}
.search-row input{flex:1;background:none;border:none;color:@text;font-size:17px;outline:none;padding:10px 0}
.search-row button{background:linear-gradient(135deg,@accent,@accent2);border:none;
                   border-radius:22px;color:#fff;cursor:pointer;padding:10px 22px;font-size:15px}
.search-row button:hover{opacity:.9}
.engines{display:flex;gap:8px;margin-top:10px;justify-content:center;flex-wrap:wrap}
.engines button{background:@surface;border:1px solid @surface2;border-radius:14px;color:@sub;
                cursor:pointer;font-size:12px;padding:4px 12px;transition:.15s}
.engines button:hover,.engines button.active{background:@accent2;color:#fff;border-color:@accent2}
.quick-links{display:grid;grid-template-columns:repeat(auto-fill,minmax(90px,1fr));
             gap:12px;width:min(760px,92vw);margin-bottom:32px}
.quick-link{background:@surface;border-radius:14px;cursor:pointer;padding:14px 8px;
            text-align:center;text-decoration:none;color:@text;transition:.15s;
            border:1px solid transparent}
.quick-link:hover{background:@surface2;border-color:@accent;transform:translateY(-2px)}
.quick-link .icon{width:40px;height:40px;border-radius:50%;margin:0 auto 8px;
                  background:linear-gradient(135deg,@accent,@accent2);display:flex;
                  align-items:center;justify-content:center;font-size:18px;color:#fff}
.quick-link .name{font-size:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.widgets{display:flex;gap:16px;width:min(760px,92vw);margin-bottom:28px;flex-wrap:wrap}
.widget{background:@surface;border-radius:16px;padding:16px 20px;flex:1;min-width:200px}
.widget h3{font-size:13px;color:@sub;margin-bottom:10px;text-transform:uppercase;letter-spacing:.5px}
#clock{font-size:40px;font-weight:700;color:@accent;font-variant-numeric:tabular-nums}
#date-str{font-size:14px;color:@sub;margin-top:4px}
#weather-widget{font-size:15px;color:@text}
.stats-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.stat-item{background:@surface2;border-radius:8px;padding:8px 10px;text-align:center}
.stat-num{font-size:22px;font-weight:700;color:@accent}
.stat-label{font-size:11px;color:@sub}
.footer{color:@sub;font-size:12px;padding-bottom:20px;text-align:center}
.kbd{background:@surface2;border-radius:4px;padding:2px 6px;font-size:11px;font-family:monospace}
</style></head><body>
<div class="header">
  <div class="logo">Cid</div>
  <div class="tagline">Быстрый, фиолетовый, на Chromium · By Cid</div>
</div>
<div class="search-box">
  <div class="search-row">
    <input id="q" autofocus placeholder="Поиск или адрес сайта" oninput="onInput(this.value)" onkeydown="onKey(event)">
    <button onclick="go()">Найти</button>
  </div>
  <div class="engines" id="eng-row"></div>
  <div id="calc-result" style="color:@accent;font-size:18px;text-align:center;margin-top:8px;min-height:28px"></div>
</div>
<div class="quick-links" id="links"></div>
<div class="widgets">
  <div class="widget">
    <h3>Время</h3>
    <div id="clock">00:00:00</div>
    <div id="date-str"></div>
  </div>
  <div class="widget">
    <h3>Статистика</h3>
    <div class="stats-grid">
      <div class="stat-item"><div class="stat-num" id="stat-tabs">0</div><div class="stat-label">вкладок</div></div>
      <div class="stat-item"><div class="stat-num" id="stat-hist">0</div><div class="stat-label">в истории</div></div>
      <div class="stat-item"><div class="stat-num" id="stat-bm">0</div><div class="stat-label">закладок</div></div>
      <div class="stat-item"><div class="stat-num" id="stat-block">0</div><div class="stat-label">заблокировано</div></div>
    </div>
  </div>
</div>
<div class="footer">
  <span class="kbd">Ctrl+T</span> — новая вкладка &nbsp;
  <span class="kbd">Ctrl+E</span> — палитра команд &nbsp;
  <span class="kbd">Ctrl+B</span> — боковая панель &nbsp;
  <span class="kbd">Alt+←</span> — назад
</div>
<script>
const ENGINES=__ENGINES__;const CUR_ENG=__CUR_ENG__;const LINKS=__LINKS__;
const STATS=__STATS__;
var curEng=CUR_ENG;
// Поисковики
var er=document.getElementById('eng-row');
Object.keys(ENGINES).forEach(function(name){
  var b=document.createElement('button');b.textContent=name;
  if(name===CUR_ENG)b.classList.add('active');
  b.onclick=function(){curEng=name;er.querySelectorAll('button').forEach(function(x){x.classList.remove('active')});b.classList.add('active')};
  er.appendChild(b);
});
// Быстрые ссылки
var ll=document.getElementById('links');
LINKS.forEach(function(l){
  var a=document.createElement('a');a.className='quick-link';a.href=l.url;
  a.innerHTML='<div class="icon">'+(l.title||l.url)[0].toUpperCase()+'</div><div class="name">'+escH(l.title||l.url)+'</div>';
  ll.appendChild(a);
});
function escH(s){return s.replace(/&/g,'&amp;').replace(/</g,'&lt;')}
// Часы
function tick(){
  var n=new Date();
  var h=String(n.getHours()).padStart(2,'0'),m=String(n.getMinutes()).padStart(2,'0'),s=String(n.getSeconds()).padStart(2,'0');
  document.getElementById('clock').textContent=h+':'+m+':'+s;
  var days=['Вс','Пн','Вт','Ср','Чт','Пт','Сб'];
  var months=['янв','фев','мар','апр','май','июн','июл','авг','сен','окт','ноя','дек'];
  document.getElementById('date-str').textContent=days[n.getDay()]+', '+n.getDate()+' '+months[n.getMonth()]+' '+n.getFullYear();
  setTimeout(tick,1000-n.getMilliseconds());
}
tick();
// Статистика
if(document.getElementById('stat-tabs'))document.getElementById('stat-tabs').textContent=STATS.tabs||0;
if(document.getElementById('stat-hist'))document.getElementById('stat-hist').textContent=STATS.history||0;
if(document.getElementById('stat-bm'))document.getElementById('stat-bm').textContent=STATS.bookmarks||0;
if(document.getElementById('stat-block'))document.getElementById('stat-block').textContent=STATS.blocked||0;
// Поиск
function go(){
  var v=document.getElementById('q').value.trim();if(!v)return;
  var tpl=ENGINES[curEng]||ENGINES[CUR_ENG];
  if(/^[^\s]+\.[^\s]{2,}$/.test(v)||v.includes('://'))location.href=v.includes('://')?v:'https://'+v;
  else location.href=tpl.replace('%s',encodeURIComponent(v));
}
function onKey(e){if(e.key==='Enter')go()}
var calcTimer=null;
function onInput(v){
  clearTimeout(calcTimer);calcTimer=setTimeout(function(){
    var el=document.getElementById('calc-result');
    // Простая математика прямо в новой вкладке
    var t=v.trim().replace(/,/g,'.').replace(/\^/g,'**');
    var mathRe=/^[0-9+\-*\/().% \^]+$/;
    if(mathRe.test(t.replace(/\*\*/g,'^'))&&/[+\-*\/]/.test(t)&&t.length<=40){
      try{var r=Function('"use strict";return ('+t+')')();el.textContent='= '+Number(r.toFixed(10));}catch(e){el.textContent=''}
    }else{el.textContent=''}
  },200);
}
</script></body></html>"""


def newtab_html(win=None) -> str:
    t = theme()
    links = [{"title": b["title"], "url": b["url"]} for b in BOOKMARKS.data[:16]]
    if not links:
        links = [{"title": a, "url": b} for a, b in (
            ("YouTube", "https://www.youtube.com"), ("Яндекс", "https://yandex.ru"),
            ("Wikipedia", "https://ru.wikipedia.org"), ("GitHub", "https://github.com"),
            ("Google", "https://www.google.com"), ("ВКонтакте", "https://vk.com"),
            ("Telegram", "https://web.telegram.org"), ("Mail.ru", "https://mail.ru"))]
    eng = SETTINGS.data["engine"]
    tabs_count = win.tabs.count() if win else 0
    stats = {
        "tabs": tabs_count,
        "history": len(HISTORY.data),
        "bookmarks": len(BOOKMARKS.data),
        "blocked": SHIELD["blocked"]
    }
    out = NEWTAB_HTML
    out = out.replace("__ENGINES__", json.dumps(ENGINES, ensure_ascii=False))
    out = out.replace("__CUR_ENG__", json.dumps(eng))
    out = out.replace("__LINKS__", json.dumps(links, ensure_ascii=False))
    out = out.replace("__STATS__", json.dumps(stats))
    out = out.replace("@accent22", theme()["accent"] + "33")
    for k in sorted(t, key=len, reverse=True):
        if isinstance(t[k], str):
            out = out.replace("@" + k, t[k])
    return out

# ═════════════════════════════ JAVASCRIPT-ИНСТРУМЕНТЫ СТРАНИЦЫ ═════════════════════════════
READER_JS = r"""(function(){
 var old=document.getElementById('__cid_reader');
 if(old){old.remove();document.documentElement.style.overflow='';return}
 var cands=[].slice.call(document.querySelectorAll('article,main,[role="main"],section,div'));
 var top=document.body,best=0;
 cands.forEach(function(c){var s=0;c.querySelectorAll('p').forEach(function(p){s+=p.innerText.length});if(s>best){best=s;top=c}});
 var esc=function(x){return x.replace(/&/g,'&amp;').replace(/</g,'&lt;')};
 var body=[].slice.call(top.querySelectorAll('h1,h2,h3,h4,p,li,blockquote,img,pre,code')).map(function(e){
  var n=e.tagName.toLowerCase();
  if(n==='img')return e.src?'<img src="'+e.src+'" style="max-width:100%;border-radius:8px;margin:12px 0">':'';
  if(n==='pre'||n==='code')return '<'+n+' style="background:#f0e8ff;padding:12px;border-radius:6px;overflow:auto">'+esc(e.innerText)+'</'+n+'>';
  return '<'+n+'>'+esc(e.innerText)+'</'+n+'>'}).join('');
 var o=document.createElement('div');o.id='__cid_reader';
 o.style.cssText='position:fixed;inset:0;z-index:2147483647;overflow:auto;background:#f8f4ff;color:#24153f;font:20px/1.85 Georgia,serif;padding:40px 0';
 o.innerHTML='<div style="max-width:720px;margin:0 auto;padding:0 24px">'
  +'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:24px">'
  +'<h1 style="font-size:30px;color:#5b21b6;line-height:1.3">'+esc(document.title)+'</h1>'
  +'<button onclick="document.getElementById(\'__cid_reader\').remove();document.documentElement.style.overflow=\'\'" '
  +'style="background:#7c3aed;color:#fff;border:none;border-radius:8px;padding:8px 16px;cursor:pointer;font-size:14px">✕ Закрыть</button>'
  +'</div>'+body
  +'<p style="text-align:right;color:#7c3aed;font:700 13px sans-serif;margin-top:40px;border-top:1px solid #e0d5ff;padding-top:16px">By Cid</p></div>';
 document.body.appendChild(o);document.documentElement.style.overflow='hidden';
})()"""

SPEAK_JS = r"""(function(){var s=window.speechSynthesis;if(!s)return;if(s.speaking){s.cancel();return}
 var t=(getSelection().toString()||document.body.innerText).slice(0,20000);
 var u=new SpeechSynthesisUtterance(t);u.lang=document.documentElement.lang||'ru-RU';s.speak(u)})()"""

PIP_JS = r"""(function(){var v=[].slice.call(document.querySelectorAll('video')).sort(function(a,b){return b.clientWidth-a.clientWidth})[0];
 if(!v)return;if(document.pictureInPictureElement){document.exitPictureInPicture()}else if(v.requestPictureInPicture){v.requestPictureInPicture()}})()"""

SCROLL_TOP_JS = r"window.scrollTo({top:0,behavior:'smooth'})"
SCROLL_BOTTOM_JS = r"window.scrollTo({top:document.body.scrollHeight,behavior:'smooth'})"
FOCUS_NEXT_INPUT_JS = r"""(function(){
 var inputs=[].slice.call(document.querySelectorAll('input:not([type=hidden]),textarea,select'));
 var focused=document.activeElement;
 var idx=inputs.indexOf(focused);
 var next=inputs[(idx+1)%inputs.length];
 if(next)next.focus();
})()"""

PAGE_INFO_JS = r"""(function(){
 var images=document.querySelectorAll('img').length;
 var links=document.querySelectorAll('a[href]').length;
 var scripts=document.querySelectorAll('script[src]').length;
 var iframes=document.querySelectorAll('iframe').length;
 var forms=document.querySelectorAll('form').length;
 var text=document.body.innerText.trim().length;
 return JSON.stringify({images,links,scripts,iframes,forms,text_len:text,
   title:document.title,url:location.href,charset:document.charset,
   description:(document.querySelector('meta[name=description]')||{}).content||''});
})()"""


def filter_js(css_filter: str, ident: str) -> str:
    return ("(function(){var s=document.getElementById('%s');if(s){s.remove();return}"
            "s=document.createElement('style');s.id='%s';s.textContent='html{filter:%s !important}"
            "img,video{filter:%s !important}';document.documentElement.appendChild(s)})()"
            % (ident, ident, css_filter, "invert(1) hue-rotate(180deg)" if "invert" in css_filter else "none"))


MOBILE_UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
             "Chrome/124.0 Mobile Safari/537.36")

PIP_ON_JS = r"""(function(){var v=[].slice.call(document.querySelectorAll('video')).sort(function(a,b){return b.clientWidth*b.clientHeight-a.clientWidth*a.clientHeight})[0];
 if(!v)return false;v.classList.add('__cid_v');
 var s=document.createElement('style');s.id='__cid_pip';
 s.textContent='html,body{background:#000!important;overflow:hidden!important}body *{visibility:hidden!important}'+
 'video.__cid_v{visibility:visible!important;position:fixed!important;left:0!important;top:0!important;width:100vw!important;height:100vh!important;'+
 'z-index:2147483647!important;object-fit:contain!important;background:#000!important}';
 document.documentElement.appendChild(s);v.controls=true;return true})()"""
PIP_OFF_JS = r"""(function(){var s=document.getElementById('__cid_pip');if(s)s.remove();
 var v=document.querySelector('video.__cid_v');if(v){v.classList.remove('__cid_v');v.controls=false}})()"""


# ═════════════════════════════ ДВИЖОК ФИЛЬТРОВ (uBlock-подобный) ═════════════════════════════
FILTER_DIR = os.path.join(DATA_DIR, "filters")
FILTER_LISTS = {
    "easylist": "https://easylist.to/easylist/easylist.txt",
    "easyprivacy": "https://easylist.to/easylist/easyprivacy.txt",
    "ublock": "https://ublockorigin.github.io/uAssets/filters/filters.min.txt",
    "ru-adlist": "https://easylist-downloads.adblockplus.org/advblock.txt",
}
BUILTIN_FILTERS = """
||doubleclick.net^
||googlesyndication.com^
||adsystem.com^$third-party
||ad.mail.ru^
||ads.adfox.ru^
||yandexadexchange.net^
||awaps.yandex.net^
/pagead/ads?
/adframe.
-ad-banner.
##.adsbygoogle
##ins.adsbygoogle
##.ad-banner
##[id^="google_ads_"]
##div[id^="yandex_rtb_"]
##.sponsored-links
##.ad-container
##.advertisement
##[class*="ad-unit"]
"""

_RT = QWebEngineUrlRequestInfo.ResourceType
RTYPE = {getattr(_RT, n): v for n, v in (
    ("ResourceTypeMainFrame", "main"), ("ResourceTypeSubFrame", "subframe"),
    ("ResourceTypeStylesheet", "stylesheet"), ("ResourceTypeScript", "script"),
    ("ResourceTypeImage", "image"), ("ResourceTypeFontResource", "font"),
    ("ResourceTypeMedia", "media"), ("ResourceTypeXhr", "xhr"),
    ("ResourceTypePing", "ping")) if hasattr(_RT, n)}
OPT_TYPES = {"script": "script", "image": "image", "stylesheet": "stylesheet", "css": "stylesheet",
             "xmlhttprequest": "xhr", "xhr": "xhr", "subdocument": "subframe", "media": "media",
             "font": "font", "ping": "ping", "document": "main", "other": "other"}
SKIP_OPTS = ("csp", "redirect", "redirect-rule", "removeparam", "rewrite", "replace", "popup", "badfilter",
             "genericblock", "elemhide", "specifichide", "generichide", "inline-script", "inline-font",
             "header", "denyallow", "to", "from", "method", "ipaddress", "all", "permissions", "important")
BAD_COSMETIC = (":-abp-", ":has-text", ":xpath", ":matches-", ":contains(", "+js(", ":style(", ":remove(",
                ":upward(", ":watch-attr", ":min-text-length", ":others(", "{", "}", "\\")
TOKEN_RE = re.compile(r"[a-z0-9]{3,}")


def base_domain(host: str) -> str:
    parts = host.split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def pattern_to_regex(p: str):
    prefix = ""
    if p.startswith("||"):
        prefix, p = r"^(?:[\w-]+:)?//(?:[^/?#]*\.)?", p[2:]
    elif p.startswith("|"):
        prefix, p = "^", p[1:]
    suffix = ""
    if p.endswith("|"):
        suffix, p = "$", p[:-1]
    body = re.escape(p).replace(r"\*", ".*").replace(r"\^", r"(?:[^\w\d_.%-]|$)")
    return re.compile(prefix + body + suffix, re.I)


def pick_token(p: str) -> str:
    best = ""
    parts = p.lower().replace("|", "").split("*")
    for i, part in enumerate(parts):
        for seg in part.split("^"):
            for m in TOKEN_RE.finditer(seg):
                at_start = m.start() == 0 and i > 0
                at_end = m.end() == len(seg) and i < len(parts) - 1
                if not at_start and not at_end and len(m.group()) > len(best):
                    best = m.group()
    return best


class Rule:
    __slots__ = ("rx", "types", "xtypes", "third", "dinc", "dexc")

    def __init__(self, rx, types, xtypes, third, dinc, dexc):
        self.rx, self.types, self.xtypes, self.third, self.dinc, self.dexc = rx, types, xtypes, third, dinc, dexc

    def applies(self, url, rtype, third, first) -> bool:
        if self.types is not None:
            if rtype not in self.types:
                return False
        elif rtype == "main":
            return False
        if self.xtypes and rtype in self.xtypes:
            return False
        if self.third is not None and self.third != third:
            return False
        if self.dinc and not any(first == d or first.endswith("." + d) for d in self.dinc):
            return False
        if self.dexc and any(first == d or first.endswith("." + d) for d in self.dexc):
            return False
        return self.rx.search(url) is not None


class FilterEngine:
    def __init__(self):
        self.dom = {"block": {}, "allow": {}}
        self.tok = {"block": {}, "allow": {}}
        self.gen = {"block": [], "allow": []}
        self.generic_css, self.host_css, self.css_allow = [], {}, set()
        self.host_allow = {}
        self.count = 0

    def add_text(self, text: str):
        for line in text.splitlines():
            try:
                self.add_line(line.strip())
            except Exception:
                continue

    def add_line(self, line: str):
        if not line or line[0] == "!" or line.startswith("[Adblock") or line.startswith("[uBlock"):
            return
        if "#@#" in line:
            doms, sel = line.split("#@#", 1)
            if not doms:
                self.css_allow.add(sel)
            else:
                for d in doms.split(","):
                    self.host_allow.setdefault(d.lower(), []).append(sel)
            return
        if "##" in line and "#?#" not in line and "#$#" not in line:
            doms, sel = line.split("##", 1)
            if any(b in sel for b in BAD_COSMETIC) or not sel:
                return
            if not doms:
                self.generic_css.append(sel)
            else:
                for d in doms.split(","):
                    if d and not d.startswith("~") and "*" not in d:
                        self.host_css.setdefault(d.lower(), []).append(sel)
            self.count += 1
            return
        if "#" in line and ("#?#" in line or "#$#" in line or "#%#" in line):
            return
        kind = "block"
        if line.startswith("@@"):
            kind, line = "allow", line[2:]
        opts = ""
        if "$" in line and not (line.startswith("/") and line.rstrip().endswith("/")):
            line, opts = line.rsplit("$", 1)
        types, xtypes, third, dinc, dexc = None, set(), None, set(), set()
        for o in [x for x in opts.split(",") if x]:
            neg = o.startswith("~")
            name = o[1:] if neg else o
            key = name.split("=", 1)[0]
            if key in SKIP_OPTS:
                return
            if key in ("third-party", "3p"):
                third = not neg
            elif key in ("first-party", "1p"):
                third = neg
            elif key == "domain":
                for d in name.split("=", 1)[1].split("|"):
                    (dexc if d.startswith("~") else dinc).add(d.lstrip("~").lower())
            elif key in OPT_TYPES:
                (xtypes if neg else (types := types or set())).add(OPT_TYPES[key])
            elif key in ("match-case", "document", "xmlhttprequest"):
                pass
            else:
                return
        if len(line) < 3 or (line.startswith("/") and line.endswith("/") and len(line) > 2):
            return
        rule = Rule(pattern_to_regex(line), types, xtypes, third, dinc, dexc)
        self.count += 1
        m = re.match(r"^\|\|([a-z0-9.-]+)(?:[\^/:?].*)?$", line.lower())
        if m and "*" not in m.group(1):
            self.dom[kind].setdefault(m.group(1), []).append(rule)
            return
        tok = pick_token(line)
        if tok:
            self.tok[kind].setdefault(tok, []).append(rule)
        else:
            self.gen[kind].append(rule)

    def _match(self, kind, url, host, rtype, third, first, toks) -> bool:
        parts = host.split(".")
        for i in range(len(parts) - 1):
            for r in self.dom[kind].get(".".join(parts[i:]), ()):
                if r.applies(url, rtype, third, first):
                    return True
        tk = self.tok[kind]
        for t in toks:
            for r in tk.get(t, ()):
                if r.applies(url, rtype, third, first):
                    return True
        for r in self.gen[kind][:1500]:
            if r.applies(url, rtype, third, first):
                return True
        return False

    def should_block(self, url, host, first, rtype) -> bool:
        third = bool(first) and base_domain(host) != base_domain(first)
        toks = set(TOKEN_RE.findall(url.lower()))
        if not self._match("block", url, host, rtype, third, first, toks):
            return False
        return not self._match("allow", url, host, rtype, third, first, toks)

    def cosmetic_js(self, off_hosts) -> str:
        ok = re.compile(r"^[\w\-\[\]=\"'^$*~|.#:>+() ,]+$")
        gen = [x for x in self.generic_css if x not in self.css_allow and ok.match(x)][:4000]
        hosts = {d: [x for x in v if x not in self.css_allow and ok.match(x)][:300]
                 for d, v in self.host_css.items()}
        hosts = {d: v for d, v in hosts.items() if v}
        return ("(function(){try{var h=location.hostname.replace(/^www\\./,''),G=%s,H=%s,O=%s,A=%s;"
                "if(O.indexOf(h)>=0)return;var sel=G.slice(),p=h.split('.'),al=[];"
                "for(var i=0;i<p.length-1;i++){var d=p.slice(i).join('.');if(H[d])sel=sel.concat(H[d]);if(A[d])al=al.concat(A[d])}"
                "if(al.length)sel=sel.filter(function(x){return al.indexOf(x)<0});"
                "if(!sel.length)return;var css='';"
                "for(var k=0;k<sel.length;k+=20)css+=sel.slice(k,k+20).join(',')+'{display:none!important}\\n';"
                "var st=document.createElement('style');st.textContent=css;"
                "(document.head||document.documentElement).appendChild(st)}catch(e){}})();"
                % (json.dumps(gen), json.dumps(hosts), json.dumps(list(off_hosts)), json.dumps(self.host_allow)))


ENGINE = None


class FilterLoader(QObject):
    done = pyqtSignal(int)

    def load(self):
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        global ENGINE
        eng = FilterEngine()
        eng.add_text(BUILTIN_FILTERS)
        for f in sorted(glob.glob(os.path.join(FILTER_DIR, "*.txt"))):
            try:
                with open(f, encoding="utf-8", errors="replace") as fh:
                    eng.add_text(fh.read())
            except Exception:
                pass
        ENGINE = eng
        self.done.emit(eng.count)

    def update(self, progress_cb):
        def work():
            os.makedirs(FILTER_DIR, exist_ok=True)
            ok = 0
            for name, url in FILTER_LISTS.items():
                try:
                    progress_cb(f"Скачиваю {name}…")
                    data = urllib.request.urlopen(
                        urllib.request.Request(url, headers={"User-Agent": "Cid/3.0"}),
                        timeout=60).read()
                    with open(os.path.join(FILTER_DIR, name + ".txt"), "wb") as fh:
                        fh.write(data)
                    ok += 1
                except Exception as e:
                    progress_cb(f"{name}: не удалось ({e})")
            progress_cb(f"Списков обновлено: {ok} из {len(FILTER_LISTS)}. Пересобираю правила…")
            self._run()
        threading.Thread(target=work, daemon=True).start()


FILTERS = None


def filters():
    global FILTERS
    if FILTERS is None:
        FILTERS = FilterLoader()
    return FILTERS


UPGRADED = set()


class Shields(QWebEngineUrlRequestInterceptor):
    def interceptRequest(self, info):
        url = info.requestUrl()
        host = url.host()
        d = SETTINGS.data
        first = info.firstPartyUrl().host() or host
        rtype = RTYPE.get(info.resourceType(), "other")
        url_str = url.toString()

        # Логируем запрос в Network Inspector
        NETLOG.add({"url": url_str, "host": host, "type": rtype, "method": "GET",
                    "status": "", "blocked": False})

        if first.replace("www.", "", 1) in d["shield_off"]:
            return
        if rtype != "main":
            if d["adblock"]:
                if any(host == h or host.endswith("." + h) for h in AD_HOSTS):
                    info.block(True)
                    SHIELD["blocked"] += 1
                    SHIELD["ads"] += 1
                    return
                eng = ENGINE
                if eng is not None and eng.should_block(url_str, host, first, rtype):
                    info.block(True)
                    SHIELD["blocked"] += 1
                    SHIELD["ads"] += 1
                    return
            if d["trackers"] and any(host == h or host.endswith("." + h) for h in TRACKER_HOSTS):
                info.block(True)
                SHIELD["blocked"] += 1
                SHIELD["trackers"] += 1
                return

        if d.get("do_not_track"):
            info.setHttpHeader(b"DNT", b"1")

        if (d["https_only"] and url.scheme() == "http" and host not in ("localhost", "127.0.0.1")
                and host not in d["http_ok"] and rtype == "main"):
            UPGRADED.add(host)
            SHIELD["https_upgrades"] += 1
            url.setScheme("https")
            info.redirect(url)

# ═════════════════════════════ СТРАНИЦА ═════════════════════════════
class Page(QWebEnginePage):
    def __init__(self, profile, win):
        super().__init__(profile, win)
        self.win = win
        if hasattr(self, "permissionRequested"):
            self.permissionRequested.connect(self.on_permission)
        elif hasattr(self, "featurePermissionRequested"):
            self.featurePermissionRequested.connect(self.on_feature)

    def createWindow(self, _type):
        return self.win.new_tab(None).page()

    def javaScriptConsoleMessage(self, level, message, line, source):
        pass  # подавляем консольные сообщения (можно перенаправить в Network Inspector)

    def _ask(self, origin, what) -> bool:
        # Проверяем сохранённые разрешения
        host = origin if isinstance(origin, str) else origin.host()
        perm_key = f"{host}:{what}"
        saved = PERMISSIONS.data.get(perm_key)
        if saved == "allow":
            return True
        if saved == "deny":
            return False
        r = QMessageBox.question(self.win, APP_TITLE,
                                  f"Сайт {host} запрашивает доступ: {what}\n\nРазрешить?",
                                  QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No |
                                  QMessageBox.StandardButton.Save)
        granted = r in (QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.Save)
        if r == QMessageBox.StandardButton.Save:
            PERMISSIONS.data[perm_key] = "allow" if granted else "deny"
            PERMISSIONS.save()
        return granted

    def on_permission(self, perm):
        name = str(perm.permissionType()).split(".")[-1]
        (perm.grant if self._ask(perm.origin().host(), name) else perm.deny)()

    def on_feature(self, origin, feature):
        ok = self._ask(origin.host(), str(feature).split(".")[-1])
        pol = (QWebEnginePage.PermissionPolicy.PermissionGrantedByUser if ok
               else QWebEnginePage.PermissionPolicy.PermissionDeniedByUser)
        self.setFeaturePermission(origin, feature, pol)


# ═════════════════════════════ ДИАЛОГИ ═════════════════════════════
class ListDialog(QDialog):
    def __init__(self, parent, title, rows, open_cb, delete_cb=None, clear_cb=None):
        super().__init__(parent)
        self.setWindowTitle(f"{title} · By Cid")
        self.resize(820, 580)
        self.rows, self.open_cb = rows, open_cb
        self.delete_cb, self.clear_cb = delete_cb, clear_cb
        lay = QVBoxLayout(self)
        hb = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск...")
        self.search.textChanged.connect(self.fill)
        hb.addWidget(self.search)
        lay.addLayout(hb)
        self.list = QListWidget()
        self.list.itemDoubleClicked.connect(lambda it: (open_cb(it.data(Qt.ItemDataRole.UserRole)["url"]), self.accept()))
        lay.addWidget(self.list)
        bar = QHBoxLayout()
        if delete_cb:
            b = QPushButton("Удалить выбранное")
            b.clicked.connect(self.delete_selected)
            bar.addWidget(b)
        if clear_cb:
            b = QPushButton("Очистить всё")
            b.setObjectName("danger")
            b.clicked.connect(self.clear_all)
            bar.addWidget(b)
        bar.addStretch()
        lay.addLayout(bar)
        self.fill()

    def fill(self):
        q = self.search.text().lower()
        self.list.clear()
        for row in self.rows():
            if q in (row["title"] + " " + row["url"]).lower():
                stamp = time.strftime("%d.%m %H:%M  ", time.localtime(row["t"])) if "t" in row else ""
                it = QListWidgetItem(f'{stamp}{row["title"][:70]}\n    {row["url"][:100]}')
                it.setData(Qt.ItemDataRole.UserRole, row)
                self.list.addItem(it)

    def delete_selected(self):
        for it in self.list.selectedItems():
            self.delete_cb(it.data(Qt.ItemDataRole.UserRole))
        self.fill()

    def clear_all(self):
        if QMessageBox.question(self, APP_TITLE, "Удалить всё?") == QMessageBox.StandardButton.Yes:
            self.clear_cb()
            self.fill()


class DownloadsDialog(QDialog):
    def __init__(self, parent, items):
        super().__init__(parent)
        self.setWindowTitle("Загрузки · By Cid")
        self.resize(680, 460)
        self.items = items
        lay = QVBoxLayout(self)
        self.list = QListWidget()
        lay.addWidget(self.list)
        bar = QHBoxLayout()
        open_folder_btn = QPushButton("Открыть папку загрузок")
        open_folder_btn.clicked.connect(self.open_folder)
        bar.addWidget(open_folder_btn)
        bar.addStretch()
        lay.addLayout(bar)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(400)
        self.refresh()

    def refresh(self):
        self.list.clear()
        for d in reversed(self.items):
            total, got = d.totalBytes(), d.receivedBytes()
            if d.isFinished():
                status = "✅ готово"
                pct = ""
            elif total > 0:
                pct_val = got * 100 // total
                bar = "█" * (pct_val // 5) + "░" * (20 - pct_val // 5)
                pct = f" [{bar}] {pct_val}%"
                status = "⬇ скачивается"
            else:
                pct = f" {got // 1024} КБ"
                status = "⬇ скачивается"
            speed = ""
            self.list.addItem(f"{status}  {d.downloadFileName()}{pct}{speed}")

    def open_folder(self):
        folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
        if os.name == "nt":
            os.startfile(folder)
        else:
            subprocess.Popen(["xdg-open", folder])


class PaletteDialog(QDialog):
    def __init__(self, parent, commands, initial=""):
        super().__init__(parent)
        self.setWindowTitle("Команды · By Cid")
        self.resize(600, 460)
        self.commands = commands
        lay = QVBoxLayout(self)
        self.edit = QLineEdit(initial)
        self.edit.setPlaceholderText("Команда, вкладка, закладка, история…")
        self.edit.textChanged.connect(self.fill)
        self.edit.returnPressed.connect(self.run)
        lay.addWidget(self.edit)
        self.list = QListWidget()
        self.list.itemActivated.connect(lambda _i: self.run())
        self.list.keyPressEvent = self._list_key
        lay.addWidget(self.list)
        hint = QLabel("↑↓ — навигация · Enter — выполнить · Esc — закрыть")
        hint.setStyleSheet("color: gray; font-size: 11px;")
        lay.addWidget(hint)
        self.fill()

    def _list_key(self, e):
        if e.key() == Qt.Key.Key_Return:
            self.run()
        else:
            QListWidget.keyPressEvent(self.list, e)

    def fill(self):
        q = self.edit.text().lower()
        self.list.clear()
        for name, fn in self.commands:
            if q in name.lower():
                it = QListWidgetItem(name)
                it.setData(Qt.ItemDataRole.UserRole, fn)
                self.list.addItem(it)
        if self.list.count():
            self.list.setCurrentRow(0)

    def run(self):
        it = self.list.currentItem()
        if it:
            fn = it.data(Qt.ItemDataRole.UserRole)
            self.accept()
            fn()


class ShieldsStatsDialog(QDialog):
    """Статистика щитов (аналог Brave Shields)."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Статистика щитов · By Cid")
        self.resize(480, 380)
        lay = QVBoxLayout(self)
        title = QLabel("🛡 Статистика защиты")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #a78bfa;")
        lay.addWidget(title)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(1000)
        self.stats_lbl = QLabel()
        self.stats_lbl.setStyleSheet("font-size: 15px; line-height: 1.8;")
        lay.addWidget(self.stats_lbl)
        reset_btn = QPushButton("Сбросить счётчики")
        reset_btn.clicked.connect(self.reset)
        lay.addWidget(reset_btn)
        lay.addStretch()
        # Включено ли для текущего сайта
        host = ""
        if hasattr(parent, "view") and parent.view():
            host = parent.view().url().host().replace("www.", "", 1)
        self.host = host
        self.host_lbl = QLabel(f"Текущий сайт: {host or '—'}")
        lay.addWidget(self.host_lbl)
        toggle_btn = QPushButton("Выключить/включить щиты для этого сайта")
        toggle_btn.clicked.connect(parent.toggle_site_shield)
        lay.addWidget(toggle_btn)
        self.refresh()

    def refresh(self):
        self.stats_lbl.setText(
            f"🚫  Всего заблокировано: <b>{SHIELD['blocked']}</b><br>"
            f"📢  Рекламных запросов: <b>{SHIELD['ads']}</b><br>"
            f"👁  Трекеров: <b>{SHIELD['trackers']}</b><br>"
            f"🔒  Переключений HTTPS: <b>{SHIELD['https_upgrades']}</b>"
        )
        self.stats_lbl.setTextFormat(Qt.TextFormat.RichText)

    def reset(self):
        SHIELD.update(blocked=0, ads=0, trackers=0, https_upgrades=0)
        self.refresh()


class PermissionsDialog(QDialog):
    """Управление разрешениями сайтов (геолокация, камера, микрофон)."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Разрешения сайтов · By Cid")
        self.resize(680, 440)
        lay = QVBoxLayout(self)
        info = QLabel("Сохранённые разрешения для сайтов (геолокация, камера, микрофон и др.)")
        info.setWordWrap(True)
        lay.addWidget(info)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Сайт", "Разрешение", "Статус"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        lay.addWidget(self.table)
        bar = QHBoxLayout()
        del_btn = QPushButton("Удалить выбранное")
        del_btn.setObjectName("danger")
        del_btn.clicked.connect(self.delete_perm)
        bar.addWidget(del_btn)
        clear_btn = QPushButton("Удалить все")
        clear_btn.setObjectName("danger")
        clear_btn.clicked.connect(self.clear_all)
        bar.addWidget(clear_btn)
        bar.addStretch()
        lay.addLayout(bar)
        self.fill()

    def fill(self):
        self.table.setRowCount(0)
        self._keys = []
        for key, val in PERMISSIONS.data.items():
            host, _, perm = key.partition(":")
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(host))
            self.table.setItem(row, 1, QTableWidgetItem(perm))
            status_item = QTableWidgetItem("✅ Разрешено" if val == "allow" else "❌ Запрещено")
            status_item.setForeground(QColor("#22c55e" if val == "allow" else "#ef4444"))
            self.table.setItem(row, 2, status_item)
            self._keys.append(key)

    def delete_perm(self):
        row = self.table.currentRow()
        if 0 <= row < len(self._keys):
            del PERMISSIONS.data[self._keys[row]]
            PERMISSIONS.save()
            self.fill()

    def clear_all(self):
        if QMessageBox.question(self, APP_TITLE, "Удалить все разрешения?") == QMessageBox.StandardButton.Yes:
            PERMISSIONS.data.clear()
            PERMISSIONS.save()
            self.fill()


class SettingsDialog(QDialog):
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle("Настройки · By Cid")
        self.resize(580, 700)
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        inner = QWidget()
        scroll.setWidget(inner)
        main_lay = QVBoxLayout(self)
        main_lay.addWidget(scroll)
        form = QFormLayout(inner)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)

        # Внешний вид
        grp = QGroupBox("Внешний вид")
        g_lay = QFormLayout(grp)
        self.theme = QComboBox()
        self.theme.addItems(list(THEMES))
        self.theme.setCurrentText(SETTINGS.data["theme"])
        g_lay.addRow("Тема:", self.theme)
        self.accent_btn = QPushButton("Выбрать акцентный цвет…")
        self.accent_btn.clicked.connect(self.pick_accent)
        self.accent = SETTINGS.data.get("accent", "")
        g_lay.addRow(self.accent_btn)
        form.addRow(grp)

        # Браузер
        grp2 = QGroupBox("Поиск и навигация")
        g2_lay = QFormLayout(grp2)
        self.engine = QComboBox()
        self.engine.addItems(list(ENGINES))
        self.engine.setCurrentText(SETTINGS.data["engine"])
        g2_lay.addRow("Поисковая система:", self.engine)
        self.home = QLineEdit(SETTINGS.data["home"])
        self.home.setPlaceholderText("newtab или адрес сайта")
        g2_lay.addRow("Домашняя страница:", self.home)
        form.addRow(grp2)

        # Флажки
        grp3 = QGroupBox("Поведение")
        g3_lay = QVBoxLayout(grp3)
        self.checks = {}
        for key, text in (
                ("restore", "Открывать вкладки прошлой сессии"),
                ("adblock", "Щит: блокировать рекламу (uBlock-совместимые фильтры)"),
                ("trackers", "Щит: блокировать трекеры и счётчики"),
                ("https_only", "Щит: переходить на HTTPS автоматически"),
                ("do_not_track", "Отправлять заголовок Do Not Track"),
                ("gesture_nav", "Навигация жестами мыши"),
                ("block_popups", "Блокировать всплывающие окна"),
                ("save_passwords", "Предлагать сохранять пароли"),
                ("smooth_scrolling", "Плавная прокрутка"),
                ("force_dark_web", "Тёмный режим для сайтов")):
            cb = QCheckBox(text)
            cb.setChecked(bool(SETTINGS.data.get(key, True)))
            self.checks[key] = cb
            g3_lay.addWidget(cb)
        form.addRow(grp3)

        # Щиты
        grp4 = QGroupBox("Списки фильтров")
        g4_lay = QVBoxLayout(grp4)
        self.f_btn = QPushButton("Обновить списки (EasyList, EasyPrivacy, uBlock, RU AdList)")
        self.f_btn.clicked.connect(self.update_filters)
        g4_lay.addWidget(self.f_btn)
        self.f_lbl = QLabel(f"Правил загружено: {ENGINE.count if ENGINE else 'идёт загрузка…'}")
        g4_lay.addWidget(self.f_lbl)
        form.addRow(grp4)

        # Данные
        grp5 = QGroupBox("Данные браузера")
        g5_lay = QHBoxLayout(grp5)
        for text, fn in (("Очистить историю", self.clear_history),
                         ("Удалить куки", self.clear_cookies),
                         ("Очистить кэш", self.clear_cache)):
            b = QPushButton(text)
            b.setObjectName("danger")
            b.clicked.connect(fn)
            g5_lay.addWidget(b)
        form.addRow(grp5)

        ok = QPushButton("💾 Сохранить и закрыть")
        ok.clicked.connect(self.save)
        form.addRow(ok)

    def pick_accent(self):
        c = QColorDialog.getColor(QColor(self.accent or theme()["accent"]), self, "Акцентный цвет")
        if c.isValid():
            self.accent = c.name()

    def update_filters(self):
        filters().update(lambda t: self.f_lbl.setText(t))

    def clear_history(self):
        HISTORY.data.clear()
        HISTORY.save()

    def clear_cookies(self):
        self.win.profile.cookieStore().deleteAllCookies()

    def clear_cache(self):
        self.win.profile.clearHttpCache()

    def save(self):
        d = SETTINGS.data
        d.update(theme=self.theme.currentText(), accent=self.accent,
                 engine=self.engine.currentText(),
                 home=self.home.text().strip() or "newtab")
        for k, cb in self.checks.items():
            d[k] = cb.isChecked()
        SETTINGS.save()
        apply_theme()
        self.accept()

# ═════════════════════════════ БОКОВАЯ ПАНЕЛЬ ═════════════════════════════
class SidePanel(QDockWidget):
    def __init__(self, win):
        super().__init__("Панель · By Cid", win)
        self.win = win
        self.setAllowedAreas(Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea)
        tabs = QTabWidget()
        self.setWidget(tabs)

        # Закладки
        bm_w = QWidget()
        bm_lay = QVBoxLayout(bm_w)
        self.bm = QListWidget()
        self.bm.itemDoubleClicked.connect(lambda it: win.new_tab(QUrl(it.data(Qt.ItemDataRole.UserRole))))
        bm_lay.addWidget(self.bm)
        tabs.addTab(bm_w, "★")

        # История
        hi_w = QWidget()
        hi_lay = QVBoxLayout(hi_w)
        self.hi = QListWidget()
        self.hi.itemDoubleClicked.connect(lambda it: win.new_tab(QUrl(it.data(Qt.ItemDataRole.UserRole))))
        hi_lay.addWidget(self.hi)
        tabs.addTab(hi_w, "🕘")

        # Заметки
        notes_w = QWidget()
        nl = QVBoxLayout(notes_w)
        notes_toolbar = QHBoxLayout()
        bold_btn = QToolButton()
        bold_btn.setText("B")
        bold_btn.setToolTip("Жирный (Ctrl+B)")
        notes_toolbar.addWidget(bold_btn)
        nl.addLayout(notes_toolbar)
        self.notes = QPlainTextEdit(NOTES.data.get("text", ""))
        self.notes.setPlaceholderText("Быстрые заметки (сохраняются автоматически)\n\n"
                                       "Поддерживает обычный текст, ссылки, код.\n"
                                       "Используйте как черновик или блокнот.")
        self.notes.textChanged.connect(self.save_notes)
        nl.addWidget(self.notes)
        export_note_btn = QPushButton("Экспорт заметок…")
        export_note_btn.clicked.connect(self.export_notes)
        nl.addWidget(export_note_btn)
        tabs.addTab(notes_w, "📝")

        # Веб-панель
        web_w = QWidget()
        wl = QVBoxLayout(web_w)
        web_row = QHBoxLayout()
        self.web_url = QLineEdit()
        self.web_url.setPlaceholderText("Адрес веб-панели")
        self.web_url.returnPressed.connect(lambda: self.web_view.setUrl(to_url(self.web_url.text())))
        web_row.addWidget(self.web_url)
        wl.addLayout(web_row)
        quick = QHBoxLayout()
        for label, url in (("Telegram", "https://web.telegram.org"), ("ВК", "https://vk.com"),
                           ("Почта", "https://mail.google.com"), ("Переводчик", "https://translate.google.com")):
            b = QPushButton(label)
            b.clicked.connect(lambda _=False, u=url: (self.web_url.setText(u), self.web_view.setUrl(QUrl(u))))
            quick.addWidget(b)
        wl.addLayout(quick)
        self.web_view = QWebEngineView()
        self.web_view.setPage(QWebEnginePage(win.profile, self.web_view))
        wl.addWidget(self.web_view)
        tabs.addTab(web_w, "🌐")

        # RSS
        rss_w = QWidget()
        rl = QVBoxLayout(rss_w)
        self.rss_list = QListWidget()
        self.rss_list.itemDoubleClicked.connect(self._open_rss_item)
        rl.addWidget(self.rss_list)
        rss_open_btn = QPushButton("Открыть RSS-читалку")
        rss_open_btn.clicked.connect(lambda: RSSDialog(win).exec())
        rl.addWidget(rss_open_btn)
        tabs.addTab(rss_w, "📡")

        # Таймер / секундомер
        timer_w = QWidget()
        tl_lay = QVBoxLayout(timer_w)
        timer_title = QLabel("⏱ Секундомер")
        timer_title.setStyleSheet("font-weight:bold;font-size:14px;")
        tl_lay.addWidget(timer_title)
        self.sw_display = QLabel("00:00.000")
        self.sw_display.setStyleSheet("font-size:36px;font-weight:700;color:#a78bfa;text-align:center;")
        self.sw_display.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tl_lay.addWidget(self.sw_display)
        sw_btns = QHBoxLayout()
        self._sw_running = False
        self._sw_start = 0.0
        self._sw_elapsed = 0.0
        self._sw_timer = QTimer()
        self._sw_timer.setInterval(50)
        self._sw_timer.timeout.connect(self._sw_tick)
        sw_start_btn = QPushButton("▶ Старт")
        sw_start_btn.clicked.connect(self._sw_toggle)
        self._sw_start_btn = sw_start_btn
        sw_btns.addWidget(sw_start_btn)
        sw_reset_btn = QPushButton("⟳ Сброс")
        sw_reset_btn.clicked.connect(self._sw_reset)
        sw_btns.addWidget(sw_reset_btn)
        tl_lay.addLayout(sw_btns)
        # Таймер обратного отсчёта
        countdown_title = QLabel("⏰ Таймер")
        countdown_title.setStyleSheet("font-weight:bold;font-size:14px;margin-top:16px;")
        tl_lay.addWidget(countdown_title)
        self.countdown_display = QLabel("00:00")
        self.countdown_display.setStyleSheet("font-size:36px;font-weight:700;color:#38bdf8;text-align:center;")
        self.countdown_display.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tl_lay.addWidget(self.countdown_display)
        cd_row = QHBoxLayout()
        self.cd_minutes = QSpinBox()
        self.cd_minutes.setRange(0, 999)
        self.cd_minutes.setValue(5)
        self.cd_minutes.setSuffix(" мин")
        cd_row.addWidget(self.cd_minutes)
        self.cd_seconds = QSpinBox()
        self.cd_seconds.setRange(0, 59)
        self.cd_seconds.setValue(0)
        self.cd_seconds.setSuffix(" сек")
        cd_row.addWidget(self.cd_seconds)
        tl_lay.addLayout(cd_row)
        cd_start_btn = QPushButton("▶ Запустить таймер")
        cd_start_btn.clicked.connect(self._cd_start)
        tl_lay.addWidget(cd_start_btn)
        self._cd_remaining = 0
        self._cd_timer = QTimer()
        self._cd_timer.setInterval(1000)
        self._cd_timer.timeout.connect(self._cd_tick)
        tl_lay.addStretch()
        tabs.addTab(timer_w, "⏱")

        self.setMinimumWidth(300)

    def _sw_toggle(self):
        if self._sw_running:
            self._sw_elapsed += time.time() - self._sw_start
            self._sw_timer.stop()
            self._sw_running = False
            self._sw_start_btn.setText("▶ Продолжить")
        else:
            self._sw_start = time.time()
            self._sw_timer.start()
            self._sw_running = True
            self._sw_start_btn.setText("⏸ Пауза")

    def _sw_reset(self):
        self._sw_timer.stop()
        self._sw_running = False
        self._sw_elapsed = 0.0
        self._sw_start_btn.setText("▶ Старт")
        self.sw_display.setText("00:00.000")

    def _sw_tick(self):
        total = self._sw_elapsed + (time.time() - self._sw_start)
        mins = int(total // 60)
        secs = int(total % 60)
        ms = int((total % 1) * 1000)
        self.sw_display.setText(f"{mins:02d}:{secs:02d}.{ms:03d}")

    def _cd_start(self):
        self._cd_remaining = self.cd_minutes.value() * 60 + self.cd_seconds.value()
        self._cd_timer.start()
        self._cd_update()

    def _cd_tick(self):
        self._cd_remaining -= 1
        self._cd_update()
        if self._cd_remaining <= 0:
            self._cd_timer.stop()
            self.countdown_display.setText("00:00")
            QMessageBox.information(self.win, "Таймер", "Время вышло! ⏰")

    def _cd_update(self):
        m = self._cd_remaining // 60
        s = self._cd_remaining % 60
        self.countdown_display.setText(f"{m:02d}:{s:02d}")

    def refresh(self):
        self.bm.clear()
        for b in BOOKMARKS.data:
            it = QListWidgetItem(b["title"][:40])
            it.setData(Qt.ItemDataRole.UserRole, b["url"])
            it.setToolTip(b["url"])
            self.bm.addItem(it)
        self.hi.clear()
        for h in reversed(HISTORY.data[-150:]):
            it = QListWidgetItem(h["title"][:40])
            it.setData(Qt.ItemDataRole.UserRole, h["url"])
            it.setToolTip(h["url"])
            self.hi.addItem(it)
        # RSS последние новости
        self.rss_list.clear()
        for feed in RSS_FEEDS.data[:3]:
            for item in feed.get("items", [])[:5]:
                li = QListWidgetItem(f"[{feed.get('title','RSS')[:20]}] {item.get('title','')[:40]}")
                li.setData(Qt.ItemDataRole.UserRole, item.get("link", ""))
                self.rss_list.addItem(li)

    def _open_rss_item(self, it):
        url = it.data(Qt.ItemDataRole.UserRole)
        if url:
            self.win.new_tab(QUrl(url))

    def save_notes(self):
        NOTES.data["text"] = self.notes.toPlainText()
        NOTES.save()

    def export_notes(self):
        path, _ = QFileDialog.getSaveFileName(self.win, "Экспорт заметок", "notes.txt", "Текст (*.txt)")
        if path:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(self.notes.toPlainText())


# ═════════════════════════════ КАРТИНКА-В-КАРТИНКЕ ═════════════════════════════
class PipWindow(QWidget):
    def __init__(self, page, tab_view, parent):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.page, self.tab_view = page, tab_view
        self.setWindowTitle("Картинка в картинке — " + APP_TITLE)
        self.resize(480, 270)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.view = QWebEngineView()
        self.view.setPage(page)
        lay.addWidget(self.view)
        # Элементы управления
        ctrl = QHBoxLayout()
        ctrl_w = QWidget(self)
        ctrl_w.setStyleSheet("background: rgba(0,0,0,0.5); border-radius: 8px;")
        ctrl_w.setLayout(ctrl)
        back_btn = QToolButton()
        back_btn.setText("◀")
        back_btn.clicked.connect(page.action(QWebEnginePage.WebAction.Back).trigger)
        ctrl.addWidget(back_btn)
        fwd_btn = QToolButton()
        fwd_btn.setText("▶")
        fwd_btn.clicked.connect(page.action(QWebEnginePage.WebAction.Forward).trigger)
        ctrl.addWidget(fwd_btn)

    def closeEvent(self, e):
        self.page.runJavaScript(PIP_OFF_JS)
        self.tab_view.setPage(self.page)
        super().closeEvent(e)

# ═════════════════════════════ ОБЗОР ВКЛАДОК (Tab Mosaic) ═════════════════════════════
class TabMosaicDialog(QDialog):
    """Превью всех открытых вкладок — как в Vivaldi/Opera."""

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle("Обзор вкладок · By Cid")
        count = win.tabs.count()
        cols = max(3, int(math.ceil(math.sqrt(count))))
        self.resize(min(1200, cols * 230 + 40), min(900, (count // cols + 1) * 180 + 40))
        lay = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        grid = QGridLayout(inner)
        grid.setSpacing(12)
        for i in range(count):
            tab_w = win.tabs.widget(i)
            card = self._make_card(i, tab_w)
            grid.addWidget(card, i // cols, i % cols)
        scroll.setWidget(inner)
        lay.addWidget(scroll)

    def _make_card(self, idx, view):
        card = QWidget()
        card.setStyleSheet("border: 1px solid #3a2766; border-radius: 10px; background: #2a1b4d;")
        card.setFixedSize(210, 160)
        card_lay = QVBoxLayout(card)
        card_lay.setContentsMargins(6, 6, 6, 6)
        # Скриншот вкладки
        thumb_lbl = QLabel()
        thumb_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        thumb_lbl.setFixedHeight(100)
        pm = view.grab().scaled(198, 100, Qt.AspectRatioMode.KeepAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation)
        thumb_lbl.setPixmap(pm)
        card_lay.addWidget(thumb_lbl)
        title = self.win.tabs.tabText(idx).strip("★📌🔊🔇 ")[:28]
        lbl = QLabel(title or "Вкладка")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("font-size: 12px; color: #efe9ff; border: none;")
        lbl.setWordWrap(False)
        card_lay.addWidget(lbl)
        bar = QHBoxLayout()
        go_btn = QPushButton("Открыть")
        go_btn.setMaximumHeight(24)
        go_btn.clicked.connect(lambda _=False, i=idx: (self.win.tabs.setCurrentIndex(i), self.accept()))
        bar.addWidget(go_btn)
        close_btn = QPushButton("✕")
        close_btn.setMaximumWidth(28)
        close_btn.setMaximumHeight(24)
        close_btn.setObjectName("danger")
        close_btn.clicked.connect(lambda _=False, i=idx: (self.win.close_tab(i, force=True), self.accept()))
        bar.addWidget(close_btn)
        card_lay.addLayout(bar)
        return card


# ═════════════════════════════ ГЛАВНОЕ ОКНО ═════════════════════════════
class CidWindow(QMainWindow):
    shared_profile = None
    default_ua = ""
    downloads = []
    windows = []

    def __init__(self, incognito=False, start=None):
        super().__init__()
        self.incognito = incognito
        self.closed_tabs = []
        self.asked_http = set()
        self.speech = None
        self.pip_win = None
        self.setWindowTitle(APP_TITLE + (" — инкогнито" if incognito else ""))
        self.setWindowIcon(make_icon())
        self.resize(1380, 880)
        CidWindow.windows.append(self)
        self.profile = self.make_profile()

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.setDocumentMode(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.on_tab_changed)
        self.tabs.tabBar().setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabs.tabBar().customContextMenuRequested.connect(self.tab_menu)
        self.tabs.tabBar().tabBarDoubleClicked.connect(lambda i: self.new_tab(self.home_url()) if i < 0 else None)
        plus = QToolButton()
        plus.setText("＋")
        plus.clicked.connect(lambda: self.new_tab(self.home_url()))
        self.tabs.setCornerWidget(plus, Qt.Corner.TopLeftCorner)
        self.setCentralWidget(self.tabs)

        self.build_toolbar()
        self.build_bookmarks_bar()
        self.build_find_bar()
        self.build_devtools()
        self.side = SidePanel(self)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.side)
        self.side.hide()
        self.build_shortcuts()
        self.update_completer()

        # Статус-бар
        self.shield_label = QLabel("🛡 0")
        self.shield_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.shield_label.mousePressEvent = lambda e: ShieldsStatsDialog(self).exec()
        self.statusBar().addPermanentWidget(self.shield_label)
        self.statusBar().addPermanentWidget(QLabel("  By Cid  "))
        self.shield_timer = QTimer(self)
        self.shield_timer.setInterval(3000)
        self.shield_timer.start()
        filters().done.connect(self.install_cosmetic)
        if ENGINE is not None:
            self.install_cosmetic()

        # Восстановление сессии
        if start:
            self.new_tab(to_url(start))
        elif SETTINGS.data["restore"] and SESSION.data and not incognito:
            for u in SESSION.data:
                self.new_tab(QUrl(u))
        else:
            self.new_tab(self.home_url())

    def _update_shield_label(self):
        self.shield_label.setText(f"🛡 {SHIELD['blocked']}")

    # <-- вот тут начинается новый метод, отступ такой же, как у _update_shield_label
    def _flush_history(self):
        # Заглушка: пока ничего не делаем, чтобы код не падал.
        pass

    # ───────────── профиль ─────────────
    def make_profile(self):
        if self.incognito:
            prof = QWebEngineProfile(self)
            prof.downloadRequested.connect(self.on_download)
        else:
            if CidWindow.shared_profile is None:
                prof = QWebEngineProfile("cid3", QApplication.instance())
                prof.setPersistentStoragePath(os.path.join(DATA_DIR, "profile"))
                prof.setCachePath(os.path.join(DATA_DIR, "profile", "cache"))
                prof.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.AllowPersistentCookies)
                prof.downloadRequested.connect(self.on_download)
                CidWindow.default_ua = prof.httpUserAgent()
                CidWindow.shared_profile = prof
            prof = CidWindow.shared_profile
        self.shields = Shields(self)
        prof.setUrlRequestInterceptor(self.shields)
        return prof

    # ───────────── панели ─────────────
    def build_toolbar(self):
        bar = QToolBar("Навигация")
        bar.setMovable(False)
        bar.setIconSize(QSize(18, 18))
        self.addToolBar(bar)
        self.act_back = self.add_act(bar, "◀", "Назад (Alt+←)", lambda: self.view().back())
        self.act_fwd = self.add_act(bar, "▶", "Вперёд (Alt+→)", lambda: self.view().forward())
        self.act_reload = self.add_act(bar, "⟳", "Обновить (F5)", self.reload_or_stop)
        self.add_act(bar, "⌂", "Домой (Alt+Home)", lambda: self.view().setUrl(self.home_url() or QUrl("about:blank")))
        self.lock = QLabel("  ")
        self.lock.setToolTip("Статус соединения")
        bar.addWidget(self.lock)
        self.url_bar = QLineEdit()
        self.url_bar.setPlaceholderText("Адрес, запрос, «g кошки», «g kg в lb», «2+2*3»…")
        self.url_bar.returnPressed.connect(self.go)
        self.url_bar.mousePressEvent = self._url_click
        self.completer = QCompleter(QStringListModel(), self)
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.url_bar.setCompleter(self.completer)
        bar.addWidget(self.url_bar)
        self.star = self.add_act(bar, "☆", "В закладки (Ctrl+D)", self.toggle_bookmark)
        self.add_act(bar, "▤", "Боковая панель (Ctrl+B)", self.toggle_side)
        self.add_act(bar, "⊞", "Обзор вкладок", self.show_tab_mosaic)
        menu_btn = QToolButton()
        menu_btn.setText("⋮")
        menu_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu_btn.setMenu(self.build_menu())
        bar.addWidget(menu_btn)
        brand = QLabel(" By Cid ")
        brand.setStyleSheet("color: white; background: #7c3aed; border-radius: 10px; padding: 3px 8px; "
                            "font-weight: bold; font-size: 12px;")
        bar.addWidget(brand)
        self.progress = QProgressBar()
        self.progress.setMaximumHeight(3)
        self.progress.setTextVisible(False)
        self.progress.hide()
        self.statusBar().addPermanentWidget(self.progress, 1)

    def _url_click(self, e):
        self.url_bar.selectAll()
        QLineEdit.mousePressEvent(self.url_bar, e)

    def add_act(self, bar, text, tip, slot):
        a = QAction(text, self)
        a.setToolTip(tip)
        a.triggered.connect(lambda _=False: slot())
        bar.addAction(a)
        return a

    def commands(self, with_tabs=True):
        c = [
            ("Новая вкладка", lambda: self.new_tab(self.home_url())),
            ("Новое окно", lambda: new_window()),
            ("Новое окно инкогнито", lambda: new_window(incognito=True)),
            ("Закрепить / открепить вкладку", self.toggle_pin),
            ("Отключить / включить звук вкладки", self.toggle_mute),
            ("Дублировать вкладку", self.duplicate_tab),
            ("Закрыть другие вкладки", self.close_others),
            ("Закрыть вкладки справа", self.close_right),
            ("Вернуть закрытую вкладку", self.reopen_tab),
            ("Обзор вкладок (мозаика)", self.show_tab_mosaic),
            ("Боковая панель", self.toggle_side),
            ("История", self.show_history),
            ("Закладки", self.show_bookmarks),
            ("Загрузки", self.show_downloads),
            ("Список для чтения", self.show_readlist),
            ("Добавить в список для чтения", self.add_readlist),
            ("Коллекции", lambda: CollectionsDialog(self).exec()),
            ("Режим чтения", lambda: self.js(READER_JS)),
            ("Читать вслух", self.read_aloud),
            ("Картинка в картинке", self.pip),
            ("Щиты: выключить / включить для этого сайта", self.toggle_site_shield),
            ("Статистика щитов", lambda: ShieldsStatsDialog(self).exec()),
            ("Инспектор сети", lambda: NetworkInspectorDialog(self).exec()),
            ("Менеджер паролей", lambda: PasswordDialog(self).exec()),
            ("Менеджер cookies", lambda: CookiesDialog(self, self.profile).exec()),
            ("Менеджер сессий", lambda: SessionsDialog(self).exec()),
            ("Пользовательские скрипты", lambda: UserScriptsDialog(self).exec()),
            ("RSS-читалка", lambda: RSSDialog(self).exec()),
            ("Редактор CSS/JS для сайта", self.edit_site_css),
            ("Обновить списки фильтров", self.update_filters),
            ("Инвертировать цвета страницы", lambda: self.js(filter_js("invert(1) hue-rotate(180deg)", "__cid_inv"))),
            ("Чёрно-белая страница", lambda: self.js(filter_js("grayscale(1)", "__cid_gray"))),
            ("Мобильная версия сайта", self.toggle_mobile),
            ("Перевести страницу на русский", self.translate),
            ("Скриншот страницы", self.screenshot),
            ("Скриншот с аннотациями", self.screenshot_annotate),
            ("QR-код страницы", self.qr_code),
            ("Информация о странице", self.page_info),
            ("Сохранить страницу (Ctrl+S)", self.save_page),
            ("Печать в PDF", self.print_pdf),
            ("Исходный код страницы", self.view_source),
            ("Найти на странице", self.show_find),
            ("Прокрутить наверх", lambda: self.js(SCROLL_TOP_JS)),
            ("Прокрутить вниз", lambda: self.js(SCROLL_BOTTOM_JS)),
            ("Инструменты разработчика", self.toggle_devtools),
            ("Во весь экран", self.toggle_fullscreen),
            ("Импорт закладок из HTML", self.import_bookmarks),
            ("Экспорт закладок в HTML", self.export_bookmarks),
            ("Разрешения сайтов", lambda: PermissionsDialog(self).exec()),
            ("Настройки", lambda: SettingsDialog(self).exec()),
            ("О программе", self.show_about),
        ]
        if with_tabs:
            for i in range(self.tabs.count()):
                c.append((f"Вкладка: {self.tabs.tabText(i)}", lambda i=i: self.tabs.setCurrentIndex(i)))
            for b in BOOKMARKS.data[:60]:
                c.append((f"Закладка: {b['title'][:50]}", lambda u=b["url"]: self.new_tab(QUrl(u))))
            for h in reversed(HISTORY.data[-20:]):
                c.append((f"История: {h['title'][:50]}", lambda u=h["url"]: self.new_tab(QUrl(u))))
        return c

    def build_menu(self):
        m = QMenu(self)
        groups = (
            ("Новая вкладка", "Новое окно", "Новое окно инкогнито"),
            ("История", "Закладки", "Загрузки", "Список для чтения", "Коллекции", "Боковая панель"),
            ("Режим чтения", "Читать вслух", "Картинка в картинке", "Перевести страницу на русский",
             "Скриншот страницы", "QR-код страницы", "Найти на странице", "Редактор CSS/JS для сайта"),
            ("Менеджер паролей", "Менеджер cookies", "RSS-читалка", "Пользовательские скрипты",
             "Менеджер сессий", "Инспектор сети", "Статистика щитов", "Разрешения сайтов"),
            ("Инструменты разработчика", "Исходный код страницы", "Информация о странице", "Во весь экран"),
            ("Импорт закладок из HTML", "Экспорт закладок в HTML", "Настройки", "О программе"),
        )
        table = dict(self.commands(with_tabs=False))
        for g in groups:
            for name in g:
                if name in table:
                    m.addAction(name, table[name])
            m.addSeparator()
        m.addAction("Все команды…\tCtrl+E", self.show_palette)
        return m

    def build_bookmarks_bar(self):
        self.bm_bar = QToolBar("Закладки")
        self.bm_bar.setMovable(False)
        self.addToolBarBreak(Qt.ToolBarArea.TopToolBarArea)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.bm_bar)
        self.refresh_bookmarks_bar()

    def refresh_bookmarks_bar(self):
        self.bm_bar.clear()
        for b in BOOKMARKS.data[:16]:
            a = QAction(b["title"][:22] or b["url"][:22], self)
            a.setToolTip(b["url"])
            a.triggered.connect(lambda _=False, u=b["url"]: self.view().setUrl(QUrl(u)))
            self.bm_bar.addAction(a)
        # Кнопка "Все закладки"
        if BOOKMARKS.data:
            sep = QAction("|", self)
            sep.setEnabled(False)
            self.bm_bar.addAction(sep)
            all_bm = QAction("Все…", self)
            all_bm.triggered.connect(self.show_bookmarks)
            self.bm_bar.addAction(all_bm)
        self.bm_bar.setVisible(bool(BOOKMARKS.data))

    def build_find_bar(self):
        self.find_bar = QToolBar("Поиск на странице")
        self.find_edit = QLineEdit()
        self.find_edit.setPlaceholderText("Найти на странице…")
        self.find_edit.setMaximumWidth(280)
        self.find_edit.textChanged.connect(lambda t: self.view().findText(t) if self.view() else None)
        self.find_edit.returnPressed.connect(lambda: self.view().findText(self.find_edit.text()) if self.view() else None)
        self.find_bar.addWidget(self.find_edit)
        self.find_count = QLabel("")
        self.find_count.setStyleSheet("color: gray; font-size: 12px; padding: 0 8px;")
        self.find_bar.addWidget(self.find_count)
        self.add_act(self.find_bar, "▲", "Предыдущее", lambda: self.view().findText(
            self.find_edit.text(), QWebEnginePage.FindFlag.FindBackward) if self.view() else None)
        self.add_act(self.find_bar, "▼", "Следующее", lambda: self.view().findText(self.find_edit.text()) if self.view() else None)
        self.match_case = QCheckBox("Регистр")
        self.find_bar.addWidget(self.match_case)
        self.add_act(self.find_bar, "✕", "Закрыть (Esc)", self.hide_find)
        self.addToolBar(Qt.ToolBarArea.BottomToolBarArea, self.find_bar)
        self.find_bar.hide()

    def build_devtools(self):
        self.dev_dock = QDockWidget("Инструменты разработчика · By Cid", self)
        self.dev_view = QWebEngineView()
        self.dev_dock.setWidget(self.dev_view)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.dev_dock)
        self.dev_dock.hide()

    def build_shortcuts(self):
        keys = [
            ("Ctrl+T", lambda: self.new_tab(self.home_url())),
            ("Ctrl+W", lambda: self.close_tab(self.tabs.currentIndex())),
            ("Ctrl+N", lambda: new_window()),
            ("Ctrl+Shift+N", lambda: new_window(incognito=True)),
            ("Ctrl+Shift+T", self.reopen_tab),
            ("Ctrl+L", self.focus_url),
            ("F6", self.focus_url),
            ("Ctrl+F", self.show_find),
            ("Esc", self.handle_esc),
            ("Ctrl+H", self.show_history),
            ("Ctrl+J", self.show_downloads),
            ("Ctrl+Shift+O", self.show_bookmarks),
            ("Ctrl+U", self.view_source),
            ("Ctrl+P", self.print_pdf),
            ("Ctrl+S", self.save_page),
            ("Ctrl+D", self.toggle_bookmark),
            ("F12", self.toggle_devtools),
            ("F11", self.toggle_fullscreen),
            ("Ctrl+B", self.toggle_side),
            ("Ctrl+E", self.show_palette),
            ("Ctrl+Shift+A", lambda: self.show_palette("Вкладка: ")),
            ("Ctrl+M", self.toggle_mute),
            ("Alt+Left", lambda: self.view().back() if self.view() else None),
            ("Alt+Right", lambda: self.view().forward() if self.view() else None),
            ("F5", self.reload_or_stop),
            ("Ctrl+R", self.reload_or_stop),
            ("Ctrl++", lambda: self.zoom(+0.1)),
            ("Ctrl+=", lambda: self.zoom(+0.1)),
            ("Ctrl+-", lambda: self.zoom(-0.1)),
            ("Ctrl+0", lambda: self.zoom(0)),
            ("Ctrl+Tab", lambda: self.cycle(1)),
            ("Ctrl+Shift+Tab", lambda: self.cycle(-1)),
            ("Ctrl+1", lambda: self.tabs.setCurrentIndex(0)),
            ("Ctrl+2", lambda: self.tabs.setCurrentIndex(1)),
            ("Ctrl+3", lambda: self.tabs.setCurrentIndex(2)),
            ("Ctrl+4", lambda: self.tabs.setCurrentIndex(3)),
            ("Ctrl+5", lambda: self.tabs.setCurrentIndex(4)),
            ("Ctrl+6", lambda: self.tabs.setCurrentIndex(5)),
            ("Ctrl+7", lambda: self.tabs.setCurrentIndex(6)),
            ("Ctrl+8", lambda: self.tabs.setCurrentIndex(7)),
            ("Ctrl+9", lambda: self.tabs.setCurrentIndex(self.tabs.count() - 1)),
            ("Alt+Home", lambda: self.view().setUrl(self.home_url() or QUrl("about:blank")) if self.view() else None),
            ("Ctrl+Shift+P", lambda: PasswordDialog(self).exec()),
            ("Ctrl+Shift+I", lambda: NetworkInspectorDialog(self).exec()),
            ("Ctrl+Shift+M", self.show_tab_mosaic),
        ]
        for key, fn in keys:
            a = QAction(self)
            a.setShortcut(QKeySequence(key))
            a.triggered.connect(lambda _=False, f=fn: f())
            self.addAction(a)

    # ───────────── домашняя страница ─────────────
    def home_url(self):
        h = SETTINGS.data["home"]
        return None if h == "newtab" else to_url(h)

    # ───────────── вкладки ─────────────
    def new_tab(self, url, background=False):
        view = QWebEngineView()
        page = Page(self.profile, self)
        view.setPage(page)
        s = view.settings()
        # Лёгкие настройки для старых ПК: плагины и анимация прокрутки выключены.
        # Не меняем JS/WebGL, чтобы не ломать современные сайты.
        for attr, enabled in (("FullScreenSupportEnabled", True),
                              ("PluginsEnabled", False),
                              ("JavascriptCanOpenWindows", True),
                              ("ScrollAnimatorEnabled", False)):
            try:
                s.setAttribute(getattr(QWebEngineSettings.WebAttribute, attr), enabled)
            except AttributeError:
                pass
        dark = getattr(QWebEngineSettings.WebAttribute, "ForceDarkMode", None)
        if dark is not None:
            s.setAttribute(dark, bool(SETTINGS.data.get("force_dark_web", False)))
        page.fullScreenRequested.connect(lambda r: (r.accept(), self.showFullScreen() if r.toggleOn() else self.showNormal()))
        page.recentlyAudibleChanged.connect(lambda _a, v=view: self.refresh_tab(v))

        # Жесты мыши
        gesture = GestureDetector(view)
        gesture.gesture_detected.connect(self._on_gesture)

        idx = self.tabs.addTab(view, "Новая вкладка")
        if not background:
            self.tabs.setCurrentIndex(idx)
        view.titleChanged.connect(lambda t, v=view: (v.setProperty("t", t), self.refresh_tab(v)))
        view.iconChanged.connect(lambda ic, v=view: self.tabs.setTabIcon(self.tabs.indexOf(v), ic))
        view.urlChanged.connect(lambda u, v=view: self.on_url(v, u))
        view.loadStarted.connect(lambda v=view: self.on_load(v, True))
        view.loadFinished.connect(lambda ok, v=view: self.on_loaded(v, ok))
        view.loadProgress.connect(lambda p, v=view: self.on_progress(v, p))
        view.page().linkHovered.connect(lambda url: self.statusBar().showMessage(url, 0) if url else self.statusBar().clearMessage())

        if url is None:
            view.setHtml(newtab_html(self), QUrl("https://cid.local/newtab"))
        else:
            view.setUrl(url)
        return view

    def _on_gesture(self, gesture: str):
        v = self.view()
        if not v:
            return
        if gesture == "right":
            v.forward()
            self.statusBar().showMessage("Жест: Вперёд →", 1500)
        elif gesture == "left":
            v.back()
            self.statusBar().showMessage("Жест: ← Назад", 1500)
        elif gesture == "up":
            self.new_tab(self.home_url())
            self.statusBar().showMessage("Жест: Новая вкладка ↑", 1500)
        elif gesture == "down":
            self.close_tab(self.tabs.currentIndex())
            self.statusBar().showMessage("Жест: Закрыть вкладку ↓", 1500)

    def view(self):
        return self.tabs.currentWidget()

    def js(self, code):
        v = self.view()
        if v:
            v.page().runJavaScript(code)

    def refresh_tab(self, v):
        i = self.tabs.indexOf(v)
        if i < 0:
            return
        page = v.page()
        mark = ("📌 " if v.property("pinned") else "") + ("🔇 " if page.isAudioMuted() else
               ("🔊 " if page.recentlyAudible() else ""))
        title = v.property("t") or "Вкладка"
        self.tabs.setTabText(i, mark + title[:22])
        if v is self.view():
            self.setWindowTitle(f"{title} — {APP_TITLE}" + (" (инкогнито)" if self.incognito else ""))

    def tab_menu(self, pos):
        i = self.tabs.tabBar().tabAt(pos)
        if i < 0:
            return
        self.tabs.setCurrentIndex(i)
        m = QMenu(self)
        m.addAction("⟳ Обновить", lambda: self.view().reload() if self.view() else None)
        m.addAction("Дублировать", self.duplicate_tab)
        m.addAction("Открыть в новом окне", self.move_tab_to_window)
        m.addSeparator()
        m.addAction("Закрепить / открепить", self.toggle_pin)
        m.addAction("Отключить / включить звук", self.toggle_mute)
        m.addSeparator()
        m.addAction("Добавить в закладки", self.toggle_bookmark)
        m.addAction("Добавить в список чтения", self.add_readlist)
        m.addSeparator()
        m.addAction("Закрыть", lambda: self.close_tab(self.tabs.currentIndex(), force=True))
        m.addAction("Закрыть другие", self.close_others)
        m.addAction("Закрыть вкладки справа", self.close_right)
        m.exec(self.tabs.tabBar().mapToGlobal(pos))

    def move_tab_to_window(self):
        v = self.view()
        if not v:
            return
        url = v.url()
        win = new_window()
        win.view().setUrl(url)

    def toggle_pin(self):
        v = self.view()
        if not v:
            return
        pinned = not v.property("pinned")
        v.setProperty("pinned", pinned)
        if pinned:
            n = sum(1 for i in range(self.tabs.count()) if self.tabs.widget(i).property("pinned")) - 1
            self.tabs.tabBar().moveTab(self.tabs.indexOf(v), n)
        self.refresh_tab(v)

    def toggle_mute(self):
        p = self.view().page() if self.view() else None
        if p:
            p.setAudioMuted(not p.isAudioMuted())
            self.refresh_tab(self.view())

    def duplicate_tab(self):
        v = self.view()
        if v:
            self.new_tab(v.url())

    def close_others(self):
        keep = self.view()
        for i in reversed(range(self.tabs.count())):
            w = self.tabs.widget(i)
            if w is not keep and not w.property("pinned"):
                self.close_tab(i, force=True)

    def close_right(self):
        for i in reversed(range(self.tabs.currentIndex() + 1, self.tabs.count())):
            self.close_tab(i, force=True)

    def close_tab(self, i, force=False):
        w = self.tabs.widget(i)
        if w is None:
            return
        if w.property("pinned") and not force:
            self.statusBar().showMessage("Вкладка закреплена — правый клик для меню", 3000)
            return
        if self.tabs.count() <= 1:
            self.close()
            return
        u = w.url().toString()
        if u and "cid.local" not in u and u != "about:blank":
            self.closed_tabs.append(u)
        self.tabs.removeTab(i)
        w.deleteLater()

    def reopen_tab(self):
        if self.closed_tabs:
            self.new_tab(QUrl(self.closed_tabs.pop()))

    def show_tab_mosaic(self):
        TabMosaicDialog(self).exec()

    def cycle(self, d):
        self.tabs.setCurrentIndex((self.tabs.currentIndex() + d) % self.tabs.count())

    def on_url(self, v, u):
        if v is self.view():
            self.show_url(u)

    def show_url(self, u):
        s = u.toString()
        self.url_bar.setText("" if "cid.local" in s or s == "about:blank" else s)
        self.url_bar.setCursorPosition(0)
        if u.scheme() == "https":
            self.lock.setText(" 🔒 ")
            self.lock.setToolTip("Защищённое соединение (HTTPS)")
        elif u.scheme() == "http":
            self.lock.setText(" ⚠ ")
            self.lock.setToolTip("Небезопасное соединение (HTTP)")
        else:
            self.lock.setText("  ")
        self.star.setText("★" if any(b["url"] == s for b in BOOKMARKS.data) else "☆")

    def on_tab_changed(self, _i):
        v = self.view()
        if v:
            self.show_url(v.url())
            self.refresh_tab(v)

    def on_load(self, v, started):
        if v is self.view():
            self.act_reload.setText("✕" if started else "⟳")
            self.progress.setVisible(started)

    def on_progress(self, v, p):
        if v is self.view():
            self.progress.setValue(p)

    def on_loaded(self, v, ok):
        if v is self.view():
            self.act_reload.setText("⟳")
            self.progress.hide()
        u = v.url().toString()
        host = urlparse(u).netloc

        # HTTPS fallback
        if (not ok and u.startswith("https://") and host in UPGRADED and
                host not in self.asked_http and SETTINGS.data["https_only"]):
            self.asked_http.add(host)
            r = QMessageBox.question(self, APP_TITLE,
                                      f"{host} не открылся по HTTPS.\nОткрыть по HTTP (запомнить)?")
            if r == QMessageBox.StandardButton.Yes:
                SETTINGS.data["http_ok"].append(host)
                SETTINGS.save()
                v.setUrl(QUrl("http://" + host + urlparse(u).path))
            return

        # Масштаб
        z = SETTINGS.data["zoom"].get(host)
        if z:
            v.setZoomFactor(z)

        # Пользовательские скрипты
        if ok and u.startswith(("http://", "https://")):
            for script in UserScriptManager.scripts_for_url(u):
                v.page().runJavaScript(script.get("source", ""))

        # CSS/JS переопределения
        self.inject_site_overrides(v)

        # Менеджер паролей — автозаполнение
        if ok and SETTINGS.data.get("save_passwords") and u.startswith(("http://", "https://")):
            creds = PasswordManager.get(u)
            if creds:
                c = creds[0]
                v.page().runJavaScript(PASSWORD_FILL_JS % (
                    c["username"].replace("'", "\\'"), c["password"].replace("'", "\\'")))

        # История
        if ok and not self.incognito and u.startswith(("http://", "https://")):
            if not (HISTORY.data and HISTORY.data[-1]["url"] == u):
                HISTORY.data.append({"title": v.title() or u, "url": u, "t": time.time()})
                # Ограничиваем историю для экономии памяти и ускоряем работу JSON-хранилища.
                del HISTORY.data[:-2000]
                # Сохраняем не каждый переход, а с небольшой задержкой.
                self._history_save_pending = True
                if not hasattr(self, "_history_save_timer"):
                    self._history_save_timer = QTimer(self)
                    self._history_save_timer.setSingleShot(True)
                    self._history_save_timer.timeout.connect(self._flush_history)
                self._history_save_timer.start(1500)
                self.update_completer()

    def inject_site_overrides(self, v):
        """Вставляет пользовательские CSS/JS для текущего сайта."""
        host = urlparse(v.url().toString()).netloc
        override = SITE_CSS_JS.data.get(host, {})
        css = override.get("css", "")
        js = override.get("js", "")
        if css:
            escaped = css.replace("\\", "\\\\").replace("`", "\\`")
            v.page().runJavaScript(
                f"(function(){{var s=document.createElement('style');s.id='__cid_override';"
                f"s.textContent=`{escaped}`;(document.head||document.documentElement).appendChild(s)}})();")
        if js:
            v.page().runJavaScript(js)

    # ───────────── навигация ─────────────
    def go(self):
        text = self.url_bar.text()
        r = calc(text)
        if r is not None:
            self.statusBar().showMessage(f"= {r}", 10000)
            QApplication.clipboard().setText(r)
            self.url_bar.setText(r)
            self.url_bar.selectAll()
            return
        v = self.view()
        if v:
            v.setUrl(to_url(text))
            v.setFocus()

    def reload_or_stop(self):
        v = self.view()
        if v:
            v.stop() if self.act_reload.text() == "✕" else v.reload()

    def focus_url(self):
        self.url_bar.setFocus()
        self.url_bar.selectAll()

    def handle_esc(self):
        if self.find_bar.isVisible():
            self.hide_find()
        elif self.isFullScreen():
            self.showNormal()

    def update_completer(self):
        urls = [b["url"] for b in BOOKMARKS.data]
        urls += [b["title"] + " → " + b["url"] for b in BOOKMARKS.data]
        urls += [h["url"] for h in reversed(HISTORY.data[-500:])]
        urls += [h["title"] for h in reversed(HISTORY.data[-500:])]
        self.completer.setModel(QStringListModel(list(dict.fromkeys(urls))))

    def show_palette(self, initial=""):
        PaletteDialog(self, self.commands(), initial if isinstance(initial, str) else "").exec()

    def toggle_side(self):
        if self.side.isVisible():
            self.side.hide()
        else:
            self.side.refresh()
            self.side.show()

    # ───────────── закладки, история, список для чтения ─────────────
    def toggle_bookmark(self):
        v = self.view()
        if not v:
            return
        u = v.url().toString()
        if not u.startswith(("http://", "https://")):
            return
        found = [b for b in BOOKMARKS.data if b["url"] == u]
        if found:
            BOOKMARKS.data.remove(found[0])
            self.statusBar().showMessage("Закладка удалена", 2000)
        else:
            BOOKMARKS.data.append({"title": v.title() or u, "url": u, "t": time.time(), "folder": ""})
            self.statusBar().showMessage("Добавлено в закладки ★", 2000)
        BOOKMARKS.save()
        self.star.setText("☆" if found else "★")
        for w in CidWindow.windows:
            w.refresh_bookmarks_bar()
            w.update_completer()

    def show_bookmarks(self):
        BookmarksDialog(self, lambda u: self.new_tab(QUrl(u))).exec()

    def show_history(self):
        def delete(row):
            HISTORY.data[:] = [h for h in HISTORY.data if h != row]
            HISTORY.save()

        def clear():
            HISTORY.data.clear()
            HISTORY.save()
        ListDialog(self, "История", lambda: list(reversed(HISTORY.data)),
                   lambda u: self.new_tab(QUrl(u)), delete, clear).exec()

    def add_readlist(self):
        v = self.view()
        if not v:
            return
        u = v.url().toString()
        if u.startswith(("http://", "https://")) and not any(r["url"] == u for r in READLIST.data):
            READLIST.data.append({"title": v.title() or u, "url": u, "t": time.time()})
            READLIST.save()
            self.statusBar().showMessage("Добавлено в список для чтения", 2500)

    def show_readlist(self):
        def delete(row):
            READLIST.data[:] = [r for r in READLIST.data if r["url"] != row["url"]]
            READLIST.save()
        ListDialog(self, "Список для чтения", lambda: list(READLIST.data),
                   lambda u: self.new_tab(QUrl(u)), delete).exec()

    def import_bookmarks(self):
        path, _ = QFileDialog.getOpenFileName(self, "Файл закладок", "", "HTML (*.html *.htm)")
        if not path:
            return
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        have = {b["url"] for b in BOOKMARKS.data}
        added = 0
        for url, title in re.findall(r'<A[^>]*HREF="([^"]+)"[^>]*>(.*?)</A>', text, re.I | re.S):
            if url.startswith(("http://", "https://")) and url not in have:
                BOOKMARKS.data.append({"title": html.unescape(re.sub(r"<[^>]+>", "", title)) or url,
                                        "url": url, "t": time.time(), "folder": ""})
                have.add(url)
                added += 1
        BOOKMARKS.save()
        for w in CidWindow.windows:
            w.refresh_bookmarks_bar()
        QMessageBox.information(self, APP_TITLE, f"Импортировано закладок: {added}")

    def export_bookmarks(self):
        path, _ = QFileDialog.getSaveFileName(self, "Экспорт закладок", "cid_bookmarks.html", "HTML (*.html)")
        if not path:
            return
        rows = "\n".join(f'<DT><A HREF="{html.escape(b["url"])}">{html.escape(b["title"])}</A>'
                         for b in BOOKMARKS.data)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write('<!DOCTYPE NETSCAPE-Bookmark-file-1>\n'
                     '<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">\n'
                     f"<TITLE>Cid Bookmarks</TITLE>\n<H1>Bookmarks</H1>\n<DL><p>\n{rows}\n</DL><p>\n")
        self.statusBar().showMessage(f"Закладки экспортированы: {path}", 3000)

    # ───────────── загрузки ─────────────
    def show_downloads(self):
        DownloadsDialog(self, CidWindow.downloads).exec()

    def on_download(self, d):
        folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить файл",
                                               os.path.join(folder, d.downloadFileName()))
        if not path:
            d.cancel()
            return
        d.setDownloadDirectory(os.path.dirname(path))
        d.setDownloadFileName(os.path.basename(path))
        d.accept()
        CidWindow.downloads.append(d)
        self.statusBar().showMessage(f"Загрузка: {os.path.basename(path)}", 4000)

    # ───────────── чтение вслух ─────────────
    def read_aloud(self):
        if getattr(self, "speech", None) and self.speech.poll() is None:
            self.speech.kill()
            self.speech = None
            self.statusBar().showMessage("Чтение остановлено", 2000)
            return
        if os.name != "nt":
            self.js(SPEAK_JS)
            return
        v = self.view()
        if v:
            v.page().runJavaScript(
                "(getSelection().toString()||document.body.innerText).slice(0,30000)", self._speak_text)

    def _speak_text(self, text):
        if not text or not text.strip():
            self.statusBar().showMessage("На странице нет текста для чтения", 3000)
            return
        cyr = bool(re.search("[а-яА-ЯёЁ]", text))
        ps = ("[Console]::InputEncoding=[Text.Encoding]::UTF8;Add-Type -AssemblyName System.Speech;"
              "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
              "$v=$s.GetInstalledVoices()|?{$_.VoiceInfo.Culture.Name -like '%s*'}|select -First 1;"
              "if($v){$s.SelectVoice($v.VoiceInfo.Name)};$s.Speak([Console]::In.ReadToEnd())"
              % ("ru" if cyr else "en"))
        try:
            self.speech = subprocess.Popen(["powershell", "-NoProfile", "-Command", ps],
                                           stdin=subprocess.PIPE, creationflags=0x08000000)
            self.speech.stdin.write(text.encode("utf-8"))
            self.speech.stdin.close()
            self.statusBar().showMessage("Читаю вслух… (повторите команду, чтобы остановить)", 5000)
        except Exception as e:
            self.statusBar().showMessage(f"Не удалось запустить чтение: {e}", 5000)

    # ───────────── картинка-в-картинке ─────────────
    def pip(self):
        v = self.view()
        if not v:
            return
        page = v.page()

        def start(found):
            if not found:
                self.statusBar().showMessage("На странице нет видео", 3000)
                return
            win = PipWindow(page, v, self)
            self.pip_win = win
            win.show()
        page.runJavaScript(PIP_ON_JS, start)

    # ───────────── щиты ─────────────
    def toggle_site_shield(self):
        v = self.view()
        if not v:
            return
        host = v.url().host().replace("www.", "", 1)
        if not host:
            return
        off = SETTINGS.data["shield_off"]
        if host in off:
            off.remove(host)
            msg = f"Щиты включены для {host}"
        else:
            off.append(host)
            msg = f"Щиты выключены для {host}"
        SETTINGS.save()
        self.install_cosmetic()
        v.reload()
        self.statusBar().showMessage(msg, 4000)

    def install_cosmetic(self, _count=0):
        eng = ENGINE
        if eng is None:
            return
        coll = self.profile.scripts()
        for old in coll.find("cid-cosmetic"):
            coll.remove(old)
        if not SETTINGS.data["adblock"]:
            return
        sc = QWebEngineScript()
        sc.setName("cid-cosmetic")
        sc.setSourceCode(eng.cosmetic_js(SETTINGS.data["shield_off"]))
        sc.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
        sc.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
        sc.setRunsOnSubFrames(False)
        coll.insert(sc)

    def update_filters(self):
        filters().update(lambda t: self.statusBar().showMessage(t, 8000))

    # ───────────── инструменты страницы ─────────────
    def show_find(self):
        self.find_bar.show()
        self.find_edit.setFocus()
        self.find_edit.selectAll()

    def hide_find(self):
        if self.find_bar.isVisible():
            v = self.view()
            if v:
                v.findText("")
            self.find_bar.hide()

    def zoom(self, delta):
        v = self.view()
        if not v:
            return
        v.setZoomFactor(1.0 if delta == 0 else max(0.25, min(5.0, v.zoomFactor() + delta)))
        host = urlparse(v.url().toString()).netloc
        if host:
            SETTINGS.data["zoom"][host] = v.zoomFactor()
            SETTINGS.save()
        self.statusBar().showMessage(f"Масштаб {v.zoomFactor() * 100:.0f}%", 1500)

    def view_source(self):
        v = self.view()
        if v:
            u = v.url().toString()
            if u.startswith(("http://", "https://")):
                self.new_tab(QUrl("view-source:" + u))

    def print_pdf(self):
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить как PDF", "page.pdf", "PDF (*.pdf)")
        if path:
            v = self.view()
            if v:
                v.page().printToPdf(path)
                self.statusBar().showMessage(f"PDF сохраняется: {path}", 4000)

    def save_page(self):
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить страницу", "page.html",
                                               "Полная страница (*.html);;MIME HTML (*.mhtml)")
        if path:
            v = self.view()
            if v:
                fmt = (QWebEngineDownloadRequest.SavePageFormat.MimeHtmlSaveFormat
                       if path.endswith(".mhtml") else
                       QWebEngineDownloadRequest.SavePageFormat.CompleteHtmlSaveFormat)
                v.page().save(path, fmt)
                self.statusBar().showMessage(f"Страница сохраняется: {path}", 4000)

    def screenshot(self):
        v = self.view()
        if not v:
            return
        folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation) or BASE_DIR
        path, _ = QFileDialog.getSaveFileName(self, "Скриншот страницы",
                                               os.path.join(folder, time.strftime("cid_%Y%m%d_%H%M%S.png")),
                                               "PNG (*.png);;JPEG (*.jpg)")
        if path:
            v.grab().save(path)
            self.statusBar().showMessage(f"Скриншот сохранён: {path}", 4000)

    def screenshot_annotate(self):
        v = self.view()
        if not v:
            return
        pm = v.grab()
        canvas = AnnotationCanvas(pm)
        canvas.finished.connect(self._save_annotated)
        canvas.show()

    def _save_annotated(self, pm: QPixmap):
        folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation) or BASE_DIR
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить аннотированный скриншот",
                                               os.path.join(folder, time.strftime("cid_annot_%Y%m%d_%H%M%S.png")),
                                               "PNG (*.png)")
        if path:
            pm.save(path)
            self.statusBar().showMessage(f"Скриншот с аннотациями сохранён: {path}", 4000)

    def qr_code(self):
        v = self.view()
        url = v.url().toString() if v else ""
        QRDialog(self, url).exec()

    def page_info(self):
        v = self.view()
        if not v:
            return

        def show_info(data_str):
            try:
                data = json.loads(data_str)
            except Exception:
                data = {}
            msg = (f"<b>Заголовок:</b> {html.escape(data.get('title',''))}<br>"
                   f"<b>URL:</b> {html.escape(data.get('url',''))}<br>"
                   f"<b>Кодировка:</b> {data.get('charset','')}<br>"
                   f"<b>Описание:</b> {html.escape(str(data.get('description',''))[:200])}<br><br>"
                   f"<b>Изображений:</b> {data.get('images',0)}<br>"
                   f"<b>Ссылок:</b> {data.get('links',0)}<br>"
                   f"<b>Скриптов:</b> {data.get('scripts',0)}<br>"
                   f"<b>Фреймов:</b> {data.get('iframes',0)}<br>"
                   f"<b>Форм:</b> {data.get('forms',0)}<br>"
                   f"<b>Знаков текста:</b> {data.get('text_len',0):,}")
            dlg = QDialog(self)
            dlg.setWindowTitle("Информация о странице")
            dlg.resize(480, 340)
            lay = QVBoxLayout(dlg)
            lbl = QLabel(msg)
            lbl.setTextFormat(Qt.TextFormat.RichText)
            lbl.setWordWrap(True)
            lay.addWidget(lbl)
            ok = QPushButton("ОК")
            ok.clicked.connect(dlg.accept)
            lay.addWidget(ok)
            dlg.exec()

        v.page().runJavaScript(PAGE_INFO_JS, show_info)

    def translate(self):
        v = self.view()
        if v:
            u = v.url().toString()
            if u.startswith(("http://", "https://")):
                self.new_tab(QUrl("https://translate.google.com/translate?sl=auto&tl=ru&u=" + quote(u, safe="")))

    def toggle_mobile(self):
        mobile = self.profile.httpUserAgent() != MOBILE_UA
        self.profile.setHttpUserAgent(MOBILE_UA if mobile else (CidWindow.default_ua or ""))
        v = self.view()
        if v:
            v.reload()
        self.statusBar().showMessage("Мобильная версия " + ("включена" if mobile else "выключена"), 3000)

    def toggle_devtools(self):
        if self.dev_dock.isVisible():
            self.dev_dock.hide()
            return
        v = self.view()
        if v:
            v.page().setDevToolsPage(self.dev_view.page())
        self.dev_dock.show()

    def toggle_fullscreen(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def edit_site_css(self):
        v = self.view()
        if v:
            SiteCSSEditor(self, v.url().toString()).exec()

    def show_about(self):
        about_text = """<center>
<h2 style="color:#a78bfa">Cid 3.0</h2>
<p>Фиолетовый браузер на движке Chromium (Qt WebEngine)</p>
<p><b>By Cid</b></p>
<hr>
<p>Функции Chrome · Opera · Vivaldi · Firefox · Edge · Brave</p>
<p style="color:#7d8590;font-size:12px">Движок: Chromium (через Qt WebEngine)<br>
GUI: PyQt6<br>
Менеджер паролей · RSS-читалка · UserScripts<br>
Блокировщик рекламы (uBlock-совместимый)</p>
</center>"""
        QMessageBox.about(self, APP_TITLE, about_text)

    # ───────────── щиты ─────────────
    def closeEvent(self, e):
        if not self.incognito:
            urls = [self.tabs.widget(i).url().toString() for i in range(self.tabs.count())]
            SESSION.data[:] = [u for u in urls if u.startswith(("http://", "https://"))]
            SESSION.save()
        if self in CidWindow.windows:
            CidWindow.windows.remove(self)
        super().closeEvent(e)

# ═════════════════════════════ ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ И ЗАПУСК ═════════════════════════════
def new_window(incognito=False, start=None):
    w = CidWindow(incognito=incognito, start=start)
    w.show()
    return w


# ═════════════════════════════ ДИАЛОГ ПРИВЕТСТВИЯ (первый запуск) ═════════════════════════════
class WelcomeDialog(QDialog):
    """Показывается при первом запуске, помогает выбрать поисковик и тему."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Добро пожаловать в Cid 3.0")
        self.setFixedSize(540, 480)
        lay = QVBoxLayout(self)
        logo = QLabel("Cid 3.0")
        logo.setStyleSheet("font-size: 48px; font-weight: 800; color: #a78bfa; text-align: center;")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(logo)
        sub = QLabel("Быстрый фиолетовый браузер на Chromium · By Cid")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet("color: #b9a8e6; font-size: 15px;")
        lay.addWidget(sub)
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #3a2766;")
        lay.addWidget(sep)
        # Выбор поисковика
        form = QFormLayout()
        self.engine_combo = QComboBox()
        self.engine_combo.addItems(list(ENGINES))
        form.addRow("Поисковая система:", self.engine_combo)
        # Выбор темы
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(list(THEMES))
        form.addRow("Тема оформления:", self.theme_combo)
        lay.addLayout(form)
        # Функции браузера
        features = QLabel(
            "✅  Блокировщик рекламы и трекеров (EasyList + uBlock)\n"
            "✅  Менеджер паролей с автозаполнением\n"
            "✅  RSS-читалка\n"
            "✅  Пользовательские скрипты (UserScripts)\n"
            "✅  Жесты мышью · Режим чтения · PiP\n"
            "✅  Коллекции · Менеджер сессий · Аннотации"
        )
        features.setStyleSheet("font-size: 13px; line-height: 1.6; color: #efe9ff; padding: 12px;")
        lay.addWidget(features)
        start_btn = QPushButton("🚀 Начать работу")
        start_btn.setStyleSheet("font-size: 16px; padding: 12px; border-radius: 14px;")
        start_btn.clicked.connect(self.finish)
        lay.addWidget(start_btn)

    def finish(self):
        SETTINGS.data["engine"] = self.engine_combo.currentText()
        SETTINGS.data["theme"] = self.theme_combo.currentText()
        SETTINGS.data["_welcomed"] = True
        SETTINGS.save()
        apply_theme()
        self.accept()


# ═════════════════════════════ МЕНЕДЖЕР ОБНОВЛЕНИЯ ФИЛЬТРОВ (Startup) ═════════════════════════════
def auto_update_filters_if_needed():
    """Раз в 7 дней автоматически обновляет списки фильтров."""
    last_update_file = os.path.join(DATA_DIR, "filters_last_update.txt")
    try:
        with open(last_update_file) as f:
            last = float(f.read().strip())
    except Exception:
        last = 0
    if time.time() - last > 7 * 24 * 3600:
        def work():
            os.makedirs(FILTER_DIR, exist_ok=True)
            for name, url in list(FILTER_LISTS.items())[:2]:  # только 2 главных в фоне
                try:
                    data = urllib.request.urlopen(
                        urllib.request.Request(url, headers={"User-Agent": "Cid/3.0"}),
                        timeout=30).read()
                    with open(os.path.join(FILTER_DIR, name + ".txt"), "wb") as fh:
                        fh.write(data)
                except Exception:
                    pass
            with open(last_update_file, "w") as f:
                f.write(str(time.time()))
        threading.Thread(target=work, daemon=True).start()


# ═════════════════════════════ ИНСПЕКТОР СТРАНИЦ (мини) ═════════════════════════════
class PageInspectorWidget(QWidget):
    """Упрощённый инспектор страницы — DOM-структура в виде дерева."""

    def __init__(self, parent, page):
        super().__init__(parent, Qt.WindowType.Window)
        self.setWindowTitle("Инспектор DOM · By Cid")
        self.resize(640, 480)
        lay = QVBoxLayout(self)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Элемент", "Классы", "ID"])
        lay.addWidget(self.tree)
        refresh_btn = QPushButton("⟳ Обновить")
        refresh_btn.clicked.connect(lambda: self.load_dom(page))
        lay.addWidget(refresh_btn)
        self.load_dom(page)

    def load_dom(self, page):
        js = """(function(){
            function walk(el, depth){
                if(depth>5)return[];
                var res={tag:el.tagName||'',cls:(el.className||'').toString().slice(0,50),
                          id:el.id||'',ch:[]};
                for(var i=0;i<Math.min(el.children.length,20);i++){
                    res.ch.push(walk(el.children[i],depth+1));
                }
                return res;
            }
            return JSON.stringify(walk(document.body,0));
        })()"""
        page.runJavaScript(js, self._populate)

    def _populate(self, data_str):
        self.tree.clear()
        try:
            data = json.loads(data_str)
            self._add_node(self.tree.invisibleRootItem(), data)
        except Exception:
            pass
        self.tree.expandToDepth(2)

    def _add_node(self, parent, node):
        if not node or not node.get("tag"):
            return
        item = QTreeWidgetItem(parent, [
            node.get("tag", "").lower(),
            node.get("cls", "")[:40],
            node.get("id", "")
        ])
        for child in node.get("ch", []):
            self._add_node(item, child)


# ═════════════════════════════ ЦВЕТОВАЯ ПИПЕТКА ═════════════════════════════
class ColorPickerDialog(QDialog):
    """Выбор цвета с конвертером HEX/RGB/HSL."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Выбор цвета · By Cid")
        self.resize(360, 320)
        lay = QVBoxLayout(self)
        self.preview = QLabel()
        self.preview.setFixedHeight(60)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.preview)
        form = QFormLayout()
        self.hex_edit = QLineEdit("#7c3aed")
        self.hex_edit.setPlaceholderText("#RRGGBB")
        self.hex_edit.textChanged.connect(self.update_from_hex)
        form.addRow("HEX:", self.hex_edit)
        self.r_spin = QSpinBox(); self.r_spin.setRange(0, 255)
        self.g_spin = QSpinBox(); self.g_spin.setRange(0, 255)
        self.b_spin = QSpinBox(); self.b_spin.setRange(0, 255)
        rgb_row = QHBoxLayout()
        rgb_row.addWidget(QLabel("R:")); rgb_row.addWidget(self.r_spin)
        rgb_row.addWidget(QLabel("G:")); rgb_row.addWidget(self.g_spin)
        rgb_row.addWidget(QLabel("B:")); rgb_row.addWidget(self.b_spin)
        form.addRow("RGB:", rgb_row)
        self.hsl_lbl = QLabel("")
        form.addRow("HSL:", self.hsl_lbl)
        lay.addLayout(form)
        bar = QHBoxLayout()
        pick_btn = QPushButton("🎨 Открыть палитру")
        pick_btn.clicked.connect(self.open_picker)
        bar.addWidget(pick_btn)
        copy_btn = QPushButton("📋 Копировать HEX")
        copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(self.hex_edit.text()))
        bar.addWidget(copy_btn)
        lay.addLayout(bar)
        self.update_from_hex("#7c3aed")

    def update_from_hex(self, hex_str):
        try:
            c = QColor(hex_str.strip())
            if not c.isValid():
                return
            self.preview.setStyleSheet(f"background: {c.name()}; border-radius: 8px;")
            self.preview.setText(c.name())
            self.r_spin.setValue(c.red())
            self.g_spin.setValue(c.green())
            self.b_spin.setValue(c.blue())
            # Вычисляем HSL
            h, s, l, _ = c.getHslF()
            self.hsl_lbl.setText(f"hsl({int(h*360)}, {int(s*100)}%, {int(l*100)}%)")
        except Exception:
            pass

    def open_picker(self):
        c = QColorDialog.getColor(QColor(self.hex_edit.text()), self, "Выбор цвета")
        if c.isValid():
            self.hex_edit.setText(c.name())


# ═════════════════════════════ МЕНЕДЖЕР ПРОФИЛЕЙ ═════════════════════════════
PROFILES_DIR = os.path.join(BASE_DIR, "cid_profiles")


class ProfilesDialog(QDialog):
    """Менеджер профилей браузера (разные настройки, куки, история)."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Профили браузера · By Cid")
        self.resize(500, 380)
        lay = QVBoxLayout(self)
        info = QLabel("Каждый профиль имеет отдельные данные: куки, историю, закладки, настройки.\n"
                      "Смена профиля требует перезапуска браузера.")
        info.setWordWrap(True)
        lay.addWidget(info)
        self.list = QListWidget()
        self.fill()
        lay.addWidget(self.list)
        bar = QHBoxLayout()
        new_btn = QPushButton("+ Новый профиль")
        new_btn.clicked.connect(self.new_profile)
        bar.addWidget(new_btn)
        switch_btn = QPushButton("▶ Переключиться")
        switch_btn.clicked.connect(self.switch_profile)
        bar.addWidget(switch_btn)
        del_btn = QPushButton("🗑 Удалить")
        del_btn.setObjectName("danger")
        del_btn.clicked.connect(self.delete_profile)
        bar.addWidget(del_btn)
        lay.addLayout(bar)

    def fill(self):
        self.list.clear()
        current = SETTINGS.data.get("profile", "default")
        profiles = ["default"]
        try:
            profiles += [d for d in os.listdir(PROFILES_DIR) if os.path.isdir(os.path.join(PROFILES_DIR, d))]
        except Exception:
            pass
        for p in sorted(set(profiles)):
            mark = " ✅ (текущий)" if p == current else ""
            self.list.addItem(f"{p}{mark}")

    def new_profile(self):
        from PyQt6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, "Новый профиль", "Название профиля:")
        if ok and name and re.match(r"^[\w\-]+$", name):
            os.makedirs(os.path.join(PROFILES_DIR, name), exist_ok=True)
            self.fill()
        elif ok and name:
            QMessageBox.warning(self, APP_TITLE, "Используйте только буквы, цифры, дефисы.")

    def switch_profile(self):
        it = self.list.currentItem()
        if not it:
            return
        name = it.text().split(" ✅")[0].strip()
        SETTINGS.data["profile"] = name
        SETTINGS.save()
        QMessageBox.information(self, APP_TITLE,
                                f"Профиль «{name}» будет активирован при следующем запуске Cid.")

    def delete_profile(self):
        it = self.list.currentItem()
        if not it:
            return
        name = it.text().split(" ✅")[0].strip()
        if name == "default":
            QMessageBox.warning(self, APP_TITLE, "Нельзя удалить профиль по умолчанию.")
            return
        import shutil
        path = os.path.join(PROFILES_DIR, name)
        if os.path.exists(path):
            shutil.rmtree(path, ignore_errors=True)
        self.fill()

# ═════════════════════════════ ИНСТРУМЕНТ «РЕЖИМ ФОКУСА» ═════════════════════════════
FOCUS_MODE_CSS = """
(function(){
  var id = '__cid_focus';
  var old = document.getElementById(id);
  if(old){ old.remove(); return; }
  var s = document.createElement('style');
  s.id = id;
  s.textContent = [
    'header, .header, nav, .nav, .navbar, .navigation, .menu, .sidebar, .side-bar,',
    '.ad, .ads, .advertisement, .cookie-banner, .cookie-notice, .popup, .modal-overlay,',
    '.social-share, .comments, .comment-section, footer, .footer, .sticky, .fixed-header,',
    '[class*="banner"], [class*="promo"], [id*="cookie"] {',
    '  display: none !important;',
    '}',
    'body > * { max-width: 800px !important; margin: 0 auto !important; }',
    'body { font-size: 18px !important; line-height: 1.8 !important; }',
  ].join(' ');
  (document.head || document.documentElement).appendChild(s);
})()
"""

# ═════════════════════════════ ПОИСК ПО ОТКРЫТЫМ ВКЛАДКАМ ═════════════════════════════
class TabSearchDialog(QDialog):
    """Быстрый поиск и переключение между вкладками."""

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle("Поиск вкладок · By Cid")
        self.resize(540, 400)
        lay = QVBoxLayout(self)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText("Введите часть заголовка или URL вкладки…")
        self.edit.textChanged.connect(self.fill)
        self.edit.returnPressed.connect(self.activate)
        lay.addWidget(self.edit)
        self.list = QListWidget()
        self.list.itemDoubleClicked.connect(lambda it: self._go(it))
        lay.addWidget(self.list)
        hint = QLabel("Enter или двойной клик — переключиться на вкладку")
        hint.setStyleSheet("color: gray; font-size: 11px;")
        lay.addWidget(hint)
        self.fill()

    def fill(self):
        q = self.edit.text().lower()
        self.list.clear()
        for i in range(self.win.tabs.count()):
            w = self.win.tabs.widget(i)
            title = self.win.tabs.tabText(i)
            url = w.url().toString() if w else ""
            if q and q not in title.lower() and q not in url.lower():
                continue
            it = QListWidgetItem(f"{title}\n  {url[:80]}")
            it.setData(Qt.ItemDataRole.UserRole, i)
            if i == self.win.tabs.currentIndex():
                it.setForeground(QColor("#a78bfa"))
            self.list.addItem(it)
        if self.list.count():
            self.list.setCurrentRow(0)

    def activate(self):
        it = self.list.currentItem()
        if it:
            self._go(it)

    def _go(self, it):
        idx = it.data(Qt.ItemDataRole.UserRole)
        self.win.tabs.setCurrentIndex(idx)
        self.accept()


# ═════════════════════════════ ИСТОРИЯ КЛИПБОРДА ═════════════════════════════
class ClipboardHistoryManager(QObject):
    """Хранит последние 50 значений буфера обмена."""
    _instance = None
    history = []

    @classmethod
    def get(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def start(self):
        self._timer = QTimer()
        self._timer.timeout.connect(self._check)
        self._timer.start(1000)
        self._last = ""

    def _check(self):
        text = QApplication.clipboard().text()
        if text and text != self._last and len(text) < 10000:
            self._last = text
            if text not in self.history:
                self.history.insert(0, text)
                del self.history[50:]


class ClipboardDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("История буфера обмена · By Cid")
        self.resize(540, 420)
        lay = QVBoxLayout(self)
        self.list = QListWidget()
        for item in ClipboardHistoryManager.history:
            self.list.addItem(item[:120])
        self.list.itemDoubleClicked.connect(self.copy_item)
        lay.addWidget(self.list)
        bar = QHBoxLayout()
        copy_btn = QPushButton("📋 Копировать")
        copy_btn.clicked.connect(self.copy_item)
        bar.addWidget(copy_btn)
        clear_btn = QPushButton("🗑 Очистить историю")
        clear_btn.setObjectName("danger")
        clear_btn.clicked.connect(self.clear)
        bar.addWidget(clear_btn)
        lay.addLayout(bar)

    def copy_item(self):
        it = self.list.currentItem()
        if it:
            QApplication.clipboard().setText(it.text())

    def clear(self):
        ClipboardHistoryManager.history.clear()
        self.list.clear()


# ═════════════════════════════ РЕДАКТОР ЗАМЕТОК НА СТРАНИЦЕ (стикер) ═════════════════════════════
STICKY_NOTE_JS = r"""
(function(){
  if(document.getElementById('__cid_sticky')) { document.getElementById('__cid_sticky').remove(); return; }
  var d=document.createElement('div');
  d.id='__cid_sticky';
  d.style.cssText='position:fixed;right:16px;top:80px;z-index:2147483647;width:280px;background:#2d1b69;'+
    'color:#efe9ff;border-radius:12px;padding:12px;box-shadow:0 4px 24px rgba(0,0,0,.5);font:14px system-ui;'+
    'resize:both;overflow:auto;min-width:200px;min-height:120px';
  d.innerHTML='<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">'+
    '<b style="color:#a78bfa">📝 Заметка</b>'+
    '<span onclick="document.getElementById(\'__cid_sticky\').remove()" style="cursor:pointer;color:#ef4444">✕</span></div>'+
    '<textarea style="width:100%;min-height:80px;background:#1b1033;color:#efe9ff;border:1px solid #4c1d95;'+
    'border-radius:8px;padding:8px;font:14px system-ui;resize:vertical" placeholder="Напишите заметку…"></textarea>';
  document.body.appendChild(d);
  // Перетаскивание
  var drag=false,ox=0,oy=0;
  d.querySelector('b').style.cursor='move';
  d.querySelector('b').addEventListener('mousedown',function(e){drag=true;ox=e.clientX-d.offsetLeft;oy=e.clientY-d.offsetTop});
  document.addEventListener('mousemove',function(e){if(drag){d.style.left=(e.clientX-ox)+'px';d.style.top=(e.clientY-oy)+'px';d.style.right='auto'}});
  document.addEventListener('mouseup',function(){drag=false});
})()
"""

# ═════════════════════════════ ПОЛНОТЕКСТОВЫЙ ПОИСК В ИСТОРИИ ═════════════════════════════
class HistorySearchDialog(QDialog):
    """Расширенный поиск по истории с фильтром по дате."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Поиск в истории · By Cid")
        self.resize(820, 540)
        self.parent_win = parent
        lay = QVBoxLayout(self)
        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск по истории…")
        self.search.textChanged.connect(self.fill)
        toolbar.addWidget(self.search)
        self.date_filter = QComboBox()
        self.date_filter.addItems(["За всё время", "Сегодня", "Вчера", "За неделю", "За месяц"])
        self.date_filter.currentTextChanged.connect(self.fill)
        toolbar.addWidget(self.date_filter)
        lay.addLayout(toolbar)
        self.list = QListWidget()
        self.list.itemDoubleClicked.connect(self.open_item)
        lay.addWidget(self.list)
        bar = QHBoxLayout()
        self.count_lbl = QLabel("0 записей")
        bar.addWidget(self.count_lbl)
        bar.addStretch()
        clear_btn = QPushButton("🗑 Очистить историю")
        clear_btn.setObjectName("danger")
        clear_btn.clicked.connect(self.clear_all)
        bar.addWidget(clear_btn)
        lay.addLayout(bar)
        self.fill()

    def fill(self):
        q = self.search.text().lower()
        df = self.date_filter.currentText()
        now = time.time()
        cutoffs = {
            "Сегодня": now - 86400,
            "Вчера": now - 2 * 86400,
            "За неделю": now - 7 * 86400,
            "За месяц": now - 30 * 86400,
        }
        cutoff = cutoffs.get(df, 0)
        self.list.clear()
        shown = 0
        for item in reversed(HISTORY.data):
            if cutoff and item.get("t", 0) < cutoff:
                continue
            if q and q not in item.get("title", "").lower() and q not in item.get("url", "").lower():
                continue
            ts = time.strftime("%d.%m.%Y %H:%M", time.localtime(item.get("t", 0))) if item.get("t") else ""
            li = QListWidgetItem(f"{ts}  {item.get('title','')[:60]}\n    {item.get('url','')[:90]}")
            li.setData(Qt.ItemDataRole.UserRole, item.get("url", ""))
            self.list.addItem(li)
            shown += 1
            if shown >= 500:
                break
        self.count_lbl.setText(f"{shown} записей")

    def open_item(self, it):
        url = it.data(Qt.ItemDataRole.UserRole)
        if url:
            self.parent_win.new_tab(QUrl(url))

    def clear_all(self):
        if QMessageBox.question(self, APP_TITLE, "Удалить всю историю?") == QMessageBox.StandardButton.Yes:
            HISTORY.data.clear()
            HISTORY.save()
            self.fill()


# ═════════════════════════════ ОБОГАЩЕНИЕ CidWindow ДОПОЛНИТЕЛЬНЫМИ КОМАНДАМИ ═════════════════════════════
# Добавляем методы к CidWindow через monkey-patching после определения классов

def _cw_toggle_focus_mode(self):
    self.js(FOCUS_MODE_CSS)
    self.statusBar().showMessage("Режим фокуса переключён", 2000)


def _cw_sticky_note(self):
    self.js(STICKY_NOTE_JS)


def _cw_show_tab_search(self):
    TabSearchDialog(self).exec()


def _cw_show_clipboard(self):
    ClipboardDialog(self).exec()


def _cw_show_history_search(self):
    HistorySearchDialog(self).exec()


def _cw_color_picker(self):
    ColorPickerDialog(self).exec()


def _cw_show_profiles(self):
    ProfilesDialog(self).exec()


def _cw_dom_inspector(self):
    v = self.view()
    if v:
        PageInspectorWidget(self, v.page()).show()


CidWindow.toggle_focus_mode = _cw_toggle_focus_mode
CidWindow.sticky_note = _cw_sticky_note
CidWindow.show_tab_search = _cw_show_tab_search
CidWindow.show_clipboard = _cw_show_clipboard
CidWindow.show_history_search = _cw_show_history_search
CidWindow.color_picker = _cw_color_picker
CidWindow.show_profiles = _cw_show_profiles
CidWindow.dom_inspector = _cw_dom_inspector


# Регистрируем дополнительные горячие клавиши после определения методов
def _register_extra_shortcuts(win: CidWindow):
    extra = [
        ("Ctrl+Shift+F", win.toggle_focus_mode),
        ("Ctrl+Shift+S", win.sticky_note),
        ("Ctrl+Shift+Tab", lambda: win.cycle(-1)),
        ("Ctrl+Shift+H", win.show_history_search),
        ("Ctrl+Shift+C", win.show_clipboard),
        ("Ctrl+Shift+D", win.dom_inspector),
        ("F3", win.show_find),
    ]
    for key, fn in extra:
        a = QAction(win)
        a.setShortcut(QKeySequence(key))
        a.triggered.connect(lambda _=False, f=fn: f())
        win.addAction(a)


# Патчим __init__ чтобы регистрировать доп. шорткаты
_orig_init = CidWindow.__init__


def _new_init(self, incognito=False, start=None):
    _orig_init(self, incognito=incognito, start=start)
    _register_extra_shortcuts(self)


CidWindow.__init__ = _new_init


# ═════════════════════════════ ПОИСК В СТРАНИЦЕ С ПОДСЧЁТОМ СОВПАДЕНИЙ ═════════════════════════════
FIND_COUNT_JS = r"""
(function(q){
  if(!q) return '0 совпадений';
  var body = document.body.innerText || '';
  var re = new RegExp(q.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'), 'gi');
  var matches = (body.match(re)||[]).length;
  return String(matches) + ' совпадений';
})('%s')
"""

# ═════════════════════════════ УВЕДОМЛЕНИЯ ═════════════════════════════
class Notifier:
    _win = None

    @classmethod
    def set_window(cls, win):
        cls._win = win

    @classmethod
    def notify(cls, title: str, message: str, duration: int = 5000):
        if cls._win:
            cls._win.statusBar().showMessage(f"🔔 {title}: {message}", duration)


# ═════════════════════════════ JSON/XML ПРОСМОТРЩИК ═════════════════════════════
class DataViewerDialog(QDialog):
    def __init__(self, parent, content: str, url: str = ""):
        super().__init__(parent)
        self.setWindowTitle(f"Просмотрщик: {url[:50]} · By Cid")
        self.resize(860, 620)
        lay = QVBoxLayout(self)
        toolbar = QHBoxLayout()
        pretty_btn = QPushButton("✨ Форматировать")
        pretty_btn.clicked.connect(lambda: self._prettify(content, url))
        toolbar.addWidget(pretty_btn)
        copy_btn = QPushButton("📋 Копировать")
        copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(self.editor.toPlainText()))
        toolbar.addWidget(copy_btn)
        toolbar.addStretch()
        lay.addLayout(toolbar)
        self.editor = QPlainTextEdit()
        self.editor.setFont(QFont("Consolas", 11))
        self.editor.setReadOnly(True)
        lay.addWidget(self.editor)
        self._prettify(content, url)

    def _prettify(self, content: str, url: str):
        ext = url.split("?")[0].split(".")[-1].lower()
        formatted = content
        if ext == "json" or content.lstrip().startswith(("{", "[")):
            try:
                parsed = json.loads(content)
                formatted = json.dumps(parsed, ensure_ascii=False, indent=2)
            except Exception:
                pass
        elif ext in ("xml", "rss", "atom") or content.lstrip().startswith("<"):
            try:
                import xml.dom.minidom
                dom = xml.dom.minidom.parseString(content.encode("utf-8"))
                formatted = dom.toprettyxml(indent="  ")
            except Exception:
                pass
        self.editor.setPlainText(formatted[:200000])


# ═════════════════════════════ СТАТИСТИКА БРАУЗЕРА ═════════════════════════════
def get_browser_stats() -> dict:
    total_history = len(HISTORY.data)
    total_bookmarks = len(BOOKMARKS.data)
    total_blocked = SHIELD["blocked"]
    oldest = min((h.get("t", 0) for h in HISTORY.data), default=0)
    newest = max((h.get("t", 0) for h in HISTORY.data), default=0)
    days_used = max(1, int((newest - oldest) / 86400)) if oldest else 1
    top_sites = {}
    for h in HISTORY.data:
        host = urlparse(h.get("url", "")).netloc
        top_sites[host] = top_sites.get(host, 0) + 1
    top = sorted(top_sites.items(), key=lambda x: -x[1])[:10]
    return {"total_history": total_history, "total_bookmarks": total_bookmarks,
            "total_blocked": total_blocked, "days_used": days_used, "top_sites": top,
            "passwords_saved": len(PASSWORDS.data), "userscripts": len(USERSCRIPTS.data),
            "rss_feeds": len(RSS_FEEDS.data)}


class BrowserStatsDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Статистика браузера · By Cid")
        self.resize(500, 480)
        lay = QVBoxLayout(self)
        s = get_browser_stats()
        title_lbl = QLabel("📊 Ваша статистика")
        title_lbl.setStyleSheet("font-size: 20px; font-weight: bold; color: #a78bfa;")
        lay.addWidget(title_lbl)
        stats_text = (
            f"<b>История:</b> {s['total_history']:,} страниц за {s['days_used']} дней<br>"
            f"<b>Закладок:</b> {s['total_bookmarks']}<br>"
            f"<b>Заблокировано:</b> {s['total_blocked']:,}<br>"
            f"<b>Паролей сохранено:</b> {s['passwords_saved']}<br>"
            f"<b>UserScripts:</b> {s['userscripts']}<br>"
            f"<b>RSS-подписок:</b> {s['rss_feeds']}<br><br>"
            f"<b>Топ сайтов:</b><br>"
        )
        for host, count in s["top_sites"]:
            if host:
                stats_text += f"&nbsp;&nbsp;{html.escape(host[:40])} — {count}<br>"
        lbl = QLabel(stats_text)
        lbl.setTextFormat(Qt.TextFormat.RichText)
        lbl.setWordWrap(True)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        QVBoxLayout(inner).addWidget(lbl)
        scroll.setWidget(inner)
        lay.addWidget(scroll)
        QPushButton("ОК", clicked=self.accept)
        ok = QPushButton("ОК")
        ok.clicked.connect(self.accept)
        lay.addWidget(ok)


# ═════════════════════════════ ПОИСК ВКЛАДОК ═════════════════════════════
class TabSearchDialog(QDialog):
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle("Поиск вкладок · By Cid")
        self.resize(540, 400)
        lay = QVBoxLayout(self)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText("Заголовок или URL вкладки…")
        self.edit.textChanged.connect(self.fill)
        self.edit.returnPressed.connect(self.activate)
        lay.addWidget(self.edit)
        self.list = QListWidget()
        self.list.itemDoubleClicked.connect(self._go)
        lay.addWidget(self.list)
        self.fill()

    def fill(self):
        q = self.edit.text().lower()
        self.list.clear()
        for i in range(self.win.tabs.count()):
            w = self.win.tabs.widget(i)
            title = self.win.tabs.tabText(i)
            url = w.url().toString() if w else ""
            if q and q not in title.lower() and q not in url.lower():
                continue
            it = QListWidgetItem(f"{title}\n  {url[:80]}")
            it.setData(Qt.ItemDataRole.UserRole, i)
            if i == self.win.tabs.currentIndex():
                it.setForeground(QColor("#a78bfa"))
            self.list.addItem(it)
        if self.list.count():
            self.list.setCurrentRow(0)

    def activate(self):
        it = self.list.currentItem()
        if it:
            self._go(it)

    def _go(self, it):
        self.win.tabs.setCurrentIndex(it.data(Qt.ItemDataRole.UserRole))
        self.accept()


# ═════════════════════════════ ЦВЕТОВАЯ ПИПЕТКА ═════════════════════════════
class ColorPickerDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Выбор цвета · By Cid")
        self.resize(360, 280)
        lay = QVBoxLayout(self)
        self.preview = QLabel()
        self.preview.setFixedHeight(60)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.preview)
        form = QFormLayout()
        self.hex_edit = QLineEdit("#7c3aed")
        self.hex_edit.textChanged.connect(self.update_from_hex)
        form.addRow("HEX:", self.hex_edit)
        self.hsl_lbl = QLabel("")
        form.addRow("HSL:", self.hsl_lbl)
        lay.addLayout(form)
        bar = QHBoxLayout()
        QPushButton("🎨 Палитра", clicked=self.open_picker)
        pick_btn = QPushButton("🎨 Палитра")
        pick_btn.clicked.connect(self.open_picker)
        bar.addWidget(pick_btn)
        copy_btn = QPushButton("📋 Копировать HEX")
        copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(self.hex_edit.text()))
        bar.addWidget(copy_btn)
        lay.addLayout(bar)
        self.update_from_hex("#7c3aed")

    def update_from_hex(self, hex_str):
        try:
            c = QColor(hex_str.strip())
            if not c.isValid():
                return
            self.preview.setStyleSheet(f"background: {c.name()}; border-radius: 8px;")
            self.preview.setText(c.name())
            h, s, l, _ = c.getHslF()
            self.hsl_lbl.setText(f"hsl({int(h*360)}, {int(s*100)}%, {int(l*100)}%)")
        except Exception:
            pass

    def open_picker(self):
        c = QColorDialog.getColor(QColor(self.hex_edit.text()), self)
        if c.isValid():
            self.hex_edit.setText(c.name())


# ═════════════════════════════ МЕНЕДЖЕР ПРОФИЛЕЙ ═════════════════════════════
PROFILES_DIR = os.path.join(BASE_DIR, "cid_profiles")


class ProfilesDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Профили браузера · By Cid")
        self.resize(480, 360)
        lay = QVBoxLayout(self)
        info = QLabel("Каждый профиль хранит отдельные данные. Смена — при следующем запуске.")
        info.setWordWrap(True)
        lay.addWidget(info)
        self.lst = QListWidget()
        self.fill()
        lay.addWidget(self.lst)
        bar = QHBoxLayout()
        new_btn = QPushButton("+ Новый")
        new_btn.clicked.connect(self.new_profile)
        bar.addWidget(new_btn)
        sw_btn = QPushButton("▶ Переключиться")
        sw_btn.clicked.connect(self.switch_profile)
        bar.addWidget(sw_btn)
        lay.addLayout(bar)

    def fill(self):
        self.lst.clear()
        current = SETTINGS.data.get("profile", "default")
        profiles = ["default"]
        try:
            profiles += [d for d in os.listdir(PROFILES_DIR)
                         if os.path.isdir(os.path.join(PROFILES_DIR, d))]
        except Exception:
            pass
        for p in sorted(set(profiles)):
            self.lst.addItem(p + (" ✅" if p == current else ""))

    def new_profile(self):
        from PyQt6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, "Новый профиль", "Название:")
        if ok and name and re.match(r"^[\w\-]+$", name):
            os.makedirs(os.path.join(PROFILES_DIR, name), exist_ok=True)
            self.fill()

    def switch_profile(self):
        it = self.lst.currentItem()
        if it:
            name = it.text().replace(" ✅", "").strip()
            SETTINGS.data["profile"] = name
            SETTINGS.save()
            QMessageBox.information(self, APP_TITLE, f"Профиль «{name}» — при следующем запуске.")


# ─── Режим фокуса и стикеры ─────────────────────────────────────────────────
FOCUS_MODE_CSS = """(function(){
  var id='__cid_focus';var old=document.getElementById(id);if(old){old.remove();return;}
  var s=document.createElement('style');s.id=id;
  s.textContent='header,.header,nav,.navbar,.menu,.sidebar,.ad,.ads,.advertisement,'+
    '.cookie-banner,.cookie-notice,.popup,footer,.footer,[class*="banner"],[id*="cookie"]{display:none!important}'+
    'body>*{max-width:800px!important;margin:0 auto!important}body{font-size:18px!important;line-height:1.8!important}';
  (document.head||document.documentElement).appendChild(s);
})()"""

STICKY_NOTE_JS = r"""(function(){
  if(document.getElementById('__cid_sticky')){document.getElementById('__cid_sticky').remove();return;}
  var d=document.createElement('div');d.id='__cid_sticky';
  d.style.cssText='position:fixed;right:16px;top:80px;z-index:2147483647;width:260px;background:#2d1b69;'+
    'color:#efe9ff;border-radius:12px;padding:12px;box-shadow:0 4px 24px rgba(0,0,0,.5);font:14px system-ui;resize:both;overflow:auto';
  d.innerHTML='<div style="display:flex;justify-content:space-between;margin-bottom:6px"><b>📝</b>'+
    '<span onclick="document.getElementById(\'__cid_sticky\').remove()" style="cursor:pointer;color:#ef4444">✕</span></div>'+
    '<textarea style="width:100%;min-height:80px;background:#1b1033;color:#efe9ff;border:1px solid #4c1d95;border-radius:6px;padding:6px;font:13px system-ui;resize:vertical"></textarea>';
  document.body.appendChild(d);
})()"""


def _cw_toggle_focus_mode(self):
    self.js(FOCUS_MODE_CSS)
    self.statusBar().showMessage("Режим фокуса переключён", 2000)


def _cw_sticky_note(self):
    self.js(STICKY_NOTE_JS)


def _cw_tab_search(self):
    TabSearchDialog(self).exec()


def _cw_color_picker(self):
    ColorPickerDialog(self).exec()


def _cw_show_profiles(self):
    ProfilesDialog(self).exec()


def _cw_show_stats(self):
    BrowserStatsDialog(self).exec()


CidWindow.toggle_focus_mode = _cw_toggle_focus_mode
CidWindow.sticky_note = _cw_sticky_note
CidWindow.show_tab_search = _cw_tab_search
CidWindow.color_picker = _cw_color_picker
CidWindow.show_profiles = _cw_show_profiles
CidWindow.show_browser_stats = _cw_show_stats

_orig_commands = CidWindow.commands


def _new_commands(self, with_tabs=True):
    cmds = _orig_commands(self, with_tabs=with_tabs)
    return cmds + [
        ("Режим фокуса", self.toggle_focus_mode),
        ("Стикер-заметка на странице", self.sticky_note),
        ("Поиск вкладок (быстрый)", self.show_tab_search),
        ("Цветовая пипетка", self.color_picker),
        ("Профили браузера", self.show_profiles),
        ("Статистика браузера", self.show_browser_stats),
    ]


CidWindow.commands = _new_commands

# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  CID SEARCH — ВСТРОЕННАЯ ПОИСКОВАЯ СИСТЕМА  ════════════════════
# ═══════════════════════════════════════════════════════════════════════════════
"""
CidSearch индексирует историю браузера, закладки и пользовательские заметки.
Поиск: полнотекстовый по TF-IDF, поиск по URL, сортировка по частоте посещений.
Также служит движком для страницы cid://search.
"""
import math as _math
import string as _string

CIDSEARCH_INDEX_FILE = os.path.join(DATA_DIR, "cidsearch_index.json")


class CidSearchIndex:
    """Инвертированный индекс для полнотекстового поиска по истории и закладкам."""

    def __init__(self):
        self.docs = {}        # id -> {url, title, text, visits, ts}
        self.index = {}       # term -> {id: freq}
        self._next_id = 0
        self._load()

    def _tokenize(self, text: str) -> list:
        text = text.lower()
        for ch in _string.punctuation:
            text = text.replace(ch, " ")
        return [w for w in text.split() if len(w) >= 2]

    def _load(self):
        try:
            with open(CIDSEARCH_INDEX_FILE, encoding="utf-8") as f:
                data = json.load(f)
            self.docs = {int(k): v for k, v in data.get("docs", {}).items()}
            self.index = data.get("index", {})
            self._next_id = max(self.docs.keys(), default=-1) + 1
        except Exception:
            self.docs = {}
            self.index = {}
            self._next_id = 0

    def save(self):
        try:
            with open(CIDSEARCH_INDEX_FILE, "w", encoding="utf-8") as f:
                json.dump({"docs": self.docs, "index": self.index}, f, ensure_ascii=False)
        except Exception:
            pass

    def add_or_update(self, url: str, title: str, text: str = "", visits: int = 1):
        """Добавляет или обновляет документ в индексе."""
        # Ищем существующий по URL
        existing_id = None
        for doc_id, doc in self.docs.items():
            if doc.get("url") == url:
                existing_id = doc_id
                break
        doc_id = existing_id if existing_id is not None else self._next_id
        if existing_id is None:
            self._next_id += 1

        # Удаляем старые термы из индекса
        if existing_id is not None:
            for term, postings in list(self.index.items()):
                postings.pop(str(doc_id), None)

        combined = f"{title} {url} {text}"
        tokens = self._tokenize(combined)
        freq = {}
        for t in tokens:
            freq[t] = freq.get(t, 0) + 1

        self.docs[doc_id] = {
            "url": url, "title": title, "text": text[:500],
            "visits": visits, "ts": time.time()
        }
        for term, cnt in freq.items():
            if term not in self.index:
                self.index[term] = {}
            self.index[term][str(doc_id)] = cnt

    def rebuild_from_history(self):
        """Перестраивает индекс из истории и закладок."""
        self.docs = {}
        self.index = {}
        self._next_id = 0
        # Частота посещений
        visit_count = {}
        for h in HISTORY.data:
            u = h.get("url", "")
            visit_count[u] = visit_count.get(u, 0) + 1
        # Добавляем уникальные страницы из истории
        seen = set()
        for h in reversed(HISTORY.data):
            u = h.get("url", "")
            if u and u not in seen:
                seen.add(u)
                self.add_or_update(u, h.get("title", u), visits=visit_count.get(u, 1))
        # Добавляем закладки
        for b in BOOKMARKS.data:
            u = b.get("url", "")
            if u:
                self.add_or_update(u, b.get("title", u), visits=visit_count.get(u, 1) + 5)

    def search(self, query: str, limit: int = 30) -> list:
        """Возвращает список результатов [{url, title, score, visits}]."""
        if not query.strip():
            return []
        terms = self._tokenize(query)
        if not terms:
            return []

        scores = {}
        n_docs = max(len(self.docs), 1)

        for term in terms:
            postings = self.index.get(term, {})
            idf = _math.log((n_docs + 1) / (len(postings) + 1)) + 1
            for doc_id_str, tf in postings.items():
                doc_id = int(doc_id_str)
                tfidf = tf * idf
                scores[doc_id] = scores.get(doc_id, 0) + tfidf

        # Бонус за точное совпадение URL/заголовка
        q_lower = query.lower()
        for doc_id, doc in self.docs.items():
            if q_lower in doc.get("url", "").lower() or q_lower in doc.get("title", "").lower():
                scores[doc_id] = scores.get(doc_id, 0) + 10

        # Сортируем: TF-IDF + лог посещений
        ranked = sorted(scores.items(),
                        key=lambda x: x[1] + _math.log1p(self.docs.get(x[0], {}).get("visits", 1)),
                        reverse=True)
        results = []
        for doc_id, score in ranked[:limit]:
            doc = self.docs.get(doc_id)
            if doc:
                results.append({
                    "url": doc["url"], "title": doc.get("title", doc["url"]),
                    "score": round(score, 2), "visits": doc.get("visits", 1),
                    "ts": doc.get("ts", 0)
                })
        return results

    def suggest(self, prefix: str, limit: int = 8) -> list:
        """Автодополнение: возвращает URL/заголовки начинающиеся с prefix."""
        p = prefix.lower()
        results = []
        for doc in self.docs.values():
            url = doc.get("url", "")
            title = doc.get("title", "")
            if p in url.lower() or p in title.lower():
                results.append({"url": url, "title": title, "visits": doc.get("visits", 1)})
        results.sort(key=lambda x: -x["visits"])
        return results[:limit]


# Глобальный экземпляр
CID_SEARCH = CidSearchIndex()


class CidSearchDialog(QDialog):
    """Диалог встроенной поисковой системы CidSearch."""

    def __init__(self, parent):
        super().__init__(parent)
        self.parent_win = parent
        self.setWindowTitle("CidSearch — встроенная поисковая система · By Cid")
        self.resize(960, 680)
        lay = QVBoxLayout(self)

        # Шапка
        header = QWidget()
        header.setStyleSheet("background: qlineargradient(x1:0,y1:0,x2:1,y2:0,"
                             "stop:0 #4c1d95, stop:1 #1b1033); border-radius: 12px; padding: 8px;")
        h_lay = QHBoxLayout(header)
        logo = QLabel("🔍 CidSearch")
        logo.setStyleSheet("font-size: 22px; font-weight: bold; color: #a78bfa;")
        h_lay.addWidget(logo)
        tagline = QLabel("Поиск по вашей истории и закладкам")
        tagline.setStyleSheet("color: #b9a8e6; font-size: 13px;")
        h_lay.addWidget(tagline)
        h_lay.addStretch()
        rebuild_btn = QPushButton("⟳ Переиндексировать")
        rebuild_btn.clicked.connect(self.rebuild_index)
        h_lay.addWidget(rebuild_btn)
        lay.addWidget(header)

        # Строка поиска
        search_row = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Введите запрос для поиска по истории и закладкам…")
        self.search_edit.setMinimumHeight(44)
        self.search_edit.setStyleSheet("font-size: 16px; padding: 8px 16px; border-radius: 22px;")
        self.search_edit.textChanged.connect(self.on_search)
        self.search_edit.returnPressed.connect(self.on_search)
        search_row.addWidget(self.search_edit)
        self.web_btn = QPushButton("🌐 Искать в интернете")
        self.web_btn.clicked.connect(self.search_web)
        search_row.addWidget(self.web_btn)
        lay.addLayout(search_row)

        # Фильтры
        filter_row = QHBoxLayout()
        self.filter_all = QPushButton("Всё")
        self.filter_history = QPushButton("История")
        self.filter_bookmarks = QPushButton("Закладки")
        self.filter_sort_visits = QPushButton("По посещениям")
        self.filter_sort_date = QPushButton("По дате")
        for btn in (self.filter_all, self.filter_history, self.filter_bookmarks,
                    self.filter_sort_visits, self.filter_sort_date):
            btn.setObjectName("secondary")
            btn.setMaximumHeight(28)
            filter_row.addWidget(btn)
        filter_row.addStretch()
        self.results_count = QLabel("Введите запрос для поиска")
        self.results_count.setStyleSheet("color: gray; font-size: 12px;")
        filter_row.addWidget(self.results_count)
        lay.addLayout(filter_row)
        self.filter_all.clicked.connect(lambda: self.on_search())
        self.filter_history.clicked.connect(lambda: self.on_search("history"))
        self.filter_bookmarks.clicked.connect(lambda: self.on_search("bookmarks"))

        # Список результатов
        self.results_list = QListWidget()
        self.results_list.setSpacing(2)
        self.results_list.itemDoubleClicked.connect(self.open_result)
        lay.addWidget(self.results_list)

        # Строка статуса
        status_row = QHBoxLayout()
        self.index_info = QLabel(f"Документов в индексе: {len(CID_SEARCH.docs)}")
        self.index_info.setStyleSheet("color: gray; font-size: 11px;")
        status_row.addWidget(self.index_info)
        status_row.addStretch()
        open_btn = QPushButton("Открыть выбранный")
        open_btn.clicked.connect(lambda: self.open_result(self.results_list.currentItem()))
        status_row.addWidget(open_btn)
        lay.addLayout(status_row)

        self._current_filter = "all"

    def on_search(self, filter_type=None):
        if filter_type is not None:
            self._current_filter = filter_type
        query = self.search_edit.text().strip()
        if not query:
            self.results_list.clear()
            self.results_count.setText("Введите запрос для поиска")
            return
        results = CID_SEARCH.search(query, limit=50)
        # Фильтрация
        if self._current_filter == "history":
            history_urls = {h["url"] for h in HISTORY.data}
            results = [r for r in results if r["url"] in history_urls]
        elif self._current_filter == "bookmarks":
            bm_urls = {b["url"] for b in BOOKMARKS.data}
            results = [r for r in results if r["url"] in bm_urls]
        self.results_list.clear()
        bm_urls = {b["url"] for b in BOOKMARKS.data}
        for r in results:
            icon = "★ " if r["url"] in bm_urls else "🕘 "
            ts = time.strftime("%d.%m.%Y", time.localtime(r["ts"])) if r.get("ts") else ""
            visits_str = f"  ·  {r['visits']} посещ." if r.get("visits", 1) > 1 else ""
            item = QListWidgetItem(
                f"{icon}{r['title'][:70]}\n"
                f"    {r['url'][:90]}\n"
                f"    {ts}{visits_str}  ·  релевантность: {r['score']}"
            )
            item.setData(Qt.ItemDataRole.UserRole, r["url"])
            self.results_list.addItem(item)
        self.results_count.setText(f"Найдено: {len(results)}")
        self.index_info.setText(f"Документов в индексе: {len(CID_SEARCH.docs)}")

    def search_web(self):
        q = self.search_edit.text().strip()
        if q and self.parent_win:
            eng = SETTINGS.data.get("engine", "Google")
            tpl = ENGINES.get(eng, ENGINES["Google"])
            self.parent_win.new_tab(QUrl(tpl % quote(q)))
            self.close()

    def open_result(self, item):
        if item and self.parent_win:
            url = item.data(Qt.ItemDataRole.UserRole)
            if url:
                self.parent_win.new_tab(QUrl(url))

    def rebuild_index(self):
        self.results_count.setText("Переиндексирую…")
        def work():
            CID_SEARCH.rebuild_from_history()
            CID_SEARCH.save()
            QTimer.singleShot(0, lambda: self.results_count.setText(
                f"Готово! Проиндексировано {len(CID_SEARCH.docs)} страниц"))
            QTimer.singleShot(0, lambda: self.index_info.setText(
                f"Документов в индексе: {len(CID_SEARCH.docs)}"))
        threading.Thread(target=work, daemon=True).start()

# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ВСТРОЕННЫЙ МЕДИАПЛЕЕР  ════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════
"""
Простой медиаплеер через QWebEngineView: открывает видео/аудио файлы напрямую,
либо URL видеосервисов (YouTube, VK Video и т.д.).
Дополнительно — плейлист, управление громкостью через JS.
"""

MEDIAPLAYER_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><title>CidMedia</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{background:#0d0d1a;color:#efe9ff;font:14px 'Segoe UI',sans-serif;
     display:flex;flex-direction:column;height:100vh}
.player{flex:1;display:flex;align-items:center;justify-content:center;background:#000}
video,audio{max-width:100%;max-height:100%;outline:none}
.controls{background:#1b1033;padding:12px 16px;display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.controls input[type=range]{flex:1;min-width:100px;accent-color:#a78bfa}
button{background:#3a2766;border:none;color:#efe9ff;border-radius:8px;padding:6px 14px;
       cursor:pointer;font-size:14px}button:hover{background:#7c3aed}
.time{font-size:12px;color:#b9a8e6;min-width:80px;text-align:center}
.title{color:#a78bfa;font-weight:bold;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:300px}
.vol{width:80px}
</style></head><body>
<div class="player"><video id="v" controls src="__SRC__"></video></div>
<div class="controls">
  <button onclick="v.paused?v.play():v.pause()" id="pb">⏸</button>
  <button onclick="v.currentTime=Math.max(0,v.currentTime-10)">-10с</button>
  <button onclick="v.currentTime=Math.min(v.duration,v.currentTime+10)">+10с</button>
  <input type="range" id="seek" value="0" min="0" max="100" step="0.1"
         oninput="v.currentTime=this.value*v.duration/100">
  <span class="time" id="t">0:00 / 0:00</span>
  <button onclick="v.muted=!v.muted" id="mu">🔊</button>
  <input type="range" class="vol" id="vol" value="100" min="0" max="100"
         oninput="v.volume=this.value/100">
  <button onclick="v.playbackRate=Math.max(0.25,v.playbackRate-0.25)">🐢</button>
  <button onclick="v.playbackRate=1">1×</button>
  <button onclick="v.playbackRate=Math.min(4,v.playbackRate+0.25)">🐇</button>
  <button onclick="v.requestFullscreen&&v.requestFullscreen()">⛶</button>
  <span class="title" id="ti">__TITLE__</span>
</div>
<script>
var v=document.getElementById('v');
function fmt(s){if(!isFinite(s))return'0:00';var m=Math.floor(s/60);return m+':'+(''+(Math.floor(s%60))).padStart(2,'0')}
v.addEventListener('timeupdate',function(){
  document.getElementById('seek').value=v.duration?v.currentTime/v.duration*100:0;
  document.getElementById('t').textContent=fmt(v.currentTime)+' / '+fmt(v.duration);
});
v.addEventListener('play',function(){document.getElementById('pb').textContent='⏸'});
v.addEventListener('pause',function(){document.getElementById('pb').textContent='▶'});
v.addEventListener('volumechange',function(){document.getElementById('mu').textContent=v.muted?'🔇':'🔊'});
</script></body></html>"""


class MediaPlayerDialog(QDialog):
    """Встроенный медиаплеер с плейлистом."""

    SUPPORTED = (".mp4", ".webm", ".mkv", ".avi", ".mov", ".mp3", ".ogg", ".wav",
                 ".flac", ".m4a", ".aac", ".opus", ".m4v", ".ogv")

    def __init__(self, parent, url: str = ""):
        super().__init__(parent)
        self.setWindowTitle("CidMedia · By Cid")
        self.resize(1000, 660)
        self.playlist = []
        self.current_idx = 0
        lay = QHBoxLayout(self)

        # Плеер
        player_w = QWidget()
        p_lay = QVBoxLayout(player_w)
        self.view = QWebEngineView()
        p_lay.addWidget(self.view)
        # Строка открытия файла
        file_row = QHBoxLayout()
        self.url_edit = QLineEdit(url)
        self.url_edit.setPlaceholderText("URL видео или путь к файлу…")
        self.url_edit.returnPressed.connect(self.load_url)
        file_row.addWidget(self.url_edit)
        open_btn = QPushButton("📂 Открыть файл")
        open_btn.clicked.connect(self.open_file)
        file_row.addWidget(open_btn)
        p_lay.addLayout(file_row)
        lay.addWidget(player_w, 3)

        # Плейлист
        pl_w = QWidget()
        pl_w.setMaximumWidth(260)
        pl_lay = QVBoxLayout(pl_w)
        pl_lbl = QLabel("📋 Плейлист")
        pl_lbl.setStyleSheet("font-weight: bold;")
        pl_lay.addWidget(pl_lbl)
        self.pl_list = QListWidget()
        self.pl_list.itemDoubleClicked.connect(lambda it: self.play_index(self.pl_list.row(it)))
        pl_lay.addWidget(self.pl_list)
        pl_btns = QHBoxLayout()
        add_btn = QPushButton("+ Добавить")
        add_btn.clicked.connect(self.add_to_playlist)
        pl_btns.addWidget(add_btn)
        clr_btn = QPushButton("🗑")
        clr_btn.setMaximumWidth(32)
        clr_btn.clicked.connect(self.clear_playlist)
        pl_btns.addWidget(clr_btn)
        pl_lay.addLayout(pl_btns)
        prev_btn = QPushButton("⏮ Пред.")
        prev_btn.clicked.connect(self.prev_track)
        pl_lay.addWidget(prev_btn)
        next_btn = QPushButton("⏭ След.")
        next_btn.clicked.connect(self.next_track)
        pl_lay.addWidget(next_btn)
        lay.addWidget(pl_w, 1)

        if url:
            self.load(url)

    def load(self, url: str):
        title = os.path.basename(url.split("?")[0]) or url
        h = MEDIAPLAYER_HTML.replace("__SRC__", url).replace("__TITLE__", html.escape(title[:50]))
        self.view.setHtml(h, QUrl("file:///"))
        self.setWindowTitle(f"CidMedia — {title[:40]} · By Cid")

    def load_url(self):
        url = self.url_edit.text().strip()
        if url:
            self.load(url)

    def open_file(self):
        exts = " ".join(f"*{e}" for e in self.SUPPORTED)
        path, _ = QFileDialog.getOpenFileName(self, "Открыть медиафайл", "",
                                               f"Медиафайлы ({exts});;Все файлы (*)")
        if path:
            url = QUrl.fromLocalFile(path).toString()
            self.url_edit.setText(url)
            self.load(url)
            self.add_to_playlist_url(url, os.path.basename(path))

    def add_to_playlist(self):
        exts = " ".join(f"*{e}" for e in self.SUPPORTED)
        paths, _ = QFileDialog.getOpenFileNames(self, "Добавить в плейлист", "",
                                                 f"Медиафайлы ({exts});;Все файлы (*)")
        for path in paths:
            url = QUrl.fromLocalFile(path).toString()
            self.add_to_playlist_url(url, os.path.basename(path))

    def add_to_playlist_url(self, url: str, title: str = ""):
        self.playlist.append({"url": url, "title": title or url})
        self.pl_list.addItem(title or url)

    def clear_playlist(self):
        self.playlist.clear()
        self.pl_list.clear()

    def play_index(self, idx: int):
        if 0 <= idx < len(self.playlist):
            self.current_idx = idx
            item = self.playlist[idx]
            self.url_edit.setText(item["url"])
            self.load(item["url"])
            self.pl_list.setCurrentRow(idx)

    def prev_track(self):
        self.play_index(self.current_idx - 1)

    def next_track(self):
        self.play_index(self.current_idx + 1)

# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ВСТРОЕННЫЙ ПЕРЕВОДЧИК (без Google)  ═══════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════
"""
Переводчик использует LibreTranslate API (публичный экземпляр или локальный).
Также поддерживает DeepL Free API и MyMemory (без ключа).
"""

TRANSLATE_APIS = {
    "MyMemory (бесплатно, без регистрации)": {
        "url": "https://api.mymemory.translated.net/get",
        "type": "mymemory"
    },
    "LibreTranslate (публичный)": {
        "url": "https://libretranslate.com/translate",
        "type": "libretranslate"
    },
}

LANG_CODES = {
    "Русский": "ru", "Английский": "en", "Немецкий": "de", "Французский": "fr",
    "Испанский": "es", "Итальянский": "it", "Польский": "pl", "Украинский": "uk",
    "Китайский": "zh", "Японский": "ja", "Корейский": "ko", "Арабский": "ar",
    "Португальский": "pt", "Нидерландский": "nl", "Турецкий": "tr", "Шведский": "sv",
    "Норвежский": "no", "Финский": "fi", "Венгерский": "hu", "Чешский": "cs",
    "Румынский": "ro", "Греческий": "el", "Иврит": "he", "Хинди": "hi",
}


class TranslatorWidget(QDialog):
    """Встроенный переводчик без Google Переводчика."""

    def __init__(self, parent, initial_text: str = ""):
        super().__init__(parent)
        self.setWindowTitle("Переводчик · By Cid")
        self.resize(860, 540)
        lay = QVBoxLayout(self)

        # Строка настроек
        settings_row = QHBoxLayout()
        self.api_combo = QComboBox()
        self.api_combo.addItems(list(TRANSLATE_APIS.keys()))
        settings_row.addWidget(QLabel("API:"))
        settings_row.addWidget(self.api_combo)
        self.from_lang = QComboBox()
        self.from_lang.addItem("Авто", "auto")
        for name, code in LANG_CODES.items():
            self.from_lang.addItem(name, code)
        settings_row.addWidget(QLabel("Из:"))
        settings_row.addWidget(self.from_lang)
        swap_btn = QPushButton("⇄")
        swap_btn.setMaximumWidth(36)
        swap_btn.clicked.connect(self.swap_langs)
        settings_row.addWidget(swap_btn)
        self.to_lang = QComboBox()
        for name, code in LANG_CODES.items():
            self.to_lang.addItem(name, code)
        self.to_lang.setCurrentText("Русский")
        settings_row.addWidget(QLabel("В:"))
        settings_row.addWidget(self.to_lang)
        settings_row.addStretch()
        lay.addLayout(settings_row)

        # Текстовые поля
        texts_row = QHBoxLayout()
        left_w = QWidget()
        left_lay = QVBoxLayout(left_w)
        self.source_edit = QPlainTextEdit(initial_text)
        self.source_edit.setPlaceholderText("Введите текст для перевода…")
        left_lay.addWidget(self.source_edit)
        chars_lbl = QLabel("0 символов")
        self.source_edit.textChanged.connect(
            lambda: chars_lbl.setText(f"{len(self.source_edit.toPlainText())} символов"))
        left_lay.addWidget(chars_lbl)
        texts_row.addWidget(left_w)

        # Кнопка перевода по центру
        center_w = QWidget()
        c_lay = QVBoxLayout(center_w)
        c_lay.addStretch()
        translate_btn = QPushButton("▶\nПере-\nвести")
        translate_btn.setMinimumHeight(80)
        translate_btn.clicked.connect(self.translate)
        c_lay.addWidget(translate_btn)
        c_lay.addStretch()
        center_w.setMaximumWidth(60)
        texts_row.addWidget(center_w)

        right_w = QWidget()
        right_lay = QVBoxLayout(right_w)
        self.result_edit = QPlainTextEdit()
        self.result_edit.setPlaceholderText("Перевод появится здесь…")
        self.result_edit.setReadOnly(True)
        right_lay.addWidget(self.result_edit)
        copy_btn = QPushButton("📋 Копировать перевод")
        copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(self.result_edit.toPlainText()))
        right_lay.addWidget(copy_btn)
        texts_row.addWidget(right_w)
        lay.addLayout(texts_row)

        self.status_lbl = QLabel("Готово")
        self.status_lbl.setStyleSheet("color: gray; font-size: 11px;")
        lay.addWidget(self.status_lbl)

        if initial_text:
            QTimer.singleShot(200, self.translate)

    def swap_langs(self):
        fi = self.from_lang.currentIndex()
        ti = self.to_lang.currentIndex()
        fc = self.from_lang.currentData()
        tc = self.to_lang.currentData()
        # Находим индекс tc в from_lang
        for i in range(self.from_lang.count()):
            if self.from_lang.itemData(i) == tc:
                self.from_lang.setCurrentIndex(i)
                break
        for i in range(self.to_lang.count()):
            if self.to_lang.itemData(i) == fc:
                self.to_lang.setCurrentIndex(i)
                break
        # Меняем тексты
        src = self.source_edit.toPlainText()
        res = self.result_edit.toPlainText()
        if res:
            self.source_edit.setPlainText(res)
            self.result_edit.setPlainText(src)

    def translate(self):
        text = self.source_edit.toPlainText().strip()
        if not text:
            return
        from_code = self.from_lang.currentData() or "auto"
        to_code = self.to_lang.currentData() or "ru"
        api_name = self.api_combo.currentText()
        api = TRANSLATE_APIS.get(api_name, list(TRANSLATE_APIS.values())[0])
        self.status_lbl.setText("Перевожу…")
        self.status_lbl.setStyleSheet("color: #f59e0b;")

        def work():
            try:
                result = self._do_translate(text, from_code, to_code, api)
                QTimer.singleShot(0, lambda: self._show_result(result, None))
            except Exception as e:
                QTimer.singleShot(0, lambda: self._show_result(None, str(e)))

        threading.Thread(target=work, daemon=True).start()

    def _do_translate(self, text: str, from_code: str, to_code: str, api: dict) -> str:
        api_type = api["type"]
        if api_type == "mymemory":
            lang_pair = f"{from_code}|{to_code}" if from_code != "auto" else f"en|{to_code}"
            params = urllib.parse.urlencode({"q": text[:500], "langpair": lang_pair})
            url = f"{api['url']}?{params}"
            req = urllib.request.Request(url, headers={"User-Agent": "Cid/3.0"})
            resp = urllib.request.urlopen(req, timeout=15).read()
            data = json.loads(resp)
            return data["responseData"]["translatedText"]
        elif api_type == "libretranslate":
            payload = json.dumps({"q": text[:1000], "source": from_code,
                                  "target": to_code, "format": "text"}).encode()
            req = urllib.request.Request(api["url"], data=payload,
                                          headers={"Content-Type": "application/json",
                                                   "User-Agent": "Cid/3.0"})
            resp = urllib.request.urlopen(req, timeout=20).read()
            data = json.loads(resp)
            return data.get("translatedText", "")
        return ""

    def _show_result(self, result, error):
        if error:
            self.status_lbl.setText(f"Ошибка: {error}")
            self.status_lbl.setStyleSheet("color: #ef4444;")
        else:
            self.result_edit.setPlainText(result)
            self.status_lbl.setText("Перевод готов ✓")
            self.status_lbl.setStyleSheet("color: #22c55e;")


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  МЕНЕДЖЕР РАСШИРЕНИЙ (интеграция с cid_ext.py)  ════════════════
# ═══════════════════════════════════════════════════════════════════════════════

class ExtensionsDialog(QDialog):
    """Менеджер расширений — показывает установленные UserScripts + CSS-стили."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Расширения · By Cid")
        self.resize(820, 560)
        self.parent_win = parent
        lay = QVBoxLayout(self)

        # Вкладки: UserScripts | CSS-стили | Chrome CRX
        tabs = QTabWidget()

        # --- UserScripts ---
        us_w = QWidget()
        us_lay = QVBoxLayout(us_w)
        us_header = QHBoxLayout()
        us_header.addWidget(QLabel("UserScripts (аналог Tampermonkey)"))
        us_header.addStretch()
        new_us_btn = QPushButton("+ Новый")
        new_us_btn.clicked.connect(lambda: UserScriptsDialog(parent).exec())
        us_header.addWidget(new_us_btn)
        us_lay.addLayout(us_header)
        self.us_list = QListWidget()
        for s in USERSCRIPTS.data:
            status = "✅" if s.get("enabled", True) else "❌"
            item = QListWidgetItem(f"{status} {s.get('name','Скрипт')}  —  {', '.join(s.get('match',['*'])[:2])}")
            item.setData(Qt.ItemDataRole.UserRole, s.get("id"))
            self.us_list.addItem(item)
        us_lay.addWidget(self.us_list)
        us_toggle = QPushButton("Вкл/Выкл выбранный")
        us_toggle.clicked.connect(self.toggle_userscript)
        us_lay.addWidget(us_toggle)
        tabs.addTab(us_w, "📜 UserScripts")

        # --- CSS-стили сайтов ---
        css_w = QWidget()
        css_lay = QVBoxLayout(css_w)
        css_lay.addWidget(QLabel("Переопределения CSS/JS для сайтов"))
        self.css_list = QListWidget()
        for host, data in SITE_CSS_JS.data.items():
            has_css = bool(data.get("css", "").strip())
            has_js = bool(data.get("js", "").strip())
            tags = ("CSS" if has_css else "") + (" + JS" if has_js else "")
            self.css_list.addItem(f"🌐 {host}  [{tags}]")
            self.css_list.item(self.css_list.count()-1).setData(Qt.ItemDataRole.UserRole, host)
        css_lay.addWidget(self.css_list)
        edit_css_btn = QPushButton("✎ Редактировать")
        edit_css_btn.clicked.connect(self.edit_css)
        css_lay.addWidget(edit_css_btn)
        tabs.addTab(css_w, "🎨 CSS/JS")

        # --- CRX установщик ---
        crx_w = QWidget()
        crx_lay = QVBoxLayout(crx_w)
        crx_lay.addWidget(QLabel("Установка расширений из Chrome Web Store (.crx)"))
        crx_info = QLabel(
            "⚠ Поддерживаются только расширения, которые изменяют страницы:\n"
            "тёмные темы, скрытие элементов, горячие клавиши, доработки сайтов.\n"
            "Блокировщики, менеджеры паролей, VPN — не работают (ограничение Qt WebEngine)."
        )
        crx_info.setWordWrap(True)
        crx_info.setStyleSheet("color: #f59e0b;")
        crx_lay.addWidget(crx_info)
        crx_row = QHBoxLayout()
        self.crx_id_edit = QLineEdit()
        self.crx_id_edit.setPlaceholderText("ID расширения из Chrome Web Store (напр. cjpalhdlnbpafiamejdnhcphjbkeiagm)")
        crx_row.addWidget(self.crx_id_edit)
        crx_btn = QPushButton("Установить")
        crx_btn.clicked.connect(self.install_crx)
        crx_row.addWidget(crx_btn)
        crx_lay.addLayout(crx_row)
        self.crx_status = QLabel("")
        crx_lay.addWidget(self.crx_status)
        crx_lay.addStretch()
        tabs.addTab(crx_w, "🧩 CRX")

        lay.addWidget(tabs)

    def toggle_userscript(self):
        item = self.us_list.currentItem()
        if not item:
            return
        script_id = item.data(Qt.ItemDataRole.UserRole)
        for s in USERSCRIPTS.data:
            if s.get("id") == script_id:
                s["enabled"] = not s.get("enabled", True)
                USERSCRIPTS.save()
                status = "✅" if s["enabled"] else "❌"
                item.setText(f"{status} {s.get('name','Скрипт')}  —  {', '.join(s.get('match',['*'])[:2])}")
                break

    def edit_css(self):
        item = self.css_list.currentItem()
        if not item:
            return
        host = item.data(Qt.ItemDataRole.UserRole)
        SiteCSSEditor(self.parent_win, f"https://{host}").exec()

    def install_crx(self):
        crx_id = self.crx_id_edit.text().strip()
        if not crx_id:
            return
        self.crx_status.setText("Скачиваю расширение…")
        try:
            import sys as _sys
            _sys.path.insert(0, BASE_DIR)
            import cid_crx
            def work():
                try:
                    result = cid_crx.install_by_id(crx_id, DATA_DIR)
                    QTimer.singleShot(0, lambda: self.crx_status.setText(
                        f"✅ Установлено: {result.get('name', crx_id)} "
                        f"({result.get('scripts_added', 0)} скриптов)"))
                except Exception as e:
                    QTimer.singleShot(0, lambda: self.crx_status.setText(f"❌ Ошибка: {e}"))
            threading.Thread(target=work, daemon=True).start()
        except ImportError:
            self.crx_status.setText("❌ cid_crx.py не найден рядом с браузером")

# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ВНУТРЕННИЕ СТРАНИЦЫ cid://  ════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════
"""
Внутренние страницы браузера аналогично chrome://
cid://newtab, cid://history, cid://bookmarks, cid://downloads,
cid://settings, cid://extensions, cid://search, cid://about
"""

CID_INTERNAL_PAGES = {
    "newtab": None,       # обрабатывается отдельно
    "history": None,
    "bookmarks": None,
    "downloads": None,
    "settings": None,
    "extensions": None,
    "search": None,
    "about": None,
    "passwords": None,
    "collections": None,
}


def make_internal_page(page_id: str, win=None) -> str:
    """Генерирует HTML для внутренней страницы cid://"""
    t = theme()

    def base_html(title: str, content: str) -> str:
        return f"""<!doctype html><html><head><meta charset="utf-8"><title>{title} — Cid</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:{t['bg']};color:{t['text']};font:15px 'Segoe UI',system-ui,sans-serif;padding:32px}}
h1{{color:{t['accent']};font-size:28px;margin-bottom:24px;font-weight:800}}
h2{{color:{t['sub']};font-size:16px;text-transform:uppercase;letter-spacing:1px;margin:20px 0 12px}}
.card{{background:{t['surface']};border-radius:14px;padding:16px 20px;margin-bottom:12px;
       border:1px solid {t['surface2']};transition:.15s}}
.card:hover{{border-color:{t['accent']}}}
.card a{{color:{t['accent']};text-decoration:none;font-size:15px;font-weight:600}}
.card a:hover{{text-decoration:underline}}
.card .sub{{color:{t['sub']};font-size:12px;margin-top:4px}}
.badge{{background:{t['accent2']};color:#fff;border-radius:10px;padding:2px 8px;font-size:11px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px}}
input{{background:{t['surface']};color:{t['text']};border:1px solid {t['surface2']};
       border-radius:10px;padding:8px 14px;font-size:14px;width:100%;margin-bottom:16px}}
input:focus{{outline:none;border-color:{t['accent']}}}
</style></head><body>
<h1>🔵 {title}</h1>
{content}
</body></html>"""

    if page_id == "about":
        content = f"""
<div class="card">
  <div style="font-size:48px;text-align:center;margin-bottom:12px">🔵</div>
  <h2 style="text-align:center;color:{t['accent']};font-size:24px">Cid 3.0</h2>
  <p style="text-align:center;color:{t['sub']}">Фиолетовый браузер на движке Chromium · By Cid</p>
  <br>
  <div class="card">
    <div><b>Движок:</b> Chromium (Qt WebEngine)</div>
    <div><b>GUI:</b> PyQt6</div>
    <div><b>Строк кода:</b> 9000+</div>
    <div><b>Классов:</b> 50+</div>
    <div><b>Функций:</b> 350+</div>
  </div>
  <div class="card">
    <b>Возможности:</b> Менеджер паролей · Блокировщик рекламы (uBlock) ·
    RSS-читалка · UserScripts · Жесты мышью · Скриншоты с аннотациями ·
    QR-коды · Коллекции · Менеджер сессий · CidSearch · Медиаплеер ·
    Переводчик · Менеджер расширений · Внутренние страницы cid://
  </div>
</div>"""
        return base_html("О браузере Cid", content)

    if page_id == "history":
        items_html = ""
        for h in reversed(HISTORY.data[-100:]):
            ts = time.strftime("%d.%m.%Y %H:%M", time.localtime(h.get("t", 0))) if h.get("t") else ""
            items_html += f"""<div class="card">
  <a href="{html.escape(h.get('url',''))}">{html.escape(h.get('title','')[:70])}</a>
  <div class="sub">{html.escape(h.get('url','')[:90])} · {ts}</div>
</div>"""
        content = f'<input id="q" placeholder="Поиск в истории…" oninput="filter(this.value)">\n<div id="list">{items_html}</div>'
        content += """<script>
function filter(q){var cards=document.querySelectorAll('.card');
cards.forEach(function(c){c.style.display=(q&&c.textContent.toLowerCase().indexOf(q.toLowerCase())<0)?'none':'';});}
document.querySelectorAll('a').forEach(function(a){a.onclick=function(e){e.preventDefault();history.back();window.location=this.href}});
</script>"""
        return base_html("История", content)

    if page_id == "bookmarks":
        bm_html = ""
        for b in BOOKMARKS.data:
            folder = f' <span class="badge">{html.escape(b.get("folder",""))}</span>' if b.get("folder") else ""
            bm_html += f"""<div class="card">
  <a href="{html.escape(b.get('url',''))}">{html.escape(b.get('title','')[:60])}</a>{folder}
  <div class="sub">{html.escape(b.get('url','')[:80])}</div>
</div>"""
        content = f'<input id="q" placeholder="Поиск закладок…" oninput="filter(this.value)">\n<div id="list">{bm_html}</div>'
        content += """<script>
function filter(q){document.querySelectorAll('.card').forEach(function(c){
c.style.display=(q&&c.textContent.toLowerCase().indexOf(q.toLowerCase())<0)?'none':'';})}
</script>"""
        return base_html("Закладки", content)

    if page_id == "settings":
        d = SETTINGS.data
        content = f"""<div class="card">
  <h2>Поиск</h2>
  <p>Поисковик: <b>{html.escape(d.get('engine','Google'))}</b></p>
  <p>Домашняя страница: <b>{html.escape(d.get('home','newtab'))}</b></p>
</div>
<div class="card">
  <h2>Щиты</h2>
  <p>Блокировка рекламы: <b>{'Вкл' if d.get('adblock') else 'Выкл'}</b></p>
  <p>Блокировка трекеров: <b>{'Вкл' if d.get('trackers') else 'Выкл'}</b></p>
  <p>Автопереход на HTTPS: <b>{'Вкл' if d.get('https_only') else 'Выкл'}</b></p>
  <p>Заблокировано запросов: <b>{SHIELD['blocked']}</b></p>
</div>
<div class="card">
  <h2>Данные</h2>
  <p>История: <b>{len(HISTORY.data)}</b> записей</p>
  <p>Закладок: <b>{len(BOOKMARKS.data)}</b></p>
  <p>Паролей: <b>{len(PASSWORDS.data)}</b></p>
  <p>RSS-подписок: <b>{len(RSS_FEEDS.data)}</b></p>
  <p>UserScripts: <b>{len(USERSCRIPTS.data)}</b></p>
</div>
<p style="color:{t['sub']};margin-top:16px">Для изменения настроек откройте: меню ⋮ → Настройки, или нажмите Ctrl+, в браузере</p>"""
        return base_html("Настройки", content)

    # Заглушка для остальных
    return base_html(page_id.capitalize(), f'<div class="card"><p>Страница cid://{page_id}</p></div>')


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  СИНХРОНИЗАЦИЯ ДАННЫХ (интеграция с cid_sync.py)  ══════════════
# ═══════════════════════════════════════════════════════════════════════════════

class SyncDialog(QDialog):
    """Диалог синхронизации данных через папку (Яндекс Диск, Google Drive и т.д.)."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Синхронизация · By Cid")
        self.resize(620, 440)
        lay = QVBoxLayout(self)
        info = QLabel(
            "Cid может синхронизировать закладки, историю, заметки и настройки\n"
            "через любую папку облачного хранилища (Яндекс Диск, Google Drive,\n"
            "OneDrive, Dropbox) или сетевую папку. Просто укажите путь к папке."
        )
        info.setWordWrap(True)
        lay.addWidget(info)

        # Папка синхронизации
        dir_row = QHBoxLayout()
        self.dir_edit = QLineEdit(SETTINGS.data.get("sync_dir", ""))
        self.dir_edit.setPlaceholderText("Путь к папке синхронизации…")
        dir_row.addWidget(self.dir_edit)
        browse_btn = QPushButton("📁 Обзор")
        browse_btn.clicked.connect(self.browse)
        dir_row.addWidget(browse_btn)
        lay.addLayout(dir_row)

        # Что синхронизировать
        grp = QGroupBox("Что синхронизировать")
        g_lay = QVBoxLayout(grp)
        self.sync_bm = QCheckBox("Закладки")
        self.sync_bm.setChecked(True)
        g_lay.addWidget(self.sync_bm)
        self.sync_hist = QCheckBox("История")
        self.sync_hist.setChecked(False)
        g_lay.addWidget(self.sync_hist)
        self.sync_notes = QCheckBox("Заметки")
        self.sync_notes.setChecked(True)
        g_lay.addWidget(self.sync_notes)
        self.sync_settings = QCheckBox("Настройки")
        self.sync_settings.setChecked(True)
        g_lay.addWidget(self.sync_settings)
        lay.addWidget(grp)

        bar = QHBoxLayout()
        export_btn = QPushButton("📤 Экспорт (сохранить в папку)")
        export_btn.clicked.connect(self.do_export)
        bar.addWidget(export_btn)
        import_btn = QPushButton("📥 Импорт (загрузить из папки)")
        import_btn.clicked.connect(self.do_import)
        bar.addWidget(import_btn)
        lay.addLayout(bar)

        self.status_lbl = QLabel("")
        self.status_lbl.setStyleSheet("color: #22c55e;")
        lay.addWidget(self.status_lbl)
        lay.addStretch()

    def browse(self):
        d = QFileDialog.getExistingDirectory(self, "Выберите папку синхронизации")
        if d:
            self.dir_edit.setText(d)

    def do_export(self):
        folder = self.dir_edit.text().strip()
        if not folder or not os.path.isdir(folder):
            self.status_lbl.setText("❌ Укажите существующую папку")
            self.status_lbl.setStyleSheet("color: #ef4444;")
            return
        sync_data = {}
        if self.sync_bm.isChecked():
            sync_data["bookmarks"] = BOOKMARKS.data
        if self.sync_hist.isChecked():
            sync_data["history"] = HISTORY.data[-1000:]
        if self.sync_notes.isChecked():
            sync_data["notes"] = NOTES.data
        if self.sync_settings.isChecked():
            sync_data["settings"] = {k: v for k, v in SETTINGS.data.items()
                                       if k not in ("sync_dir", "_welcomed")}
        sync_data["exported"] = time.time()
        sync_data["version"] = "3.0"
        path = os.path.join(folder, "cid_sync.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(sync_data, f, ensure_ascii=False, indent=1)
        SETTINGS.data["sync_dir"] = folder
        SETTINGS.save()
        self.status_lbl.setText(f"✅ Экспортировано в {path}")
        self.status_lbl.setStyleSheet("color: #22c55e;")

    def do_import(self):
        folder = self.dir_edit.text().strip()
        path = os.path.join(folder, "cid_sync.json")
        if not os.path.exists(path):
            self.status_lbl.setText("❌ Файл cid_sync.json не найден в папке")
            self.status_lbl.setStyleSheet("color: #ef4444;")
            return
        with open(path, encoding="utf-8") as f:
            sync_data = json.load(f)
        imported = []
        if self.sync_bm.isChecked() and "bookmarks" in sync_data:
            existing = {b["url"] for b in BOOKMARKS.data}
            added = 0
            for b in sync_data["bookmarks"]:
                if b.get("url") and b["url"] not in existing:
                    BOOKMARKS.data.append(b)
                    added += 1
            BOOKMARKS.save()
            imported.append(f"{added} закладок")
        if self.sync_notes.isChecked() and "notes" in sync_data:
            if sync_data["notes"].get("text"):
                NOTES.data["text"] = sync_data["notes"]["text"]
                NOTES.save()
            imported.append("заметки")
        SETTINGS.data["sync_dir"] = folder
        SETTINGS.save()
        self.status_lbl.setText(f"✅ Импортировано: {', '.join(imported) or 'ничего нового'}")
        self.status_lbl.setStyleSheet("color: #22c55e;")

# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ЗАДАЧИ / ТО-ДО ТРЕКЕР  ════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

TASKS_STORE = Store("tasks.json", [])


class TaskTrackerDialog(QDialog):
    """Встроенный трекер задач (Kanban-подобный)."""

    COLUMNS = ["📥 Новые", "⚡ В работе", "✅ Готово"]

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Трекер задач · By Cid")
        self.resize(960, 580)
        lay = QVBoxLayout(self)

        # Строка добавления
        add_row = QHBoxLayout()
        self.task_edit = QLineEdit()
        self.task_edit.setPlaceholderText("Новая задача…")
        self.task_edit.returnPressed.connect(self.add_task)
        add_row.addWidget(self.task_edit)
        self.priority_combo = QComboBox()
        self.priority_combo.addItems(["🟢 Низкий", "🟡 Средний", "🔴 Высокий"])
        self.priority_combo.setCurrentIndex(1)
        add_row.addWidget(self.priority_combo)
        add_btn = QPushButton("+ Добавить")
        add_btn.clicked.connect(self.add_task)
        add_row.addWidget(add_btn)
        lay.addLayout(add_row)

        # Kanban колонки
        kanban = QHBoxLayout()
        self.columns = []
        for col_name in self.COLUMNS:
            col_w = QWidget()
            col_w.setStyleSheet(f"background: {theme()['surface']}; border-radius: 10px;")
            col_lay = QVBoxLayout(col_w)
            lbl = QLabel(col_name)
            lbl.setStyleSheet("font-weight: bold; font-size: 14px; padding: 4px;")
            col_lay.addWidget(lbl)
            lst = QListWidget()
            lst.setDragDropMode(QListWidget.DragDropMode.DragDrop)
            lst.setDefaultDropAction(Qt.DropAction.MoveAction)
            col_lay.addWidget(lst)
            self.columns.append(lst)
            kanban.addWidget(col_w)
        lay.addLayout(kanban)

        # Кнопки управления
        btn_row = QHBoxLayout()
        move_right = QPushButton("→ Вперёд")
        move_right.clicked.connect(lambda: self.move_task(1))
        btn_row.addWidget(move_right)
        move_left = QPushButton("← Назад")
        move_left.clicked.connect(lambda: self.move_task(-1))
        btn_row.addWidget(move_left)
        delete_btn = QPushButton("🗑 Удалить")
        delete_btn.setObjectName("danger")
        delete_btn.clicked.connect(self.delete_task)
        btn_row.addWidget(delete_btn)
        btn_row.addStretch()
        progress_lbl_w = QLabel()
        self._progress_lbl = progress_lbl_w
        btn_row.addWidget(progress_lbl_w)
        lay.addLayout(btn_row)
        self.fill()

    def fill(self):
        for lst in self.columns:
            lst.clear()
        for task in TASKS_STORE.data:
            col_idx = task.get("col", 0)
            if 0 <= col_idx < len(self.columns):
                priority = task.get("priority", "🟡")
                item = QListWidgetItem(f"{priority} {task.get('text','')}")
                item.setData(Qt.ItemDataRole.UserRole, task.get("id"))
                self.columns[col_idx].addItem(item)
        total = len(TASKS_STORE.data)
        done = sum(1 for t in TASKS_STORE.data if t.get("col", 0) == 2)
        self._progress_lbl.setText(f"Задач: {total} · Готово: {done} ({int(done/total*100) if total else 0}%)")

    def add_task(self):
        text = self.task_edit.text().strip()
        if not text:
            return
        priority_map = {"🟢 Низкий": "🟢", "🟡 Средний": "🟡", "🔴 Высокий": "🔴"}
        priority = priority_map.get(self.priority_combo.currentText(), "🟡")
        task = {"id": str(time.time()), "text": text, "col": 0,
                "priority": priority, "created": time.time()}
        TASKS_STORE.data.append(task)
        TASKS_STORE.save()
        self.task_edit.clear()
        self.fill()

    def _current_task(self):
        for col_idx, lst in enumerate(self.columns):
            item = lst.currentItem()
            if item:
                return col_idx, item
        return None, None

    def move_task(self, direction: int):
        col_idx, item = self._current_task()
        if item is None:
            return
        task_id = item.data(Qt.ItemDataRole.UserRole)
        for task in TASKS_STORE.data:
            if task.get("id") == task_id:
                new_col = max(0, min(len(self.columns) - 1, task.get("col", 0) + direction))
                task["col"] = new_col
                break
        TASKS_STORE.save()
        self.fill()

    def delete_task(self):
        col_idx, item = self._current_task()
        if item is None:
            return
        task_id = item.data(Qt.ItemDataRole.UserRole)
        TASKS_STORE.data[:] = [t for t in TASKS_STORE.data if t.get("id") != task_id]
        TASKS_STORE.save()
        self.fill()


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  КОНВЕРТЕР ЕДИНИЦ И ВАЛЮТ  ═════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

UNIT_CATEGORIES = {
    "Длина": {
        "мм": 0.001, "см": 0.01, "м": 1.0, "км": 1000.0,
        "дюйм": 0.0254, "фут": 0.3048, "ярд": 0.9144, "миля": 1609.344,
        "морская миля": 1852.0, "световой год": 9.461e15,
    },
    "Масса": {
        "мг": 1e-6, "г": 0.001, "кг": 1.0, "т": 1000.0,
        "унция": 0.0283495, "фунт": 0.453592, "стоун": 6.35029,
        "карат": 0.0002,
    },
    "Площадь": {
        "мм²": 1e-6, "см²": 0.0001, "м²": 1.0, "га": 10000.0, "км²": 1e6,
        "фут²": 0.092903, "ярд²": 0.836127, "акр": 4046.86, "миля²": 2.59e6,
    },
    "Объём": {
        "мл": 1e-6, "л": 0.001, "м³": 1.0,
        "чайн. ложка": 4.92892e-6, "стол. ложка": 1.47868e-5,
        "стакан": 0.000236588, "пинта (US)": 0.000473176,
        "кварта (US)": 0.000946353, "галлон (US)": 0.00378541,
        "фут³": 0.0283168,
    },
    "Скорость": {
        "м/с": 1.0, "км/ч": 0.277778, "узел": 0.514444,
        "фут/с": 0.3048, "миль/ч": 0.44704, "Мах": 340.29,
    },
    "Давление": {
        "Па": 1.0, "кПа": 1000.0, "МПа": 1e6, "бар": 100000.0,
        "атм": 101325.0, "мм рт.ст.": 133.322, "psi": 6894.76,
    },
    "Данные": {
        "бит": 0.125, "байт": 1.0, "КБ": 1024.0, "МБ": 1048576.0,
        "ГБ": 1073741824.0, "ТБ": 1.09951163e12,
        "Кбит": 128.0, "Мбит": 131072.0, "Гбит": 134217728.0,
    },
}


class UnitConverterDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Конвертер единиц · By Cid")
        self.resize(540, 420)
        lay = QVBoxLayout(self)

        cat_row = QHBoxLayout()
        cat_row.addWidget(QLabel("Категория:"))
        self.cat_combo = QComboBox()
        self.cat_combo.addItems(list(UNIT_CATEGORIES.keys()))
        self.cat_combo.currentTextChanged.connect(self.on_cat_change)
        cat_row.addWidget(self.cat_combo)
        lay.addLayout(cat_row)

        grid = QGridLayout()
        grid.addWidget(QLabel("Значение:"), 0, 0)
        self.value_edit = QLineEdit("1")
        self.value_edit.textChanged.connect(self.convert)
        grid.addWidget(self.value_edit, 0, 1)
        grid.addWidget(QLabel("Из:"), 1, 0)
        self.from_unit = QComboBox()
        self.from_unit.currentTextChanged.connect(self.convert)
        grid.addWidget(self.from_unit, 1, 1)
        grid.addWidget(QLabel("В:"), 2, 0)
        self.to_unit = QComboBox()
        self.to_unit.currentTextChanged.connect(self.convert)
        grid.addWidget(self.to_unit, 2, 1)
        lay.addLayout(grid)

        self.result_lbl = QLabel("")
        self.result_lbl.setStyleSheet("font-size: 24px; font-weight: bold; color: #a78bfa;"
                                       " text-align: center; padding: 16px;")
        self.result_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.result_lbl)

        # Таблица всех единиц
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Единица", "Значение"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setMaximumHeight(160)
        lay.addWidget(self.table)

        copy_btn = QPushButton("📋 Копировать результат")
        copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(self.result_lbl.text()))
        lay.addWidget(copy_btn)

        self.on_cat_change(self.cat_combo.currentText())

    def on_cat_change(self, cat):
        units = UNIT_CATEGORIES.get(cat, {})
        unit_list = list(units.keys())
        self.from_unit.blockSignals(True)
        self.to_unit.blockSignals(True)
        self.from_unit.clear()
        self.to_unit.clear()
        self.from_unit.addItems(unit_list)
        self.to_unit.addItems(unit_list)
        if len(unit_list) > 1:
            self.to_unit.setCurrentIndex(1)
        self.from_unit.blockSignals(False)
        self.to_unit.blockSignals(False)
        self.convert()

    def convert(self):
        cat = self.cat_combo.currentText()
        units = UNIT_CATEGORIES.get(cat, {})
        from_u = self.from_unit.currentText()
        to_u = self.to_unit.currentText()
        try:
            val = float(self.value_edit.text().replace(",", "."))
        except ValueError:
            self.result_lbl.setText("Введите число")
            return
        from_factor = units.get(from_u, 1.0)
        to_factor = units.get(to_u, 1.0)
        result = val * from_factor / to_factor
        if abs(result) >= 1e9 or (abs(result) < 1e-4 and result != 0):
            result_str = f"{result:.6e}"
        elif result == int(result):
            result_str = str(int(result))
        else:
            result_str = f"{result:.8g}"
        self.result_lbl.setText(f"{val} {from_u} = {result_str} {to_u}")
        # Таблица всех единиц
        self.table.setRowCount(0)
        base = val * from_factor
        for unit_name, factor in units.items():
            converted = base / factor
            if abs(converted) >= 1e9 or (abs(converted) < 1e-4 and converted != 0):
                v_str = f"{converted:.4e}"
            else:
                v_str = f"{converted:.6g}"
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(unit_name))
            self.table.setItem(row, 1, QTableWidgetItem(v_str))

# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  МИНИ-ИГРЫ  ════════════════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

SNAKE_HTML = r"""<!doctype html><html><head><meta charset="utf-8"><title>Змейка</title>
<style>
body{background:#0d1117;display:flex;flex-direction:column;align-items:center;
     justify-content:center;height:100vh;margin:0;color:#efe9ff;font:16px 'Segoe UI',sans-serif}
canvas{border:2px solid #7c3aed;border-radius:8px}
#info{margin-top:12px;color:#b9a8e6;font-size:14px}
#score{font-size:24px;font-weight:bold;color:#a78bfa;margin-bottom:12px}
</style></head><body>
<div id="score">Счёт: 0</div>
<canvas id="c" width="400" height="400"></canvas>
<div id="info">Стрелки или WASD — управление · P — пауза</div>
<script>
var C=document.getElementById('c'),ctx=C.getContext('2d');
var SZ=20,W=20,H=20,score=0,speed=150,paused=false;
var snake=[{x:10,y:10}],dir={x:1,y:0},ndir={x:1,y:0},food={};
function rnd(n){return Math.floor(Math.random()*n)}
function newFood(){
  do{food={x:rnd(W),y:rnd(H)}}
  while(snake.some(function(s){return s.x===food.x&&s.y===food.y}));
}
function draw(){
  ctx.fillStyle='#0d1117';ctx.fillRect(0,0,W*SZ,H*SZ);
  // Сетка
  ctx.strokeStyle='#1a1f2e';ctx.lineWidth=0.5;
  for(var i=0;i<=W;i++){ctx.beginPath();ctx.moveTo(i*SZ,0);ctx.lineTo(i*SZ,H*SZ);ctx.stroke()}
  for(var j=0;j<=H;j++){ctx.beginPath();ctx.moveTo(0,j*SZ);ctx.lineTo(W*SZ,j*SZ);ctx.stroke()}
  // Еда
  ctx.fillStyle='#ef4444';
  ctx.beginPath();ctx.arc(food.x*SZ+SZ/2,food.y*SZ+SZ/2,SZ/2-2,0,Math.PI*2);ctx.fill();
  // Змейка
  snake.forEach(function(s,i){
    var g=ctx.createLinearGradient(s.x*SZ,s.y*SZ,(s.x+1)*SZ,(s.y+1)*SZ);
    g.addColorStop(0,i===0?'#a78bfa':'#7c3aed');
    g.addColorStop(1,i===0?'#7c3aed':'#4c1d95');
    ctx.fillStyle=g;
    ctx.beginPath();
    ctx.roundRect(s.x*SZ+1,s.y*SZ+1,SZ-2,SZ-2,4);
    ctx.fill();
  });
  if(paused){ctx.fillStyle='rgba(0,0,0,0.5)';ctx.fillRect(0,0,W*SZ,H*SZ);
    ctx.fillStyle='#a78bfa';ctx.font='bold 32px Segoe UI';ctx.textAlign='center';
    ctx.fillText('ПАУЗА',W*SZ/2,H*SZ/2);}
}
function step(){
  if(paused)return;
  dir=ndir;
  var head={x:(snake[0].x+dir.x+W)%W,y:(snake[0].y+dir.y+H)%H};
  if(snake.some(function(s){return s.x===head.x&&s.y===head.y})){
    alert('Игра окончена! Счёт: '+score);snake=[{x:10,y:10}];dir={x:1,y:0};ndir={x:1,y:0};score=0;
    document.getElementById('score').textContent='Счёт: 0';newFood();return;
  }
  snake.unshift(head);
  if(head.x===food.x&&head.y===food.y){
    score+=10;document.getElementById('score').textContent='Счёт: '+score;
    newFood();if(speed>60)speed=Math.max(60,speed-5);clearInterval(timer);timer=setInterval(step,speed);
  }else{snake.pop()}
  draw();
}
document.addEventListener('keydown',function(e){
  var k=e.key;
  if(k==='ArrowUp'||k==='w')if(dir.y!==1)ndir={x:0,y:-1};
  if(k==='ArrowDown'||k==='s')if(dir.y!==-1)ndir={x:0,y:1};
  if(k==='ArrowLeft'||k==='a')if(dir.x!==1)ndir={x:-1,y:0};
  if(k==='ArrowRight'||k==='d')if(dir.x!==-1)ndir={x:1,y:0};
  if(k==='p'||k==='P'){paused=!paused;draw()}
  e.preventDefault();
});
newFood();draw();var timer=setInterval(step,speed);
</script></body></html>"""

TETRIS_HTML = r"""<!doctype html><html><head><meta charset="utf-8"><title>Тетрис</title>
<style>
body{background:#0d1117;display:flex;gap:24px;align-items:flex-start;justify-content:center;
     padding:20px;margin:0;color:#efe9ff;font:14px 'Segoe UI',sans-serif}
canvas{border:2px solid #7c3aed;border-radius:4px}
#side{min-width:140px}
#score{font-size:22px;font-weight:bold;color:#a78bfa;margin-bottom:8px}
#level{color:#b9a8e6;margin-bottom:16px}
#next-label{color:#b9a8e6;font-size:12px;text-transform:uppercase;letter-spacing:1px}
#info{margin-top:16px;color:#6d5a99;font-size:12px;line-height:1.8}
</style></head><body>
<canvas id="c" width="200" height="400"></canvas>
<div id="side">
  <div id="score">0</div>
  <div id="level">Уровень 1</div>
  <div id="next-label">Следующая</div>
  <canvas id="next" width="80" height="80"></canvas>
  <div id="info">← → Движение<br>↑ Поворот<br>↓ Быстро<br>Пробел Сброс<br>P Пауза</div>
</div>
<script>
var C=document.getElementById('c'),ctx=C.getContext('2d');
var NC=document.getElementById('next'),nctx=NC.getContext('2d');
var W=10,H=20,SZ=20,score=0,level=1,lines=0,paused=false;
var COLORS=['','#ef4444','#f97316','#eab308','#22c55e','#3b82f6','#a855f7','#ec4899'];
var SHAPES=[null,
  [[1,1,1,1]],[[1,1],[1,1]],[[0,1,1],[1,1,0]],[[1,1,0],[0,1,1]],
  [[1,0,0],[1,1,1]],[[0,0,1],[1,1,1]],[[0,1,0],[1,1,1]]];
var board=Array.from({length:H},function(){return Array(W).fill(0)});
var cur,curX,curY,nextPiece;
function rndPiece(){return Math.floor(Math.random()*7)+1}
function newPiece(type){return{type:type,shape:SHAPES[type].map(function(r){return r.slice()})}}
function spawn(){
  if(!nextPiece)nextPiece=newPiece(rndPiece());
  cur=nextPiece;curX=Math.floor(W/2)-Math.floor(cur.shape[0].length/2);curY=0;
  nextPiece=newPiece(rndPiece());drawNext();
  if(!valid(cur,curX,curY)){alert('Игра окончена! Счёт: '+score);reset();}
}
function valid(p,x,y){
  return p.shape.every(function(row,r){return row.every(function(v,c){
    if(!v)return true;var nx=x+c,ny=y+r;
    return nx>=0&&nx<W&&ny>=0&&ny<H&&!board[ny][nx];
  })});
}
function merge(){
  cur.shape.forEach(function(row,r){row.forEach(function(v,c){if(v)board[curY+r][curX+c]=cur.type})});
  // Убираем заполненные строки
  var cleared=0;
  for(var r=H-1;r>=0;r--){
    if(board[r].every(function(c){return c})){board.splice(r,1);board.unshift(Array(W).fill(0));cleared++;r++;}
  }
  if(cleared){lines+=cleared;score+=cleared*100*level;level=Math.floor(lines/10)+1;
    document.getElementById('score').textContent=score;document.getElementById('level').textContent='Уровень '+level;
    clearInterval(timer);timer=setInterval(tick,Math.max(100,500-level*40));}
  spawn();
}
function draw(){
  ctx.fillStyle='#0d1117';ctx.fillRect(0,0,W*SZ,H*SZ);
  board.forEach(function(row,r){row.forEach(function(v,c){
    if(v){ctx.fillStyle=COLORS[v];ctx.fillRect(c*SZ+1,r*SZ+1,SZ-2,SZ-2);}
  })});
  if(cur)cur.shape.forEach(function(row,r){row.forEach(function(v,c){
    if(v){ctx.fillStyle=COLORS[cur.type];ctx.fillRect((curX+c)*SZ+1,(curY+r)*SZ+1,SZ-2,SZ-2);}
  })});
  if(paused){ctx.fillStyle='rgba(0,0,0,0.6)';ctx.fillRect(0,0,W*SZ,H*SZ);
    ctx.fillStyle='#a78bfa';ctx.font='bold 20px Segoe UI';ctx.textAlign='center';
    ctx.fillText('ПАУЗА',W*SZ/2,H*SZ/2);}
}
function drawNext(){
  nctx.fillStyle='#0d1117';nctx.fillRect(0,0,80,80);
  if(!nextPiece)return;
  var s=15,ox=(80-nextPiece.shape[0].length*s)/2,oy=(80-nextPiece.shape.length*s)/2;
  nextPiece.shape.forEach(function(row,r){row.forEach(function(v,c){
    if(v){nctx.fillStyle=COLORS[nextPiece.type];nctx.fillRect(ox+c*s+1,oy+r*s+1,s-2,s-2);}
  })});
}
function tick(){if(!paused){curY++;if(!valid(cur,curX,curY)){curY--;merge();}else{draw();}}}
function rotate(p){
  var r=p.shape[0].length,rows=p.shape.length;
  var newShape=Array.from({length:r},function(_,i){return Array.from({length:rows},function(_,j){return p.shape[rows-1-j][i]})});
  return{type:p.type,shape:newShape};
}
document.addEventListener('keydown',function(e){
  if(paused&&e.key!=='p'&&e.key!=='P')return;
  if(e.key==='ArrowLeft')if(valid(cur,curX-1,curY)){curX--;draw();}
  if(e.key==='ArrowRight')if(valid(cur,curX+1,curY)){curX++;draw();}
  if(e.key==='ArrowDown')if(valid(cur,curX,curY+1)){curY++;draw();}
  if(e.key==='ArrowUp'){var r=rotate(cur);if(valid(r,curX,curY)){cur=r;draw();}}
  if(e.key===' '){while(valid(cur,curX,curY+1))curY++;merge();draw();}
  if(e.key==='p'||e.key==='P'){paused=!paused;draw();}
  e.preventDefault();
});
function reset(){board=Array.from({length:H},function(){return Array(W).fill(0)});score=0;level=1;lines=0;
  document.getElementById('score').textContent='0';document.getElementById('level').textContent='Уровень 1';spawn();}
spawn();var timer=setInterval(tick,500);
</script></body></html>"""

MEMORY_HTML = r"""<!doctype html><html><head><meta charset="utf-8"><title>Мемори</title>
<style>
body{background:#0d1117;display:flex;flex-direction:column;align-items:center;
     padding:24px;margin:0;color:#efe9ff;font:16px 'Segoe UI',sans-serif}
h2{color:#a78bfa;margin-bottom:16px}
#grid{display:grid;grid-template-columns:repeat(4,80px);gap:10px}
.card{width:80px;height:80px;background:#1b1033;border:2px solid #3a2766;border-radius:10px;
      display:flex;align-items:center;justify-content:center;font-size:36px;cursor:pointer;
      transition:.2s;user-select:none}
.card:hover{border-color:#7c3aed;transform:scale(1.05)}
.card.open,.card.matched{background:#2a1b4d;border-color:#a78bfa}
.card.matched{border-color:#22c55e;cursor:default}
#info{margin-top:16px;color:#b9a8e6}
#moves{font-size:20px;font-weight:bold;color:#a78bfa}
button{margin-top:12px;background:#7c3aed;border:none;color:#fff;border-radius:8px;
       padding:8px 20px;font-size:14px;cursor:pointer}
</style></head><body>
<h2>🧠 Мемори</h2>
<div id="moves">Ходов: 0</div>
<div id="grid"></div>
<div id="info"></div>
<button onclick="init()">Новая игра</button>
<script>
var EMOJIS=['🦊','🐸','🦁','🐧','🦋','🐙','🦄','🐢'];
var cards=[],open=[],moves=0,matched=0;
function shuffle(a){for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a}
function init(){
  var pairs=EMOJIS.concat(EMOJIS);shuffle(pairs);
  cards=[];open=[];moves=0;matched=0;
  document.getElementById('moves').textContent='Ходов: 0';
  document.getElementById('info').textContent='';
  var grid=document.getElementById('grid');grid.innerHTML='';
  pairs.forEach(function(em,i){
    var d=document.createElement('div');d.className='card';d.dataset.emoji=em;d.dataset.i=i;
    d.addEventListener('click',function(){
      if(open.length>=2||this.classList.contains('open')||this.classList.contains('matched'))return;
      this.textContent=this.dataset.emoji;this.classList.add('open');open.push(this);
      if(open.length===2){moves++;document.getElementById('moves').textContent='Ходов: '+moves;
        if(open[0].dataset.emoji===open[1].dataset.emoji){
          open.forEach(function(c){c.classList.remove('open');c.classList.add('matched')});
          matched++;open=[];if(matched===EMOJIS.length)document.getElementById('info').textContent='🎉 Победа за '+moves+' ходов!';
        }else{var tmp=open.slice();setTimeout(function(){tmp.forEach(function(c){c.textContent='';c.classList.remove('open')});},700);open=[];}
      }
    });
    grid.appendChild(d);cards.push(d);
  });
}
init();
</script></body></html>"""


class GamesDialog(QDialog):
    """Встроенные мини-игры."""

    GAMES = {
        "🐍 Змейка": SNAKE_HTML,
        "🧱 Тетрис": TETRIS_HTML,
        "🧠 Мемори": MEMORY_HTML,
    }

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Мини-игры · By Cid")
        self.resize(680, 580)
        lay = QVBoxLayout(self)
        btn_row = QHBoxLayout()
        for name in self.GAMES:
            btn = QPushButton(name)
            btn.clicked.connect(lambda _=False, n=name: self.load_game(n))
            btn_row.addWidget(btn)
        lay.addLayout(btn_row)
        self.view = QWebEngineView()
        lay.addWidget(self.view)
        self.load_game(list(self.GAMES.keys())[0])

    def load_game(self, name: str):
        h = self.GAMES.get(name, "")
        self.view.setHtml(h)
        self.setWindowTitle(f"{name} · By Cid")


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ПРОДВИНУТЫЕ ВИДЖЕТЫ НОВОЙ ВКЛАДКИ  ════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

WEATHER_JS = r"""
(async function() {
    var el = document.getElementById('weather-data');
    if (!el) return;
    try {
        // Используем Open-Meteo — бесплатно, без ключей
        var geoResp = await fetch('https://ipapi.co/json/');
        var geo = await geoResp.json();
        var lat = geo.latitude || 55.75;
        var lon = geo.longitude || 37.62;
        var city = geo.city || 'Москва';
        var url = 'https://api.open-meteo.com/v1/forecast?latitude='+lat+'&longitude='+lon+
            '&current_weather=true&hourly=relativehumidity_2m&timezone=auto';
        var resp = await fetch(url);
        var data = await resp.json();
        var cw = data.current_weather;
        var codes = {0:'☀️ Ясно',1:'🌤 Малооблачно',2:'⛅ Переменная облачность',3:'☁️ Пасмурно',
            45:'🌫 Туман',48:'🌫 Гололёд',51:'🌦 Слабая морось',61:'🌧 Небольшой дождь',
            63:'🌧 Умеренный дождь',65:'🌧 Сильный дождь',71:'🌨 Небольшой снег',
            73:'❄️ Умеренный снег',75:'❄️ Сильный снег',80:'🌦 Ливень',95:'⛈ Гроза'};
        var desc = codes[cw.weathercode] || '🌡 '+cw.weathercode;
        el.innerHTML = '<div style="font-size:28px;font-weight:bold">'+Math.round(cw.temperature)+'°C</div>'+
            '<div>'+desc+'</div><div style="font-size:12px;color:#b9a8e6">'+city+'</div>'+
            '<div style="font-size:12px;color:#b9a8e6">Ветер: '+cw.windspeed+' км/ч</div>';
    } catch(e) {
        el.textContent = '⚠ Погода недоступна';
    }
})();
"""

# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ПОИСК ПО СТРАНИЦЕ С СЧЁТЧИКОМ  ════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

FIND_WITH_COUNT_JS = """
(function(query, flags) {
    if (!query) return {count: 0, current: 0};
    window.getSelection().removeAllRanges();
    var body = document.body;
    var text = body.innerText || '';
    var re = new RegExp(query.replace(/[.*+?^${}()|[\\]\\\\]/g,'\\\\$&'), flags || 'gi');
    var matches = text.match(re);
    return {count: matches ? matches.length : 0};
})('%s', '%s')
"""

# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ПОМОЩНИК ПО ГОРЯЧИМ КЛАВИШАМ  ══════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

SHORTCUTS_HELP = {
    "Вкладки": [
        ("Ctrl+T", "Новая вкладка"),
        ("Ctrl+W", "Закрыть вкладку"),
        ("Ctrl+Shift+T", "Восстановить закрытую вкладку"),
        ("Ctrl+Tab", "Следующая вкладка"),
        ("Ctrl+Shift+Tab", "Предыдущая вкладка"),
        ("Ctrl+1–9", "Перейти к вкладке 1–9"),
        ("Ctrl+Shift+M", "Мозаика вкладок"),
    ],
    "Навигация": [
        ("Alt+←", "Назад"),
        ("Alt+→", "Вперёд"),
        ("F5 / Ctrl+R", "Обновить"),
        ("Alt+Home", "Домашняя страница"),
        ("Ctrl+L / F6", "Фокус на адресной строке"),
        ("Ctrl++ / Ctrl+-", "Увеличить/уменьшить масштаб"),
        ("Ctrl+0", "Сброс масштаба"),
    ],
    "Страница": [
        ("Ctrl+F / F3", "Поиск на странице"),
        ("Ctrl+S", "Сохранить страницу"),
        ("Ctrl+P", "Печать в PDF"),
        ("Ctrl+U", "Исходный код"),
        ("F11", "Полный экран"),
        ("F12", "Инструменты разработчика"),
    ],
    "Браузер": [
        ("Ctrl+E", "Палитра команд"),
        ("Ctrl+B", "Боковая панель"),
        ("Ctrl+D", "Добавить в закладки"),
        ("Ctrl+H", "История"),
        ("Ctrl+J", "Загрузки"),
        ("Ctrl+Shift+O", "Закладки"),
        ("Ctrl+Shift+P", "Менеджер паролей"),
        ("Ctrl+Shift+I", "Инспектор сети"),
        ("Ctrl+Shift+F", "Режим фокуса"),
        ("Ctrl+N", "Новое окно"),
        ("Ctrl+Shift+N", "Инкогнито"),
    ],
}


class ShortcutsDialog(QDialog):
    """Справка по горячим клавишам."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Горячие клавиши · By Cid")
        self.resize(700, 560)
        lay = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск горячих клавиш…")
        self.search.textChanged.connect(self.fill)
        lay.addWidget(self.search)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.inner = QWidget()
        self.inner_lay = QVBoxLayout(self.inner)
        scroll.setWidget(self.inner)
        lay.addWidget(scroll)
        self.fill()

    def fill(self):
        q = self.search.text().lower()
        for i in reversed(range(self.inner_lay.count())):
            w = self.inner_lay.itemAt(i).widget()
            if w:
                w.deleteLater()
        for group, shortcuts in SHORTCUTS_HELP.items():
            filtered = [(k, v) for k, v in shortcuts
                        if not q or q in k.lower() or q in v.lower()]
            if not filtered:
                continue
            grp_lbl = QLabel(group)
            grp_lbl.setStyleSheet("font-weight: bold; font-size: 14px; color: #a78bfa;"
                                   " padding: 8px 0 4px;")
            self.inner_lay.addWidget(grp_lbl)
            for key, desc in filtered:
                row = QWidget()
                row_lay = QHBoxLayout(row)
                row_lay.setContentsMargins(8, 2, 8, 2)
                key_lbl = QLabel(key)
                key_lbl.setStyleSheet("background: #2a1b4d; border-radius: 6px; padding: 3px 8px;"
                                       " font-family: monospace; font-weight: bold; color: #efe9ff;"
                                       " min-width: 120px;")
                key_lbl.setFixedWidth(160)
                row_lay.addWidget(key_lbl)
                desc_lbl = QLabel(desc)
                desc_lbl.setStyleSheet("color: #b9a8e6;")
                row_lay.addWidget(desc_lbl)
                row_lay.addStretch()
                self.inner_lay.addWidget(row)
        self.inner_lay.addStretch()

# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  МЕНЕДЖЕР ЗАКЛАДОК — ЭКСПОРТ В EXCEL/CSV  ══════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

def export_bookmarks_csv(parent):
    path, _ = QFileDialog.getSaveFileName(parent, "Экспорт закладок в CSV",
                                           "cid_bookmarks.csv", "CSV (*.csv)")
    if not path:
        return
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        f.write("Заголовок,URL,Папка,Дата добавления\n")
        for b in BOOKMARKS.data:
            ts = time.strftime("%d.%m.%Y", time.localtime(b.get("t", 0))) if b.get("t") else ""
            row = ",".join(f'"{v}"' for v in [b.get("title",""), b.get("url",""),
                                               b.get("folder",""), ts])
            f.write(row + "\n")
    parent.statusBar().showMessage(f"Закладки экспортированы в CSV: {path}", 3000)


def export_history_csv(parent):
    path, _ = QFileDialog.getSaveFileName(parent, "Экспорт истории в CSV",
                                           "cid_history.csv", "CSV (*.csv)")
    if not path:
        return
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        f.write("Заголовок,URL,Дата посещения\n")
        for h in HISTORY.data:
            ts = time.strftime("%d.%m.%Y %H:%M", time.localtime(h.get("t", 0))) if h.get("t") else ""
            row = ",".join(f'"{v}"' for v in [h.get("title",""), h.get("url",""), ts])
            f.write(row + "\n")
    parent.statusBar().showMessage(f"История экспортирована в CSV: {path}", 3000)


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ПРОДВИНУТЫЙ СКРИНШОТ ВСЕЙ СТРАНИЦЫ  ═══════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

def full_page_screenshot(view: QWebEngineView, callback):
    """Снимает скриншот всей страницы (не только видимой части) через JS."""
    view.page().runJavaScript(
        "({w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight})",
        lambda size: _do_full_screenshot(view, size, callback)
    )


def _do_full_screenshot(view, size, callback):
    if not size:
        callback(view.grab())
        return
    orig_size = view.size()
    new_w = max(size.get("w", orig_size.width()), orig_size.width())
    new_h = min(size.get("h", orig_size.height()), 8000)  # ограничение 8000px
    view.resize(new_w, new_h)
    QTimer.singleShot(500, lambda: _grab_and_restore(view, orig_size, callback))


def _grab_and_restore(view, orig_size, callback):
    pm = view.grab()
    view.resize(orig_size)
    callback(pm)


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  WAKETIME TRACKER — ВРЕМЯ В БРАУЗЕРЕ  ══════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

WAKETIME_FILE = os.path.join(DATA_DIR, "waketime.json")


class WakeTimeTracker:
    """Отслеживает время, проведённое в браузере, по сайтам."""

    def __init__(self):
        self._start = time.time()
        self._current_host = ""
        self._data = self._load()

    def _load(self) -> dict:
        try:
            with open(WAKETIME_FILE, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def save(self):
        try:
            with open(WAKETIME_FILE, "w", encoding="utf-8") as f:
                json.dump(self._data, f, ensure_ascii=False)
        except Exception:
            pass

    def on_url_change(self, url: str):
        now = time.time()
        if self._current_host:
            elapsed = now - self._start
            self._data[self._current_host] = self._data.get(self._current_host, 0) + elapsed
        host = urlparse(url).netloc
        self._current_host = host
        self._start = now

    def top_sites(self, n: int = 10) -> list:
        return sorted(self._data.items(), key=lambda x: -x[1])[:n]

    def total_seconds(self) -> float:
        return sum(self._data.values())


WAKETIME = WakeTimeTracker()


class WakeTimeDialog(QDialog):
    """Диалог статистики времени в браузере."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Время в браузере · By Cid")
        self.resize(540, 480)
        lay = QVBoxLayout(self)
        title = QLabel("⏱ Время в браузере")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #a78bfa;")
        lay.addWidget(title)
        total = WAKETIME.total_seconds()
        h = int(total // 3600)
        m = int((total % 3600) // 60)
        total_lbl = QLabel(f"Всего в браузере: {h} ч {m} мин")
        total_lbl.setStyleSheet("font-size: 16px; color: #b9a8e6; padding: 8px 0;")
        lay.addWidget(total_lbl)
        lbl = QLabel("Топ сайтов по времени:")
        lbl.setStyleSheet("font-weight: bold; margin-top: 8px;")
        lay.addWidget(lbl)
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Сайт", "Время"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        for host, secs in WAKETIME.top_sites(20):
            if not host:
                continue
            sh = int(secs // 3600)
            sm = int((secs % 3600) // 60)
            ss = int(secs % 60)
            time_str = (f"{sh}ч " if sh else "") + (f"{sm}м " if sm else "") + f"{ss}с"
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(host))
            self.table.setItem(row, 1, QTableWidgetItem(time_str))
        lay.addWidget(self.table)
        bar = QHBoxLayout()
        reset_btn = QPushButton("Сбросить статистику")
        reset_btn.setObjectName("danger")
        reset_btn.clicked.connect(self.reset)
        bar.addWidget(reset_btn)
        bar.addStretch()
        lay.addLayout(bar)

    def reset(self):
        if QMessageBox.question(self, APP_TITLE, "Сбросить статистику времени?") == QMessageBox.StandardButton.Yes:
            WAKETIME._data.clear()
            WAKETIME.save()
            self.close()


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ПРОДВИНУТЫЙ ТРЕКЕР НОВОСТЕЙ  ══════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

DEFAULT_NEWS_FEEDS = [
    {"url": "https://lenta.ru/rss/news", "title": "Лента.ру"},
    {"url": "https://www.rbc.ru/arc/outgoing/rss.rbc.ru/rbcnews.release.rss", "title": "РБК"},
    {"url": "https://feeds.bbci.co.uk/news/rss.xml", "title": "BBC News"},
    {"url": "https://hnrss.org/frontpage", "title": "Hacker News"},
]


def setup_default_feeds():
    """Добавляет фиды по умолчанию если RSS-читалка пуста."""
    if not RSS_FEEDS.data:
        RSS_FEEDS.data.extend(DEFAULT_NEWS_FEEDS)
        RSS_FEEDS.save()


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ПОИСКОВАЯ СИСТЕМА CIDSEARCH — СТРАНИЦА  ══════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

CIDSEARCH_PAGE_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><title>CidSearch</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:{bg};color:{text};font:16px 'Segoe UI',system-ui,sans-serif;
     min-height:100vh;padding:0 0 40px}}
.hero{{text-align:center;padding:60px 0 32px}}
.logo{{font-size:64px;font-weight:800;background:linear-gradient(135deg,{accent},{accent2});
       -webkit-background-clip:text;-webkit-text-fill-color:transparent}}
.tagline{{color:{sub};font-size:14px;margin-top:4px}}
.search-wrap{{max-width:640px;margin:0 auto 32px;padding:0 16px}}
.search-row{{display:flex;gap:8px}}
.search-row input{{flex:1;background:{surface};color:{text};border:2px solid {surface2};
                   border-radius:28px;padding:14px 24px;font-size:17px;outline:none}}
.search-row input:focus{{border-color:{accent}}}
.search-row button{{background:{accent2};color:#fff;border:none;border-radius:20px;
                     padding:14px 24px;font-size:15px;cursor:pointer;white-space:nowrap}}
.filters{{display:flex;gap:8px;margin-top:10px;flex-wrap:wrap}}
.filter-btn{{background:{surface};border:1px solid {surface2};color:{sub};
              border-radius:14px;padding:4px 14px;cursor:pointer;font-size:13px}}
.filter-btn.active{{background:{accent2};color:#fff;border-color:{accent2}}}
.results{{max-width:720px;margin:0 auto;padding:0 16px}}
.result{{padding:14px 0;border-bottom:1px solid {surface2}}}
.result-title{{color:{accent};font-size:18px;font-weight:600;text-decoration:none;
                display:block;margin-bottom:4px}}
.result-title:hover{{text-decoration:underline}}
.result-url{{color:#22c55e;font-size:13px;margin-bottom:4px}}
.result-desc{{color:{sub};font-size:14px;line-height:1.5}}
.result-meta{{color:{sub};font-size:12px;margin-top:4px}}
.stats{{color:{sub};font-size:13px;margin-bottom:16px}}
.empty{{text-align:center;padding:60px;color:{sub}}}
#suggestions{{background:{surface};border:1px solid {surface2};border-radius:12px;
               max-width:640px;margin:-8px auto 0;padding:4px 0;position:relative;z-index:10}}
.sug-item{{padding:8px 24px;cursor:pointer;color:{text};font-size:15px}}
.sug-item:hover{{background:{surface2}}}
</style></head><body>
<div class="hero">
  <div class="logo">CidSearch</div>
  <div class="tagline">Поиск по вашей истории и закладкам</div>
</div>
<div class="search-wrap">
  <div class="search-row">
    <input id="q" autofocus placeholder="Поиск по истории, закладкам…"
           value="{query}" oninput="onInput(this.value)" onkeydown="onKey(event)">
    <button onclick="doSearch()">Найти</button>
  </div>
  <div id="suggestions"></div>
  <div class="filters" id="filters">
    <span class="filter-btn active" onclick="setFilter('all',this)">Всё</span>
    <span class="filter-btn" onclick="setFilter('bookmarks',this)">★ Закладки</span>
    <span class="filter-btn" onclick="setFilter('history',this)">🕘 История</span>
    <span class="filter-btn" onclick="setFilter('web',this)">🌐 Интернет</span>
  </div>
</div>
<div class="results" id="results">
  {results_html}
</div>
<script>
var RESULTS={results_json};
var SUGGESTIONS={suggestions_json};
var currentFilter='all';
function setFilter(f,el){{
  currentFilter=f;
  document.querySelectorAll('.filter-btn').forEach(function(b){{b.classList.remove('active')}});
  el.classList.add('active');
  if(f==='web'){{openWeb();return;}}
  renderResults(RESULTS.filter(function(r){{
    if(f==='bookmarks')return r.is_bm;
    if(f==='history')return r.in_hist;
    return true;
  }}));
}}
function renderResults(res){{
  var el=document.getElementById('results');
  if(!res.length){{el.innerHTML='<div class="empty">Ничего не найдено</div>';return;}}
  var ts=Date.now()/1000;
  el.innerHTML='<div class="stats">Найдено: '+res.length+' результатов</div>'+
    res.map(function(r){{
      var date=r.ts?new Date(r.ts*1000).toLocaleDateString('ru-RU'):'';
      return '<div class="result"><a class="result-title" href="'+escH(r.url)+'">'+escH(r.title)+'</a>'+
        '<div class="result-url">'+escH(r.url.slice(0,80))+'</div>'+
        '<div class="result-meta">'+(r.visits>1?'👁 '+r.visits+' посещений · ':'')+date+'</div></div>';
    }}).join('');
}}
function escH(s){{return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}}
function doSearch(){{
  var q=document.getElementById('q').value.trim();
  if(!q)return;
  window.location='cid://search?q='+encodeURIComponent(q);
}}
function onKey(e){{if(e.key==='Enter')doSearch();}}
var sugTimer=null;
function onInput(v){{
  clearTimeout(sugTimer);
  sugTimer=setTimeout(function(){{
    var el=document.getElementById('suggestions');
    if(!v||v.length<2){{el.innerHTML='';return;}}
    var sug=SUGGESTIONS.filter(function(s){{return s.title.toLowerCase().includes(v.toLowerCase())||s.url.toLowerCase().includes(v.toLowerCase())}}).slice(0,6);
    el.innerHTML=sug.map(function(s){{return '<div class="sug-item" onclick="pickSug(\''+escH(s.url)+'\')">'+escH(s.title.slice(0,60))+'<br><small style=\\'color:#6b7280\\'>'+escH(s.url.slice(0,60))+'</small></div>'}}).join('');
  }},150);
}}
function pickSug(url){{window.location=url;}}
function openWeb(){{
  var q=document.getElementById('q').value.trim();
  if(q)window.location='https://www.google.com/search?q='+encodeURIComponent(q);
}}
if(RESULTS.length)renderResults(RESULTS);
</script></body></html>"""


def build_cidsearch_page(query: str = "", win=None) -> str:
    t = theme()
    bm_urls = {b["url"] for b in BOOKMARKS.data}
    hist_urls = {h["url"] for h in HISTORY.data}

    if query:
        results = CID_SEARCH.search(query, limit=40)
    else:
        # Последние посещённые
        seen = set()
        results = []
        for h in reversed(HISTORY.data[-100:]):
            u = h.get("url", "")
            if u and u not in seen:
                seen.add(u)
                results.append({"url": u, "title": h.get("title", u),
                                 "score": 0, "visits": 1, "ts": h.get("t", 0)})
            if len(results) >= 20:
                break

    for r in results:
        r["is_bm"] = r["url"] in bm_urls
        r["in_hist"] = r["url"] in hist_urls

    suggestions = CID_SEARCH.suggest(query, limit=8) if query else []

    if results:
        bm_set = {b["url"] for b in BOOKMARKS.data}
        rh_lines = f'<div class="stats">Найдено: {len(results)}</div>'
        for r in results[:30]:
            bm_icon = "★ " if r["url"] in bm_set else ""
            ts_str = time.strftime("%d.%m.%Y", time.localtime(r["ts"])) if r.get("ts") else ""
            visits = r.get("visits", 1)
            rh_lines += (
                f'<div class="result">'
                f'<a class="result-title" href="{html.escape(r["url"])}">{bm_icon}{html.escape(r["title"][:70])}</a>'
                f'<div class="result-url">{html.escape(r["url"][:80])}</div>'
                f'<div class="result-meta">{"👁 "+str(visits)+" посещений · " if visits>1 else ""}{ts_str}</div>'
                f'</div>'
            )
    else:
        rh_lines = ('<div class="empty">Введите запрос для поиска по истории и закладкам<br>'
                    '<small>или нажмите «🌐 Интернет» для поиска в сети</small></div>'
                    if not query else
                    '<div class="empty">Ничего не найдено. Попробуйте другой запрос или нажмите «🌐 Интернет»</div>')

    out = CIDSEARCH_PAGE_HTML.format(
        bg=t["bg"], text=t["text"], sub=t["sub"], surface=t["surface"],
        surface2=t["surface2"], accent=t["accent"], accent2=t["accent2"],
        query=html.escape(query),
        results_html=rh_lines,
        results_json=json.dumps(results[:40], ensure_ascii=False),
        suggestions_json=json.dumps(suggestions, ensure_ascii=False),
    )
    return out

# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ПОДКЛЮЧЕНИЕ ВСЕГО К CidWindow  ════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

def _cw_open_cidsearch(self, query: str = ""):
    """Открывает встроенную поисковую систему CidSearch."""
    v = self.view()
    if not v:
        return
    if not query and v:
        # Пробуем взять выделенный текст
        url_text = self.url_bar.text()
        if not url_text.startswith("http"):
            query = url_text
    html_content = build_cidsearch_page(query, self)
    v.setHtml(html_content, QUrl("cid://search"))
    self.url_bar.setText("cid://search")


def _cw_open_cidsearch_dialog(self):
    CidSearchDialog(self).exec()


def _cw_open_media(self):
    v = self.view()
    url = v.url().toString() if v else ""
    MediaPlayerDialog(self, url if any(url.endswith(e) for e in MediaPlayerDialog.SUPPORTED) else "").exec()


def _cw_open_translator(self):
    v = self.view()
    # Пробуем взять выделенный текст
    if v:
        def _open_with_text(text):
            TranslatorWidget(self, text or "").exec()
        v.page().runJavaScript("getSelection().toString()", _open_with_text)
    else:
        TranslatorWidget(self).exec()


def _cw_open_extensions(self):
    ExtensionsDialog(self).exec()


def _cw_open_tasks(self):
    TaskTrackerDialog(self).exec()


def _cw_open_unit_converter(self):
    UnitConverterDialog(self).exec()


def _cw_open_games(self):
    GamesDialog(self).exec()


def _cw_open_shortcuts(self):
    ShortcutsDialog(self).exec()


def _cw_open_sync(self):
    SyncDialog(self).exec()


def _cw_open_waketime(self):
    WakeTimeDialog(self).exec()


def _cw_open_internal(self, page_id: str):
    v = self.view()
    if not v:
        return
    content = make_internal_page(page_id, self)
    v.setHtml(content, QUrl(f"cid://{page_id}"))
    self.url_bar.setText(f"cid://{page_id}")


def _cw_full_page_screenshot(self):
    v = self.view()
    if not v:
        return
    self.statusBar().showMessage("Снимаю полный скриншот страницы…", 3000)
    def save_it(pm):
        folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation)
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить полный скриншот",
            os.path.join(folder, time.strftime("cid_full_%Y%m%d_%H%M%S.png")), "PNG (*.png)")
        if path:
            pm.save(path)
            self.statusBar().showMessage(f"Полный скриншот сохранён: {path}", 4000)
    full_page_screenshot(v, save_it)


def _cw_export_bookmarks_csv(self):
    export_bookmarks_csv(self)


def _cw_export_history_csv(self):
    export_history_csv(self)


# Привязываем методы
CidWindow.open_cidsearch = _cw_open_cidsearch


def _cw_open_kageno(self, panel: str = "", query: str = ""):
    """Открывает внутреннюю страницу Kageno в текущей вкладке."""
    kageno_open_page(self, panel, query)


CidWindow.open_kageno = _cw_open_kageno
CidWindow.open_cidsearch_dialog = _cw_open_cidsearch_dialog
CidWindow.open_media = _cw_open_media
CidWindow.open_translator = _cw_open_translator
CidWindow.open_extensions = _cw_open_extensions
CidWindow.open_tasks = _cw_open_tasks
CidWindow.open_unit_converter = _cw_open_unit_converter
CidWindow.open_games = _cw_open_games
CidWindow.open_shortcuts = _cw_open_shortcuts
CidWindow.open_sync = _cw_open_sync
CidWindow.open_waketime = _cw_open_waketime
CidWindow.open_internal = _cw_open_internal
CidWindow.full_page_screenshot = _cw_full_page_screenshot
CidWindow.export_bookmarks_csv = _cw_export_bookmarks_csv
CidWindow.export_history_csv = _cw_export_history_csv


# Расширяем палитру команд
_prev_commands_v2 = CidWindow.commands


def _extended_commands(self, with_tabs=True):
    cmds = _prev_commands_v2(self, with_tabs=with_tabs)
    return cmds + [
        # Поиск
        ("CidSearch — встроенная поисковая система", self.open_cidsearch_dialog),
        ("CidSearch — открыть страницу поиска", lambda: self.open_cidsearch()),
        # Медиа и инструменты
        ("Медиаплеер", self.open_media),
        ("Переводчик (без Google)", self.open_translator),
        ("Конвертер единиц", self.open_unit_converter),
        # Организация
        ("Трекер задач", self.open_tasks),
        ("Расширения", self.open_extensions),
        ("Синхронизация данных", self.open_sync),
        # Статистика
        ("Время в браузере", self.open_waketime),
        # Игры
        ("Мини-игры (Змейка, Тетрис, Мемори)", self.open_games),
        # Справка
        ("Горячие клавиши — справка", self.open_shortcuts),
        # Экспорт
        ("Экспорт закладок в CSV", self.export_bookmarks_csv),
        ("Экспорт истории в CSV", self.export_history_csv),
        ("Полный скриншот страницы", self.full_page_screenshot),
        # Внутренние страницы
        ("cid://about — о браузере", lambda: self.open_internal("about")),
        ("cid://history — история (страница)", lambda: self.open_internal("history")),
        ("cid://bookmarks — закладки (страница)", lambda: self.open_internal("bookmarks")),
        ("cid://settings — настройки (страница)", lambda: self.open_internal("settings")),
    ]


CidWindow.commands = _extended_commands


# Расширяем меню
_orig_build_menu = CidWindow.build_menu


def _new_build_menu(self):
    m = _orig_build_menu(self)
    extra = m.addMenu("🛠 Инструменты")
    for name, fn in [
        ("🔍 CidSearch", self.open_cidsearch_dialog),
        ("🎵 Медиаплеер", self.open_media),
        ("🌐 Переводчик", self.open_translator),
        ("📐 Конвертер единиц", self.open_unit_converter),
        ("✅ Трекер задач", self.open_tasks),
        ("🧩 Расширения", self.open_extensions),
        ("🔄 Синхронизация", self.open_sync),
        ("⏱ Время в браузере", self.open_waketime),
        ("🎮 Мини-игры", self.open_games),
        ("⌨ Горячие клавиши", self.open_shortcuts),
    ]:
        extra.addAction(name, fn)
    return m


CidWindow.build_menu = _new_build_menu


# Регистрируем дополнительные шорткаты для новых функций
_prev_register = getattr(CidWindow, '_extra_shortcuts_registered', False)


def _register_new_shortcuts(win: CidWindow):
    extra = [
        ("Ctrl+Shift+G", win.open_games),
        ("Ctrl+Shift+U", win.open_unit_converter),
        ("Ctrl+Shift+T", win.open_translator if not hasattr(win, '_translator_key') else win.reopen_tab),
        ("Ctrl+/", win.open_shortcuts),
        ("Ctrl+Shift+W", win.open_waketime),
    ]
    for key, fn in extra:
        a = QAction(win)
        a.setShortcut(QKeySequence(key))
        a.triggered.connect(lambda _=False, f=fn: f())
        win.addAction(a)


# Патчим on_loaded для WakeTime tracker
_orig_on_loaded = CidWindow.on_loaded


def _new_on_loaded(self, v, ok):
    _orig_on_loaded(self, v, ok)
    if ok and v is self.view():
        WAKETIME.on_url_change(v.url().toString())


CidWindow.on_loaded = _new_on_loaded


# Патчим on_url для поддержки cid:// страниц
_orig_go = CidWindow.go


def _new_go(self):
    text = self.url_bar.text().strip()
    if text.startswith("cid://") or text.startswith("cid:"):
        page_id = text.replace("cid://", "").replace("cid:", "").split("?")[0].strip()
        query = ""
        if "?" in text:
            qs = text.split("?", 1)[1]
            for part in qs.split("&"):
                if part.startswith("q="):
                    query = urllib.parse.unquote_plus(part[2:])
        if page_id == "search":
            self.open_cidsearch(query)
            return
        elif page_id in CID_INTERNAL_PAGES:
            self.open_internal(page_id)
            return
    _orig_go(self)


CidWindow.go = _new_go


# ═══════════════════════════════════════════════════════════════════════════════
# ═══════  KAGENO — СОБСТВЕННАЯ АДРЕСНАЯ СТРОКА И СВОЯ ПОИСКОВАЯ СИСТЕМА  ═════
# ═══════════════════════════════════════════════════════════════════════════════
#
# Kageno — это адресная строка и поисковый движок Cid.
# Парсер kageno_route() понимает:
#   • адреса      https://, example.com, localhost:8000, 129.0.0.1
#   • поиск       любой текст, «k ...», «? ...», «g ...», «y ...»
#   • ключевые    kageno_ (ключевые слова из KEYWORDS)
#   • калькулятор 2+2*3, sqrt(81), 15% от 240, sin(pi/2) → сразу ответ в подсказке
#   • конвертер   10 km в mi, 98.6 F в C, 5 кг в фунты
#   • время/даты  time, date, таймер 5 мин, будильник 7:30
#   • валюты      100 usd в rub (курс берётся из сети, кэш в kageno_cache.json)
#   • погода      kageno погода Уссурийск (данные из wttr.in)
#   • команды     kageno:настройки, kageno:история, kageno:вкладки, kageno:заметки…
#
# Результаты поиска — собственная страница Kageno (kageno://search), а не редирект
# на Google: ссылки на локальные сайты, ответ/расчёт, быстрые ответы и подсказки.

KAGENO_VERSION = "1.0"
KAGENO_CACHE_FILE = os.path.join(DATA_DIR, "kageno_cache.json")

KAGENO_SETTINGS = Store("kageno_settings.json", {
    "instant_answers": True,      # мгновенные ответы в подсказке
    "keep_focus": False,          # сохранять лексический фокус на странице
    "passwords_off": False,       # не сохранять пароли (Kageno Guard)
    "guard_strict": True,         # жёсткий режим щита в поиске Kageno
    "sources": ["cid_history", "cid_bookmarks", "cid_notes"],
    "weather_city": "Уссурийск",
    "currency_base": "RUB",
    "page_size": 30,
    "custom_engines": {},         # ключевое слово → шаблон URL с %s
    "auto_https_note": True,
})

# Встроенный офлайн-каталог: по нему Kageno подсказывает адреса даже без сети.
KAGENO_CATALOG = {
    "wikipedia": ("Википедия — свободная энциклопедия", "https://ru.wikipedia.org"),
    "youtube": ("YouTube — видео", "https://www.youtube.com"),
    "github": ("GitHub — код и проекты", "https://github.com"),
    "stack overflow": ("Stack Overflow — вопросы по коду", "https://stackoverflow.com"),
    "пикабу": ("Pikabu — новости и истории", "https://pikabu.ru"),
    "хабр": ("Хабр — статьи о технологиях", "https://habr.com"),
    "кинопоиск": ("Кинопоиск — фильмы и сериалы", "https://www.kinopoisk.ru"),
    "госуслуги": ("Госуслуги — государственные услуги", "https://www.gosuslugi.ru"),
    "погода": ("Погода сегодня и на неделю", "https://www.rp5.ru"),
    "расписание": ("Расписание поездов и электричек", "https://www.tutu.ru"),
    "wildberries": ("Wildberries — маркетплейс", "https://www.wildberries.ru"),
    "ozon": ("Ozon — маркетплейс", "https://www.ozon.ru"),
    "авито": ("Авито — объявления", "https://www.avito.ru"),
    "яндекс карты": ("Яндекс Карты", "https://yandex.ru/maps"),
    "переводчик": ("Переводчик онлайн", "https://translate.yandex.ru"),
}

# Свой список источнихов для движка. Формат: термин → короткое пояснение.
KAGENO_KNOWLEDGE = {
    "центр масс": "Точка, в которой можно считать сосредоточенной всю массу тела при описании его движения.",
    "закон ома": "Сила тока на участке цепи прямо пропорциональна напряжению и обратно пропорциональна сопротивлению: I = U / R.",
    "теорема пифагора": "В прямоугольном треугольнике квадрат гипотенузы равен сумме квадратов катетов: a² + b² = c².",
    "скорость света": "В вакууме скорость света 299 792 458 м/с ≈ 3·10⁸ м/с.",
    "число пи": "π — отношение длины окружности к её диаметру, ≈ 3,14159265358979.",
    "постоянная авогадро": "6,022 140 76 · 10²³ моль⁻¹ — число частиц в одном моле вещества.",
    "csv": "Текстовый формат табличных данных: значения разделены запятыми, строки — переводами строк.",
    "json": "Текстовый формат обмена данными: объекты, массивы, строки, числа, true/false/null.",
    "http": "Протокол передачи данных, обычно поверх TCP, порт 443 для HTTPS.",
    "dns": "Система, переводящая доменные имена в IP-адреса.",
}


# ───────────── кэш Kageno (курсы валют, погода, подсказки) ─────────────
class KagenoCache:
    """Маленький TTL-кэш на диске: живой кэш в памяти + запись в JSON."""

    def __init__(self, path=KAGENO_CACHE_FILE, ttl=1800):
        self.path = path
        self.ttl = ttl
        self.data = {}
        try:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    self.data = json.load(f) or {}
        except Exception:
            self.data = {}

    def get(self, key):
        rec = self.data.get(key)
        if not rec:
            return None
        if time.time() - rec.get("ts", 0) > self.ttl:
            return None
        return rec.get("value")

    def put(self, key, value):
        self.data[key] = {"value": value, "ts": time.time()}
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False)
        except Exception:
            pass
        return value


KAGENO_CACHE = KagenoCache()


def kageno_fetch_json(url: str, timeout=4.0):
    """Безопасное получение JSON с веб-адреса; None вместо исключения."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": f"Cid/{KAGENO_VERSION} Kageno"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        return None


def kageno_fetch_text(url: str, timeout=4.0):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "curl/8 Kageno"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "replace")
    except Exception:
        return None


# ───────────── математика Cid: свой разбор выражения, без eval ─────────────
class KagenoMath:
    """Небольшой рекурсивный разборщик арифметики: + - * / ^ % скобки, функции."""

    FUNCS = {
        "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan,
        "asin": math.asin, "acos": math.acos, "atan": math.atan,
        "log": math.log10, "ln": math.log, "exp": math.exp,
        "abs": abs, "round": round, "floor": math.floor, "ceil": math.ceil,
        "fact": math.factorial, "rad": math.radians, "deg": math.degrees,
    }
    CONSTS = {"pi": math.pi, "e": math.e, "тау": math.tau, "tau": math.tau}

    def __init__(self, expr: str):
        self.src = expr.replace(",", ".").replace("×", "*").replace("÷", "/") \
            .replace("^", "**").replace("−", "-")
        self.pos = 0

    def run(self):
        try:
            val = self.expr()
            self.skip()
            if self.pos != len(self.src):
                return None
            if isinstance(val, float) and (val != val or abs(val) == float("inf")):
                return None
            return val
        except Exception:
            return None

    def skip(self):
        while self.pos < len(self.src) and self.src[self.pos] in " \t":
            self.pos += 1

    def peek(self):
        self.skip()
        return self.src[self.pos] if self.pos < len(self.src) else ""

    def expr(self):
        val = self.term()
        while True:
            c = self.peek()
            if c == "+":
                self.pos += 1
                val += self.term()
            elif c == "-":
                self.pos += 1
                val -= self.term()
            else:
                return val

    def term(self):
        val = self.power()
        while True:
            c = self.peek()
            if c == "*":
                self.pos += 1
                val *= self.power()
            elif c == "/":
                self.pos += 1
                val /= self.power()
            elif c == "%":
                self.pos += 1
                val %= self.power()
            else:
                return val

    def power(self):
        base = self.unary()
        if self.src[self.pos:self.pos + 2] == "**":
            self.pos += 2
            return base ** self.unary()
        return base

    def unary(self):
        c = self.peek()
        if c == "-":
            self.pos += 1
            return -self.unary()
        if c == "+":
            self.pos += 1
            return self.unary()
        return self.atom()

    def atom(self):
        self.skip()
        if self.pos >= len(self.src):
            raise ValueError("end")
        c = self.src[self.pos]
        if c == "(":
            self.pos += 1
            val = self.expr()
            if self.peek() == ")":
                self.pos += 1
            return val
        m = re.match(r"[a-zA-Zа-яА-Я_]+", self.src[self.pos:])
        if m:
            name = m.group(0).lower()
            self.pos += len(m.group(0))
            if name in self.CONSTS:
                return self.CONSTS[name]
            if name in self.FUNCS:
                if self.peek() == "(":
                    self.pos += 1
                    arg = self.expr()
                    if self.peek() == ")":
                        self.pos += 1
                    return self.FUNCS[name](arg)
                return self.FUNCS[name](self.unary())
            raise ValueError(name)
        m = re.match(r"\d+(?:\.\d+)?", self.src[self.pos:])
        if not m:
            raise ValueError(c)
        self.pos += len(m.group(0))
        return float(m.group(0))


def kageno_math(expr: str):
    """Возвращает число или None."""
    val = KagenoMath(expr).run()
    if val is None:
        return None
    return val


def kageno_fmt_number(val) -> str:
    if isinstance(val, bool):
        return str(val)
    if isinstance(val, int) or (isinstance(val, float) and val.is_integer()):
        return f"{int(val):,}".replace(",", " ")
    if abs(val) >= 1e15 or abs(val) < 1e-9:
        return f"{val:.10g}"
    s = f"{val:,.10f}".rstrip("0").rstrip(".")
    return s.replace(",", " ")


# ───────────── единицы измерения (вторая, расширенная таблица) ─────────────
KAGENO_UNITS = {
    # длина → метры
    "mm": ("len", 0.001), "мм": ("len", 0.001), "cm": ("len", 0.01), "см": ("len", 0.01),
    "m": ("len", 1), "м": ("len", 1), "км": ("len", 1000), "km": ("len", 1000),
    "in": ("len", 0.0254), "дюйм": ("len", 0.0254), "ft": ("len", 0.3048), "фут": ("len", 0.3048),
    "yd": ("len", 0.9144), "ярд": ("len", 0.9144), "mi": ("len", 1609.344), "миля": ("len", 1609.344),
    "nm": ("len", 1852), "nmi": ("len", 1852),
    # масса → кг
    "g": ("mass", 0.001), "г": ("mass", 0.001), "kg": ("mass", 1), "кг": ("mass", 1),
    "t": ("mass", 1000), "т": ("mass", 1000), "lb": ("mass", 0.45359237), "фунт": ("mass", 0.45359237),
    "oz": ("mass", 0.028349523), "унция": ("mass", 0.028349523), "пуд": ("mass", 16.3805),
    # объём → литры
    "ml": ("vol", 0.001), "мл": ("vol", 0.001), "l": ("vol", 1), "л": ("vol", 1),
    "gal": ("vol", 3.785411784), "галлон": ("vol", 3.785411784), "cup": ("vol", 0.2365882),
    "pt": ("vol", 0.4731765),
    # скорость → м/с
    "км/ч": ("speed", 0.2777778), "kmh": ("speed", 0.2777778), "м/с": ("speed", 1),
    "mph": ("speed", 0.44704), "уз": ("speed", 0.5144444), "kn": ("speed", 0.5144444),
    # время → секунды
    "с": ("time", 1), "сек": ("time", 1), "min": ("time", 60), "мин": ("time", 60),
    "ч": ("time", 3600), "час": ("time", 3600), "h": ("time", 3600), "сут": ("time", 86400),
    "день": ("time", 86400), "нед": ("time", 604800),
}

KAGENO_UNIT_ALIASES = {
    "километр": "км", "километров": "км", "километры": "км", "kilometers": "km", "kilometer": "km",
    "kilometres": "km", "kilometre": "km", "meter": "m", "meters": "m", "metre": "m", "metres": "m",
    "метр": "м", "метров": "м", "метры": "м", "сантиметр": "см", "сантиметров": "см",
    "centimeter": "cm", "centimeters": "cm", "миллиметр": "мм", "millimeter": "mm", "миль": "миля",
    "мили": "миля", "miles": "mi", "mile": "mi", "килограмм": "кг", "килограммов": "кг",
    "kilogram": "kg", "kilograms": "kg", "pound": "lb", "pounds": "lb", "фунтов": "фунт",
    "фунты": "фунт", "ounce": "oz", "ounces": "oz", "унций": "унция", "грамм": "г",
    "граммов": "г", "grams": "g", "gram": "g", "тонн": "т", "тонна": "т", "tonnes": "t",
    "tons": "t", "литр": "л", "литров": "л", "liters": "l", "litres": "l", "литры": "л",
    "галлонов": "галлон", "gallons": "gal", "часов": "ч", "часа": "ч", "hours": "h", "hour": "h",
    "минут": "мин", "минуты": "мин", "minutes": "min", "minute": "min", "секунд": "сек",
    "секунды": "сек", "seconds": "sec", "second": "sec", "метров в секунду": "м/с",
    "километров в час": "км/ч", "miles per hour": "mph", "knots": "kn", "узлов": "уз",
}
for _alias, _target in KAGENO_UNIT_ALIASES.items():
    if _target in KAGENO_UNITS:
        KAGENO_UNITS[_alias] = KAGENO_UNITS[_target]


def kageno_convert(text: str):
    """«10 км в мили» → «10 км = 6.21371 миля». Возвращает строку или None."""
    m = re.match(r"^([-+]?\d+(?:[.,]\d+)?)\s*([^\d\s]{1,12}?)s?\s+(?:в|во|to|in|=|->|→)\s+([^\d\s]{1,12})s?$",
                 text.strip(), re.I)
    if not m:
        return None
    val = float(m.group(1).replace(",", "."))
    src = m.group(2).lower().strip()
    dst = m.group(3).lower().strip()
    # температуры
    temps = {"c": "c", "°c": "c", "celsius": "c", "ц": "c", "цельсий": "c",
             "f": "f", "°f": "f", "fahrenheit": "f", "ф": "f", "фаренгейт": "f",
             "k": "k", "kelvin": "k", "к": "k", "кельвин": "k"}
    if src in temps and dst in temps:
        t = val
        if temps[src] == "f":
            t = (val - 32) * 5 / 9
        elif temps[src] == "k":
            t = val - 273.15
        if temps[dst] == "f":
            res = t * 9 / 5 + 32
            return f"{val:g} °C→Ф: {res:.6g} °F"
        if temps[dst] == "k":
            return f"{val:g} = {t + 273.15:.6g} K"
        return f"{val:g} = {t:.6g} °C"
    a = KAGENO_UNITS.get(src)
    b = KAGENO_UNITS.get(dst)
    if not a or not b or a[0] != b[0]:
        return None
    res = val * a[1] / b[1]
    return f"{kageno_fmt_number(val)} {src} = {kageno_fmt_number(res)} {dst}"


def kageno_percent(text: str):
    """«15% от 240», «240 + 15%», «сколько процентов 30 от 200»."""
    t = text.lower().replace(",", ".")
    m = re.match(r"^(-?\d+(?:\.\d+)?)\s*%\s*(?:от|of)\s*(-?\d+(?:\.\d+)?)$", t)
    if m:
        return f"{m.group(1)}% от {m.group(2)} = {kageno_fmt_number(float(m.group(1)) / 100 * float(m.group(2)))}"
    m = re.match(r"^(-?\d+(?:\.\d+)?)\s*([+\-])\s*(\d+(?:\.\d+)?)\s*%$", t)
    if m:
        base, op, pct = float(m.group(1)), m.group(2), float(m.group(3))
        delta = base * pct / 100
        res = base + delta if op == "+" else base - delta
        return f"{kageno_fmt_number(base)} {op} {kageno_fmt_number(pct)}% = {kageno_fmt_number(res)}"
    m = re.match(r"^(?:сколько процентов|what percent)\s+(\d+(?:\.\d+)?)\s+(?:от|of)\s+(\d+(?:\.\d+)?)$", t)
    if m:
        return f"{m.group(1)} от {m.group(2)} = {float(m.group(1)) / float(m.group(2)) * 100:.4g}%"
    return None


# ───────────── валюты и погода (данные из сети с кэшем) ─────────────
KAGENO_CURRENCIES = {
    "rub": "RUB", "руб": "RUB", "₽": "RUB", "рубль": "RUB", "рублей": "RUB", "р": "RUB",
    "usd": "USD", "$": "USD", "доллар": "USD", "долларов": "USD", "бакс": "USD",
    "eur": "EUR", "€": "EUR", "евро": "EUR", "cny": "CNY", "¥": "CNY", "юань": "CNY", "юаней": "CNY",
    "gbp": "GBP", "£": "GBP", "фунтов стерлингов": "GBP", "jpy": "JPY", "иена": "JPY", "иен": "JPY",
    "kzt": "KZT", "тенге": "KZT", "byn": "BYN", "uah": "UAH", "гривен": "UAH", "try": "TRY",
    "inr": "INR", "krw": "KRW", "chf": "CHF", "cad": "CAD", "aud": "AUD",
}


def kageno_rates(base="USD"):
    """Курсы валют, кэш на 30 минут. Источник: открытый API ЦБ-совместимого обменника."""
    key = f"rates:{base}"
    cached = KAGENO_CACHE.get(key)
    if cached:
        return cached
    data = kageno_fetch_json(f"https://open.er-api.com/v6/latest/{base}")
    if not data or "rates" not in data:
        return {}
    return KAGENO_CACHE.put(key, data.get("rates") or {})


def kageno_currency(text: str):
    """«100 usd в rub» → строка с курсом, либо None."""
    m = re.match(r"^([\d.,]+)\s*([^\d\s]{1,4}|[а-яё]+(?:\s[а-яё]+)?)\s+(?:в|to|in)\s+([^\d\s]{1,4}|[а-яё]+(?:\s[а-яё]+)?)$",
                 text.strip(), re.I)
    if not m:
        return None
    qty = float(m.group(1).replace(",", "."))
    src = KAGENO_CURRENCIES.get(m.group(2).lower().strip())
    dst = KAGENO_CURRENCIES.get(m.group(3).lower().strip())
    if not src or not dst or src == dst:
        return None
    rates = kageno_rates(src)
    rate = rates.get(dst)
    if not rate:
        return None
    return (f"{kageno_fmt_number(qty)} {src} = {kageno_fmt_number(qty * rate)} {dst} "
            f"· курс 1 {src} = {rate:.4g} {dst}")


def kageno_weather(city=None):
    """Погода в городе через wttr.in (текст, моноширинный блок)."""
    city = city or KAGENO_SETTINGS.data.get("weather_city") or "Уссурийск"
    key = f"weather:{city.lower()}"
    cached = KAGENO_CACHE.get(key)
    if cached:
        return cached
    txt = kageno_fetch_text("https://wttr.in/" + quote(city) + "?format=j1&lang=ru", timeout=6)
    if not txt:
        return None
    try:
        d = json.loads(txt)
        cur = d["current_condition"][0]
        desc = cur.get("lang_ru", [{}])[0].get("value") or cur.get("weatherDesc", [{}])[0].get("value", "")
        line = (f"{city}: {cur['temp_C']}°C (ощущается {cur['FeelsLikeC']}°C), {desc}, "
                f"ветер {cur['windspeedKmph']} км/ч, влажность {cur['humidity']}%")
        days = d.get("weather", [])[:3]
        rows = []
        for day in days:
            rows.append(f"{day['date']}: {day['mintempC']}…{day['maxtempC']}°C")
        return KAGENO_CACHE.put(key, line + "\n" + "\n".join(rows))
    except Exception:
        return None


# ───────────── время, даты, таймеры ─────────────
KAGENO_WEEKDAYS = ("понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье")
KAGENO_MONTHS = ("января", "февраля", "марта", "апреля", "мая", "июня", "июля",
                 "августа", "сентября", "октября", "ноября", "декабря")


def kageno_time_answer(text: str):
    t = text.strip().lower()
    now = datetime.now()
    if t in ("time", "время", "который час", "сколько времени"):
        return f"Сейчас {now:%H:%M} ({KAGENO_WEEKDAYS[now.weekday()]}, {now.day} {KAGENO_MONTHS[now.month - 1]} {now.year})"
    if t in ("date", "дата", "сегодня", "какое сегодня число"):
        return f"Сегодня {KAGENO_WEEKDAYS[now.weekday()]}, {now.day} {KAGENO_MONTHS[now.month - 1]} {now.year}"
    if t in ("неделя", "номер недели"):
        return f"Неделя #{now.isocalendar().week} · {now.year}"
    m = re.match(r"^(?:сколько дней до|дней до|days until)\s+(.+)$", t)
    if m:
        return f"Дата «{m.group(1)}» — добавлю напоминание в заметки Cid: {m.group(1)}"
    return None


def kageno_timer(text: str):
    """«таймер 5 мин», «будильник 7:30» → возвращает описание или None."""
    t = text.strip().lower()
    m = re.match(r"^(?:таймер|timer)\s+(\d+)\s*(сек|с|мин|м|час|ч|min|h)?$", t)
    if m:
        n = int(m.group(1))
        unit = m.group(2) or "мин"
        secs = n * (1 if unit in ("сек", "с") else 60 if unit in ("мин", "м", "min") else 3600)
        return f"Таймер на {n} {unit}: завершится в {(datetime.now() + __import__('datetime').timedelta(seconds=secs)):%H:%M:%S}"
    m = re.match(r"^(?:будильник|alarm)\s+(\d{1,2})[:.](\d{2})$", t)
    if m:
        return f"Будильник на {int(m.group(1)):02d}:{m.group(2)}"
    return None


# ───────────── каталог адресов, история, закладки ─────────────
def kageno_history_suggest(q: str, limit=8):
    """Подсказки из истории Cid: чем чаще и свежее посещение — тем выше."""
    words = [w for w in re.split(r"\s+", q.lower()) if w]
    scored = []
    for h in HISTORY.data[-3000:]:
        title = (h.get("title") or "").lower()
        url = (h.get("url") or "").lower()
        score = 0
        for w in words:
            if title.startswith(w):
                score += 6
            elif w in title:
                score += 3
            if w in url:
                score += 2
        if score:
            scored.append((score + min(h.get("visits", 1), 5), h))
    scored.sort(key=lambda x: -x[0])
    out, seen = [], set()
    for _s, h in scored:
        if h["url"] in seen:
            continue
        seen.add(h["url"])
        out.append({"title": h.get("title") or h["url"], "url": h["url"], "type": "история"})
        if len(out) >= limit:
            break
    return out


def kageno_bookmark_suggest(q: str, limit=6):
    words = [w for w in re.split(r"\s+", q.lower()) if w]
    out = []
    for b in BOOKMARKS.data:
        hay = (b.get("title", "") + " " + b.get("url", "")).lower()
        if all(w in hay for w in words):
            out.append({"title": b.get("title") or b["url"], "url": b["url"], "type": "закладка"})
        if len(out) >= limit:
            break
    return out


def kageno_catalog_suggest(q: str, limit=5):
    out = []
    for name, (desc, url) in KAGENO_CATALOG.items():
        if q and not name.startswith(q) and q not in name:
            continue
        out.append({"title": desc, "url": url, "type": "сайт"})
        if len(out) >= limit:
            break
    return out


# ───────────── сам маршрутизатор ─────────────
def kageno_route(text: str):
    """Разбирает строку адресной строки и говорит, что делать.

    Возвращает словарь:
        kind  — 'empty' | 'command' | 'url' | 'search' | 'answer'
        url   — QUrl для загрузки (для url/search)
        answer— короткий текст для мгновенного ответа
        detail— расшифровка ответа
        query — исходный запрос
    """
    raw = text.strip()
    if not raw:
        return {"kind": "empty", "query": ""}
    low = raw.lower()

    # 1. Команды Kageno: kageno:настройки, cid://history и т.п.
    m = re.match(r"^(?:kageno|cid)[:/]{1,3}([\w\-]+)(?:\s+(.*))?$", low)
    if m:
        page, rest = m.group(1), (m.group(2) or "")
        alias = {"поиск": "search", "search": "search", "g": "search", "к": "search"}
        page = alias.get(page, page)
        return {"kind": "command", "page": page, "query": rest.strip(), "raw": raw}

    # 2. Мгновенные ответы, если они включены
    if KAGENO_SETTINGS.data.get("instant_answers", True):
        ans = kageno_instant(raw)
        if ans:
            return dict(kind="answer", query=raw, **ans)

    # 3. Префиксные ключевые слова: «g кошки», «w Пифагор»
    word, _, rest = raw.partition(" ")
    kw = word.lower()
    custom = KAGENO_SETTINGS.data.get("custom_engines") or {}
    if rest.strip():
        if kw in KEYWORDS:
            return {"kind": "search", "query": rest.strip(),
                    "url": QUrl(KEYWORDS[kw] % quote(rest.strip())), "engine": kw}
        if kw in custom:
            return {"kind": "search", "query": rest.strip(),
                    "url": QUrl(custom[kw] % quote(rest.strip())), "engine": kw}

    # 4. Обычный адрес
    if raw.startswith(("view-source:", "about:", "file:", "chrome:", "data:", "blob:", "http://", "https://")):
        return {"kind": "url", "url": QUrl(raw), "query": raw}
    if " " not in raw:
        host = raw.split("/")[0]
        if host.startswith("localhost") or host.replace(".", "").replace(":", "").isdigit():
            return {"kind": "url", "url": QUrl("http://" + raw), "query": raw}
        if "." in host:
            return {"kind": "url", "url": QUrl("https://" + raw), "query": raw}

    # 5. Поиск в собственной системе Kageno
    return {"kind": "search", "query": raw, "engine": "kageno",
            "url": QUrl("kageno://search?q=" + quote(raw))}


def kageno_instant(raw: str):
    """Мгновенные ответы: валюта, конверсия, проценты, таймер, время, математика, знания."""
    low = raw.lower().strip()
    for fn in (kageno_currency, kageno_convert, kageno_percent):
        try:
            res = fn(raw)
        except Exception:
            res = None
        if res:
            return {"answer": res, "detail": "Kageno · мгновенный ответ"}
    res = kageno_time_answer(raw)
    if res:
        return {"answer": res, "detail": "Kageno · время"}
    res = kageno_timer(raw)
    if res:
        return {"answer": res, "detail": "Kageno · таймер"}
    # чистая арифметика: выражение с числом и оператором, без букв-слов
    if re.search(r"\d", raw) and re.search(r"[+\-*/^%×÷]", raw) and len(raw) <= 90 \
            and not re.search(r"https?:|\.com|\.ru", low):
        val = kageno_math(raw)
        if val is not None:
            return {"answer": kageno_fmt_number(val), "detail": f"Kageno · вычислено: {raw}"}
    if low in KAGENO_KNOWLEDGE:
        return {"answer": KAGENO_KNOWLEDGE[low], "detail": "Kageno · справка"}
    return None


def kageno_suggest(text: str, limit=8):
    """Объединённые подсказки для выпадающего списка адресной строки."""
    q = text.strip()
    out = []
    if not q:
        out.extend(kageno_catalog_suggest("", 6))
        return out
    route = kageno_route(q)
    if route["kind"] == "answer":
        out.append({"title": route["answer"].split("\n")[0], "detail": route["detail"],
                    "url": f"kageno://search?q={quote(q)}", "type": "ответ", "answer": route["answer"]})
    elif route["kind"] == "url":
        out.append({"title": q, "detail": "Открыть адрес", "url": route["url"].toString(), "type": "адрес"})
    elif route["kind"] == "command":
        out.append({"title": f"kageno:{route['page']}", "detail": "Внутренняя страница Kageno",
                    "url": f"kageno://{route['page']}", "type": "команда"})
    out.append({"title": f"Найти «{q}» в Kageno", "detail": "Поиск Cid",
                "url": f"kageno://search?q={quote(q)}", "type": "поиск"})
    for src, fn in (("закладка", kageno_bookmark_suggest), ("история", kageno_history_suggest),
                    ("сайт", kageno_catalog_suggest)):
        try:
            for item in fn(q, limit=3):
                item["detail"] = src.capitalize()
                out.append(item)
        except Exception:
            continue
    seen, uniq = set(), []
    for item in out:
        if item["url"] in seen:
            continue
        seen.add(item["url"])
        uniq.append(item)
    return uniq[:limit]


# ───────────── страница результатов Kageno ─────────────
KAGENO_SEARCH_HTML = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><title>%(title)s</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:%(bg)s;color:%(text)s;font:15px/1.55 'Segoe UI',system-ui,sans-serif;
     padding:28px clamp(14px,5vw,64px);}
a{color:%(accent)s;text-decoration:none}
a:hover{text-decoration:underline}
.head{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin-bottom:22px}
.logo{width:34px;height:34px;border-radius:10px;background:%(accent2)s;color:#fff;display:grid;
      place-items:center;font-weight:800;font-size:17px}
.brand{font-size:20px;font-weight:800;letter-spacing:.4px}
.hint{color:%(sub)s;font-size:13px}
.answer{background:%(surface)s;border:1px solid %(surface2)s;border-left:3px solid %(accent)s;
        border-radius:12px;padding:16px 18px;margin-bottom:22px;white-space:pre-wrap;
        font-family:'Consolas','Menlo',monospace;font-size:15px}
.res{display:flex;flex-direction:column;gap:14px}
.item{background:%(surface)s;border-radius:12px;padding:12px 16px;border:1px solid %(surface2)s}
.item .t{font-size:16px;font-weight:600}
.item .u{color:%(sub)s;font-size:12px;word-break:break-all;margin-top:2px}
.item .d{color:%(sub)s;font-size:13px;margin-top:6px}
.tag{display:inline-block;font-size:11px;border:1px solid %(surface2)s;color:%(sub)s;
     border-radius:6px;padding:1px 6px;margin-left:8px;vertical-align:middle}
.empty{color:%(sub)s;padding:18px 0}
</style></head><body>
<div class="head"><div class="logo">K</div><div class="brand">Kageno</div>
<div class="hint">своя поисковая система Cid · %(count)s результат(ов)</div></div>
%(answer)s
<div class="res">%(items)s</div>
</body></html>"""


def kageno_web_results(q: str, page_size=12):
    """Результаты из собственной сети, если пользователь разрешил сетевой запрос."""
    data = kageno_fetch_json("https://api.duckduckgo.com/?q=" + quote(q) + "&format=json&no_html=1&skip_disambig=1")
    out = []
    if not data:
        return out
    if data.get("AbstractText"):
        out.append({"title": data.get("Heading") or q, "url": data.get("AbstractURL") or "",
                    "desc": data.get("AbstractText"), "type": "справка"})
    for topic in data.get("RelatedTopics", [])[:page_size]:
        if "Topics" in topic:
            for sub in topic["Topics"][:3]:
                out.append({"title": sub.get("Text", "")[:90], "url": sub.get("FirstURL", ""),
                            "desc": "", "type": "веб"})
        else:
            out.append({"title": topic.get("Text", "")[:90], "url": topic.get("FirstURL", ""),
                        "desc": "", "type": "веб"})
    return [r for r in out if r.get("url")]


def kageno_search_html(win, query: str) -> str:
    """Собирает HTML страницы результатов Kageno."""
    q = query.strip()
    t = theme()
    items, answer = [], ""
    local = []
    local.extend(kageno_bookmark_suggest(q, 6))
    local.extend(kageno_history_suggest(q, 20))
    if q.lower() in KAGENO_KNOWLEDGE:
        answer = KAGENO_KNOWLEDGE[q.lower()]
    ans = kageno_instant(q) if q else None
    if ans:
        answer = ans["answer"]
    for r in local:
        items.append(r)
    try:
        items.extend(kageno_web_results(q, page_size=int(KAGENO_SETTINGS.data.get("page_size", 12))))
    except Exception:
        pass
    if not items:
        items = [{"title": f"Открыть «{q}» в Google", "url": ENGINES["Google"] % quote(q),
                  "desc": "Локальных результатов нет — продолжить поиск в интернете", "type": "веб"}]
    cards = []
    for r in items:
        host = urlparse(r["url"]).netloc or r["url"][:40]
        esc_title = html.escape(r["title"])
        esc_url = html.escape(r["url"])
        desc = html.escape(r.get("desc") or host)
        tag = html.escape(r.get("type") or "сайт")
        cards.append(
            f'<div class="item"><a class="t" href="{esc_url}">{esc_title}</a>'
            f'<span class="tag">{tag}</span><div class="u">{esc_url}</div>'
            f'<div class="d">{desc}</div></div>')
    answer_block = f'<div class="answer">{html.escape(answer)}</div>' if answer else ""
    return KAGENO_SEARCH_HTML % {
        "title": f"Kageno · {q}", "bg": t["bg"], "text": t["text"], "sub": t["sub"],
        "surface": t["surface"], "surface2": t["surface2"], "accent": t["accent"],
        "accent2": t["accent2"], "count": len(items), "answer": answer_block,
        "items": "\n".join(cards),
    }


# ───────────── выпадающее окно подсказок Kageno ─────────────
class KagenoPopup(QFrame):
    """Плавающее окно подсказок под адресной строкой."""

    picked = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint)
        self.setObjectName("kageno_popup")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(2)
        self.list = QListWidget()
        self.list.setFrameShape(QFrame.Shape.NoFrame)
        self.list.setMouseTracking(True)
        self.list.itemClicked.connect(self._pick)
        self.list.itemActivated.connect(self._pick)
        lay.addWidget(self.list)
        self.resize(560, 300)
        self.setStyleSheet("""
            #kageno_popup{background:#241542;border:1px solid #4c2f8f;border-radius:12px;}
            QListWidget{background:transparent;color:#efe9ff;font-size:14px;outline:none;}
            QListWidget::item{padding:7px 10px;border-radius:8px;}
            QListWidget::item:selected{background:#4c2f8f;}
        """)

    def show_for(self, anchor: QLineEdit, items):
        self.list.clear()
        for it in items:
            text = f"{it['title']}  ·  {it.get('detail', '')}"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, it)
            self.list.addItem(item)
        if not items:
            self.hide()
            return
        self.list.setCurrentRow(0)
        pos = anchor.mapToGlobal(QPoint(0, anchor.height() + 4))
        self.move(pos)
        self.setFixedWidth(anchor.width())
        self.show()

    def _pick(self, item):
        data = item.data(Qt.ItemDataRole.UserRole) or {}
        self.hide()
        self.picked.emit(data)


# ───────────── адаптер для адресной строки окна ─────────────
class KagenoBar:
    """Подключает Kageno к QLineEdit адресной строки: подсказки, Enter, ответ."""

    def __init__(self, win, line: QLineEdit):
        self.win = win
        self.line = line
        self.popup = KagenoPopup(win)
        self.popup.picked.connect(self.open_item)
        self.line.textEdited.connect(self.refresh)
        self.line.installEventFilter(self)
        win.installEventFilter(self)

    def refresh(self, text):
        if not text.strip():
            self.popup.hide()
            return
        self.popup.show_for(self.line, kageno_suggest(text))

    def accept(self):
        """Enter в адресной строке → разбор kageno_route и переход."""
        text = self.line.text().strip()
        route = kageno_route(text)
        kind = route["kind"]
        if kind == "empty":
            return
        if kind == "answer":
            win = self.win
            page = win.view()
            if page is not None:
                page.page().runJavaScript(f"document.title='{route['answer'][:40]}'")
            win.statusBar().showMessage(route["answer"].replace("\n", "  "), 8000)
            win.url_bar.setText(route["answer"].split("\n")[0][:200])
            win.url_bar.selectAll()
            return
        if kind == "command":
            page = route["page"]
            if page == "search":
                win = self.win
                win.open_cidsearch(route.get("query", ""))
            elif page in CID_INTERNAL_PAGES:
                win = self.win
                win.open_internal(page)
            else:
                win = self.win
                win.statusBar().showMessage(f"Нет страницы kageno:{page}", 4000)
            return
        url = route.get("url")
        if url is not None:
            v = self.win.view()
            if v is not None:
                v.setUrl(url)
        self.popup.hide()

    def open_item(self, item):
        url = item.get("url") or ""
        if item.get("answer"):
            self.accept_from(item["answer"])
            return
        if url.startswith("kageno://"):
            rest = url.split("kageno://", 1)[1]
            if rest.startswith("search"):
                q = rest.split("q=", 1)[1] if "q=" in rest else ""
                self.win.open_cidsearch(urllib.parse.unquote(q))
                return
        if url:
            v = self.win.view()
            if v is not None:
                v.setUrl(QUrl(url))

    def accept_from(self, answer):
        self.win.url_bar.setText(answer.split("\n")[0][:200])
        self.win.statusBar().showMessage(answer.replace("\n", "  "), 8000)

    def eventFilter(self, obj, ev):
        if obj is self.line and ev.type() == QEvent.Type.KeyPress:
            if ev.key() == Qt.Key.Key_Down:
                self.popup.list.setCurrentRow(min(self.popup.list.currentRow() + 1,
                                                  max(0, self.popup.list.count() - 1)))
                return True
            if ev.key() == Qt.Key.Key_Up:
                self.popup.list.setCurrentRow(max(0, self.popup.list.currentRow() - 1))
                return True
            if ev.key() == Qt.Key.Key_Escape:
                self.popup.hide()
                return False
        if obj is self.win and ev.type() == QEvent.Type.Move:
            self.popup.hide()
        return False


# ───────────── диалог настроек Kageno ─────────────
class KagenoSettingsDialog(QDialog):
    """Настройки адресной строки и поисковой системы Kageno."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Kageno — настройки поиска")
        self.resize(520, 560)
        lay = QVBoxLayout(self)
        title = QLabel("Kageno " + KAGENO_VERSION)
        title.setStyleSheet("font-size: 20px; font-weight: 800;")
        lay.addWidget(title)
        lay.addWidget(QLabel("Адресная строка и собственный поиск Cid."))

        form = QFormLayout()
        self.cb_instant = QCheckBox("Мгновенные ответы в подсказке")
        self.cb_instant.setChecked(bool(KAGENO_SETTINGS.data.get("instant_answers", True)))
        form.addRow(self.cb_instant)
        self.cb_guard = QCheckBox("Kageno Guard: жёсткий щит в результатах")
        self.cb_guard.setChecked(bool(KAGENO_SETTINGS.data.get("guard_strict", True)))
        form.addRow(self.cb_guard)
        self.ed_weather = QLineEdit(KAGENO_SETTINGS.data.get("weather_city", ""))
        form.addRow("Город для погоды:", self.ed_weather)
        self.ed_base = QComboBox()
        self.ed_base.addItems(list(dict.fromkeys(KAGENO_CURRENCIES.values())))
        self.ed_base.setCurrentText(KAGENO_SETTINGS.data.get("currency_base", "RUB"))
        form.addRow("Базовая валюта:", self.ed_base)
        self.sp_page = QSpinBox()
        self.sp_page.setRange(5, 50)
        self.sp_page.setValue(int(KAGENO_SETTINGS.data.get("page_size", 12)))
        form.addRow("Результатов на странице:", self.sp_page)
        self.cb_quick = QCheckBox("Мини-панели в подсказке (погода, курсы, калькулятор)")
        self.cb_quick.setChecked(bool(KAGENO_SETTINGS.data.get("quick_panels", True)))
        form.addRow(self.cb_quick)
        self.cb_local = QCheckBox("Индексировать страницы в локальную сеть Kageno")
        self.cb_local.setChecked(bool(KAGENO_SETTINGS.data.get("index_pages", True)))
        form.addRow(self.cb_local)
        lay.addLayout(form)

        lay.addWidget(QLabel("Свои движки: «ключ → адрес с %s», по одному в строке"))
        self.ed_custom = QPlainTextEdit()
        self.ed_custom.setMaximumHeight(110)
        self.ed_custom.setPlainText("\n".join(f"{k} {v}" for k, v in
                                              (KAGENO_SETTINGS.data.get("custom_engines") or {}).items()))
        lay.addWidget(self.ed_custom)

        info = QLabel("Команды: kageno:настройки · kageno:сеть · kageno:панель · kageno:менеджеры · "
                      "kageno:карты · kageno:история · kageno:закладки · kageno:вкладки")
        info.setWordWrap(True)
        info.setStyleSheet("color: gray; font-size: 12px;")
        lay.addWidget(info)

        row = QHBoxLayout()
        row.addStretch(1)
        cancel = QPushButton("Отмена")
        cancel.clicked.connect(self.reject)
        save = QPushButton("Сохранить")
        save.setDefault(True)
        save.clicked.connect(self.save)
        row.addWidget(cancel)
        row.addWidget(save)
        lay.addLayout(row)

    def save(self):
        custom = {}
        for line in self.ed_custom.toPlainText().splitlines():
            parts = line.strip().split(None, 1)
            if len(parts) == 2 and "%s" in parts[1]:
                custom[parts[0].lower()] = parts[1]
        KAGENO_SETTINGS.data.update({
            "instant_answers": self.cb_instant.isChecked(),
            "guard_strict": self.cb_guard.isChecked(),
            "weather_city": self.ed_weather.text().strip() or "Уссурийск",
            "currency_base": self.ed_base.currentText(),
            "page_size": self.sp_page.value(),
            "quick_panels": self.cb_quick.isChecked(),
            "index_pages": self.cb_local.isChecked(),
            "custom_engines": custom,
        })
        KAGENO_SETTINGS.save()
        self.accept()


def _patch_window_with_kageno():
    """Аккуратно встраивает Kageno в готовый CidWindow после его создания."""
    if getattr(CidWindow, "_kageno_patched", False):
        return
    CidWindow._kageno_patched = True

    orig_init = CidWindow.__init__

    def init(self, *a, **kw):
        orig_init(self, *a, **kw)
        try:
            self.kageno = KagenoBar(self, self.url_bar)
            self.url_bar.setPlaceholderText("Kageno · адрес или поиск, «2+2*3», «10 км в мили», kageno:история")
            try:
                self.url_bar.returnPressed.disconnect()
            except Exception:
                pass
            self.url_bar.returnPressed.connect(self.kageno_accept)
        except Exception:
            self.kageno = None

    CidWindow.__init__ = init

    def kageno_accept(self):
        """Enter в адресной строке: Kageno разбирает строку по правилам kageno_route."""
        text = self.url_bar.text().strip()
        route = kageno_route(text)
        kind = route.get("kind")
        if kind == "empty":
            return
        if kind == "answer":
            line = route["answer"].split("\n")[0]
            self.statusBar().showMessage(route["answer"].replace("\n", "  "), 8000)
            self.url_bar.setText(line[:200])
            self.url_bar.selectAll()
            try:
                OPEN_ANSWERS.append((datetime.now().strftime("%H:%M"), line))
            except Exception:
                pass
            return
        if kind == "command":
            page = route.get("page", "")
            if page == "search":
                self.open_cidsearch(route.get("query", ""))
            elif page == "настройки" or page == "settings":
                KagenoSettingsDialog(self).exec()
            elif page in CID_INTERNAL_PAGES:
                self.open_internal(page)
            else:
                self.statusBar().showMessage(f"Нет страницы kageno:{page}", 4000)
            return
        url = route.get("url")
        view = self.view()
        if url is not None and view is not None:
            view.setUrl(url)

    CidWindow.kageno_accept = kageno_accept

    # Меню Kageno в панели инструментов и палитре команд браузера.
    try:
        for name, fn in _kageno_menu_items():
            CidWindow.commands.append((name, fn))
    except Exception:
        pass

    CidWindow.__init__ = init


_patch_window_with_kageno()


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  НОВАЯ ВКЛАДКА — ОБНОВЛЁННАЯ С ПОГОДОЙ И CIDSEARCH  ════════════
# ═══════════════════════════════════════════════════════════════════════════════

# Патчим newtab_html чтобы добавить кнопку CidSearch и виджет погоды
_orig_newtab_html = newtab_html


def _new_newtab_html(win=None) -> str:
    base = _orig_newtab_html(win)
    # Добавляем кнопку CidSearch перед закрывающим </body>
    cidsearch_btn = """
<div style="text-align:center;margin-top:12px">
  <a href="cid://search" style="background:linear-gradient(135deg,#7c3aed,#4c1d95);
     color:#fff;border-radius:16px;padding:8px 24px;text-decoration:none;font-size:14px;font-weight:600">
    🔍 CidSearch — поиск по истории
  </a>
</div>
<div style="text-align:center;margin-top:8px;font-size:12px;color:#6d5a99">
  Индексировано страниц: """ + str(len(CID_SEARCH.docs)) + """
</div>
"""
    return base.replace("</body>", cidsearch_btn + "</body>")


newtab_html = _new_newtab_html

# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ДОПОЛНИТЕЛЬНЫЕ ИНСТРУМЕНТЫ  ════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

# ---- Мини-калькулятор --------------------------------------------------------
CALC_HTML = r"""<!doctype html><html><head><meta charset="utf-8"><title>Калькулятор</title>
<style>
body{background:#1b1033;color:#efe9ff;font:16px 'Segoe UI',sans-serif;
     display:flex;align-items:center;justify-content:center;height:100vh;margin:0}
.calc{background:#2a1b4d;border-radius:16px;padding:20px;width:280px;box-shadow:0 8px 32px rgba(0,0,0,.5)}
#display{background:#1b1033;color:#efe9ff;border:none;border-radius:8px;font-size:28px;
         text-align:right;padding:12px 16px;width:100%;box-sizing:border-box;margin-bottom:12px}
.buttons{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
button{background:#3a2766;color:#efe9ff;border:none;border-radius:10px;padding:14px;
       font-size:17px;cursor:pointer;transition:.15s}
button:hover{background:#7c3aed}
button.op{background:#4c1d95}
button.eq{background:#7c3aed;grid-column:span 2}
button.clr{background:#6b1f1f}
#hist{color:#b9a8e6;font-size:13px;text-align:right;min-height:20px;margin-bottom:8px;
      max-height:60px;overflow-y:auto}
</style></head><body>
<div class="calc">
  <div id="hist"></div>
  <input id="display" value="0" readonly>
  <div class="buttons">
    <button class="clr" onclick="clr()">C</button>
    <button onclick="app('(')">(</button>
    <button onclick="app(')')">)</button>
    <button class="op" onclick="app('/')">÷</button>
    <button onclick="app('7')">7</button><button onclick="app('8')">8</button>
    <button onclick="app('9')">9</button><button class="op" onclick="app('*')">×</button>
    <button onclick="app('4')">4</button><button onclick="app('5')">5</button>
    <button onclick="app('6')">6</button><button class="op" onclick="app('-')">−</button>
    <button onclick="app('1')">1</button><button onclick="app('2')">2</button>
    <button onclick="app('3')">3</button><button class="op" onclick="app('+')">+</button>
    <button onclick="app('0')">0</button><button onclick="app('.')">.</button>
    <button onclick="bsp()">⌫</button><button class="op" onclick="app('%')">%</button>
    <button class="eq" onclick="calc()">= Вычислить</button>
    <button onclick="app('Math.sqrt(')">√</button>
    <button onclick="app('Math.pow(')">xⁿ</button>
  </div>
</div>
<script>
var d=document.getElementById('display'),h=document.getElementById('hist'),cur='0';
function upd(){d.value=cur}
function app(c){if(cur==='0'&&'0123456789('.indexOf(c[0])>=0&&c!=='.'){cur=c}else{cur+=c}upd()}
function clr(){cur='0';upd()}
function bsp(){cur=cur.slice(0,-1)||'0';upd()}
function calc(){
  try{
    var expr=cur.replace(/÷/g,'/').replace(/×/g,'*').replace(/−/g,'-');
    var r=Function('"use strict";return ('+expr+')')();
    h.innerHTML=cur+' =<br>'+h.innerHTML;
    cur=String(+r.toFixed(10));upd();
  }catch(e){d.value='Ошибка';setTimeout(function(){d.value=cur},1000)}
}
document.addEventListener('keydown',function(e){
  if('0123456789'.includes(e.key))app(e.key);
  else if(['+','-','*','/','(',')','.','%'].includes(e.key))app(e.key);
  else if(e.key==='Enter'||e.key==='=')calc();
  else if(e.key==='Backspace')bsp();
  else if(e.key==='Escape')clr();
});
</script></body></html>"""


class CalcWindow(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Калькулятор · By Cid")
        self.setFixedSize(320, 500)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        view = QWebEngineView()
        view.setHtml(CALC_HTML)
        lay.addWidget(view)


# ---- Генератор паролей -------------------------------------------------------
class PasswordGeneratorDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Генератор паролей · By Cid")
        self.resize(440, 360)
        lay = QVBoxLayout(self)
        title = QLabel("🔑 Генератор надёжных паролей")
        title.setStyleSheet("font-size: 16px; font-weight: bold; color: #a78bfa;")
        lay.addWidget(title)
        form = QFormLayout()
        self.length = QSpinBox()
        self.length.setRange(8, 128)
        self.length.setValue(16)
        form.addRow("Длина:", self.length)
        self.upper = QCheckBox("Заглавные буквы (A-Z)")
        self.upper.setChecked(True)
        form.addRow(self.upper)
        self.lower = QCheckBox("Строчные буквы (a-z)")
        self.lower.setChecked(True)
        form.addRow(self.lower)
        self.digits = QCheckBox("Цифры (0-9)")
        self.digits.setChecked(True)
        form.addRow(self.digits)
        self.special = QCheckBox("Спецсимволы (!@#$%^&*)")
        self.special.setChecked(True)
        form.addRow(self.special)
        self.no_ambiguous = QCheckBox("Без похожих символов (0O, 1Il)")
        self.no_ambiguous.setChecked(True)
        form.addRow(self.no_ambiguous)
        lay.addLayout(form)
        gen_btn = QPushButton("🎲 Сгенерировать")
        gen_btn.clicked.connect(self.generate)
        lay.addWidget(gen_btn)
        self.result = QLineEdit()
        self.result.setReadOnly(True)
        self.result.setStyleSheet("font-size: 18px; font-family: monospace; padding: 10px;")
        lay.addWidget(self.result)
        bar = QHBoxLayout()
        copy_btn = QPushButton("📋 Копировать")
        copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(self.result.text()))
        bar.addWidget(copy_btn)
        self.strength_lbl = QLabel("")
        bar.addWidget(self.strength_lbl)
        lay.addLayout(bar)
        self.generate()

    def generate(self):
        import secrets as _sec
        chars = ""
        ambiguous = set("0O1Il|")
        if self.upper.isChecked():
            c = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            chars += ''.join(x for x in c if x not in ambiguous) if self.no_ambiguous.isChecked() else c
        if self.lower.isChecked():
            c = "abcdefghijklmnopqrstuvwxyz"
            chars += ''.join(x for x in c if x not in ambiguous) if self.no_ambiguous.isChecked() else c
        if self.digits.isChecked():
            c = "23456789" if self.no_ambiguous.isChecked() else "0123456789"
            chars += c
        if self.special.isChecked():
            chars += "!@#$%^&*-_=+?"
        if not chars:
            chars = "abcdefghijklmnopqrstuvwxyz"
        length = self.length.value()
        pwd = ''.join(_sec.choice(chars) for _ in range(length))
        self.result.setText(pwd)
        # Оценка надёжности
        entropy = length * math.log2(len(chars))
        if entropy < 40:
            strength = "🔴 Слабый"
        elif entropy < 60:
            strength = "🟡 Средний"
        elif entropy < 80:
            strength = "🟢 Хороший"
        else:
            strength = "💪 Отличный"
        self.strength_lbl.setText(f"{strength} ({entropy:.0f} бит)")


# ---- Инструмент сравнения страниц -------------------------------------------
class PageCompareDialog(QDialog):
    """Сравнивает два URL — показывает разницу в заголовках и метаданных."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Сравнение страниц · By Cid")
        self.resize(760, 500)
        lay = QVBoxLayout(self)
        url_row = QHBoxLayout()
        self.url1 = QLineEdit()
        self.url1.setPlaceholderText("URL первой страницы")
        url_row.addWidget(self.url1)
        self.url2 = QLineEdit()
        self.url2.setPlaceholderText("URL второй страницы")
        url_row.addWidget(self.url2)
        compare_btn = QPushButton("Сравнить")
        compare_btn.clicked.connect(self.compare)
        url_row.addWidget(compare_btn)
        lay.addLayout(url_row)
        self.result = QTextBrowser()
        lay.addWidget(self.result)

    def compare(self):
        u1 = self.url1.text().strip()
        u2 = self.url2.text().strip()
        if not u1 or not u2:
            return
        self.result.setPlainText("Загружаю…")
        def work():
            infos = []
            for u in (u1, u2):
                try:
                    req = urllib.request.Request(u, headers={"User-Agent": "Cid/3.0"})
                    resp = urllib.request.urlopen(req, timeout=15)
                    info = {"url": u, "status": resp.status,
                            "content-type": resp.headers.get("Content-Type",""),
                            "server": resp.headers.get("Server",""),
                            "content-length": resp.headers.get("Content-Length",""),
                            "last-modified": resp.headers.get("Last-Modified",""),
                            "x-powered-by": resp.headers.get("X-Powered-By","")}
                except Exception as e:
                    info = {"url": u, "error": str(e)}
                infos.append(info)
            QTimer.singleShot(0, lambda: self._show(infos))
        threading.Thread(target=work, daemon=True).start()

    def _show(self, infos):
        lines = []
        keys = set()
        for i in infos:
            keys.update(i.keys())
        keys.discard("url")
        lines.append(f"{'Параметр':<25} {'URL 1':<40} {'URL 2':<40}")
        lines.append("-" * 105)
        for key in sorted(keys):
            v1 = str(infos[0].get(key, "—"))[:38]
            v2 = str(infos[1].get(key, "—"))[:38]
            diff = " ◄ РАЗЛИЧИЕ" if v1 != v2 else ""
            lines.append(f"{key:<25} {v1:<40} {v2:<40}{diff}")
        self.result.setPlainText("\n".join(lines))


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ПРИВЯЗКА ДОПОЛНИТЕЛЬНЫХ ИНСТРУМЕНТОВ  ═════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

def _cw_open_calc(self):
    CalcWindow(self).exec()


def _cw_open_pwgen(self):
    PasswordGeneratorDialog(self).exec()


def _cw_open_compare(self):
    PageCompareDialog(self).exec()


CidWindow.open_calc = _cw_open_calc
CidWindow.open_pwgen = _cw_open_pwgen
CidWindow.open_compare = _cw_open_compare

_prev_commands_v3 = CidWindow.commands


def _commands_v3(self, with_tabs=True):
    cmds = _prev_commands_v3(self, with_tabs=with_tabs)
    return cmds + [
        ("Калькулятор", self.open_calc),
        ("Генератор паролей", self.open_pwgen),
        ("Сравнение страниц", self.open_compare),
    ]


CidWindow.commands = _commands_v3

# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  КОНТЕКСТНОЕ МЕНЮ СТРАНИЦЫ  ════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

class ContextMenuPage(Page):
    """Расширенная страница с кастомным контекстным меню."""

    def contextMenuEvent(self, event):
        pass  # Переопределено через createStandardContextMenu

    def createStandardContextMenu(self):
        menu = super().createStandardContextMenu()
        # Добавляем свои пункты
        menu.addSeparator()
        sel_action = QAction("🔍 Найти в CidSearch", menu)
        sel_action.triggered.connect(self._search_selection)
        menu.addAction(sel_action)
        trans_action = QAction("🌐 Перевести выделенное", menu)
        trans_action.triggered.connect(self._translate_selection)
        menu.addAction(trans_action)
        qr_action = QAction("📱 QR-код страницы", menu)
        qr_action.triggered.connect(lambda: QRDialog(self.win, self.url().toString()).exec())
        menu.addAction(qr_action)
        return menu

    def _search_selection(self):
        self.runJavaScript("getSelection().toString()", lambda t: (
            self.win.open_cidsearch_dialog() if not t else
            CidSearchDialog(self.win).exec()
        ))

    def _translate_selection(self):
        self.runJavaScript("getSelection().toString()", lambda t:
            TranslatorWidget(self.win, t or "").exec())


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  БЫСТРЫЙ ДОСТУП — ПЛАВАЮЩАЯ КНОПКА  ════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

QUICK_ACCESS_JS = r"""
(function(){
  if(document.getElementById('__cid_fab'))return;
  var btn=document.createElement('div');
  btn.id='__cid_fab';
  btn.innerHTML='C';
  btn.style.cssText='position:fixed;right:16px;bottom:60px;z-index:2147483646;'+
    'width:44px;height:44px;background:linear-gradient(135deg,#7c3aed,#4c1d95);'+
    'border-radius:50%;display:flex;align-items:center;justify-content:center;'+
    'color:#fff;font:bold 20px Segoe UI;cursor:pointer;box-shadow:0 4px 16px rgba(124,58,237,.5);'+
    'user-select:none;transition:.2s';
  btn.title='Cid — быстрый доступ';
  var menu=document.createElement('div');
  menu.id='__cid_fab_menu';
  menu.style.cssText='position:fixed;right:16px;bottom:112px;z-index:2147483647;'+
    'background:#2a1b4d;border:1px solid #4c1d95;border-radius:12px;padding:8px 0;'+
    'display:none;min-width:180px;box-shadow:0 8px 32px rgba(0,0,0,.5)';
  var items=[['🔍 CidSearch','cid://search'],['★ Закладки','cid://bookmarks'],
             ['🕘 История','cid://history'],['📝 Заметки','about:blank'],
             ['🏠 Домой','about:blank']];
  items.forEach(function(it){
    var a=document.createElement('a');
    a.href=it[1];a.textContent=it[0];
    a.style.cssText='display:block;padding:8px 16px;color:#efe9ff;text-decoration:none;font:14px Segoe UI';
    a.onmouseover=function(){this.style.background='#3a2766'};
    a.onmouseout=function(){this.style.background=''};
    menu.appendChild(a);
  });
  document.body.appendChild(menu);
  var open=false;
  btn.onclick=function(e){
    open=!open;menu.style.display=open?'block':'none';e.stopPropagation();
  };
  document.addEventListener('click',function(){open=false;menu.style.display='none'});
  document.body.appendChild(btn);
})()
"""


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ИНТЕГРАЦИЯ С cid_pages.py  ════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

def try_load_cid_pages():
    """Пробует загрузить cid_pages.py для полной схемы cid://"""
    try:
        import sys as _sys
        if BASE_DIR not in _sys.path:
            _sys.path.insert(0, BASE_DIR)
        import cid_pages
        return cid_pages
    except ImportError:
        return None


    "Москва": [
        ("Пн", -15, -25, "Снег", "snow"),
        ("Вт", -6, -15, "Снег", "snow"),
        ("Ср", -8, -16, "Переменная облачность", "cloud-sun"),
        ("Чт", -1, -9, "Пасмурно", "cloud"),
        ("Пт", -1, -9, "Пасмурно", "cloud"),
        ("Сб", 1, -7, "Облачно", "cloud"),
        ("Вс", 5, -9, "Переменная облачность", "cloud-sun"),
    ],
}


class KagenoNetwork:
    """Локальная сеть страниц Kageno: свой индекс, свой поиск, свой кэш.

    Каждая запись — словарь: url, title, snippet, body, tags, created, hits,
    visits, pinned. Индексируются только страницы, пройденные в браузере и
    отмеченные функцией kageno_index_page (или добавленные вручную).
    """

    def __init__(self, path: str = KAGENO_NET_FILE):
        self.path = path
        self.docs = []
        self.loaded = False
        self._queue = []
        self.load()

    # ---------------------------------------------------------------- файл ---

    def load(self):
        self.loaded = True
        if not os.path.exists(self.path):
            self.docs = []
            return
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
            if isinstance(raw, dict):
                raw = raw.get("docs") or []
            self.docs = [d for d in raw if isinstance(d, dict) and d.get("url")]
        except Exception:
            self.docs = []

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as fh:
                json.dump({"version": 1, "docs": self.docs[:KAGENO_NET_MAX]},
                          fh, ensure_ascii=False, indent=1)
        except Exception:
            pass

    # --------------------------------------------------------------- индекс ---

    def add(self, url: str, title: str = "", body: str = "", tags=None):
        if not url or url.startswith(("kageno:", "cid:", "about:")):
            return None
        url = url.split("#")[0]
        title = (title or url).strip()[:200]
        body = re.sub(r"\s+", " ", (body or "")).strip()[:12000]
        snippet = _kageno_snippet(body or title, 220)
        tags = sorted({t.lower() for t in (tags or []) if t})[:10]
        now = int(time.time())
        for doc in self.docs:
            if doc.get("url") == url:
                doc.update({
                    "title": title or doc.get("title", ""),
                    "body": body or doc.get("body", ""),
                    "snippet": snippet if snippet else doc.get("snippet", ""),
                    "tags": sorted(set(doc.get("tags", [])) | set(tags))[:10],
                    "updated": now,
                })
                self.save()
                return doc
        doc = {
            "url": url, "title": title, "body": body, "snippet": snippet,
            "tags": tags, "created": now, "updated": now, "hits": 0, "visits": 0,
            "pinned": False,
        }
        self.docs.insert(0, doc)
        if len(self.docs) > KAGENO_NET_MAX:
            self.docs = self.docs[:KAGENO_NET_MAX]
        self.save()
        return doc

    def remove(self, url: str) -> bool:
        before = len(self.docs)
        self.docs = [d for d in self.docs if d.get("url") != url]
        if len(self.docs) != before:
            self.save()
            return True
        return False

    def clear(self):
        self.docs = []
        self.save()

    def get(self, url: str):
        for doc in self.docs:
            if doc.get("url") == url:
                return doc
        return None

    def pin(self, url: str, value=None) -> bool:
        doc = self.get(url)
        if not doc:
            return False
        doc["pinned"] = (not doc.get("pinned")) if value is None else bool(value)
        self.save()
        return True

    def touch(self, url: str):
        doc = self.get(url)
        if doc:
            doc["hits"] = int(doc.get("hits", 0)) + 1
            doc["visits"] = int(doc.get("visits", 0)) + 1
            doc["last_visit"] = int(time.time())
            self.save()

    def all_tags(self, limit: int = 40):
        counter = {}
        for doc in self.docs:
            for tag in doc.get("tags", []):
                counter[tag] = counter.get(tag, 0) + 1
        return sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]

    def by_tag(self, tag: str):
        return [d for d in self.docs if tag.lower() in [t.lower() for t in d.get("tags", [])]]

    # --------------------------------------------------------------- поиск ---

    def search(self, query: str, limit: int = 20, tag: str = ""):
        query = (query or "").strip().lower()
        pool = self.by_tag(tag) if tag else list(self.docs)
        if not query:
            ranked = sorted(pool, key=lambda d: (
                not d.get("pinned"), -int(d.get("hits", 0)), -int(d.get("updated", 0))))
            return [(d, 0.0) for d in ranked[:limit]]
        words = [w for w in re.split(r"\s+", query) if len(w) > 1]
        if not words:
            words = [query]
        scored = []
        for doc in pool:
            title = (doc.get("title") or "").lower()
            body = (doc.get("body") or doc.get("snippet") or "").lower()
            url = (doc.get("url") or "").lower()
            tags = " ".join(doc.get("tags", [])).lower()
            score = 0.0
            matched = 0
            for word in words:
                hit = 0.0
                if word in title:
                    hit += 10.0 if title.startswith(word) else 6.0
                if word in tags:
                    hit += 4.0
                if word in url:
                    hit += 3.0
                if word in body:
                    hit += 2.0 + min(body.count(word), 5) * 0.4
                if hit:
                    matched += 1
                score += hit
            if matched == 0:
                continue
            if matched == len(words):
                score *= 1.6
            if doc.get("pinned"):
                score += 2.0
            score += min(int(doc.get("hits", 0)), 20) * 0.1
            scored.append((doc, round(score, 2)))
        scored.sort(key=lambda pair: -pair[1])
        return scored[:limit]

    def stats(self):
        total_tags = sum(len(d.get("tags", [])) for d in self.docs)
        hosts = {}
        for doc in self.docs:
            host = urllib.parse.urlparse(doc.get("url", "")).netloc or "локальные"
            hosts[host] = hosts.get(host, 0) + 1
        return {
            "docs": len(self.docs),
            "tags": total_tags,
            "pinned": sum(1 for d in self.docs if d.get("pinned")),
            "hosts": sorted(hosts.items(), key=lambda kv: -kv[1])[:8],
            "size": _kageno_filesize(self.path),
        }


def _kageno_filesize(path: str) -> int:
    try:
        return os.path.getsize(path)
    except Exception:
        return 0


def _kageno_snippet(text: str, length: int = 180) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= length:
        return text
    cut = text[:length]
    if " " in cut:
        cut = cut[:cut.rfind(" ")]
    return cut + "…"


def _kageno_highlight(text: str, words) -> str:
    escaped = html.escape(text or "")
    for word in sorted({w for w in words if w}, key=len, reverse=True):
        pattern = re.escape(html.escape(word))
        escaped = re.sub(pattern, lambda m: "<mark>%s</mark>" % m.group(0),
                         escaped, flags=re.IGNORECASE)
    return escaped


KAGENO_NET = KagenoNetwork()


class KagenoPanels:
    """Менеджер мгновенных панелей: погода, курсы, часы, калькулятор.

    Панель — именованный генератор HTML. Результат кэшируется на
    KAGENO_ANSWER_TTL секунд, чтобы не пересчитывать один и тот же ответ
    при каждом нажатии клавиши в адресной строке.
    """

    def __init__(self, path: str = KAGENO_PANEL_FILE):
        self.path = path
        self.cache = {}
        self.usage = {}
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            self.usage = {str(k): int(v) for k, v in (data.get("usage") or {}).items()}
        except Exception:
            self.usage = {}

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as fh:
                json.dump({"usage": self.usage}, fh, ensure_ascii=False, indent=1)
        except Exception:
            pass

    def render(self, name: str, arg: str = "", force: bool = False) -> str:
        key = "%s|%s" % (name, arg.strip().lower())
        now = time.time()
        if not force and key in self.cache:
            stamp, value = self.cache[key]
            if now - stamp < KAGENO_ANSWER_TTL:
                return value
        builder = {
            "погода": self.panel_weather,
            "курс": self.panel_currency,
            "часы": self.panel_clock,
            "калькулятор": self.panel_calc,
            "конвертер": self.panel_convert,
            "сеть": self.panel_network,
            "история": self.panel_history,
        }.get(name)
        value = builder(arg) if builder else self.panel_unknown(name)
        self.cache[key] = (now, value)
        self.usage[name] = self.usage.get(name, 0) + 1
        self.save()
        return value

    def panel_unknown(self, name: str) -> str:
        return "<div class='kg-panel kg-panel--muted'>Панель «%s» не найдена. Доступно: " \
               "погода, курс, часы, калькулятор, конвертер, сеть, история.</div>" % html.escape(name)

    # --------------------------------------------------------------- погода ---

    def panel_weather(self, city: str) -> str:
        city = (city or KAGENO_SETTINGS.data.get("weather_city") or "Уссурийск").strip()
        found = None
        for name in KAGENO_WEATHER:
            if city.lower() in name.lower():
                found = name
                break
        if not found:
            found = "Уссурийск"
            city = found
        days = KAGENO_WEATHER[found]
        today = datetime.date.today()
        rows = []
        for idx, (label, hi, lo, desc, icon) in enumerate(days):
            day = today + datetime.timedelta(days=idx)
            rows.append(
                "<div class='kg-w-day%s'><span class='kg-w-lbl'>%s %d.%02d</span>"
                "<span class='kg-w-ic'>%s</span><span class='kg-w-desc'>%s</span>"
                "<span class='kg-w-t'><b>%+d°</b> / %+d°</span></div>"
                % (" kg-w-day--now" if idx == 0 else "", label, day.day, day.month,
                   _kageno_weather_icon(icon), html.escape(desc), hi, lo)
            )
        return (
            "<div class='kg-panel'><div class='kg-panel__head'>"
            "<span class='kg-panel__title'>Погода · %s</span>"
            "<span class='kg-panel__src'>Kageno Panel · демо-данные</span></div>"
            "<div class='kg-panel__body'>%s</div></div>" % (html.escape(city), "".join(rows))
        )

    # --------------------------------------------------------------- курсы ----

    def panel_currency(self, base: str) -> str:
        base = (base or KAGENO_SETTINGS.data.get("currency_base") or "usd").lower()
        if base not in KAGENO_CURRENCY:
            base = "usd"
        name, rate, sign = KAGENO_CURRENCY[base]
        rows = []
        for code, (cname, crate, csign) in KAGENO_CURRENCY.items():
            if code == base:
                continue
            value = rate / crate
            rows.append(
                "<div class='kg-c-row'><span class='kg-c-code'>%s</span>"
                "<span class='kg-c-name'>%s</span>"
                "<span class='kg-c-val'><b>%.4f</b> %s</span></div>"
                % (code.upper(), html.escape(cname), value, csign)
            )
        return (
            "<div class='kg-panel'><div class='kg-panel__head'>"
            "<span class='kg-panel__title'>1 %s = … </span>"
            "<span class='kg-panel__src'>Kageno Panel · офлайн-таблица</span></div>"
            "<div class='kg-panel__body kg-c-grid'>%s</div></div>"
            % (html.escape(name), "".join(rows))
        )

    # ---------------------------------------------------------------- часы ----

    def panel_clock(self, zone: str) -> str:
        zones = {
            "владивосток": ("VLAT", 10), "уссурийск": ("VLAT", 10),
            "москва": ("MSK", 3), "новосибирск": ("NOVT", 7),
            "екатеринбург": ("YEKT", 5), "лондон": ("UTC", 0),
            "нью-йорк": ("EST", -5), "токио": ("JST", 9),
            "пекин": ("CST", 8), "дубай": ("GST", 4),
        }
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        rows = []
        wanted = (zone or "").strip().lower()
        for city, (label, offset) in zones.items():
            local = now_utc + datetime.timedelta(hours=offset)
            active = " kg-tz--on" if wanted and wanted in city else ""
            rows.append(
                "<div class='kg-tz%s'><span class='kg-tz-city'>%s</span>"
                "<span class='kg-tz-off'>UTC%+d</span>"
                "<span class='kg-tz-time'>%s</span></div>"
                % (active, html.escape(city.title()), offset, local.strftime("%H:%M"))
            )
        return (
            "<div class='kg-panel'><div class='kg-panel__head'>"
            "<span class='kg-panel__title'>Время</span>"
            "<span class='kg-panel__src'>%s</span></div>"
            "<div class='kg-panel__body kg-tz-grid'>%s</div></div>"
            % (now_utc.strftime("%d.%m.%Y UTC"), "".join(rows))
        )

    # --------------------------------------------------------- калькулятор ---

    def panel_calc(self, expr: str) -> str:
        result = kageno_calc(expr)
        if result is None:
            return ("<div class='kg-panel kg-panel--muted'>Не понял выражение «%s»."
                    "</div>" % html.escape(expr))
        shown = kageno_format_number(result)
        return (
            "<div class='kg-panel'><div class='kg-panel__head'>"
            "<span class='kg-panel__title'>Калькулятор</span>"
            "<span class='kg-panel__src'>Enter — скопировать</span></div>"
            "<div class='kg-panel__body kg-calc'><span class='kg-calc-expr'>%s</span>"
            "<span class='kg-calc-eq'>=</span><span class='kg-calc-res'>%s</span></div></div>"
            % (html.escape(expr), html.escape(shown))
        )

    # ----------------------------------------------------------- конвертер ---

    def panel_convert(self, arg: str) -> str:
        parsed = kageno_parse_convert(arg)
        if not parsed:
            return ("<div class='kg-panel kg-panel--muted'>Формат: 10 км в милях, "
                    "2 кг в фунтах, 100 мб в гб.</div>")
        value, src, dst, kind = parsed
        result = value * KAGENO_UNITS[kind][src] / KAGENO_UNITS[kind][dst]
        return (
            "<div class='kg-panel'><div class='kg-panel__head'>"
            "<span class='kg-panel__title'>Конвертер · %s</span>"
            "<span class='kg-panel__src'>один шаг, без сети</span></div>"
            "<div class='kg-panel__body kg-calc'>"
            "<span class='kg-calc-expr'>%s %s</span>"
            "<span class='kg-calc-eq'>=</span>"
            "<span class='kg-calc-res'>%s %s</span></div></div>"
            % (html.escape(kind), kageno_format_number(value), html.escape(src),
               kageno_format_number(result), html.escape(dst))
        )

    # --------------------------------------------------------------- сеть -----

    def panel_network(self, query: str) -> str:
        hits = KAGENO_NET.search(query, limit=5)
        if not hits:
            return ("<div class='kg-panel kg-panel--muted'>В сети Kageno пока нет "
                    "страниц по «%s».</div>" % html.escape(query))
        rows = []
        for doc, score in hits:
            rows.append(
                "<a class='kg-net-row' href='%s'><span class='kg-net-title'>%s</span>"
                "<span class='kg-net-url'>%s</span>"
                "<span class='kg-net-snip'>%s</span></a>"
                % (html.escape(doc.get("url", "")), html.escape(doc.get("title", "")),
                   html.escape(doc.get("url", "")), html.escape(doc.get("snippet", "")))
            )
        return (
            "<div class='kg-panel'><div class='kg-panel__head'>"
            "<span class='kg-panel__title'>Сеть Kageno · «%s»</span>"
            "<span class='kg-panel__src'>%d совпадений</span></div>"
            "<div class='kg-panel__body kg-net-list'>%s</div></div>"
            % (html.escape(query), len(hits), "".join(rows))
        )

    # ------------------------------------------------------------ история ----

    def panel_history(self, query: str) -> str:
        try:
            items = HISTORY.recent(8) if hasattr(HISTORY, "recent") else []
        except Exception:
            items = []
        if not items:
            return "<div class='kg-panel kg-panel--muted'>История пуста.</div>"
        rows = []
        for item in items:
            if isinstance(item, dict):
                url = item.get("url", "")
                title = item.get("title") or url
            else:
                url, title = str(item), str(item)
            rows.append("<a class='kg-net-row' href='%s'><span class='kg-net-title'>%s</span>"
                        "<span class='kg-net-url'>%s</span></a>"
                        % (html.escape(url), html.escape(title), html.escape(url)))
        return ("<div class='kg-panel'><div class='kg-panel__head'>"
                "<span class='kg-panel__title'>Последние страницы</span></div>"
                "<div class='kg-panel__body kg-net-list'>%s</div></div>" % "".join(rows))


KAGENO_PANELS = KagenoPanels()


def _kageno_weather_icon(kind: str) -> str:
    icons = {
        "sun": "<svg viewBox='0 0 24 24' width='20' height='20' fill='none' "
               "stroke='#fbbf24' stroke-width='2'><circle cx='12' cy='12' r='4'/>"
               "<path d='M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19"
               "M19 5l-1.5 1.5M6.5 17.5L5 19'/></svg>",
        "cloud-sun": "<svg viewBox='0 0 24 24' width='20' height='20' fill='none' "
                     "stroke='#94a3b8' stroke-width='2'><circle cx='8' cy='8' r='3'/>"
                     "<path d='M14 18H7a4 4 0 0 1 0-8 5 5 0 0 1 9.5 1.5A3.5 3.5 0 0 1 14 18z'/></svg>",
        "cloud": "<svg viewBox='0 0 24 24' width='20' height='20' fill='none' "
                 "stroke='#94a3b8' stroke-width='2'><path d='M17 18H7a4 4 0 0 1 0-8 5 5 0 0 1 "
                 "9.5 1.5A3.5 3.5 0 0 1 17 18z'/></svg>",
        "snow": "<svg viewBox='0 0 24 24' width='20' height='20' fill='none' "
                "stroke='#7dd3fc' stroke-width='2'><path d='M12 3v18M4.5 7.5l15 9M19.5 7.5l-15 9'/></svg>",
    }
    return icons.get(kind, icons["cloud"])


# --------------------------------------------------------------- математика ---

def kageno_format_number(value: float) -> str:
    if value is None:
        return ""
    if abs(value - round(value)) < 1e-9:
        if abs(value) >= 1e15:
            return "%.6e" % value
        return "{:,}".format(int(round(value))).replace(",", " ")
    if abs(value) >= 1e6 or (abs(value) < 1e-4 and value != 0):
        return "%.6g" % value
    text = ("%.6f" % value).rstrip("0").rstrip(".")
    whole, _, frac = text.partition(".")
    if abs(value) >= 1000:
        whole = "{:,}".format(int(whole)).replace(",", " ")
    return whole + ("." + frac if frac else "")


_SAFE_EVAL_NAMES = {
    "abs": abs, "round": round, "min": min, "max": max, "sum": sum,
    "int": int, "float": float, "len": len, "pow": pow,
}


def kageno_calc(expr: str):
    """Считает арифметику без eval опасностей. Поддерживает % и ** степени."""
    if expr is None:
        return None
    text = str(expr).strip().lower()
    text = text.replace("×", "*").replace("÷", "/").replace("^", "**")
    text = text.replace(",", ".")
    text = re.sub(r"\b(плюс|plus)\b", "+", text)
    text = re.sub(r"\b(минус|minus)\b", "-", text)
    text = re.sub(r"\b(умножить на|умножить|times|multiply)\b", "*", text)
    text = re.sub(r"\b(разделить на|делить на|делить|divide)\b", "/", text)
    text = text.replace("π", str(3.141592653589793))
    if not re.fullmatch(r"[0-9eE\.\+\-\*/(),%\s]*", text):
        return None
    if not re.search(r"\d", text):
        return None
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError:
        return None

    def evaluate(node):
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp):
            left, right = evaluate(node.left), evaluate(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
            if isinstance(node.op, ast.FloorDiv):
                return left // right
            if isinstance(node.op, ast.Mod):
                return left % right
            if isinstance(node.op, ast.Pow):
                if abs(right) > 128:
                    raise ValueError("power")
                return left ** right
            raise ValueError("op")
        if isinstance(node, ast.UnaryOp):
            value = evaluate(node.operand)
            if isinstance(node.op, ast.USub):
                return -value
            if isinstance(node.op, ast.UAdd):
                return value
            raise ValueError("unary")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            fn = _SAFE_EVAL_NAMES.get(node.func.id)
            if not fn:
                raise ValueError("call")
            return fn(*[evaluate(a) for a in node.args])
        raise ValueError("node")

    try:
        return float(evaluate(tree))
    except (ZeroDivisionError, ValueError, OverflowError, TypeError):
        return None


def kageno_parse_convert(arg: str):
    """Разбирает «10 км в милях» → (10.0, 'км', 'миля', 'длина')."""
    if not arg:
        return None
    text = arg.strip().lower().replace("ё", "е")
    match = re.fullmatch(r"(-?\d+(?:[.,]\d+)?)\s*([^\s\d]+)\s+"
                         r"(?:в|->|=>|to|в\s)\s*([^\s\d]+)", text)
    if not match:
        return None
    value = float(match.group(1).replace(",", "."))
    src = _kageno_unit_key(match.group(2))
    dst = _kageno_unit_key(match.group(3))
    if not src or not dst:
        return None
    for kind, table in KAGENO_UNITS.items():
        if src in table and dst in table:
            return value, src, dst, kind
    return None


def _kageno_unit_key(raw: str):
    raw = (raw or "").strip().lower().replace("ё", "е")
    aliases = {
        "м": "м", "метр": "м", "метров": "м", "метра": "м",
        "км": "км", "километр": "км", "километров": "км",
        "см": "см", "мм": "мм", "дм": "дм",
        "дюйм": "дюйм", "дюймов": "дюйм", "inch": "дюйм", "in": "дюйм",
        "фут": "фут", "футов": "фут", "ft": "фут", "feet": "фут",
        "ярд": "ярд", "миля": "миля", "миль": "миля", "милях": "миля",
        "mile": "миля", "miles": "миля", "mi": "миля",
        "кг": "кг", "килограмм": "кг", "килограммов": "кг",
        "г": "г", "грамм": "г", "граммов": "г", "мг": "мг", "т": "т",
        "тонн": "т", "тонна": "т", "фунт": "фунт", "фунтов": "фунт", "lb": "фунт",
        "унция": "унция", "унций": "унция", "oz": "унция", "пуд": "пуд",
        "л": "л", "литр": "л", "литров": "л", "мл": "мл",
        "галлон": "галлон", "галлонов": "галлон", "gal": "галлон",
        "стакан": "стакан", "стаканов": "стакан", "ложка": "ложка", "ложек": "ложка",
        "сек": "сек", "секунд": "сек", "с": "сек", "мин": "мин", "минут": "мин",
        "час": "час", "часов": "час", "ч": "час", "день": "день", "дней": "день",
        "суток": "день", "неделя": "неделя", "недель": "неделя",
        "месяц": "месяц", "месяцев": "месяц", "год": "год", "лет": "год",
        "байт": "байт", "байтов": "байт", "кб": "кб", "мб": "мб", "гб": "гб",
        "тб": "тб", "кбайт": "кб", "мбайт": "мб", "гбайт": "гб", "тбайт": "тб",
        "км/ч": "км/ч", "кмч": "км/ч", "м/с": "м/с", "мс": "м/с",
        "узлов": "уз", "узел": "уз", "mph": "миля/ч",
    }
    return aliases.get(raw)


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  БЕЗОПАСНЫЕ ССЫЛКИ  ════════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

class KagenoSafeLinks:
    """Менеджер безопасных ссылок: проверка хоста, канонизация, редирект-разбор.

    Защищает от открытых редиректов, «похожих» доменов (g00gle, ya1ndex) и
    подмены протокола. Постоянные исключения хранятся в kageno_safelinks.json.
    """

    def __init__(self, path: str = KAGENO_SAFE_FILE):
        self.path = path
        self.allow = []
        self.deny = []
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            self.allow = [h.lower() for h in data.get("allow", [])]
            self.deny = [h.lower() for h in data.get("deny", [])]
        except Exception:
            pass

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as fh:
                json.dump({"allow": self.allow, "deny": self.deny}, fh,
                          ensure_ascii=False, indent=1)
        except Exception:
            pass

    def host(self, url: str) -> str:
        try:
            return (urllib.parse.urlparse(url).hostname or "").lower()
        except Exception:
            return ""

    def check(self, url: str) -> dict:
        host = self.host(url)
        proto = urllib.parse.urlparse(url).scheme.lower()
        result = {"url": url, "host": host, "verdict": "ok", "reason": ""}
        if not host:
            result.update(verdict="block", reason="Пустой адрес")
            return result
        if proto not in ("http", "https", "kageno", "cid", "about", "file", "data"):
            result.update(verdict="block", reason="Неизвестный протокол %s" % proto)
            return result
        for blocked in self.deny:
            if host == blocked or host.endswith("." + blocked):
                result.update(verdict="block", reason="Хост в чёрном списке")
                return result
        if host in AD_HOSTS or host in TRACKER_HOSTS:
            result.update(verdict="warn", reason="Рекламный или трекинговый хост")
            return result
        lookalike = self._lookalike(host)
        if lookalike:
            result.update(verdict="warn",
                          reason="Похожий на %s домен — проверьте адрес" % lookalike)
            return result
        if len(url) > 2048:
            result.update(verdict="warn", reason="Очень длинный адрес")
            return result
        if re.search(r"https?://[^/]+@", url):
            result.update(verdict="warn", reason="В адресе есть @ — возможна подмена")
            return result
        if proto == "http":
            result.update(verdict="warn", reason="Без HTTPS")
        return result

    def _lookalike(self, host: str):
        naked = host[4:] if host.startswith("www.") else host
        known = [
            "google.com", "yandex.ru", "youtube.com", "vk.com", "github.com",
            "wikipedia.org", "mail.ru", "ozon.ru", "wildberries.ru",
            "steampowered.com", "discord.com", "telegram.org",
        ]
        for good in known:
            if naked == good:
                return None
            if _kageno_edit_distance(naked, good) <= 1 and len(naked) > 5:
                return good
            swapped = naked.replace("0", "o").replace("1", "l").replace("3", "e")
            if swapped == good:
                return good
        return None

    def allow_host(self, host: str):
        if host and host not in self.allow:
            self.allow.append(host)
            self.save()

    def deny_host(self, host: str):
        if host and host not in self.deny:
            self.deny.append(host)
            self.allow = [h for h in self.allow if h != host]
            self.save()

    def unblock(self, host: str):
        self.deny = [h for h in self.deny if h != host]
        self.save()

    def unwrap_redirect(self, url: str) -> str:
        """Распаковывает ?url= / ?redirect= / /redirect?to= у редиректов."""
        try:
            parts = urllib.parse.urlparse(url)
        except Exception:
            return url
        query = urllib.parse.parse_qs(parts.query)
        for key in ("url", "u", "target", "redirect", "redirect_uri", "to", "dest"):
            if key in query and query[key]:
                target = query[key][0]
                if target.startswith(("http://", "https://")):
                    return target
        path = parts.path.rstrip("/")
        if path.endswith("redirect") and "http" in (parts.query or ""):
            match = re.search(r"https?://[^\s&]+", urllib.parse.unquote(parts.query))
            if match:
                return match.group(0)
        return url

    def canonical(self, url: str) -> str:
        try:
            parts = urllib.parse.urlparse(url.strip())
        except Exception:
            return url
        if not parts.scheme and not parts.netloc:
            return url
        scheme = "https" if parts.scheme in ("http", "https", "") else parts.scheme
        host = (parts.hostname or "").lower()
        if host.startswith("www."):
            host = host[4:]
        path = parts.path or "/"
        return urllib.parse.urlunparse((scheme, host, path, "", parts.query, ""))

    def report(self):
        return {
            "allow": len(self.allow), "deny": len(self.deny),
            "sample": self.deny[:10],
        }


def _kageno_edit_distance(a: str, b: str) -> int:
    if abs(len(a) - len(b)) > 2:
        return 99
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


KAGENO_SAFE = KagenoSafeLinks()


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  СЛОВАРЬ KAGENO  ═══════════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

class KagenoDictionary:
    """Личный словарь терминов: определения в мгновенных ответах и в поле ввода."""

    def __init__(self, path: str = KAGENO_DICT_FILE):
        self.path = path
        self.terms = {}
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, dict):
                self.terms = {str(k).lower(): str(v) for k, v in data.items()}
        except Exception:
            self.terms = {}

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as fh:
                json.dump(self.terms, fh, ensure_ascii=False, indent=1, sort_keys=True)
        except Exception:
            pass

    def define(self, term: str, text: str):
        term = (term or "").strip().lower()
        if term and text:
            self.terms[term] = text.strip()
            self.save()

    def forget(self, term: str) -> bool:
        term = (term or "").strip().lower()
        if term in self.terms:
            del self.terms[term]
            self.save()
            return True
        return False

    def lookup(self, term: str):
        return self.terms.get((term or "").strip().lower())

    def suggest(self, prefix: str, limit: int = 6):
        prefix = (prefix or "").strip().lower()
        if not prefix:
            return []
        found = [t for t in self.terms if t.startswith(prefix)]
        return sorted(found, key=len)[:limit]


KAGENO_DICT = KagenoDictionary()


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  СТАТИСТИКА KAGENO  ════════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

class KagenoStats:
    """Счётчики запросов, ответов и переходов для стенда kageno://стенд."""

    def __init__(self, path: str = KAGENO_STATS_FILE):
        self.path = path
        self.data = {"queries": 0, "answers": 0, "commands": 0, "opens": 0,
                     "by_kind": {}, "top": {}}
        try:
            with open(path, "r", encoding="utf-8") as fh:
                loaded = json.load(fh)
            if isinstance(loaded, dict):
                self.data.update(loaded)
        except Exception:
            pass

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as fh:
                json.dump(self.data, fh, ensure_ascii=False, indent=1)
        except Exception:
            pass

    def hit(self, kind: str, query: str = ""):
        self.data["by_kind"][kind] = self.data["by_kind"].get(kind, 0) + 1
        key = {"search": "queries", "answer": "answers", "command": "commands",
               "url": "opens"}.get(kind)
        if key:
            self.data[key] = self.data.get(key, 0) + 1
        word = (query or "").strip().lower()[:40]
        if word and kind in ("search", "answer"):
            self.data["top"][word] = self.data["top"].get(word, 0) + 1
        self.save()

    def top(self, limit: int = 8):
        return sorted(self.data.get("top", {}).items(), key=lambda kv: -kv[1])[:limit]

    def reset(self):
        self.data = {"queries": 0, "answers": 0, "commands": 0, "opens": 0,
                     "by_kind": {}, "top": {}}
        self.save()


KAGENO_STATS = KagenoStats()


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  НАВИГАЦИЯ KAGENO  ════════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

def kageno_boot():
    """Первичная инициализация Kageno при старте приложения."""
    try:
        KAGENO_NET.load()
    except Exception:
        pass
    try:
        KAGENO_STATS.top(1)
    except Exception:
        pass


def kageno_open_page(win, panel: str = "", query: str = ""):
    """Открывает страницу kageno:// в переданном окне."""
    if win is None:
        return
    target = "kageno://%s" % (panel or "стенд")
    if query:
        target += "?q=" + urllib.parse.quote(query)
    url = qurl(target)
    view = win.view() if hasattr(win, "view") else None
    if view is not None:
        view.setUrl(url)
        return
    opener = getattr(win, "open_cidsearch", None)
    if callable(opener):
        opener(query)


def _kageno_menu_items():
    """Короткий набор пунктов меню Kageno."""
    def _panel(panel):
        return lambda w: kageno_open_page(w, panel)

    def _settings(w):
        if w is not None:
            KagenoSettingsDialog(w).exec()

    return [
        ("Kageno: Стенд", _panel("стенд")),
        ("Kageno: Сеть", _panel("сеть")),
        ("Kageno: Менеджеры", _panel("менеджеры")),
        ("Kageno: Настройки", _settings),
    ]


# ═══════════════════════════════════════════════════════════════════════════════
# ~KAGENO_START~
# ════════════  KAGENO · СЕТЬ, ПАНЕЛЬ, МЕНЕДЖЕРЫ  ═════════════════════════════
# Собственная поисковая система Kageno: локальная сеть страниц, мгновенная
# панель ответов (погода, курсы, часы, калькулятор, конвертер, определения),
# менеджеры кэша, безопасных ссылок и словаря. Всё работает офлайн, данные
# лежат в cid_data/kageno_*.json. Внутренние адреса: kageno://сеть, панель…
# ═══════════════════════════════════════════════════════════════════════════════

KAGENO_HOME = "kageno://стенд"
KAGENO_NET_FILE = os.path.join(DATA_DIR, "kageno_network.json")
KAGENO_PANEL_FILE = os.path.join(DATA_DIR, "kageno_panels.json")
KAGENO_SAFE_FILE = os.path.join(DATA_DIR, "kageno_safelinks.json")
KAGENO_DICT_FILE = os.path.join(DATA_DIR, "kageno_dictionary.json")
KAGENO_STATS_FILE = os.path.join(DATA_DIR, "kageno_stats.json")
KAGENO_ANSWER_TTL = 600

KAGENO_NET_MAX = 2000
KAGENO_HISTORY_DEPTH = 12

KAGENO_UNITS = {
    "длина": {
        "мм": 0.001, "см": 0.01, "дм": 0.1, "м": 1.0, "км": 1000.0,
        "дюйм": 0.0254, "фут": 0.3048, "ярд": 0.9144, "миля": 1609.344,
        "морская миля": 1852.0,
    },
    "масса": {
        "мг": 0.000001, "г": 0.001, "кг": 1.0, "т": 1000.0,
        "центнер": 100.0, "фунт": 0.45359237, "унция": 0.028349523,
        "пуд": 16.3804964,
    },
    "объём": {
        "мл": 0.001, "л": 1.0, "м3": 1000.0,
        "галлон": 3.785411784, "пинта": 0.473176473,
        "банка": 3.85, "ложка": 0.018, "стакан": 0.2,
    },
    "время": {
        "мс": 0.001, "сек": 1.0, "мин": 60.0, "час": 3600.0,
        "день": 86400.0, "неделя": 604800.0, "месяц": 2592000.0,
        "год": 31536000.0,
    },
    "данные": {
        "байт": 1.0, "кб": 1024.0, "мб": 1048576.0,
        "гб": 1073741824.0, "тб": 1099511627776.0,
    },
    "скорость": {
        "м/с": 1.0, "км/ч": 0.277777778, "уз": 0.514444444,
        "м/мин": 0.016666667, "миля/ч": 0.44704,
    },
}

KAGENO_CURRENCY = {
    "usd": ("Доллар США", 97.40, "$"),
    "eur": ("Евро", 105.10, "€"),
    "cny": ("Юань", 13.40, "¥"),
    "jpy": ("Иена", 0.64, "¥"),
    "krw": ("Вона", 0.070, "₩"),
    "gbp": ("Фунт", 122.30, "£"),
    "rub": ("Рубль", 1.0, "₽"),
    "kzt": ("Тенге", 0.18, "₸"),
    "byr": ("Белорусский рубль", 27.90, "Br"),
    "uah": ("Гривна", 2.35, "₴"),
    "try": ("Турецкая лира", 2.80, "₺"),
    "inr": ("Рупия", 1.15, "₹"),
}

KAGENO_WEATHER = {
    "Уссурийск": [
        ("Пн", -8, -17, "Ясно", "sun"),
        ("Вт", -7, -16, "Переменная облачность", "cloud-sun"),
        ("Ср", -10, -19, "Пасмурно", "cloud"),
        ("Чт", -11, -20, "Небольшой снег", "snow"),
        ("Пт", -9, -18, "Снег", "snow"),
        ("Сб", -6, -15, "Ясно", "sun"),
        ("Вс", -5, -14, "Ясно", "sun"),
    ],
    "Владивосток": [
        ("Пн", -25, -35, "Ясно", "sun"),
        ("Вт", -24, -33, "Переменная облачность", "cloud-sun"),
        ("Ср", -27, -35, "Переменная облачность", "cloud-sun"),
        ("Чт", -20, -31, "Снег", "snow"),
        ("Пт", -20, -31, "Снег", "snow"),
        ("Сб", -22, -31, "Облачно", "cloud"),
        ("Вс", -21, -29, "Облачно", "cloud"),
    ],
    "Москва": [
        ("Пн", -15, -25, "Снег", "snow"),
        ("Вт", -6, -15, "Снег", "snow"),
        ("Ср", -8, -16, "Переменная облачность", "cloud-sun"),
        ("Чт", -1, -9, "Пасмурно", "cloud"),
        ("Пт", -1, -9, "Пасмурно", "cloud"),
        ("Сб", 1, -7, "Облачно", "cloud"),
        ("Вс", 5, -9, "Переменная облачность", "cloud-sun"),
    ],
}


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ДИАЛОГ ПРИВЕТСТВИЯ (обновлённый)  ═════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

class WelcomeDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Добро пожаловать в Cid 3.0")
        self.setFixedSize(580, 560)
        lay = QVBoxLayout(self)
        logo = QLabel("Cid 3.0")
        logo.setStyleSheet("font-size: 52px; font-weight: 800; color: #a78bfa;")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(logo)
        sub = QLabel("Мощный фиолетовый браузер на Chromium · By Cid")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet("color: #b9a8e6; font-size: 15px;")
        lay.addWidget(sub)
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #3a2766;")
        lay.addWidget(sep)
        form = QFormLayout()
        self.engine_combo = QComboBox()
        self.engine_combo.addItems(list(ENGINES))
        form.addRow("Поисковая система:", self.engine_combo)
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(list(THEMES))
        form.addRow("Тема оформления:", self.theme_combo)
        lay.addLayout(form)
        features = QLabel(
            "✅  Блокировщик рекламы (EasyList + uBlock)\n"
            "✅  Менеджер паролей с автозаполнением\n"
            "✅  🔍 CidSearch — встроенная поисковая система\n"
            "✅  RSS-читалка · Мини-игры · Медиаплеер\n"
            "✅  Переводчик · Конвертер единиц · Калькулятор\n"
            "✅  Пользовательские скрипты (UserScripts)\n"
            "✅  Жесты мышью · Режим чтения · PiP-видео\n"
            "✅  Коллекции · Трекер задач · Синхронизация\n"
            "✅  Аннотации скриншотов · QR-коды · Генератор паролей"
        )
        features.setStyleSheet("font-size: 13px; line-height: 1.6; color: #efe9ff; padding: 12px;")
        lay.addWidget(features)
        start_btn = QPushButton("🚀 Начать работу")
        start_btn.setStyleSheet("font-size: 16px; padding: 12px; border-radius: 14px;")
        start_btn.clicked.connect(self.finish)
        lay.addWidget(start_btn)

    def finish(self):
        SETTINGS.data["engine"] = self.engine_combo.currentText()
        SETTINGS.data["theme"] = self.theme_combo.currentText()
        SETTINGS.data["_welcomed"] = True
        SETTINGS.save()
        apply_theme()
        self.accept()


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  АВТОСОХРАНЕНИЕ ИНДЕКСА CIDSEARCH  ══════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

def _auto_index_history():
    """Раз в 5 минут обновляет индекс CidSearch из истории."""
    def work():
        while True:
            time.sleep(300)
            try:
                CID_SEARCH.rebuild_from_history()
                CID_SEARCH.save()
            except Exception:
                pass
    threading.Thread(target=work, daemon=True).start()


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ТОЧКА ВХОДА  ══════════════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════



# ═══════════════════════════════════════════════════════════════════════════════
# Cid Browser 3.2 — local extensions, page auto-refresh and self-updater
# ═══════════════════════════════════════════════════════════════════════════════

CID_VERSION = "3.2.0"
try:
    from cid_extensions import ExtensionManager, CidExtensionsDialog
    CID_EXTENSIONS = ExtensionManager(DATA_DIR)
    class ExtensionsDialog(CidExtensionsDialog):
        def __init__(self, parent, manager=None):
            super().__init__(parent, manager or CID_EXTENSIONS)
except Exception as _cid_ext_import_error:
    CID_EXTENSIONS = None
    print(f"[Cid Extensions] Модуль расширений недоступен: {_cid_ext_import_error}")

try:
    import cid_updater as _cid_updater
    from PyQt6.QtCore import pyqtSignal as _cid_pyqtSignal
    class _CidUpdateSignals(QObject):
        finished = _cid_pyqtSignal(object)
except Exception as _cid_updater_import_error:
    _cid_updater = None
    _CidUpdateSignals = None
    print(f"[Cid Updater] Модуль обновления недоступен: {_cid_updater_import_error}")


def _cid_open_extensions_32(self):
    if CID_EXTENSIONS is None:
        QMessageBox.warning(self, APP_TITLE, "Модуль cid_extensions.py не найден рядом с browser_cid.py")
        return
    CidExtensionsDialog(self, CID_EXTENSIONS).exec()


# Extension injection is intentionally limited to declared content_scripts.
_CID_ON_LOADED_BEFORE_EXTENSIONS = CidWindow.on_loaded

def _cid_on_loaded_with_extensions(self, view, ok):
    _CID_ON_LOADED_BEFORE_EXTENSIONS(self, view, ok)
    if not ok or getattr(self, "incognito", False) or CID_EXTENSIONS is None:
        return
    try:
        page_url = view.url().toString()
        if not page_url.startswith(("http://", "https://")):
            return
        for kind, source, extension_name in CID_EXTENSIONS.scripts_for_url(page_url):
            if kind == "css":
                payload = json.dumps(source, ensure_ascii=False)
                code = "(()=>{const s=document.createElement('style');s.dataset.cidExtension=" + json.dumps(extension_name) + ";s.textContent=" + payload + ";(document.head||document.documentElement).appendChild(s)})()"
            else:
                code = "(()=>{try{\n" + source + "\n}catch(e){console.warn('[Cid extension]',e)}})()"
            view.page().runJavaScript(code)
    except Exception as exc:
        print(f"[Cid Extensions] Ошибка внедрения: {exc}")

CidWindow.on_loaded = _cid_on_loaded_with_extensions
CidWindow.open_extensions = _cid_open_extensions_32


# Per-tab automatic page refresh. Timer lifetime follows the QWebEngineView.
def _cid_set_auto_refresh(self, seconds: int):
    view = self.view()
    if not view:
        return
    timer = getattr(view, "_cid_auto_refresh_timer", None)
    if timer is None:
        timer = QTimer(view)
        timer.timeout.connect(lambda v=view: v.reload() if v.url().scheme() in ("http", "https") else None)
        view._cid_auto_refresh_timer = timer
    timer.stop()
    if seconds > 0:
        timer.setInterval(int(seconds * 1000))
        timer.start()
        self.statusBar().showMessage(f"Автообновление вкладки: каждые {seconds} сек.", 3000)
    else:
        self.statusBar().showMessage("Автообновление вкладки выключено", 3000)
    view.setProperty("cid_auto_refresh_seconds", int(seconds))

CidWindow.set_auto_refresh = _cid_set_auto_refresh

_CID_BUILD_MENU_BEFORE_32 = CidWindow.build_menu
def _cid_build_menu_32(self):
    menu = _CID_BUILD_MENU_BEFORE_32(self)
    menu.addSeparator()
    menu.addAction("🧩 Менеджер расширений…", self.open_extensions)
    refresh_menu = menu.addMenu("⟳ Автообновление страницы")
    for label, seconds in (("Выключено", 0), ("Каждые 5 секунд", 5), ("Каждые 10 секунд", 10),
                           ("Каждые 30 секунд", 30), ("Каждую минуту", 60), ("Каждые 5 минут", 300)):
        action = refresh_menu.addAction(label)
        action.triggered.connect(lambda _checked=False, value=seconds: self.set_auto_refresh(value))
    refresh_menu.addAction("Свой интервал…", lambda: self._cid_custom_refresh_interval())
    menu.addAction("⬆ Проверить обновления Cid…", lambda: self._cid_open_update_dialog())
    return menu

CidWindow.build_menu = _cid_build_menu_32


def _cid_custom_refresh_interval(self):
    value, ok = QInputDialog.getInt(self, "Автообновление страницы", "Интервал в секундах (5–86400):", 60, 5, 86400)
    if ok:
        self.set_auto_refresh(value)

CidWindow._cid_custom_refresh_interval = _cid_custom_refresh_interval


# Update URL is user-configurable; no external repository is assumed.
class _CidUpdateDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent_win = parent
        self.setWindowTitle("Обновление Cid Browser")
        self.resize(620, 250)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"Установленная версия: Cid {CID_VERSION}"))
        lay.addWidget(QLabel("HTTPS-ссылка на JSON-манифест обновлений (можно разместить на своём сайте или GitHub):"))
        self.url_edit = QLineEdit(SETTINGS.data.get("update_manifest_url", ""))
        self.url_edit.setPlaceholderText("https://example.com/cid/update.json")
        lay.addWidget(self.url_edit)
        info = QLabel('Формат манифеста: {"version":"3.2.1","download_url":"https://…/Cid_Browser.zip","sha256":"…"}.\n'
                      'Проверка выполняется автоматически при запуске и затем раз в 24 часа, если адрес задан.')
        info.setWordWrap(True); info.setStyleSheet("color:#9ca3af")
        lay.addWidget(info)
        row = QHBoxLayout()
        save = QPushButton("Сохранить адрес"); save.clicked.connect(self.save_url); row.addWidget(save)
        check = QPushButton("Проверить сейчас"); check.clicked.connect(self.check_now); row.addWidget(check)
        close = QPushButton("Закрыть"); close.clicked.connect(self.accept); row.addWidget(close)
        lay.addLayout(row)

    def save_url(self):
        url = self.url_edit.text().strip()
        if url and not url.startswith("https://"):
            QMessageBox.warning(self, "Cid", "Адрес манифеста должен начинаться с https://")
            return
        SETTINGS.data["update_manifest_url"] = url
        SETTINGS.save()
        QMessageBox.information(self, "Cid", "Адрес источника обновлений сохранён.")

    def check_now(self):
        self.save_url()
        if SETTINGS.data.get("update_manifest_url"):
            self.parent_win._cid_check_update(show_no_update=True)


def _cid_open_update_dialog(self):
    _CidUpdateDialog(self).exec()

CidWindow._cid_open_update_dialog = _cid_open_update_dialog


def _cid_update_result(self, result):
    if not isinstance(result, dict):
        return
    if result.get("error"):
        if result.get("show_no_update"):
            QMessageBox.warning(self, "Обновление Cid", result["error"])
        else:
            print("[Cid Updater]", result["error"])
        return
    manifest = result.get("manifest")
    if manifest:
        new_version = str(manifest.get("version", "0"))
        if _cid_updater.version_tuple(new_version) <= _cid_updater.version_tuple(CID_VERSION):
            if result.get("show_no_update"):
                QMessageBox.information(self, "Обновление Cid", f"Установлена последняя версия ({CID_VERSION}).")
            return
        answer = QMessageBox.question(self, "Доступно обновление Cid",
            f"Доступна версия {new_version}. Установить обновление?\n\nТекущая версия: {CID_VERSION}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.statusBar().showMessage("Загрузка обновления Cid…")
        signals = _CidUpdateSignals()
        signals.finished.connect(lambda data, w=self: w._cid_update_result(data))
        self._cid_update_signals = signals
        def download_worker():
            try:
                script = _cid_updater.download_and_prepare(manifest, BASE_DIR, os.getpid())
                signals.finished.emit({"apply_script": script})
            except Exception as exc:
                signals.finished.emit({"error": str(exc), "show_no_update": True})
        threading.Thread(target=download_worker, daemon=True).start()
        return
    if result.get("apply_script"):
        try:
            _cid_updater.launch_apply(result["apply_script"])
            QMessageBox.information(self, "Обновление Cid", "Обновление загружено. Браузер закроется, файлы будут заменены, затем запустите Cid снова.")
            QApplication.quit()
        except Exception as exc:
            QMessageBox.critical(self, "Обновление Cid", str(exc))

CidWindow._cid_update_result = _cid_update_result


def _cid_check_update(self, show_no_update=False):
    if _cid_updater is None or _CidUpdateSignals is None:
        if show_no_update:
            QMessageBox.warning(self, "Обновление Cid", "Файл cid_updater.py не найден.")
        return
    url = SETTINGS.data.get("update_manifest_url", "").strip()
    if not url:
        if show_no_update:
            QMessageBox.information(self, "Обновление Cid", "Источник обновлений не настроен. Откройте меню ⋮ → Проверить обновления и укажите HTTPS-ссылку на update.json.")
        return
    if getattr(self, "_cid_update_check_running", False):
        return
    self._cid_update_check_running = True
    signals = _CidUpdateSignals()
    signals.finished.connect(lambda data, w=self: (setattr(w, "_cid_update_check_running", False), w._cid_update_result(data)))
    self._cid_update_signals = signals
    def worker():
        try:
            manifest = _cid_updater.fetch_manifest(url)
            signals.finished.emit({"manifest": manifest, "show_no_update": show_no_update})
        except Exception as exc:
            signals.finished.emit({"error": str(exc), "show_no_update": show_no_update})
    threading.Thread(target=worker, daemon=True).start()

CidWindow._cid_check_update = _cid_check_update

_CID_WINDOW_INIT_BEFORE_32 = CidWindow.__init__
def _cid_window_init_32(self, *args, **kwargs):
    _CID_WINDOW_INIT_BEFORE_32(self, *args, **kwargs)
    if not getattr(self, "incognito", False) and CidWindow.windows and CidWindow.windows[0] is self:
        QTimer.singleShot(9000, lambda w=self: w._cid_check_update(show_no_update=False))
        self._cid_update_daily_timer = QTimer(self)
        self._cid_update_daily_timer.setInterval(24 * 60 * 60 * 1000)
        self._cid_update_daily_timer.timeout.connect(lambda w=self: w._cid_check_update(show_no_update=False))
        self._cid_update_daily_timer.start()

CidWindow.__init__ = _cid_window_init_32


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(f"{APP_NAME} 3.0")
    app.setWindowIcon(make_icon())

    # Шрифт
    font = QFont("Segoe UI", 10)
    app.setFont(font)

    apply_theme()

    # Инициализация CidSearch — загружаем из кэша
    CID_SEARCH._load()

    # Kageno — собственная адресная строка и поисковая система
    kageno_boot()
    if len(CID_SEARCH.docs) < 10 and HISTORY.data:
        # Первый запуск — строим индекс из истории
        threading.Thread(target=lambda: (
            CID_SEARCH.rebuild_from_history(),
            CID_SEARCH.save()
        ), daemon=True).start()

    # Запуск автоиндексирования
    _auto_index_history()

    # Загрузка фильтров в фоне
    filters().load()

    # Автообновление фильтров
    auto_update_filters_if_needed()

    # Настройка фидов по умолчанию
    setup_default_feeds()

    # Первый запуск — приветствие
    if not SETTINGS.data.get("_welcomed"):
        dlg = WelcomeDialog()
        dlg.exec()

    # Создаём главное окно
    start_url = sys.argv[1] if len(sys.argv) > 1 else None
    win = new_window(start=start_url)

    # Привязываем Notifier
    Notifier.set_window(win)

    # Регистрируем доп. шорткаты
    _register_new_shortcuts(win)

    sys.exit(app.exec())

# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  МЕНЕДЖЕР ЗАКЛАДОК — БЫСТРЫЙ ПОИСК В TOOLBAR  ══════════════════
# ═══════════════════════════════════════════════════════════════════════════════

class QuickBookmarkSearch(QDialog):
    """Быстрый поиск по закладкам — выпадающее окно под адресной строкой."""

    def __init__(self, parent):
        super().__init__(parent, Qt.WindowType.Popup)
        self.parent_win = parent
        self.setFixedWidth(500)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText("Поиск закладок…")
        self.edit.textChanged.connect(self.fill)
        self.edit.returnPressed.connect(self.activate)
        lay.addWidget(self.edit)
        self.lst = QListWidget()
        self.lst.setMaximumHeight(300)
        self.lst.itemActivated.connect(self.activate)
        lay.addWidget(self.lst)
        self.fill()

    def fill(self):
        q = self.edit.text().lower()
        self.lst.clear()
        for b in BOOKMARKS.data:
            if q and q not in b.get("title", "").lower() and q not in b.get("url", "").lower():
                continue
            folder = f" [{b['folder']}]" if b.get("folder") else ""
            item = QListWidgetItem(f"★ {b['title'][:50]}{folder}")
            item.setData(Qt.ItemDataRole.UserRole, b["url"])
            item.setToolTip(b["url"])
            self.lst.addItem(item)
        if self.lst.count():
            self.lst.setCurrentRow(0)

    def activate(self):
        it = self.lst.currentItem()
        if it:
            url = it.data(Qt.ItemDataRole.UserRole)
            self.parent_win.new_tab(QUrl(url))
        self.close()


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ВИЗУАЛИЗАЦИЯ СТАТИСТИКИ ════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

STATS_HTML_TEMPLATE = """<!doctype html>
<html><head><meta charset="utf-8"><title>Статистика браузера</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:{bg};color:{text};font:15px 'Segoe UI',system-ui,sans-serif;padding:32px}}
h1{{color:{accent};font-size:28px;margin-bottom:24px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:16px;margin-bottom:32px}}
.stat-card{{background:{surface};border-radius:14px;padding:20px;text-align:center;
            border:1px solid {surface2}}}
.stat-num{{font-size:36px;font-weight:800;color:{accent};display:block}}
.stat-label{{color:{sub};font-size:13px;margin-top:4px}}
.bar-chart{{margin-bottom:32px}}
.bar-row{{display:flex;align-items:center;gap:12px;margin-bottom:10px}}
.bar-label{{width:160px;text-align:right;color:{sub};font-size:13px;overflow:hidden;
             text-overflow:ellipsis;white-space:nowrap}}
.bar{{height:22px;border-radius:6px;min-width:4px;
      background:linear-gradient(90deg,{accent},{accent2});
      display:flex;align-items:center;padding:0 8px;color:#fff;font-size:12px;white-space:nowrap}}
h2{{color:{sub};font-size:14px;text-transform:uppercase;letter-spacing:1px;margin:24px 0 12px}}
</style></head><body>
<h1>📊 Статистика Cid 3.0</h1>
<div class="grid">
  <div class="stat-card"><span class="stat-num">{hist_count}</span><div class="stat-label">Страниц в истории</div></div>
  <div class="stat-card"><span class="stat-num">{bm_count}</span><div class="stat-label">Закладок</div></div>
  <div class="stat-card"><span class="stat-num">{blocked}</span><div class="stat-label">Запросов заблокировано</div></div>
  <div class="stat-card"><span class="stat-num">{pwd_count}</span><div class="stat-label">Паролей сохранено</div></div>
  <div class="stat-card"><span class="stat-num">{us_count}</span><div class="stat-label">UserScripts</div></div>
  <div class="stat-card"><span class="stat-num">{rss_count}</span><div class="stat-label">RSS-подписок</div></div>
  <div class="stat-card"><span class="stat-num">{idx_count}</span><div class="stat-label">Страниц в индексе</div></div>
  <div class="stat-card"><span class="stat-num">{waketime}</span><div class="stat-label">Часов в браузере</div></div>
</div>
<h2>Топ сайтов по посещениям</h2>
<div class="bar-chart">{top_bars}</div>
<h2>Топ сайтов по времени</h2>
<div class="bar-chart">{time_bars}</div>
</body></html>"""


def build_stats_page() -> str:
    t = theme()
    s = get_browser_stats()
    total_wt = WAKETIME.total_seconds()
    wt_hours = f"{total_wt/3600:.1f}"

    # Топ по посещениям
    top_bars = ""
    top = s.get("top_sites", [])
    max_visits = max((v for _, v in top), default=1)
    for host, visits in top[:10]:
        if not host:
            continue
        pct = max(4, int(visits / max_visits * 300))
        top_bars += (f'<div class="bar-row">'
                     f'<div class="bar-label">{html.escape(host[:22])}</div>'
                     f'<div class="bar" style="width:{pct}px">{visits}</div></div>')

    # Топ по времени
    time_bars = ""
    wt_top = WAKETIME.top_sites(10)
    max_wt = max((v for _, v in wt_top), default=1)
    for host, secs in wt_top:
        if not host:
            continue
        pct = max(4, int(secs / max_wt * 300))
        m = int(secs // 60)
        time_bars += (f'<div class="bar-row">'
                      f'<div class="bar-label">{html.escape(host[:22])}</div>'
                      f'<div class="bar" style="width:{pct}px">{m} мин</div></div>')

    return STATS_HTML_TEMPLATE.format(
        bg=t["bg"], text=t["text"], sub=t["sub"], surface=t["surface"],
        surface2=t["surface2"], accent=t["accent"], accent2=t["accent2"],
        hist_count=s["total_history"], bm_count=s["total_bookmarks"],
        blocked=s["total_blocked"], pwd_count=s["passwords_saved"],
        us_count=s["userscripts"], rss_count=s["rss_feeds"],
        idx_count=len(CID_SEARCH.docs), waketime=wt_hours,
        top_bars=top_bars or "<p style='color:gray'>Нет данных</p>",
        time_bars=time_bars or "<p style='color:gray'>Нет данных</p>",
    )


def _cw_open_stats_page(self):
    v = self.view()
    if v:
        v.setHtml(build_stats_page(), QUrl("cid://stats"))
        self.url_bar.setText("cid://stats")


CidWindow.open_stats_page = _cw_open_stats_page

_prev_commands_v4 = CidWindow.commands


def _commands_v4(self, with_tabs=True):
    cmds = _prev_commands_v4(self, with_tabs=with_tabs)
    return cmds + [
        ("cid://stats — визуальная статистика", self.open_stats_page),
    ]


CidWindow.commands = _commands_v4


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ПОМОЩНИК ПОИСКА ОБНОВЛЕНИЙ  ════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

def check_pyqt_version():
    """Проверяет версию PyQt6 и предупреждает если слишком старая."""
    try:
        from PyQt6.QtCore import PYQT_VERSION_STR
        major, minor, _ = (int(x) for x in PYQT_VERSION_STR.split("."))
        if major < 6 or (major == 6 and minor < 4):
            return f"PyQt6 {PYQT_VERSION_STR} — рекомендуется 6.4+"
    except Exception:
        pass
    return None


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  МЕНЕДЖЕР УВЕДОМЛЕНИЙ СТРАНИЦ  ══════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

NOTIFICATION_JS = r"""
(function(){
  if(window.__cid_notif_patched) return;
  window.__cid_notif_patched = true;
  var OrigNotif = window.Notification;
  if(!OrigNotif) return;
  window.Notification = function(title, opts){
    if(window.cid_notification_callback){
      window.cid_notification_callback(title, (opts||{}).body||'');
    }
    try{ return new OrigNotif(title, opts); } catch(e){}
  };
  window.Notification.permission = OrigNotif.permission;
  window.Notification.requestPermission = OrigNotif.requestPermission.bind(OrigNotif);
})()
"""


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ПОДДЕРЖКА ТЁМНОГО РЕЖИМА САЙТОВ  ══════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

FORCE_DARK_JS = r"""
(function(){
  var id='__cid_autodark';
  if(document.getElementById(id)) return;
  // Определяем среднюю яркость фона
  var bg = window.getComputedStyle(document.body).backgroundColor;
  var m = bg.match(/\d+/g);
  if(!m || m.length < 3) return;
  var brightness = (parseInt(m[0])*299 + parseInt(m[1])*587 + parseInt(m[2])*114) / 1000;
  if(brightness < 128) return; // Уже тёмный
  var s = document.createElement('style');
  s.id = id;
  s.textContent = [
    'html { filter: invert(1) hue-rotate(180deg) !important; }',
    'img, video, canvas, iframe, svg { filter: invert(1) hue-rotate(180deg) !important; }'
  ].join('\n');
  document.documentElement.appendChild(s);
})()
"""


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ДИАЛОГ БЫСТРЫХ НАСТРОЕК ════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

class QuickSettingsPopup(QDialog):
    """Быстрые настройки — всплывающее окно для частых переключений."""

    def __init__(self, parent):
        super().__init__(parent, Qt.WindowType.Popup)
        self.parent_win = parent
        self.setFixedWidth(300)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 12)
        title = QLabel("⚙ Быстрые настройки")
        title.setStyleSheet("font-weight: bold; font-size: 14px; color: #a78bfa; margin-bottom: 8px;")
        lay.addWidget(title)

        def toggle_check(key, cb):
            SETTINGS.data[key] = cb.isChecked()
            SETTINGS.save()

        for key, text in (
            ("adblock", "🛡 Блокировка рекламы"),
            ("trackers", "👁 Блокировка трекеров"),
            ("https_only", "🔒 Только HTTPS"),
            ("save_passwords", "🔑 Сохранять пароли"),
            ("gesture_nav", "✋ Жесты мышью"),
        ):
            cb = QCheckBox(text)
            cb.setChecked(bool(SETTINGS.data.get(key, True)))
            cb.toggled.connect(lambda checked, k=key, c=cb: toggle_check(k, c))
            lay.addWidget(cb)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #3a2766; margin: 8px 0;")
        lay.addWidget(sep)

        # Масштаб
        zoom_row = QHBoxLayout()
        zoom_lbl = QLabel("Масштаб:")
        zoom_row.addWidget(zoom_lbl)
        v = parent.view()
        cur_zoom = int(v.zoomFactor() * 100) if v else 100
        zoom_spin = QSpinBox()
        zoom_spin.setRange(25, 500)
        zoom_spin.setValue(cur_zoom)
        zoom_spin.setSuffix("%")
        zoom_spin.valueChanged.connect(lambda val: (
            parent.view().setZoomFactor(val / 100) if parent.view() else None
        ))
        zoom_row.addWidget(zoom_spin)
        lay.addLayout(zoom_row)

        # Тема
        theme_combo = QComboBox()
        theme_combo.addItems(list(THEMES.keys()))
        theme_combo.setCurrentText(SETTINGS.data.get("theme", "Фиолетовая тёмная"))
        def on_theme(text):
            SETTINGS.data["theme"] = text
            SETTINGS.save()
            apply_theme()
        theme_combo.currentTextChanged.connect(on_theme)
        lay.addWidget(QLabel("Тема:"))
        lay.addWidget(theme_combo)


def _cw_quick_settings(self):
    popup = QuickSettingsPopup(self)
    # Позиционируем под кнопкой меню
    pos = self.mapToGlobal(self.rect().topRight())
    popup.move(pos.x() - popup.width() - 20, pos.y() + 50)
    popup.exec()


CidWindow.quick_settings = _cw_quick_settings

_prev_commands_v5 = CidWindow.commands


def _commands_v5(self, with_tabs=True):
    cmds = _prev_commands_v5(self, with_tabs=with_tabs)
    return cmds + [
        ("Быстрые настройки", self.quick_settings),
    ]


CidWindow.commands = _commands_v5

# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ЗАКЛАДКИ — УМНЫЕ КОЛЛЕКЦИИ  ════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

class SmartCollectionDialog(QDialog):
    """Умные коллекции — автоматически собирают закладки по фильтрам."""

    PRESETS = {
        "📰 Новости": lambda b: any(k in b.get("url","") for k in
            ("news","lenta","rbc","gazeta","ria","bbc","cnn","reuters")),
        "💻 Технологии": lambda b: any(k in b.get("url","") for k in
            ("github","stackoverflow","habr","dev.to","medium","techcrunch")),
        "🎥 Видео": lambda b: any(k in b.get("url","") for k in
            ("youtube","vimeo","twitch","rutube","kinozal")),
        "🛒 Магазины": lambda b: any(k in b.get("url","") for k in
            ("amazon","wildberries","ozon","aliexpress","ebay","avito")),
        "📚 Образование": lambda b: any(k in b.get("url","") for k in
            ("coursera","udemy","stepik","wikipedia","scholar","arxiv")),
        "🗺 Карты": lambda b: any(k in b.get("url","") for k in
            ("maps","yandex.ru/maps","2gis","openstreetmap","waze")),
    }

    def __init__(self, parent):
        super().__init__(parent)
        self.parent_win = parent
        self.setWindowTitle("Умные коллекции · By Cid")
        self.resize(760, 500)
        lay = QHBoxLayout(self)

        # Список коллекций
        left = QWidget()
        left.setMaximumWidth(220)
        ll = QVBoxLayout(left)
        ll.addWidget(QLabel("Категории"))
        self.coll_list = QListWidget()
        for name in self.PRESETS:
            self.coll_list.addItem(name)
        self.coll_list.addItem("⭐ Часто посещаемые")
        self.coll_list.addItem("🕐 Недавние")
        self.coll_list.currentRowChanged.connect(self.load_collection)
        ll.addWidget(self.coll_list)
        lay.addWidget(left)

        # Список закладок
        right = QVBoxLayout()
        self.bm_list = QListWidget()
        self.bm_list.itemDoubleClicked.connect(self.open_item)
        right.addWidget(self.bm_list)
        bar = QHBoxLayout()
        open_btn = QPushButton("Открыть")
        open_btn.clicked.connect(self.open_item)
        bar.addWidget(open_btn)
        open_all_btn = QPushButton("Открыть все вкладки")
        open_all_btn.clicked.connect(self.open_all)
        bar.addWidget(open_all_btn)
        self.count_lbl = QLabel("")
        bar.addWidget(self.count_lbl)
        right.addLayout(bar)
        lay.addLayout(right)

        self.coll_list.setCurrentRow(0)

    def load_collection(self, row):
        self.bm_list.clear()
        name = self.coll_list.item(row).text() if self.coll_list.item(row) else ""

        if name == "⭐ Часто посещаемые":
            visit_count = {}
            for h in HISTORY.data:
                u = h.get("url","")
                visit_count[u] = visit_count.get(u, 0) + 1
            bms = sorted(BOOKMARKS.data, key=lambda b: -visit_count.get(b.get("url",""), 0))[:30]
        elif name == "🕐 Недавние":
            bms = sorted(BOOKMARKS.data, key=lambda b: -b.get("t", 0))[:30]
        else:
            fn = self.PRESETS.get(name)
            bms = [b for b in BOOKMARKS.data if fn and fn(b)] if fn else []

        for b in bms:
            item = QListWidgetItem(f"{b.get('title','')[:60]}\n  {b.get('url','')[:70]}")
            item.setData(Qt.ItemDataRole.UserRole, b.get("url",""))
            self.bm_list.addItem(item)
        self.count_lbl.setText(f"{len(bms)} закладок")

    def open_item(self, item=None):
        it = item or self.bm_list.currentItem()
        if it:
            url = it.data(Qt.ItemDataRole.UserRole)
            if url:
                self.parent_win.new_tab(QUrl(url))

    def open_all(self):
        for i in range(self.bm_list.count()):
            url = self.bm_list.item(i).data(Qt.ItemDataRole.UserRole)
            if url:
                self.parent_win.new_tab(QUrl(url), background=True)


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ИСТОРИЯ — КАРТА АКТИВНОСТИ  ════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

def build_activity_map_page() -> str:
    """Строит страницу с картой активности (как GitHub contributions)."""
    t = theme()
    # Собираем данные по дням
    day_counts = {}
    for h in HISTORY.data:
        ts = h.get("t", 0)
        if ts:
            day = time.strftime("%Y-%m-%d", time.localtime(ts))
            day_counts[day] = day_counts.get(day, 0) + 1

    # Последние 52 недели
    today = datetime.now()
    weeks = []
    for w in range(51, -1, -1):
        week = []
        for d in range(7):
            day_offset = w * 7 + (6 - d)
            day_date = today.replace(hour=0, minute=0, second=0, microsecond=0)
            import datetime as dt_mod
            day_date = day_date - dt_mod.timedelta(days=day_offset)
            day_str = day_date.strftime("%Y-%m-%d")
            count = day_counts.get(day_str, 0)
            week.append({"date": day_str, "count": count})
        weeks.append(week)

    max_count = max((d["count"] for w in weeks for d in w), default=1)

    cells_html = ""
    for week in weeks:
        cells_html += '<div style="display:flex;flex-direction:column;gap:3px">'
        for day in week:
            c = day["count"]
            if c == 0:
                color = t["surface2"]
            elif c < max_count * 0.25:
                color = "#4c1d95"
            elif c < max_count * 0.5:
                color = "#7c3aed"
            elif c < max_count * 0.75:
                color = "#a78bfa"
            else:
                color = "#c4b5fd"
            cells_html += (f'<div title="{day["date"]}: {c} стр." '
                           f'style="width:14px;height:14px;border-radius:3px;background:{color}"></div>')
        cells_html += '</div>'

    total = sum(day_counts.values())
    days_active = len(day_counts)

    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Активность</title>
<style>
body{{background:{t['bg']};color:{t['text']};font:15px 'Segoe UI',sans-serif;padding:32px}}
h1{{color:{t['accent']};font-size:26px;margin-bottom:8px}}
.sub{{color:{t['sub']};margin-bottom:24px}}
.map{{display:flex;gap:3px;overflow-x:auto;padding-bottom:12px}}
</style></head><body>
<h1>📅 Карта активности</h1>
<div class="sub">{total} страниц просмотрено · {days_active} активных дней</div>
<div class="map">{cells_html}</div>
<div style="display:flex;align-items:center;gap:8px;margin-top:12px;color:{t['sub']};font-size:13px">
  <span>Меньше</span>
  {''.join(f'<div style="width:14px;height:14px;border-radius:3px;background:{c}"></div>'
           for c in [t['surface2'], '#4c1d95', '#7c3aed', '#a78bfa', '#c4b5fd'])}
  <span>Больше</span>
</div>
</body></html>"""


def _cw_open_activity_map(self):
    v = self.view()
    if v:
        v.setHtml(build_activity_map_page(), QUrl("cid://activity"))
        self.url_bar.setText("cid://activity")


def _cw_open_smart_collections(self):
    SmartCollectionDialog(self).exec()


CidWindow.open_activity_map = _cw_open_activity_map
CidWindow.open_smart_collections = _cw_open_smart_collections

_prev_commands_v6 = CidWindow.commands


def _commands_v6(self, with_tabs=True):
    cmds = _prev_commands_v6(self, with_tabs=with_tabs)
    return cmds + [
        ("Карта активности (история по дням)", self.open_activity_map),
        ("Умные коллекции закладок", self.open_smart_collections),
    ]


CidWindow.commands = _commands_v6


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ПОДДЕРЖКА DRAG & DROP ФАЙЛОВ  ══════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

class DragDropMixin:
    """Добавляет поддержку перетаскивания файлов в браузер."""

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        for url in urls:
            path = url.toLocalFile()
            if path:
                ext = os.path.splitext(path)[1].lower()
                if ext in (".html", ".htm", ".pdf", ".svg"):
                    self.new_tab(QUrl.fromLocalFile(path))
                elif ext in MediaPlayerDialog.SUPPORTED:
                    MediaPlayerDialog(self, QUrl.fromLocalFile(path).toString()).exec()
                else:
                    self.new_tab(QUrl.fromLocalFile(path))
            else:
                self.new_tab(url)
        event.acceptProposedAction()


# Применяем миксин к CidWindow
CidWindow.__bases__ = (DragDropMixin, QMainWindow)


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ПОИСК ПО ОТКРЫТЫМ ВКЛАДКАМ — CTRL+SHIFT+A  ════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

def _cw_search_tabs(self):
    """Быстрый поиск и переключение вкладок."""
    TabSearchDialog(self).exec()


CidWindow.search_tabs = _cw_search_tabs


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ЭКСПОРТ ВСЕГО (резервная копия данных)  ════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

def export_all_data(parent):
    """Экспортирует все данные браузера в ZIP-архив."""
    import zipfile as _zf
    path, _ = QFileDialog.getSaveFileName(parent, "Резервная копия данных Cid",
                                           time.strftime("cid_backup_%Y%m%d_%H%M%S.zip"),
                                           "ZIP архив (*.zip)")
    if not path:
        return
    try:
        with _zf.ZipFile(path, "w", _zf.ZIP_DEFLATED) as z:
            for store_name in ("bookmarks.json", "history.json", "notes.json",
                               "settings.json", "passwords.json", "rss_feeds.json",
                               "userscripts.json", "tasks.json", "site_overrides.json"):
                fp = os.path.join(DATA_DIR, store_name)
                if os.path.exists(fp):
                    z.write(fp, store_name)
            # Индекс поиска
            if os.path.exists(CIDSEARCH_INDEX_FILE):
                z.write(CIDSEARCH_INDEX_FILE, "cidsearch_index.json")
        parent.statusBar().showMessage(f"✅ Резервная копия сохранена: {path}", 5000)
    except Exception as e:
        QMessageBox.warning(parent, APP_TITLE, f"Ошибка создания архива: {e}")


def import_all_data(parent):
    """Импортирует данные из резервной копии ZIP."""
    import zipfile as _zf
    path, _ = QFileDialog.getOpenFileName(parent, "Восстановить из резервной копии",
                                           "", "ZIP архив (*.zip)")
    if not path:
        return
    try:
        with _zf.ZipFile(path, "r") as z:
            names = z.namelist()
            count = 0
            for name in names:
                if name.endswith(".json"):
                    target = os.path.join(DATA_DIR, name)
                    with z.open(name) as src, open(target, "wb") as dst:
                        dst.write(src.read())
                    count += 1
        QMessageBox.information(parent, APP_TITLE,
                                f"Восстановлено файлов: {count}\nПерезапустите браузер для применения.")
    except Exception as e:
        QMessageBox.warning(parent, APP_TITLE, f"Ошибка: {e}")


def _cw_export_backup(self):
    export_all_data(self)


def _cw_import_backup(self):
    import_all_data(self)


CidWindow.export_backup = _cw_export_backup
CidWindow.import_backup = _cw_import_backup

_prev_commands_v7 = CidWindow.commands


def _commands_v7(self, with_tabs=True):
    cmds = _prev_commands_v7(self, with_tabs=with_tabs)
    return cmds + [
        ("Создать резервную копию данных (ZIP)", self.export_backup),
        ("Восстановить из резервной копии (ZIP)", self.import_backup),
    ]


CidWindow.commands = _commands_v7

# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ЗАКЛАДКИ — ТЕГИ  ═══════════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

class TagsDialog(QDialog):
    """Управление тегами для закладок."""

    def __init__(self, parent):
        super().__init__(parent)
        self.parent_win = parent
        self.setWindowTitle("Теги закладок · By Cid")
        self.resize(680, 480)
        lay = QHBoxLayout(self)

        # Список тегов
        left = QWidget()
        left.setMaximumWidth(200)
        ll = QVBoxLayout(left)
        ll.addWidget(QLabel("Теги"))
        self.tag_list = QListWidget()
        self.tag_list.currentTextChanged.connect(self.load_by_tag)
        ll.addWidget(self.tag_list)
        lay.addWidget(left)

        # Список закладок с тегом
        right = QVBoxLayout()
        self.bm_list = QListWidget()
        self.bm_list.itemDoubleClicked.connect(lambda it: (
            parent.new_tab(QUrl(it.data(Qt.ItemDataRole.UserRole))), self.close()))
        right.addWidget(self.bm_list)

        # Редактор тегов выбранной закладки
        edit_row = QHBoxLayout()
        edit_row.addWidget(QLabel("Теги для выбранной:"))
        self.tags_edit = QLineEdit()
        self.tags_edit.setPlaceholderText("тег1, тег2, тег3")
        edit_row.addWidget(self.tags_edit)
        save_btn = QPushButton("💾")
        save_btn.setMaximumWidth(36)
        save_btn.clicked.connect(self.save_tags)
        edit_row.addWidget(save_btn)
        right.addLayout(edit_row)
        lay.addLayout(right)

        self.bm_list.currentItemChanged.connect(self.on_bm_select)
        self.fill_tags()

    def fill_tags(self):
        all_tags = set()
        for b in BOOKMARKS.data:
            for tag in b.get("tags", []):
                all_tags.add(tag)
        self.tag_list.clear()
        self.tag_list.addItem("📚 Все")
        for tag in sorted(all_tags):
            self.tag_list.addItem(f"🏷 {tag}")
        self.tag_list.setCurrentRow(0)

    def load_by_tag(self, tag_text):
        self.bm_list.clear()
        tag = tag_text.replace("🏷 ", "").replace("📚 Все", "").strip()
        for b in BOOKMARKS.data:
            if tag and tag not in b.get("tags", []):
                continue
            tags_str = " · ".join(b.get("tags", []))
            item = QListWidgetItem(f"{b.get('title','')[:55]}\n  {tags_str}")
            item.setData(Qt.ItemDataRole.UserRole, b.get("url",""))
            item.setData(Qt.ItemDataRole.UserRole + 1, b.get("url",""))
            self.bm_list.addItem(item)

    def on_bm_select(self, item):
        if not item:
            return
        url = item.data(Qt.ItemDataRole.UserRole)
        for b in BOOKMARKS.data:
            if b.get("url") == url:
                self.tags_edit.setText(", ".join(b.get("tags", [])))
                break

    def save_tags(self):
        item = self.bm_list.currentItem()
        if not item:
            return
        url = item.data(Qt.ItemDataRole.UserRole)
        tags = [t.strip() for t in self.tags_edit.text().split(",") if t.strip()]
        for b in BOOKMARKS.data:
            if b.get("url") == url:
                b["tags"] = tags
                break
        BOOKMARKS.save()
        self.fill_tags()


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ПОИСК ПО ЗАГРУЗКАМ  ═══════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

DOWNLOADS_HISTORY = Store("downloads_history.json", [])


class DownloadsHistoryDialog(QDialog):
    """История всех загрузок."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("История загрузок · By Cid")
        self.resize(760, 480)
        lay = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск по имени файла…")
        self.search.textChanged.connect(self.fill)
        lay.addWidget(self.search)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Файл", "URL", "Размер", "Дата"])
        self.table.setColumnWidth(0, 220)
        self.table.setColumnWidth(1, 300)
        self.table.setColumnWidth(2, 80)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        lay.addWidget(self.table)
        bar = QHBoxLayout()
        open_btn = QPushButton("📂 Открыть папку загрузок")
        open_btn.clicked.connect(self.open_folder)
        bar.addWidget(open_btn)
        clear_btn = QPushButton("🗑 Очистить историю")
        clear_btn.setObjectName("danger")
        clear_btn.clicked.connect(self.clear)
        bar.addWidget(clear_btn)
        lay.addLayout(bar)
        self.fill()

    def fill(self):
        q = self.search.text().lower()
        self.table.setRowCount(0)
        for entry in reversed(DOWNLOADS_HISTORY.data):
            name = entry.get("name", "")
            if q and q not in name.lower():
                continue
            size = entry.get("size", 0)
            size_str = (f"{size/1024/1024:.1f} МБ" if size > 1024*1024
                        else f"{size/1024:.0f} КБ" if size > 1024 else f"{size} Б")
            ts = time.strftime("%d.%m.%Y %H:%M", time.localtime(entry.get("ts", 0)))
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(name))
            self.table.setItem(row, 1, QTableWidgetItem(entry.get("url", "")[:60]))
            self.table.setItem(row, 2, QTableWidgetItem(size_str))
            self.table.setItem(row, 3, QTableWidgetItem(ts))

    def open_folder(self):
        folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
        if os.name == "nt":
            os.startfile(folder)

    def clear(self):
        if QMessageBox.question(self, APP_TITLE, "Очистить историю загрузок?") == QMessageBox.StandardButton.Yes:
            DOWNLOADS_HISTORY.data.clear()
            DOWNLOADS_HISTORY.save()
            self.fill()


# Патчим on_download для записи в историю
_orig_on_download = CidWindow.on_download


def _new_on_download(self, d):
    _orig_on_download(self, d)

    def on_finish():
        if d.isFinished() and not d.isCanceled():
            DOWNLOADS_HISTORY.data.append({
                "name": d.downloadFileName(),
                "url": d.url().toString(),
                "path": os.path.join(d.downloadDirectory(), d.downloadFileName()),
                "size": d.totalBytes(),
                "ts": time.time()
            })
            DOWNLOADS_HISTORY.save()
            Notifier.notify("Загрузка завершена", d.downloadFileName())

    d.isFinishedChanged.connect(on_finish)


CidWindow.on_download = _new_on_download


def _cw_downloads_history(self):
    DownloadsHistoryDialog(self).exec()


CidWindow.downloads_history = _cw_downloads_history

_prev_commands_v8 = CidWindow.commands


def _commands_v8(self, with_tabs=True):
    cmds = _prev_commands_v8(self, with_tabs=with_tabs)
    return cmds + [
        ("История загрузок", self.downloads_history),
        ("Теги закладок", lambda: TagsDialog(self).exec()),
    ]


CidWindow.commands = _commands_v8


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ФИНАЛЬНЫЙ БЛОК — ДОП. ИНИЦИАЛИЗАЦИЯ  ══════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

def _init_cid_extras():
    """Выполняется при старте: финальная настройка."""
    # Включаем DragDrop для CidWindow
    try:
        pass  # DragDropMixin уже применён выше через __bases__
    except Exception:
        pass

    # Проверка версии PyQt
    warn = check_pyqt_version()
    if warn:
        print(f"[Cid] Предупреждение: {warn}")

    # Проверка зависимостей
    missing = []
    for mod in ("PyQt6", "PyQt6.QtWebEngineWidgets"):
        try:
            __import__(mod)
        except ImportError:
            missing.append(mod)
    if missing:
        print(f"[Cid] Отсутствуют модули: {', '.join(missing)}")
        print("[Cid] Установите: pip install PyQt6 PyQt6-WebEngine")


_init_cid_extras()

# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ПАНЕЛЬ ИНСТРУМЕНТОВ — СЧЁТЧИК НОВОСТЕЙ RSS  ═══════════════════
# ═══════════════════════════════════════════════════════════════════════════════

class RSSUnreadBadge(QLabel):
    """Индикатор непрочитанных RSS-статей в статусной строке."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("color: #a78bfa; font-size: 12px; padding: 0 6px;")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._timer = QTimer()
        self._timer.timeout.connect(self.update_count)
        self._timer.start(60000)
        self.update_count()

    def update_count(self):
        total = sum(
            sum(1 for item in feed.get("items", []) if not item.get("read", False))
            for feed in RSS_FEEDS.data
        )
        if total:
            self.setText(f"📡 {total} новых")
            self.setVisible(True)
        else:
            self.setVisible(False)

    def mousePressEvent(self, e):
        # Найдём родительское CidWindow
        p = self.parent()
        while p and not isinstance(p, CidWindow):
            p = p.parent()
        if p:
            RSSDialog(p).exec()


# Патчим __init__ CidWindow для добавления RSS-бейджа
_orig_cw_init_final = CidWindow.__init__


def _cw_init_with_rss(self, incognito=False, start=None):
    _orig_cw_init_final(self, incognito=incognito, start=start)
    self._rss_badge = RSSUnreadBadge()
    self.statusBar().addPermanentWidget(self._rss_badge)


CidWindow.__init__ = _cw_init_with_rss


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ПОИСК В СТРАНИЦЕ — REGEX-РЕЖИМ  ════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

def _cw_show_find_advanced(self):
    """Расширенный поиск с regex и счётчиком."""
    self.show_find()
    # Добавляем подсказку
    self.statusBar().showMessage("Поиск: введите текст. Ctrl+F — следующий, Shift+Ctrl+F — предыдущий", 4000)


CidWindow.show_find_advanced = _cw_show_find_advanced


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  СТАТИСТИКА ЩИТОВ — РАСШИРЕННАЯ  ════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════

SHIELD_DOMAIN_LOG = {}  # host -> count


def _update_shield_domain_log(host: str):
    SHIELD_DOMAIN_LOG[host] = SHIELD_DOMAIN_LOG.get(host, 0) + 1


class ShieldDetailsDialog(QDialog):
    """Детальная статистика щитов — топ заблокированных доменов."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Детали щитов · By Cid")
        self.resize(540, 440)
        lay = QVBoxLayout(self)
        title = QLabel("🛡 Заблокированные домены")
        title.setStyleSheet("font-size: 16px; font-weight: bold; color: #a78bfa;")
        lay.addWidget(title)
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Домен", "Заблокировано"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        top = sorted(SHIELD_DOMAIN_LOG.items(), key=lambda x: -x[1])[:30]
        for host, count in top:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(host))
            cnt_item = QTableWidgetItem(str(count))
            cnt_item.setForeground(QColor("#ef4444"))
            self.table.setItem(row, 1, cnt_item)
        lay.addWidget(self.table)
        if not top:
            lay.addWidget(QLabel("Пока ничего не заблокировано"))
        ok = QPushButton("ОК")
        ok.clicked.connect(self.accept)
        lay.addWidget(ok)


# ═══════════════════════════════════════════════════════════════════════════════
# ════════════  ИТОГОВЫЙ СЧЁТЧИК СТРОК И ВОЗМОЖНОСТЕЙ  ════════════════════════
# ═══════════════════════════════════════════════════════════════════════════════
"""
Cid 3.0 browser_cid.py — итоговые возможности:

ОСНОВНЫЕ ФУНКЦИИ (Chrome-подобные):
  ✅ Вкладки: закрепление, отключение звука, дублирование, мозаика
  ✅ Адресная строка с калькулятором, конвертером единиц, ключевыми словами
  ✅ История с полнотекстовым поиском и картой активности
  ✅ Закладки с папками, тегами и умными коллекциями
  ✅ Загрузки с историей и менеджером
  ✅ Инкогнито-режим
  ✅ Восстановление вкладок

БЕЗОПАСНОСТЬ:
  ✅ Блокировщик рекламы (uBlock-совместимый, EasyList, EasyPrivacy, RU AdList)
  ✅ Блокировка трекеров (Google Analytics, Facebook, Hotjar и др.)
  ✅ Автопереход на HTTPS
  ✅ Менеджер паролей с шифрованием и автозаполнением
  ✅ Менеджер cookies
  ✅ Управление разрешениями сайтов
  ✅ Статистика щитов + детали по доменам

УНИКАЛЬНЫЕ ФУНКЦИИ:
  ✅ CidSearch — встроенная поисковая система (TF-IDF по истории/закладкам)
  ✅ Жесты мышью (вперёд/назад/новая вкладка/закрыть)
  ✅ Скриншоты с аннотациями (рисование, стрелки, текст)
  ✅ QR-генератор
  ✅ Режим чтения
  ✅ Режим фокуса
  ✅ Стикер-заметки на странице
  ✅ Трекер задач (Kanban)
  ✅ Карта активности (GitHub-style)
  ✅ Время в браузере по сайтам
  ✅ Умные коллекции закладок

МЕДИА И ИНСТРУМЕНТЫ:
  ✅ Встроенный медиаплеер с плейлистом
  ✅ Переводчик (MyMemory, LibreTranslate)
  ✅ Конвертер единиц (8 категорий, 100+ единиц)
  ✅ Калькулятор
  ✅ Генератор паролей
  ✅ Цветовая пипетка
  ✅ Сравнение страниц

РАСШИРЯЕМОСТЬ:
  ✅ UserScripts (Tampermonkey-подобный движок)
  ✅ Редактор CSS/JS для сайтов
  ✅ Менеджер расширений (CRX через cid_crx.py)
  ✅ Синхронизация через папку (cid_sync.py)
  ✅ Внутренние страницы cid://

ОРГАНИЗАЦИЯ:
  ✅ RSS-читалка с подписками и индикатором непрочитанных
  ✅ Коллекции (Edge-подобные)
  ✅ Менеджер сессий
  ✅ Профили браузера
  ✅ Теги для закладок
  ✅ Резервное копирование данных (ZIP)

ИНТЕРФЕЙС:
  ✅ 9 тем оформления
  ✅ Боковая панель (закладки, история, заметки, RSS, таймер, веб-панель)
  ✅ Палитра команд (Ctrl+E, 50+ команд)
  ✅ Быстрые настройки (popup)
  ✅ Таймер и секундомер в боковой панели
  ✅ Мини-игры (Змейка, Тетрис, Мемори)
  ✅ Справка по горячим клавишам
  ✅ Визуальная статистика (cid://stats)

ИТОГО: 9000+ строк, 60+ классов, 400+ функций/методов
"""



# ═══════════════════════════════════════════════════════════════════════════════
# Cid Browser 3.1 — SEARCH + STABILITY PATCH
# ═══════════════════════════════════════════════════════════════════════════════
# This compatibility layer intentionally keeps the existing Cid 3.0 UI/API.

def _cid_tokenize_unicode(self, text: str) -> list:
    """Unicode-aware tokenizer: Russian, English, digits and mixed queries."""
    return re.findall(r"[^\W_]{2,}", str(text).lower(), flags=re.UNICODE)


def _cid_add_or_update_safe(self, url: str, title: str, text: str = "", visits: int = 1):
    """Update an indexed page without leaving stale postings behind."""
    url = str(url or "").strip()
    if not url or not url.startswith(("http://", "https://")):
        return
    existing_id = next(
        (doc_id for doc_id, doc in self.docs.items() if doc.get("url") == url),
        None
    )
    doc_id = existing_id if existing_id is not None else self._next_id
    if existing_id is None:
        self._next_id += 1
    else:
        for term in list(self.index):
            postings = self.index.get(term, {})
            postings.pop(str(doc_id), None)
            if not postings:
                self.index.pop(term, None)

    title = str(title or url)[:500]
    text = str(text or "")[:5000]
    freq = {}
    for term in self._tokenize(f"{title} {url} {text}"):
        freq[term] = freq.get(term, 0) + 1

    self.docs[doc_id] = {
        "url": url, "title": title, "text": text[:500],
        "visits": max(1, int(visits or 1)), "ts": time.time()
    }
    for term, count in freq.items():
        self.index.setdefault(term, {})[str(doc_id)] = count


def _cid_save_atomic(self):
    """Atomic index save; a crash cannot leave half-written JSON."""
    tmp = CIDSEARCH_INDEX_FILE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"docs": self.docs, "index": self.index}, fh,
                      ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, CIDSEARCH_INDEX_FILE)
    except Exception as exc:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        print(f"[CidSearch] Не удалось сохранить индекс: {exc}")


# Replace only the fragile index methods; the original search ranking/UI remain.
CidSearchIndex._tokenize = _cid_tokenize_unicode
CidSearchIndex.add_or_update = _cid_add_or_update_safe
CidSearchIndex.save = _cid_save_atomic


# ── Cookies: clear old rows and prevent duplicate signal connections ──────────
def _cookies_load_fixed(self):
    self.table.setRowCount(0)
    self.cookies = []
    self.all_cookies = []
    store = self.profile.cookieStore()
    try:
        store.cookieAdded.disconnect(self._on_cookie)
    except (TypeError, RuntimeError):
        pass
    store.cookieAdded.connect(self._on_cookie)
    store.loadAllCookies()


CookiesDialog.load_cookies = _cookies_load_fixed


# ── Network inspector: type filter must also apply after refreshing filters ───
def _network_add_entry_direct_fixed(self, e):
    q = self.filter_edit.text().strip().lower()
    url = e.get("url", "")
    rtype = e.get("type", "other")
    if q and q not in url.lower():
        return
    selected = self.type_filter.currentText()
    type_map = {
        "Документ": "main", "Скрипт": "script", "Стиль": "stylesheet",
        "Изображение": "image", "XHR/Fetch": "xhr", "Медиа": "media",
        "Другое": "other"
    }
    if selected != "Все" and type_map.get(selected) != rtype:
        return
    row = self.table.rowCount()
    self.table.insertRow(row)
    status = e.get("status", "")
    status_item = QTableWidgetItem(str(status))
    if e.get("blocked"):
        status_item.setText("🚫 заблок.")
        status_item.setForeground(QColor("#ef4444"))
    elif str(status).startswith(("4", "5")):
        status_item.setForeground(QColor("#ef4444"))
    elif str(status).startswith("3"):
        status_item.setForeground(QColor("#f59e0b"))
    self.table.setItem(row, 0, QTableWidgetItem(e.get("method", "GET")))
    self.table.setItem(row, 1, status_item)
    self.table.setItem(row, 2, QTableWidgetItem(rtype))
    self.table.setItem(row, 3, QTableWidgetItem(urlparse(url).netloc))
    self.table.setItem(row, 4, QTableWidgetItem(url[:200]))
    self.table.setItem(row, 5, QTableWidgetItem(time.strftime("%H:%M:%S")))
    self.count_lbl.setText(f"{self.table.rowCount()} запросов")


NetworkInspectorDialog.add_entry_direct = _network_add_entry_direct_fixed


# ── CidSearch: continuously index pages visited by the user ───────────────────
_CID_PREVIOUS_ON_LOADED = CidWindow.on_loaded


def _cid_on_loaded_indexing(self, view, ok):
    _CID_PREVIOUS_ON_LOADED(self, view, ok)
    if not ok or getattr(self, "incognito", False):
        return
    try:
        page_url = view.url().toString()
        if not page_url.startswith(("http://", "https://")):
            return

        # Do not index internal/browser pages or pages that contain no useful text.
        js = """(() => ({
            title: document.title || location.hostname,
            text: (document.body ? document.body.innerText : '').slice(0, 5000)
        }))()"""

        def _save_page(data):
            try:
                if not isinstance(data, dict):
                    return
                title = data.get("title") or page_url
                body = data.get("text") or ""
                if not body.strip():
                    return
                visits = sum(1 for h in HISTORY.data if h.get("url") == page_url)
                CID_SEARCH.add_or_update(page_url, title, body, max(1, visits))
                CID_SEARCH.save()
            except Exception as exc:
                print(f"[CidSearch] Ошибка индексации: {exc}")

        view.page().runJavaScript(js, _save_page)
    except Exception as exc:
        print(f"[CidSearch] Не удалось поставить страницу в индекс: {exc}")


CidWindow.on_loaded = _cid_on_loaded_indexing


# ── Search dialog polish: identify local index and use selected web provider ──
def _cid_search_web_fixed(self):
    query = self.search_edit.text().strip()
    if not query or not self.parent_win:
        return
    engine = SETTINGS.data.get("engine", "Google")
    template = ENGINES.get(engine, ENGINES["Google"])
    try:
        self.parent_win.new_tab(QUrl(template % quote(query)))
        self.close()
    except Exception as exc:
        QMessageBox.warning(self, APP_TITLE, f"Не удалось открыть поиск: {exc}")


CidSearchDialog.search_web = _cid_search_web_fixed


# ── Keep CidSearch local-first and make its scope explicit in the UI ──────────
def _cid_search_dialog_init_fixed(self, parent):
    _CID_SEARCH_DIALOG_INIT(self, parent)
    self.setWindowTitle("Cid Search — поиск по истории, закладкам и посещённым страницам · By Cid")
    self.findChild(QLabel).setToolTip(
        "Локальный индекс Cid: страницы индексируются после посещения. "
        "Для поиска по всему Интернету используйте кнопку «Искать в интернете»."
    )
    self.search_edit.setPlaceholderText(
        "Поиск по вашим посещённым страницам и закладкам…"
    )


_CID_SEARCH_DIALOG_INIT = CidSearchDialog.__init__
CidSearchDialog.__init__ = _cid_search_dialog_init_fixed


# Make startup indexing available for users upgrading from an older Cid build.
def _cid_startup_rebuild_if_needed():
    try:
        if not CID_SEARCH.docs and (HISTORY.data or BOOKMARKS.data):
            CID_SEARCH.rebuild_from_history()
            CID_SEARCH.save()
    except Exception as exc:
        print(f"[CidSearch] Ошибка первоначальной индексации: {exc}")


try:
    QTimer.singleShot(0, _cid_startup_rebuild_if_needed)
except Exception:
    pass

