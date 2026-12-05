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
           соединения и отдельным маленьким окном «Kageno Mini» (Ctrl+Shift+K).
Kageno ✚ : менеджер разрешений сайтов — просмотр, смена доступа и выгрузка разрешений
           в файл (JSON / CSV / HTML). Класс KagenoPermissionsDialog.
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
                             QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
                             QInputDialog)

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
    QDialog#kagenoMini { border: 1px solid @accent; border-radius: 14px; }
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

    def set_hint(self, text, push_to_status=False):
        """Строка-подсказка под полем + (опционально) дубль в статус-бар окна."""
        self._status_text = text or ""
        if not self.compact:
            self.hint.setText(self._status_text)
        if push_to_status and self.window is not None and hasattr(self.window, "show_kageno_status"):
            self.window.show_kageno_status(self._status_text)

    def set_loading(self, loading):
        self.stop_btn.setVisible(bool(loading))

    # ───────────── подсказки ─────────────
    def show_suggestions(self, text):
        """Подсказки показываются сразу при вводе (Ctrl+↓/Alt+↓ — раскрыть из истории)."""
        q = text.strip().lower()
        if not q and not getattr(self, "_show_recent", False):
            self.tips.hide()
            return
        self._show_recent = False
        rows = []
        seen = set()

        def add(icon, title, url):
            if url and url not in seen and len(rows) < 8:
                seen.add(url)
                rows.append((icon, title[:70], url))

        if q:
            for b in BOOKMARKS.data:
                if q in (b.get("title", "") + " " + b.get("url", "")).lower():
                    add("★", b.get("title", b["url"]), b["url"])
            for h in reversed(HISTORY.data[-400:]):
                if q in (h.get("title", "") + " " + h.get("url", "")).lower():
                    add("🕘", (h.get("title") or h.get("url"))[:70], h["url"])

        if not q and getattr(self, "_show_recent", False):
            for h in reversed(HISTORY.data[-60:]):
                add("🕘", (h.get("title") or h.get("url"))[:70], h.get("url", ""))

        # Tab-завершение: общий префикс похожих адресов уже в самом поле.
        if q and not rows:
            for b in BOOKMARKS.data:
                title = b.get("title", "")
                bm_url = b.get("url", "")
                if title.lower().startswith(q) or bm_url.lower().startswith(q):
                    add("★", title or bm_url, bm_url)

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

    def show_recent_tips(self):
        """Раскрывает последние сайты по Ctrl+↓ / Alt+↓, без ввода текста."""
        self._show_recent = True
        self.show_suggestions("")

    def _tips_geometry(self):
        geo = self.input.mapTo(self.window, QPoint(0, self.input.height() + 4))
        width = max(360, self.input.width())
        return QRect(geo.x(), geo.y(), width, 300)

    def on_tip_chosen(self, value):
        if not value:
            return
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
                self.input.setFocus()
                self.submitted.emit(value)

    # ───────────── открытие ─────────────
    def on_return(self):
        text = self.input.text()
        kind, value = self.kageno_route(text)
        if kind in ("calc", "unit"):
            QApplication.clipboard().setText(value)
            if self.window is not None and self.window.statusBar():
                self.window.statusBar().showMessage("Kageno: %s → в буфер обмена" % value, 4000)
            self.set_hint("=%s   ✓ скопировано" % value, push_to_status=True)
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
        """Наведение на ссылку: показываем адрес и в подсказке, и в статус-баре."""
        self.set_hint(text if text else self.hint_text(self.input.text()), push_to_status=True)

    def update_hint(self):
        """Перерисовывает подсказку после смены поисковика в настройках."""
        self.set_hint(self.hint_text(self.input.text()))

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


# ═══════════════════════════════ KAGENO Mini ═══════════════════════════════
class KagenoMini(QDialog):
    """Маленькое окно Kageno: только поле ввода, подсказки и Enter.

    Открывается по Ctrl+Shift+K из любого места браузера. Ввод трактуется
    ровно теми же правилами Kageno (адрес, поиск, g кошки, 2+2, 10 km в mi).
    """

    def __init__(self, window):
        super().__init__(window, Qt.WindowType.Popup)
        self.window = window
        self.setWindowTitle("Kageno Mini")
        self.setObjectName("kagenoMini")
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)
        title = QLabel("Kageno Mini · Enter — открыть, Esc — закрыть")
        title.setObjectName("kagenoHint")
        lay.addWidget(title)
        self.bar = KagenoBar(window, compact=True)
        self.bar.submitted.connect(self.open_value)
        lay.addWidget(self.bar)
        self.empty_hint = QLabel("")
        self.empty_hint.setObjectName("kagenoHint")
        lay.addWidget(self.empty_hint)
        self._recent = []

    def push_recent(self, html):
        """Kageno Mini сразу показывает последние сайты как стартовый экран."""
        self._recent = html or []
        self.empty_hint.setText("Последние: %s" % " · ".join(self._recent[:4]) if self._recent else
                                "Введите адрес или запрос")

    def results_shown(self, rows):
        """Компактный список результатов: вместо «в новом табе» — здесь же."""
        self.bar.tips.setGeometry(QRect(10, self.bar.geometry().height() + 6,
                                        self.width() - 20, min(260, max(1, len(rows)) * 32 + 8)))
        self.bar.tips.show_rows(rows)

    def open_value(self, text):
        kind, value = self.bar.kageno_route(text)
        if kind in ("calc", "unit"):
            QApplication.clipboard().setText(value)
            self.bar.set_hint("=%s   ✓ скопировано" % value)
            return
        if kind == "empty":
            return
        self.window.open_from_kageno(text)
        self.close()

    def showEvent(self, e):
        super().showEvent(e)
        self.bar._show_recent = True
        self.bar.input.setFocus()


# ═══════════════════════════════ KAGENO Разрешения ═══════════════════════════════
# Разрешения сайтов (геолокация, камера, микрофон и т. д.) хранятся в PERMISSIONS:
#   "домен:имя-разрешения" -> "allow" | "deny"
KAGENO_PERM_ALL = "(любое)"

KAGENO_PERMISSION_NAMES = {
    "Notifications": "Уведомления",
    "Geolocation": "Геолокация",
    "MediaAudioCapture": "Микрофон",
    "MediaVideoCapture": "Камера",
    "MediaAudioVideoCapture": "Камера и микрофон",
    "MediaAudioVideoCanvasCapture": "Захват экрана",
    "MouseLock": "Захват мыши",
    "DesktopVideoCapture": "Демонстрация экрана",
    "DesktopAudioVideoCapture": "Демонстрация экрана со звуком",
    "ClipboardReadWrite": "Буфер обмена",
    "ClipboardSanitizedWrite": "Буфер обмена (запись)",
    "WebGL": "WebGL",
    "Unknown": "Другое",
}


def kageno_permission_status(host, what):
    """Разрешение для домена и типа; точный ключ важнее общего."""
    return PERMISSIONS.data.get("%s:%s" % (host, what)) or PERMISSIONS.data.get("%s:%s" % (host, KAGENO_PERM_ALL))


def kageno_export_permissions(path, fmt):
    """Сохраняет разрешения из PERMISSIONS в файл."""
    rows = []
    for key, value in PERMISSIONS.data.items():
        host, _, what = key.rpartition(":")
        rows.append({"host": host, "permission": what, "name": KAGENO_PERMISSION_NAMES.get(what, what),
                     "status": value, "exported": time.strftime("%Y-%m-%d %H:%M:%S")})
    rows.sort(key=lambda r: (r["host"], r["permission"]))
    if fmt == "csv":
        with open(path, "w", encoding="utf-8-sig", newline="") as fh:
            fh.write("host,permission,permission_ru,access,exported\n")
            for r in rows:
                fh.write("%s,%s,%s,%s,%s\n" % tuple('"%s"' % str(r[k]).replace('"', '""') for k in
                                                     ("host", "permission", "name", "status", "exported")))
    elif fmt == "html":
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("<!doctype html><meta charset='utf-8'><title>Разрешения сайтов</title>")
            fh.write("<h1>Разрешения сайтов</h1><table border='1' cellpadding='6'>")
            fh.write("<tr><th>Сайт</th><th>Разрешение</th><th>Доступ</th><th>Экспорт</th></tr>")
            for r in rows:
                fh.write("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % tuple(
                    html.escape(str(r[k])) for k in ("host", "name", "status", "exported")))
            fh.write("</table>")
    else:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(rows, fh, ensure_ascii=False, indent=2)
    return len(rows)


def kageno_import_permissions(path):
    """Читает JSON или CSV Kageno и добавляет записи в PERMISSIONS.

    JSON: список объектов с полями host, permission, status.
    CSV: колонки host, permission, status (в любом порядке, по заголовку).
    """
    added = 0
    with open(path, encoding="utf-8-sig") as fh:
        raw = fh.read()
    if path.lower().endswith(".json"):
        data = json.loads(raw)
        for r in data if isinstance(data, list) else []:
            host = str(r.get("host", "")).strip().lower()
            what = str(r.get("permission", KAGENO_PERM_ALL)).strip()
            status = str(r.get("status", "allow")).strip().lower()
            if host and status in ("allow", "deny", "ask"):
                PERMISSIONS.data["%s:%s" % (host, what)] = status
                added += 1
    else:
        import csv as _csv
        for r in _csv.DictReader(raw.splitlines()):
            host = (r.get("host") or "").strip().lower()
            what = (r.get("permission") or KAGENO_PERM_ALL).strip()
            status = (r.get("status") or r.get("access") or "allow").strip().lower()
            if host and status in ("allow", "deny", "ask"):
                PERMISSIONS.data["%s:%s" % (host, what)] = status
                added += 1
    PERMISSIONS.save()
    return added


class KagenoPermissionsDialog(QDialog):
    """Kageno — менеджер разрешений сайтов с экспортом в файл.

    Показывает все сохранённые разрешения, позволяет менять статус,
    удалять записи и скачивать файл: JSON, CSV или HTML.
    """

    def __init__(self, parent):
        super().__init__(parent)
        self.window = parent
        self.setWindowTitle("Kageno — разрешения сайтов")
        self.resize(820, 560)
        lay = QVBoxLayout(self)

        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Фильтр по сайту или разрешению…")
        self.search.textChanged.connect(self.fill)
        top.addWidget(self.search)
        add_btn = QPushButton("+ Разрешение")
        add_btn.setObjectName("secondary")
        add_btn.clicked.connect(self.add_entry)
        top.addWidget(add_btn)
        lay.addLayout(top)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Сайт", "Разрешение", "Доступ"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setColumnWidth(0, 300)
        self.table.setColumnWidth(1, 260)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.cellDoubleClicked.connect(self.cycle_status)
        lay.addWidget(self.table)

        actions = QHBoxLayout()
        toggle_btn = QPushButton("Сменить доступ")
        toggle_btn.clicked.connect(self.toggle_status)
        actions.addWidget(toggle_btn)
        del_btn = QPushButton("Удалить")
        del_btn.setObjectName("danger")
        del_btn.clicked.connect(self.delete_entry)
        actions.addWidget(del_btn)
        clear_btn = QPushButton("Удалить все")
        clear_btn.setObjectName("danger")
        clear_btn.clicked.connect(self.clear_all)
        actions.addWidget(clear_btn)
        actions.addStretch()
        self.count_lbl = QLabel("")
        self.count_lbl.setObjectName("kagenoHint")
        actions.addWidget(self.count_lbl)
        lay.addLayout(actions)

        export_row = QHBoxLayout()
        export_row.addWidget(QLabel("Скачать файл:"))
        for fmt, label in (("json", "JSON"), ("csv", "CSV (Excel)"), ("html", "HTML (таблица)")):
            b = QPushButton(label)
            b.clicked.connect(lambda _=False, f=fmt: self.export(f))
            export_row.addWidget(b)
        import_btn = QPushButton("Загрузить из файла…")
        import_btn.setObjectName("secondary")
        import_btn.clicked.connect(self.import_file)
        export_row.addWidget(import_btn)
        export_row.addStretch()
        lay.addLayout(export_row)

        hint = QLabel("Двойной клик по строке — переключить доступ. "
                      "«(любое)» важно для разрешений, различающихся только типом.")
        hint.setObjectName("kagenoHint")
        hint.setWordWrap(True)
        lay.addWidget(hint)
        self.fill()

    def _keys(self):
        q = self.search.text().strip().lower()
        keys = sorted(PERMISSIONS.data, key=lambda k: k.lower())
        return [k for k in keys if not q or q in k.lower() or
                q in KAGENO_PERMISSION_NAMES.get(k.rpartition(":")[2], "").lower()]

    def fill(self):
        self.table.setRowCount(0)
        self._shown = self._keys()
        for key in self._shown:
            host, _, what = key.rpartition(":")
            status = PERMISSIONS.data.get(key, "ask")
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(host))
            self.table.setItem(row, 1, QTableWidgetItem("%s (%s)" % (
                KAGENO_PERMISSION_NAMES.get(what, what), what)))
            item = QTableWidgetItem({"allow": "✅ Разрешено", "deny": "⛔ Запрещено"}.get(
                status, "❔ Спрашивать"))
            item.setForeground(QColor({"allow": "#22c55e", "deny": "#ef4444"}.get(status, "#f59e0b")))
            self.table.setItem(row, 2, item)
        self.count_lbl.setText("Записей: %d" % len(self._shown))

    def _current_key(self):
        row = self.table.currentRow()
        if 0 <= row < len(getattr(self, "_shown", [])):
            return self._shown[row]
        return None

    def _next_status(self, key):
        order = ("allow", "deny", "ask")
        try:
            idx = order.index(PERMISSIONS.data.get(key, "ask"))
        except ValueError:
            idx = 2
        return order[(idx + 1) % len(order)]

    def cycle_status(self, row, _col):
        self.table.selectRow(row)
        self.toggle_status()

    def toggle_status(self):
        key = self._current_key()
        if not key:
            return
        PERMISSIONS.data[key] = self._next_status(key)
        PERMISSIONS.save()
        self.fill()

    def delete_entry(self):
        key = self._current_key()
        if key and key in PERMISSIONS.data:
            del PERMISSIONS.data[key]
            PERMISSIONS.save()
            self.fill()

    def clear_all(self):
        if not PERMISSIONS.data:
            return
        if QMessageBox.question(self, KAGENO_TITLE, "Удалить все сохранённые разрешения?"
                                ) == QMessageBox.StandardButton.Yes:
            PERMISSIONS.data.clear()
            PERMISSIONS.save()
            self.fill()

    def add_entry(self):
        host, ok = QInputDialog.getText(self, "Новое разрешение", "Сайт (домен):")
        if not ok or not host.strip():
            return
        names = list(KAGENO_PERMISSION_NAMES.values())
        name, ok = QInputDialog.getItem(self, "Новое разрешение", "Тип:", names, 0, False)
        if not ok:
            return
        what = next(k for k, v in KAGENO_PERMISSION_NAMES.items() if v == name)
        PERMISSIONS.data["%s:%s" % (host.strip().lower().replace("https://", "").split("/")[0], what)] = "allow"
        PERMISSIONS.save()
        self.fill()

    def export(self, fmt):
        ext = {"json": "json", "csv": "csv", "html": "html"}[fmt]
        default = os.path.join(QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DownloadLocation) or BASE_DIR,
            time.strftime("kageno_permissions_%Y%m%d.%s") % ext)
        path, _ = QFileDialog.getSaveFileName(self, "Скачать разрешения Kageno", default,
                                              "%s (*.%s)" % (ext.upper(), ext))
        if not path:
            return
        if not path.lower().endswith("." + ext):
            path += "." + ext
        try:
            count = kageno_export_permissions(path, fmt)
        except Exception as exc:
            QMessageBox.warning(self, KAGENO_TITLE, "Не удалось сохранить файл: %s" % exc)
            return
        if self.window is not None and self.window.statusBar():
            self.window.statusBar().showMessage("Kageno: %d разрешений → %s" % (count, path), 6000)
        QMessageBox.information(self, KAGENO_TITLE,
                                "Сохранено разрешений: %d\n\nФайл: %s" % (count, path))

    def import_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Загрузить разрешения Kageno", "",
                                              "Kageno (*.json *.csv)")
        if not path:
            return
        try:
            added = kageno_import_permissions(path)
        except Exception as exc:
            QMessageBox.warning(self, KAGENO_TITLE, "Не удалось прочитать файл: %s" % exc)
            return
        self.fill()
        if self.window is not None and self.window.statusBar():
            self.window.statusBar().showMessage("Kageno: добавлено разрешений — %d" % added, 5000)

