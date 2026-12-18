# -*- coding: utf-8 -*-
"""نافذة الإعدادات: الوحدات، الواجهات، المظهر، العنصر العائم،
الإقلاع التلقائي، الحد الشهري، مدة السجلات، وأزرار التصفير.
"""

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from .i18n import _
from . import netinfo, autostart
from .dashboard import confirm_dialog, info_dialog


class SettingsDialog(Gtk.Dialog):
    def __init__(self, ctx):
        super().__init__(title=_("settings"))
        self.ctx = ctx
        if ctx.dashboard is not None:
            self.set_transient_for(ctx.dashboard)
        self.set_modal(True)
        self.set_default_size(540, 640)
        self.add_buttons(
            _("cancel"), Gtk.ResponseType.CANCEL,
            _("save"), Gtk.ResponseType.OK,
        )
        self.set_default_response(Gtk.ResponseType.OK)

        cfg = ctx.cfg
        self._iface_cbs = []

        area = self.get_content_area()
        area.set_border_width(12)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        area.add(box)

        self._build_units(box, cfg)
        self._build_appearance(box, cfg)
        self._build_interfaces(box, cfg)
        self._build_widget(box, cfg)
        self._build_boot(box)
        self._build_limits(box, cfg)
        self._build_resets(box)

        self.connect("response", self._on_response)
        box.show_all()

    # ---- بناء الأقسام ----
    def _header(self, box, text):
        l = Gtk.Label(label=text, xalign=0)
        st = l.get_style_context()
        st.add_class("dim")
        st.add_class("title-2")
        box.add(l)

    def _build_units(self, box, cfg):
        self._header(box, _("units_row"))
        cb = Gtk.ComboBoxText()
        cb.append("KB/s", _("unit_kbs"))
        cb.append("Kbps", _("unit_kbps"))
        cb.set_active_id(cfg.get("unit_mode"))
        self.unit_cb = cb
        box.add(cb)

    def _build_appearance(self, box, cfg):
        self._header(box, _("appearance"))
        cb = Gtk.ComboBoxText()
        cb.append("dark", _("dark"))
        cb.append("light", _("light"))
        cb.set_active_id(cfg.get("theme"))
        self.theme_cb = cb
        box.add(cb)

    def _build_interfaces(self, box, cfg):
        self._header(box, _("interfaces_row"))
        self.auto_cb = Gtk.CheckButton.new_with_label(_("auto_all"))
        self.auto_cb.set_active(not (cfg.get("interfaces") or []))
        box.add(self.auto_cb)

        phys = netinfo.list_physical()
        self.iface_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        if not phys:
            l = Gtk.Label(label=_("no_ifaces"), xalign=0)
            l.get_style_context().add_class("dim")
            self.iface_vbox.add(l)
        for name in phys:
            cb = Gtk.CheckButton.new_with_label(
                "%s — %s" % (name, netinfo._type_ar(netinfo.iface_type(name)))
            )
            cb.iface = name
            cb.set_active(name in (cfg.get("interfaces") or []))
            self._iface_cbs.append(cb)
            self.iface_vbox.add(cb)
        box.add(self.iface_vbox)

        self.auto_cb.connect("toggled", self._on_auto_toggled)
        self._on_auto_toggled()

    def _on_auto_toggled(self, *a):
        disabled = self.auto_cb.get_active()
        for cb in self._iface_cbs:
            cb.set_sensitive(not disabled)

    def _switch_row(self, box, text, active):
        h = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        l = Gtk.Label(label=text, xalign=0)
        sw = Gtk.Switch(active=active)
        sw.set_halign(Gtk.Align.END)
        h.add(l)
        h.pack_end(sw, False, False, 0)
        box.add(h)
        return sw

    def _build_widget(self, box, cfg):
        self._header(box, _("floating_section"))
        self.sw_widget = self._switch_row(
            box, _("show_widget_set"), bool(cfg.get("show_widget"))
        )
        self.sw_above = self._switch_row(
            box, _("keep_above"), bool(cfg.get("keep_above"))
        )
        self.sw_hide = self._switch_row(
            box, _("autohide_set"), bool(cfg.get("autohide"))
        )

    def _build_boot(self, box):
        self.sw_boot = self._switch_row(box, _("autostart_row"), autostart.is_enabled())

    def _build_limits(self, box, cfg):
        self._header(box, _("cap_row"))
        adj = Gtk.Adjustment(
            value=float(cfg.get("cap_gb") or 0),
            lower=0, upper=10000, step_increment=1, page_increment=10,
        )
        self.cap_spin = Gtk.SpinButton(adjustment=adj)
        self.cap_spin.set_digits(0)
        box.add(self.cap_spin)

        l = Gtk.Label(label=_("retention_row"), xalign=0)
        l.get_style_context().add_class("dim")
        box.add(l)
        adj2 = Gtk.Adjustment(
            value=float(cfg.get("retention_days") or 365),
            lower=7, upper=3650, step_increment=1, page_increment=30,
        )
        self.ret_spin = Gtk.SpinButton(adjustment=adj2)
        self.ret_spin.set_digits(0)
        box.add(self.ret_spin)

    def _build_resets(self, box):
        self._header(box, _("resets_section"))
        h = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        b1 = Gtk.Button.new_with_label(_("reset_today"))
        b1.connect("clicked", self._on_reset_today)
        b2 = Gtk.Button.new_with_label(_("reset_month"))
        b2.connect("clicked", self._on_reset_month)
        h.add(b1)
        h.add(b2)
        box.add(h)

    # ---- تصفير ----
    def _on_reset_today(self, *a):
        if confirm_dialog(self, _("confirm_reset_today")):
            self.ctx.stats.reset_today()
            info_dialog(self, _("reset_done"))

    def _on_reset_month(self, *a):
        if confirm_dialog(self, _("confirm_reset_month")):
            self.ctx.stats.reset_month()
            info_dialog(self, _("reset_done"))

    # ---- الحفظ ----
    def _on_response(self, dlg, resp):
        if resp != Gtk.ResponseType.OK:
            return
        cfg = self.ctx.cfg
        cfg.set("unit_mode", self.unit_cb.get_active_id() or "KB/s")
        cfg.set("theme", self.theme_cb.get_active_id() or "dark")
        if self.auto_cb.get_active():
            cfg.set("interfaces", [])
        else:
            cfg.set(
                "interfaces",
                [cb.iface for cb in self._iface_cbs if cb.get_active()],
            )
        cfg.set("show_widget", bool(self.sw_widget.get_active()))
        cfg.set("keep_above", bool(self.sw_above.get_active()))
        cfg.set("autohide", bool(self.sw_hide.get_active()))
        cfg.set("cap_gb", float(self.cap_spin.get_value()))
        cfg.set("retention_days", int(self.ret_spin.get_value()))
        if self.sw_boot.get_active():
            autostart.enable(True)
        else:
            autostart.disable()
        cfg.save()
        self.ctx.apply_settings()
