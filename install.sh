#!/usr/bin/env bash
# مثبّت «مراقب سرعة الشبكة» على أوبونتو — يثبّت الاعتماديات ثم ينسخ الملفات
# ويجهّز مدخل قائمة التطبيقات واختياريًا الإقلاع التلقائي.
set -euo pipefail

APP="netspeed-monitor"
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_DIR="$HOME/.local/lib/$APP"
BIN_DIR="$HOME/.local/bin"
APP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"

c_info() { printf '\033[1;34m[+]\033[0m %s\n' "$1"; }
c_ok()   { printf '\033[1;32m[✓]\033[0m %s\n' "$1"; }
c_warn() { printf '\033[1;33m[!]\033[0m %s\n' "$1"; }

# ---------- 1) الاعتماديات عبر apt ----------
REQUIRED_PKGS=(
  python3
  python3-gi
  python3-gi-cairo
  gir1.2-gtk-3.0
)
OPTIONAL_PKGS=(
  gir1.2-ayatanaappindicator3-0.1
  network-manager
  wireless-tools
  fonts-noto-core
)
missing_required=()
missing_optional=()
for p in "${REQUIRED_PKGS[@]}"; do
  dpkg -s "$p" >/dev/null 2>&1 || missing_required+=("$p")
done
for p in "${OPTIONAL_PKGS[@]}"; do
  dpkg -s "$p" >/dev/null 2>&1 || missing_optional+=("$p")
done

if [ ${#missing_required[@]} -gt 0 ]; then
  if ! command -v apt-get >/dev/null 2>&1; then
    c_warn "تعذر العثور على apt-get. ثبّت الاعتماديات المطلوبة يدويًا: ${missing_required[*]}"
    exit 1
  fi
  c_info "تثبيت الاعتماديات المطلوبة: ${missing_required[*]}"
  sudo apt-get update || c_warn "تعذر تحديث فهرس الحزم؛ ستتم محاولة التثبيت على أي حال"
  if ! sudo apt-get install -y "${missing_required[@]}"; then
    c_warn "فشل تثبيت الاعتماديات المطلوبة؛ أُوقف التثبيت قبل نسخ التطبيق"
    exit 1
  fi
fi

if [ ${#missing_optional[@]} -gt 0 ] && command -v apt-get >/dev/null 2>&1; then
  c_info "تثبيت الاعتماديات الاختيارية: ${missing_optional[*]}"
  sudo apt-get install -y "${missing_optional[@]}" || \
    c_warn "تعذر تثبيت بعض الاعتماديات الاختيارية؛ قد لا تتوفر بعض الميزات"
elif [ ${#missing_optional[@]} -gt 0 ]; then
  c_warn "اعتماديات اختيارية غير مثبتة: ${missing_optional[*]}"
fi

c_ok "الاعتماديات المطلوبة متوفرة"

# ---------- 2) نسخ ملفات التطبيق ----------
c_info "نسخ الملفات إلى $INSTALL_DIR"
mkdir -p "$INSTALL_DIR" "$BIN_DIR" "$APP_DIR" "$ICON_DIR"
cp -r "$SRC_DIR/netspeed_monitor" "$INSTALL_DIR/"
cp -r "$SRC_DIR/data" "$INSTALL_DIR/"
[ -f "$SRC_DIR/README.md" ] && cp "$SRC_DIR/README.md" "$INSTALL_DIR/" || true
[ -f "$SRC_DIR/LICENSE" ]   && cp "$SRC_DIR/LICENSE" "$INSTALL_DIR/"   || true
cp "$SRC_DIR/data/icons/netspeed-monitor.svg" "$ICON_DIR/"
command -v gtk-update-icon-cache >/dev/null 2>&1 && \
  gtk-update-icon-cache -f -q "$HOME/.local/share/icons/hicolor" || true

# ---------- 3) المشغّل ~/.local/bin/netmon ----------
c_info "إنشاء المشغّل $BIN_DIR/netmon"
cat > "$BIN_DIR/netmon" <<EOF
#!/usr/bin/env bash
export PYTHONPATH="$INSTALL_DIR\${PYTHONPATH:+:\$PYTHONPATH}"
exec python3 -m netspeed_monitor "\$@"
EOF
chmod +x "$BIN_DIR/netmon"

# ---------- 4) مدخل قائمة التطبيقات ----------
cat > "$APP_DIR/$APP.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=مراقب سرعة الشبكة
Comment=مراقبة سرعة الإنترنت واستخدام البيانات اليومي والشهري
Exec=$BIN_DIR/netmon
Icon=netspeed-monitor
Terminal=false
Categories=Network;Monitor;Utility;
StartupNotify=false
EOF
command -v update-desktop-database >/dev/null 2>&1 && \
  update-desktop-database "$APP_DIR" || true

# ---------- 5) الإقلاع التلقائي (اختياري) ----------
read -r -p "هل تريد التشغيل تلقائيًا عند إقلاع النظام؟ [Y/n] " ans || ans=""
if [[ ! "${ans:-}" =~ ^(n|N) ]]; then
  mkdir -p "$HOME/.config/autostart"
  cat > "$HOME/.config/autostart/$APP.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=مراقب سرعة الشبكة
Comment=مراقبة سرعة الشبكة في الخلفية
Exec="$BIN_DIR/netmon" --background
Icon=netspeed-monitor
Terminal=false
Categories=Network;Monitor;Utility;
X-GNOME-Autostart-enabled=true
EOF
  c_ok "تم تفعيل الإقلاع التلقائي (يمكن تغييره من إعدادات التطبيق)"
fi

# ---------- 6) إنهاء ----------
c_ok "تم التثبيت بنجاح!"
echo "   ▸ التشغيل الآن    : $BIN_DIR/netmon"
echo "   ▸ من قائمة GNOME  : «مراقب سرعة الشبكة»"
echo "   ▸ بيانات الاستخدام: ~/.local/share/netspeed-monitor/stats.db"
echo "   ▸ الإعدادات       : ~/.config/netspeed-monitor/config.json"
echo "   ▸ الإلغاء لاحقًا  : bash $SRC_DIR/uninstall.sh"

case ":$PATH:" in
  *":$BIN_DIR:"*) : ;;
  *) c_warn "أضف $BIN_DIR إلى PATH:"; echo "     echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ~/.bashrc && source ~/.bashrc" ;;
esac
