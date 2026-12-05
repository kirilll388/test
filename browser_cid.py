# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║  Cid 3.1 — фиолетовый браузер на движке Chromium (Qt WebEngine)              ║
║  Расширенная версия — как настоящий Chrome (+ собственная адресная строка)   ║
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

Kageno   : собственная адресная строка поверх движка. Адресная строка стала отдельным классом
           KagenoBar с подсказками (закладки/история/поиск), строкой-статусом (поисковик,
           калькулятор, конвертер единиц, «сайт найден»), кнопкой звёздочки, индикатором
           соединения и отдельным маленьким окном «Kageno Mini».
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
            "clipboard_monitor": False, "rss_badge": False,
            # Kageno — собственная адресная строка.
            "kageno_enabled": True, "kageno_suggestions": True, "kageno_hints": True,
            "kageno_compact": False, "kageno_mini": False}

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
    /* Kageno — собственная адресная строка */
    QLineEdit#kagenoInput { background: @surface; color: @text; border: 1px solid @surface2;
        border-radius: 17px; padding: 7px 14px; font-size: 14px; }
    QLineEdit#kagenoInput:hover { border-color: @accent; }
    QLineEdit#kagenoInput:focus { border: 2px solid @accent; background: @surface2; }
    QFrame#kagenoBox { background: transparent; border-radius: 17px; }
    QLabel#kagenoLock { color: @sub; font-size: 13px; padding: 0 2px; }
    QLabel#kagenoHint { color: @sub; font-size: 11px; padding: 0 8px; }
    QListWidget#kagenoSug { background: @surface; color: @text; border: 1px solid @surface2;
        border-radius: 10px; padding: 4px; }
    QListWidget#kagenoSug::item { padding: 6px 10px; border-radius: 6px; }
    QListWidget#kagenoSug::item:selected { background: @accent2; color: white; }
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


# ═══════════════════════════════ KAGENO 1.0 ═══════════════════════════════
# Собственная адресная строка: ввод, подсказки, строка-статус, кнопка звёздочки,
# индикатор соединения, мини-адресная строка и профиль настроек.
KAGENO_TITLE = "Kageno · собственная адресная строка"
KAGENO_HINT_SEARCH = "Поиск: %s"
KAGENO_HINT_SITE = "Сайт: %s"
KAGENO_HINT_CALC = "Калькулятор: %s   (Enter — скопировать результат)"
KAGENO_HINT_KEYWORD = "Быстрый поиск «%s» на %s"
KAGENO_HINT_UNIT = "Конвертер единиц: %s   (Enter — вставить результат)"


def kageno_engine_name(template=None):
    template = template or ENGINES.get(SETTINGS.data.get("engine"), ENGINES["Google"])
    for name, tpl in ENGINES.items():
        if tpl == template:
            return name
    return "поиск"


def kageno_host_from_title(text):
    """«ru.wikipedia.org/wiki/…» → «ru.wikipedia.org» — короткое имя сайта.

    Автор текста использует это для строки-подсказки «Сайт: …» в Kageno.
    """
    host = (text or "").split("/")[0].split(":")[0].strip().lower()
    return host[4:] if host.startswith("www.") else host


def kageno_is_url(text):
    """Проверяет, похож ли текст на адрес: домен или явная схема."""
    t = text.strip()
    if not t or " " in t:
        return False
    if "://" in t:
        return True
    host = t.split("/")[0]
    if host.startswith(("localhost", "127.0.0.1")) or host.replace(".", "").replace(":", "").isdigit():
        return True
    return "." in host and not host.endswith(".")


class KagenoTip(QListWidget):
    """Подсказки под адресной строкой (закладки, история, поисковые запросы)."""

    chosen = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("kagenoSug")
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setMouseTracking(True)
        self.setMaximumHeight(300)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.hide()
        self.itemClicked.connect(self._pick)
        self.itemActivated.connect(self._pick)
        self._rows = []

    def _pick(self, item):
        self.chosen.emit(item.data(Qt.ItemDataRole.UserRole) or item.text())
        self.hide()

    def show_rows(self, rows):
        self._rows = rows
        self.clear()
        for icon, title, url in rows:
            it = QListWidgetItem("%s  %s" % (icon, title))
            it.setData(Qt.ItemDataRole.UserRole, url)
            it.setToolTip(url)
            self.addItem(it)
        self.setCurrentRow(0 if rows else -1)
        if rows:
            self.setFixedHeight(min(300, max(1, len(rows)) * 34 + 12))
            self.raise_()
            self.show()
        else:
            self.hide()

    def move_up(self):
        if self.count():
            self.setCurrentRow(max(0, self.currentRow() - 1))

    def move_down(self):
        if self.count():
            self.setCurrentRow(min(self.count() - 1, self.currentRow() + 1))

    def current_value(self):
        it = self.currentItem()
        return it.data(Qt.ItemDataRole.UserRole) if it else None


class KagenoBar(QWidget):
    """Kageno — собственная адресная строка Cid.

    Собирается из: индикатор соединения (lock), поле ввода, строка-статус и звёздочка
    «в закладки». Работает и в компактном режиме (без строки-статуса), нужном для
    мини-окна Kageno Mini.
    """

    submitted = pyqtSignal(str)
    stop_clicked = pyqtSignal()
    star_clicked = pyqtSignal()

    def __init__(self, window, compact=False):
        super().__init__(window)
        self.window = window
        self.compact = compact
        self._history = []
        self._skip_suggest = False
        self._status_text = ""
        self._status_url = ""

        box = QFrame(self)
        box.setObjectName("kagenoBox")
        lay = QHBoxLayout(box)
        lay.setContentsMargins(8, 1, 6, 1)
        lay.setSpacing(4)

        self.lock = QLabel("  ")
        self.lock.setObjectName("kagenoLock")
        self.lock.setToolTip("Состояние соединения: Kageno")
        self.lock.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lock.setMinimumWidth(22)
        lay.addWidget(self.lock)

        self.input = QLineEdit()
        self.input.setObjectName("kagenoInput")
        self.input.setClearButtonEnabled(True)
        self.input.setPlaceholderText(
            "Адрес, запрос, «g кошки», «10 km в mi», «2+2*3»…")
        self.input.installEventFilter(self)
        self.input.textEdited.connect(self.on_typed)
        self.input.returnPressed.connect(self.on_return)
        self.input.cursorPositionChanged.connect(self.on_cursor)
        self.input.mousePressEvent = self._input_click
        lay.addWidget(self.input, 1)

        self.stop_btn = QToolButton()
        self.stop_btn.setText("✕")
        self.stop_btn.setToolTip("Остановить загрузку")
        self.stop_btn.setAutoRaise(True)
        self.stop_btn.hide()
        self.stop_btn.clicked.connect(lambda: self.stop_clicked.emit())
        lay.addWidget(self.stop_btn)

        self.star = QToolButton()
        self.star.setText("☆")
        self.star.setToolTip("В закладки (Ctrl+D) · Kageno")
        self.star.setAutoRaise(True)
        self.star.clicked.connect(lambda: self.star_clicked.emit())
        lay.addWidget(self.star)

        self.badge = QLabel("K")
        self.badge.setToolTip("Kageno — адресная строка Cid")
        self.badge.setStyleSheet(
            "background: %s; color: white; border-radius: 8px; padding: 2px 7px;"
            " font-weight: bold; font-size: 11px;" % theme()["accent2"])
        lay.addWidget(self.badge)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(3)
        outer.addWidget(box)

        self.hint = QLabel("")
        self.hint.setObjectName("kagenoHint")
        if compact:
            self.hint.hide()
        else:
            outer.addWidget(self.hint)

        self.lock.mousePressEvent = self.on_lock_click

        # Подсказки живут отдельным окном, чтобы не растягивать панель.
        self.tips = KagenoTip(self.window)
        self.tips.chosen.connect(self.on_tip_chosen)

    # ───────────── ввод ─────────────
    def eventFilter(self, obj, event):
        if obj is self.input:
            etype = event.type()
            if etype == QEvent.Type.KeyPress:
                key = event.key()
                if key in (Qt.Key.Key_Down, Qt.Key.Key_Up) and self.tips.isVisible():
                    (self.tips.move_down if key == Qt.Key.Key_Down else self.tips.move_up)()
                    return True
                if key == Qt.Key.Key_Escape:
                    self.tips.hide()
                    self.input.clearFocus()
                    return True
                if key == Qt.Key.Key_Tab and self.tips.isVisible():
                    value = self.tips.current_value()
                    if value:
                        self.apply_suggestion(value, focus=False)
                        return True
            elif etype == QEvent.Type.FocusOut:
                QTimer.singleShot(150, self.tips.hide)
            elif etype == QEvent.Type.FocusIn:
                if self.input.text() and not self.tips.isVisible():
                    self.on_typed(self.input.text())
        return super().eventFilter(obj, event)

    def _input_click(self, e):
        self.input.selectAll()
        QLineEdit.mousePressEvent(self.input, e)

    def on_cursor(self, _pos):
        if not SETTINGS.data.get("kageno_enabled", True) or not self.input.hasFocus():
            return
        text = self.input.text()
        if not text:
            return
        self.input.setToolTip(text)

    def kageno_route(self, text):
        """Определяет, как Kageno обойдётся с текущим вводом.

        Возвращает (тип, значение): ('unit', строка) | ('calc', строка)
        | ('keyword', url) | ('url', url) | ('search', url) | ('empty', '')
        """
        t = (text or "").strip()
        if not t:
            return "empty", ""
        word, _, rest = t.partition(" ")
        if word.lower() in KEYWORDS and rest.strip():
            return "keyword", KEYWORDS[word.lower()]
        unit = calc(t)
        if unit is not None:
            if re.match(r"^[\d.,]+\s*[a-zA-Z°]+\s+(in|to|в)", t, re.I):
                return "unit", unit
            return "calc", unit
        if t.startswith(("view-source:", "about:", "file:", "chrome:", "cid:", "data:", "blob:")):
            return "url", t
        if kageno_is_url(t):
            return "url", t if "://" in t else ("http://" + t if t.split("/")[0].startswith(
                ("localhost", "127.0.0.1")) else "https://" + t)
        return "search", ENGINES.get(SETTINGS.data["engine"], ENGINES["Google"]) % quote(t)

    def hint_text(self, text):
        kind, value = self.kageno_route(text)
        if kind == "empty":
            return "Kageno · %s" % (SETTINGS.data.get("engine") or "Google")
        if kind == "calc":
            return KAGENO_HINT_CALC % value
        if kind == "unit":
            return KAGENO_HINT_UNIT % value
        if kind == "keyword":
            word = text.strip().split(" ", 1)[0]
            tpl = KEYWORDS.get(word.lower(), "")
            return KAGENO_HINT_KEYWORD % (word, kageno_engine_name(tpl))
        if kind == "url":
            return KAGENO_HINT_SITE % kageno_host_from_title(value)
        return KAGENO_HINT_SEARCH % (SETTINGS.data.get("engine") or "Google")

    def on_typed(self, text):
        if self._skip_suggest:
            return
        if SETTINGS.data.get("kageno_hints", True):
            self.set_hint(self.hint_text(text) if text else "")
        if not SETTINGS.data.get("kageno_suggestions", True) or not text.strip():
            self.tips.hide()
            return
        self.show_suggestions(text)

    def set_hint(self, text):
        self._status_text = text or ""
        if not self.compact:
            self.hint.setText(self._status_text)

    def set_loading(self, loading):
        self.stop_btn.setVisible(bool(loading))

    # ───────────── подсказки ─────────────
    def show_suggestions(self, text):
        q = text.strip().lower()
        rows = []
        seen = set()

        def add(icon, title, url):
            if url and url not in seen and len(rows) < 8:
                seen.add(url)
                rows.append((icon, title[:70], url))

        for b in BOOKMARKS.data:
            if q in (b.get("title", "") + " " + b.get("url", "")).lower():
                add("★", b.get("title", b["url"]), b["url"])
        for h in reversed(HISTORY.data[-400:]):
            if q in (h.get("title", "") + " " + h.get("url", "")).lower():
                add("🕘", (h.get("title") or h.get("url"))[:70], h["url"])

        kind, _value = self.kageno_route(text)
        if kind == "search":
            add("🔍", "%s — %s" % (text.strip(), SETTINGS.data.get("engine", "Google")),
                ENGINES.get(SETTINGS.data["engine"], ENGINES["Google"]) % quote(text.strip()))
        elif kind in ("url", "keyword"):
            add("→", text.strip(), text.strip())
        elif kind == "calc":
            add("=", "Скопировать результат: %s" % _value, "")
        elif kind == "unit":
            add("⇄", "Вставить результат: %s" % _value, "")

        if not SETTINGS.data.get("kageno_enabled", True):
            rows = rows[:5]
        self.tips.setGeometry(self._tips_geometry())
        self.tips.show_rows(rows)

    def _tips_geometry(self):
        geo = self.input.mapTo(self.window, QPoint(0, self.input.height() + 4))
        width = max(360, self.input.width())
        return QRect(geo.x(), geo.y(), width, 300)

    def on_tip_chosen(self, value):
        if not value:
            return
        if weight_search_value(self.input.text(), value):
            pass
        self.apply_suggestion(value, focus=True)

    def apply_suggestion(self, value, focus=True):
        """Ставит значение в поле и сообщает окну, что его надо открыть."""
        kind, _resolved = self.kageno_route(value)
        if kind in ("search", "url", "keyword"):
            self._skip_suggest = True
            self.input.setText(value)
            self._skip_suggest = False
            self.tips.hide()
            if focus:
                self.submitted.emit(value)

    # ───────────── открытие ─────────────
    def on_return(self):
        text = self.input.text()
        kind, value = self.kageno_route(text)
        if kind in ("calc", "unit"):
            QApplication.clipboard().setText(value)
            if self.window is not None and self.window.statusBar():
                self.window.statusBar().showMessage("Kageno: %s → в буфер обмена" % value, 4000)
            self.set_hint("=%s   ✓ скопировано" % value)
            return
        if kind == "empty":
            return
        if self.tips.isVisible():
            tip = self.tips.current_value()
            if tip and (tip.lower() == text.strip().lower() or tip.startswith("http")):
                text = tip
        self.submitted.emit(text)
        self.tips.hide()

    def set_url(self, url):
        self._skip_suggest = True
        self.input.setText(url)
        self.input.setCursorPosition(0)
        self._skip_suggest = False
        self.tips.hide()
        self.set_hint(self.hint_text(url) if url else "")
        if url.startswith("https://"):
            self.lock.setText("🔒")
            self.lock.setToolTip("Kageno · защищённое соединение (HTTPS)")
        elif url.startswith("http://"):
            self.lock.setText("⚠")
            self.lock.setToolTip("Kageno · небезопасное соединение (HTTP)")
        else:
            self.lock.setText("·")
            self.lock.setToolTip("Kageno · внутренняя страница")

    def set_bookmarked(self, on):
        self.star.setText("★" if on else "☆")

    def set_status(self, text, is_url=False):
        self.set_hint(text if text else self.hint_text(self.input.text()))

    def on_lock_click(self, _e):
        host = kageno_host_from_title(urllib.parse.urlparse(self.input.text()).netloc)
        kind = "HTTPS" if self.lock.text() == "🔒" else ("HTTP" if self.lock.text() == "⚠" else "Кириллица/локалка")
        QMessageBox.information(self.window, KAGENO_TITLE,
                                "Kageno\n\nСайт: %s\nСоединение: %s\nПоисковик: %s"
                                % (host or "—", kind, SETTINGS.data.get("engine", "Google")))

    def focus_input(self):
        self.input.setFocus()
        self.input.selectAll()
        self.on_typed(self.input.text())


def weight_search_value(query, value):
    """Служебная проверка: не подменяет ли подсказка ввод пользователя."""
    return bool(query) and bool(value) and query.strip() != value.strip()
