# -*- coding: utf-8 -*-
"""Windows desktop frontend built with PySide6."""

import os
import sys
import time
from pathlib import Path

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSystemTrayIcon,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from . import __version__
from .config import Config
from .format import fmt_bytes, fmt_speed
from .i18n import _
from .monitor import NetMonitor
from .stats import Stats
from .windows_backend import connection_summary, list_interfaces


APP_ID = "netspeed-monitor"
GIGABYTE = 1024 ** 3


def _resource_path(*parts):
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return root.joinpath(*parts)


def _set_theme(app, theme):
    if theme == "light":
        app.setStyleSheet("""
            QWidget { color: #20242b; font-family: 'Segoe UI'; font-size: 10pt; }
            QMainWindow, QDialog { background: #f3f5f8; }
            QFrame#card, QGroupBox { background: white; border: 1px solid #e1e5eb;
                border-radius: 12px; }
            QLabel#muted { color: #687386; }
            QLabel#download { color: #1769aa; font-size: 22pt; font-weight: 700; }
            QLabel#upload { color: #bc5b12; font-size: 22pt; font-weight: 700; }
            QPushButton { background: #e8edf4; border: 0; border-radius: 7px;
                padding: 8px 12px; }
            QPushButton:hover { background: #dce5ef; }
            QTableWidget { background: white; gridline-color: #e7eaf0; }
        """)
    else:
        app.setStyleSheet("""
            QWidget { color: #e8edf5; font-family: 'Segoe UI'; font-size: 10pt; }
            QMainWindow, QDialog { background: #171b22; }
            QFrame#card, QGroupBox { background: #202631; border: 1px solid #303846;
                border-radius: 12px; }
            QLabel#muted { color: #9aa6b8; }
            QLabel#download { color: #72b7ff; font-size: 22pt; font-weight: 700; }
            QLabel#upload { color: #ffc078; font-size: 22pt; font-weight: 700; }
            QPushButton { background: #303846; border: 0; border-radius: 7px;
                padding: 8px 12px; }
            QPushButton:hover { background: #3a4657; }
            QTableWidget { background: #202631; gridline-color: #303846; }
            QHeaderView::section { background: #303846; padding: 6px; border: 0; }
            QProgressBar { background: #303846; border: 0; border-radius: 5px;
                text-align: center; min-height: 18px; }
            QProgressBar::chunk { background: #38a879; border-radius: 5px; }
        """)


class SpeedChart(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.samples = []
        self.setMinimumHeight(145)

    def set_samples(self, samples):
        self.samples = list(samples)[-120:]
        self.update()

    def paintEvent(self, event):
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        bounds = self.rect().adjusted(10, 8, -10, -12)
        painter.setPen(QPen(QColor("#384353"), 1, Qt.PenStyle.DashLine))
        for row in range(1, 4):
            y = bounds.top() + bounds.height() * row / 4
            painter.drawLine(int(bounds.left()), int(y), int(bounds.right()), int(y))
        if len(self.samples) < 2:
            painter.setPen(QColor("#9aa6b8"))
            painter.drawText(bounds, Qt.AlignmentFlag.AlignCenter, "تُجمع بيانات الرسم…")
            return

        maximum = max(max(rx, tx) for rx, tx in self.samples) or 1.0
        for index, color in ((0, QColor("#55aaff")), (1, QColor("#ffad55"))):
            path = QPainterPath()
            for i, sample in enumerate(self.samples):
                x = bounds.left() + bounds.width() * i / (len(self.samples) - 1)
                y = bounds.bottom() - bounds.height() * min(sample[index] / maximum, 1)
                if i == 0:
                    path.moveTo(x, y)
                else:
                    path.lineTo(x, y)
            painter.setPen(QPen(color, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawPath(path)


class SpeedOverlay(QWidget):
    def __init__(self, controller):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowStaysOnTopHint)
        self.controller = controller
        self._drag_offset = QPoint()
        self._press_position = QPoint()
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle(_("app_name"))
        self.setStyleSheet("QFrame { background: rgba(25, 31, 42, 225); border-radius: 10px; }")
        self.label = QLabel("↓ 0 KB/s  ↑ 0 KB/s")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setStyleSheet("color: #f5f7fa; font-weight: 700; padding: 9px 13px;")
        frame = QFrame()
        frame_layout = QVBoxLayout(frame)
        frame_layout.setContentsMargins(0, 0, 0, 0)
        frame_layout.addWidget(self.label)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(frame)
        self.resize(235, 48)

    def update_speeds(self, rx, tx, unit):
        self.label.setText("↓ %s   ↑ %s" % (fmt_speed(rx, unit), fmt_speed(tx, unit)))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_position = event.globalPosition().toPoint()
            self._drag_offset = self._press_position - self.frameGeometry().topLeft()
        elif event.button() == Qt.MouseButton.RightButton:
            self.controller.show_dashboard()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)

    def mouseReleaseEvent(self, event):
        moved = (event.globalPosition().toPoint() - self._press_position).manhattanLength() > 5
        if event.button() == Qt.MouseButton.LeftButton and not moved:
            self.controller.show_dashboard()
        self.controller.cfg.set("widget_x", self.x())
        self.controller.cfg.set("widget_y", self.y())

    def wheelEvent(self, event):
        del event
        self.controller.toggle_units()

    def mouseDoubleClickEvent(self, event):
        del event
        self.controller.show_dashboard()


class SettingsDialog(QDialog):
    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.setWindowTitle(_("settings"))
        self.setMinimumWidth(390)
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.unit = QComboBox()
        self.unit.addItem("كيلوبايت/ثانية (KB/s)", "KB/s")
        self.unit.addItem("كيلوبت/ثانية (Kbps)", "Kbps")
        self.unit.setCurrentIndex(max(0, self.unit.findData(controller.cfg.get("unit_mode"))))
        form.addRow(_("units_row"), self.unit)

        self.theme = QComboBox()
        self.theme.addItem(_("dark"), "dark")
        self.theme.addItem(_("light"), "light")
        self.theme.setCurrentIndex(max(0, self.theme.findData(controller.cfg.get("theme"))))
        form.addRow(_("appearance"), self.theme)

        self.cap = QSpinBox()
        self.cap.setRange(0, 100000)
        self.cap.setSuffix(" GB")
        self.cap.setValue(int(controller.cfg.get("cap_gb") or 0))
        form.addRow(_("cap_row"), self.cap)

        layout.addLayout(form)
        self.interfaces = QGroupBox(_("interfaces_row"))
        iface_layout = QVBoxLayout(self.interfaces)
        self.iface_checks = {}
        current = set(controller.cfg.get("interfaces") or [])
        self.auto = QCheckBox(_("auto_all"))
        self.auto.setChecked(not current)
        iface_layout.addWidget(self.auto)
        for name in list_interfaces():
            checkbox = QCheckBox(name)
            checkbox.setChecked(not current or name in current)
            checkbox.setEnabled(not self.auto.isChecked())
            checkbox.stateChanged.connect(
                lambda _state, item=checkbox: self.auto.setChecked(False)
                if item.isEnabled() else None
            )
            self.iface_checks[name] = checkbox
            iface_layout.addWidget(checkbox)
        self.auto.toggled.connect(self._toggle_interfaces)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.interfaces)
        scroll.setMaximumHeight(190)
        layout.addWidget(scroll)

        self.widget_enabled = QCheckBox(_("show_widget_set"))
        self.widget_enabled.setChecked(bool(controller.cfg.get("show_widget")))
        layout.addWidget(self.widget_enabled)
        self.autostart = QCheckBox(_("autostart_row"))
        self.autostart.setChecked(controller.autostart_enabled())
        layout.addWidget(self.autostart)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _toggle_interfaces(self, automatic):
        for checkbox in self.iface_checks.values():
            checkbox.setEnabled(not automatic)
            if automatic:
                checkbox.setChecked(False)

    def values(self):
        selected = [] if self.auto.isChecked() else [
            name for name, checkbox in self.iface_checks.items() if checkbox.isChecked()
        ]
        return {
            "unit_mode": self.unit.currentData(),
            "theme": self.theme.currentData(),
            "cap_gb": float(self.cap.value()),
            "interfaces": selected,
            "show_widget": self.widget_enabled.isChecked(),
            "autostart": self.autostart.isChecked(),
        }


class DashboardWindow(QMainWindow):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self._connection_checked_at = -10.0
        self.setWindowTitle(_("app_name"))
        self.setMinimumSize(720, 680)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        heading = QHBoxLayout()
        title = QLabel(_("app_name"))
        title.setStyleSheet("font-size: 19pt; font-weight: 700;")
        self.connection = QLabel("")
        self.connection.setObjectName("muted")
        heading.addWidget(title)
        heading.addStretch(1)
        heading.addWidget(self.connection)
        layout.addLayout(heading)

        speeds = QHBoxLayout()
        self.download = self._card(speeds, _("download"), "download")
        self.upload = self._card(speeds, _("upload"), "upload")
        layout.addLayout(speeds)

        usage = QGridLayout()
        self.today_label = QLabel("—")
        self.month_label = QLabel("—")
        usage.addWidget(self._usage_card(_("today_usage"), self.today_label), 0, 0)
        usage.addWidget(self._usage_card(_("month_usage"), self.month_label), 0, 1)
        layout.addLayout(usage)

        self.cap_bar = QProgressBar()
        self.cap_bar.setVisible(False)
        layout.addWidget(self.cap_bar)

        chart_header = QHBoxLayout()
        chart_header.addWidget(QLabel(_("speed_chart_title")))
        self.pause_button = QPushButton(_("pause"))
        self.pause_button.clicked.connect(self.controller.toggle_pause)
        chart_header.addStretch(1)
        chart_header.addWidget(self.pause_button)
        layout.addLayout(chart_header)
        self.chart = SpeedChart()
        chart_frame = QFrame()
        chart_frame.setObjectName("card")
        chart_layout = QVBoxLayout(chart_frame)
        chart_layout.addWidget(self.chart)
        layout.addWidget(chart_frame)

        actions = QHBoxLayout()
        for text, callback in ((_("settings"), self.controller.show_settings),
                               (_("export_csv"), self.export_csv),
                               (_("reset_today"), self.reset_today),
                               (_("reset_month"), self.reset_month)):
            button = QPushButton(text)
            button.clicked.connect(callback)
            actions.addWidget(button)
        layout.addLayout(actions)

        self.history = QTableWidget(0, 3)
        self.history.setHorizontalHeaderLabels([_("date"), _("download"), _("upload")])
        self.history.horizontalHeader().setStretchLastSection(True)
        self.history.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.history.setMaximumHeight(170)
        layout.addWidget(QLabel(_("history7")))
        layout.addWidget(self.history)
        self.setCentralWidget(root)
        self.refresh()

    @staticmethod
    def _card(parent_layout, title, object_name):
        frame = QFrame()
        frame.setObjectName("card")
        box = QVBoxLayout(frame)
        heading = QLabel(title)
        heading.setObjectName("muted")
        value = QLabel("0 KB/s")
        value.setObjectName(object_name)
        box.addWidget(heading)
        box.addWidget(value)
        parent_layout.addWidget(frame)
        return value

    @staticmethod
    def _usage_card(title, value):
        frame = QFrame()
        frame.setObjectName("card")
        box = QVBoxLayout(frame)
        heading = QLabel(title)
        heading.setObjectName("muted")
        box.addWidget(heading)
        value.setStyleSheet("font-size: 15pt; font-weight: 600;")
        box.addWidget(value)
        return frame

    def refresh(self):
        ctl = self.controller
        unit = ctl.cfg.get("unit_mode")
        self.download.setText(fmt_speed(ctl.monitor.rx_bps, unit))
        self.upload.setText(fmt_speed(ctl.monitor.tx_bps, unit))
        self.pause_button.setText(_("resume") if ctl.paused else _("pause"))
        rx_today, tx_today = ctl.stats.today()
        self.today_label.setText("↓ %s   ↑ %s" % (fmt_bytes(rx_today), fmt_bytes(tx_today)))
        rx_month, tx_month = ctl.stats.month()
        self.month_label.setText("↓ %s   ↑ %s" % (fmt_bytes(rx_month), fmt_bytes(tx_month)))
        cap = float(ctl.cfg.get("cap_gb") or 0)
        self.cap_bar.setVisible(cap > 0)
        if cap > 0:
            pct = min(100, int((rx_month + tx_month) * 100 / (cap * GIGABYTE)))
            self.cap_bar.setValue(pct)
            self.cap_bar.setFormat(_("cap_bar_text").format(pct=pct, cap=cap))
        if time.monotonic() - self._connection_checked_at >= 10:
            _, title, details = connection_summary(ctl.monitor.interfaces)
            self.connection.setText("%s — %s" % (title, details) if details else title)
            self._connection_checked_at = time.monotonic()
        self.chart.set_samples(ctl.monitor.buffer)
        rows = ctl.stats.last_days(7)
        self.history.setRowCount(len(rows))
        for row, (date, rx, tx) in enumerate(rows):
            for col, value in enumerate((date, fmt_bytes(rx), fmt_bytes(tx))):
                self.history.setItem(row, col, QTableWidgetItem(str(value)))

    def export_csv(self):
        path, _filter = QFileDialog.getSaveFileName(
            self, _("export_title"), _("csv_default_name"), "CSV (*.csv)"
        )
        if path:
            count = self.controller.stats.export_csv(path)
            QMessageBox.information(self, _("info"),
                                    _("exported").format(n=count, path=path))

    def reset_today(self):
        if QMessageBox.question(self, _("confirm"), _("confirm_reset_today")) == \
                QMessageBox.StandardButton.Yes:
            self.controller.stats.reset_today()
            self.refresh()

    def reset_month(self):
        if QMessageBox.question(self, _("confirm"), _("confirm_reset_month")) == \
                QMessageBox.StandardButton.Yes:
            self.controller.stats.reset_month()
            self.refresh()

    def closeEvent(self, event):
        if self.controller.tray is not None and self.controller.tray.isVisible():
            event.ignore()
            self.hide()
        else:
            event.accept()
            self.controller.app.quit()


class AppController:
    def __init__(self, app, background=False):
        self.app = app
        self.cfg = Config()
        self.stats = Stats()
        self.monitor = NetMonitor(self.cfg.get("interfaces"))
        self.paused = False
        self._cap_ticks = 0
        self._month_bytes = None
        self.dashboard = DashboardWindow(self)
        self.overlay = SpeedOverlay(self)
        widget_x = int(self.cfg.get("widget_x", -1))
        widget_y = int(self.cfg.get("widget_y", -1))
        if widget_x >= 0 and widget_y >= 0:
            self.overlay.move(widget_x, widget_y)
        self.tray = None
        self.tray_menu = None
        self._init_tray()
        self.timer = QTimer()
        self.timer.timeout.connect(self.tick)
        self.timer.start(max(250, int(float(self.cfg.get("interval") or 1) * 1000)))
        self.cleanup_timer = QTimer()
        self.cleanup_timer.timeout.connect(self.cleanup)
        self.cleanup_timer.start(60 * 60 * 1000)
        if self.cfg.get("show_widget"):
            self.overlay.show()
        if not background or self.tray is None:
            self.show_dashboard()

    def _init_tray(self):
        icon = QIcon(str(_resource_path("data", "icons", "netspeed-monitor.svg")))
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(icon, self.app)
        menu = self.tray.contextMenu() or None
        if menu is None:
            from PySide6.QtWidgets import QMenu
            menu = QMenu()
        self.tray_menu = menu
        for label, callback in ((_("dashboard"), self.show_dashboard),
                                (_("settings"), self.show_settings)):
            action = QAction(label, menu)
            action.triggered.connect(callback)
            menu.addAction(action)
        menu.addSeparator()
        self.pause_action = QAction(_("pause"), menu)
        self.pause_action.triggered.connect(self.toggle_pause)
        menu.addAction(self.pause_action)
        self.overlay_action = QAction(_("hide_widget"), menu)
        self.overlay_action.triggered.connect(self.toggle_overlay)
        menu.addAction(self.overlay_action)
        menu.addSeparator()
        quit_action = QAction(_("quit"), menu)
        quit_action.triggered.connect(self.app.quit)
        menu.addAction(quit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda reason: self.show_dashboard()
                                    if reason == QSystemTrayIcon.ActivationReason.Trigger else None)
        self.tray.setToolTip(_("app_name"))
        self.tray.show()

    def show_dashboard(self):
        self.dashboard.show()
        self.dashboard.raise_()
        self.dashboard.activateWindow()

    def show_settings(self):
        dialog = SettingsDialog(self, self.dashboard)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            values = dialog.values()
            for key, value in values.items():
                if key != "autostart":
                    self.cfg.set(key, value, save=False)
            self.cfg.save()
            self.set_autostart(values["autostart"])
            self.monitor.set_interfaces(self.cfg.get("interfaces"))
            _set_theme(self.app, self.cfg.get("theme"))
            if self.cfg.get("show_widget"):
                self.overlay.show()
            else:
                self.overlay.hide()
            self.dashboard.refresh()

    def toggle_pause(self):
        self.paused = not self.paused
        if self.tray:
            self.pause_action.setText(_("resume") if self.paused else _("pause"))
        self.dashboard.pause_button.setText(_("resume") if self.paused else _("pause"))

    def toggle_units(self):
        next_mode = "Kbps" if self.cfg.get("unit_mode") == "KB/s" else "KB/s"
        self.cfg.set("unit_mode", next_mode)
        self.dashboard.refresh()

    def toggle_overlay(self):
        if self.overlay.isVisible():
            self.overlay.hide()
            self.cfg.set("show_widget", False)
            self.overlay_action.setText(_("show_widget"))
        else:
            self.overlay.show()
            self.cfg.set("show_widget", True)
            self.overlay_action.setText(_("hide_widget"))

    def tick(self):
        self.monitor.tick()
        if not self.paused:
            self.stats.add(self.monitor.deltas)
        unit = self.cfg.get("unit_mode")
        self.overlay.update_speeds(self.monitor.rx_bps, self.monitor.tx_bps, unit)
        self.tray_update()
        if self.dashboard.isVisible():
            self.dashboard.refresh()
        self.check_cap()

    def tray_update(self):
        if self.tray:
            self.tray.setToolTip("↓ %s   ↑ %s" % (
                fmt_speed(self.monitor.rx_bps, self.cfg.get("unit_mode")),
                fmt_speed(self.monitor.tx_bps, self.cfg.get("unit_mode")),
            ))

    def check_cap(self):
        cap = float(self.cfg.get("cap_gb") or 0)
        if cap <= 0 or self.tray is None:
            return
        self._cap_ticks += 1
        if self._month_bytes is None or self._cap_ticks >= 10:
            rx, tx = self.stats.month()
            self._month_bytes = rx + tx
            self._cap_ticks = 0
        percentage = self._month_bytes / (cap * GIGABYTE)
        month = time.strftime("%Y-%m")
        if percentage >= 1 and not self.stats.get_meta("cap100:%s" % month):
            self.tray.showMessage(_("cap80_title"), _("cap100_body").format(cap=cap))
            self.stats.set_meta("cap100:%s" % month, "1")
        elif percentage >= 0.8 and not self.stats.get_meta("cap80:%s" % month):
            self.tray.showMessage(_("cap80_title"), _("cap80_body").format(cap=cap))
            self.stats.set_meta("cap80:%s" % month, "1")

    def cleanup(self):
        self.stats.cleanup(self.cfg.get("retention_days"))

    @staticmethod
    def _startup_path():
        base = os.environ.get("APPDATA") or os.path.join(
            os.path.expanduser("~"), "AppData", "Roaming"
        )
        return Path(base) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / \
            "netspeed-monitor.vbs"

    def autostart_enabled(self):
        return self._startup_path().exists()

    def set_autostart(self, enabled):
        path = self._startup_path()
        if not enabled:
            try:
                path.unlink()
            except FileNotFoundError:
                pass
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        if getattr(sys, "frozen", False):
            arguments = " --background"
            working_dir = str(Path(sys.executable).parent)
        else:
            arguments = " -m netspeed_monitor --background"
            working_dir = str(Path(__file__).resolve().parent.parent)
        script = (
            'Set shell = CreateObject("WScript.Shell")\r\n'
            'shell.CurrentDirectory = "%s"\r\n'
            'shell.Run Chr(34) & "%s" & Chr(34) & "%s", 0, False\r\n'
        ) % (working_dir, sys.executable, arguments)
        path.write_text(script, encoding="utf-16")

    def shutdown(self):
        self.timer.stop()
        self.cleanup_timer.stop()
        self.stats.close()


def main(argv=None):
    args = list(argv or [])
    if "--version" in args or "-v" in args:
        print("netspeed-monitor %s" % __version__)
        return 0
    if "--help" in args or "-h" in args:
        print("مراقب سرعة الشبكة — Net Speed Monitor\n\n"
              "الاستخدام:\n  netmon [--background] [--version]")
        return 0

    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_ID)
    app.setApplicationVersion(__version__)
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    app.setQuitOnLastWindowClosed(False)
    cfg = Config()
    _set_theme(app, cfg.get("theme"))
    app.setWindowIcon(QIcon(str(_resource_path("data", "icons", "netspeed-monitor.svg"))))
    controller = AppController(app, background="--background" in args)
    app.aboutToQuit.connect(controller.shutdown)
    return app.exec()
