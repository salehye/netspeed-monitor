#!/usr/bin/env bash
# إزالة «مراقب سرعة الشبكة» — يترك سجلات الاستخدام إلا إذا اخترت حذفها
set -uo pipefail

APP="netspeed-monitor"

echo "إزالة مراقب سرعة الشبكة..."
rm -rf "$HOME/.local/lib/$APP"
rm -f  "$HOME/.local/bin/netmon" \
       "$HOME/.local/share/applications/$APP.desktop" \
       "$HOME/.config/autostart/$APP.desktop" \
       "$HOME/.local/share/icons/hicolor/scalable/apps/$APP.svg"
rm -rf "$HOME/.config/netspeed-monitor"
echo "تمت إزالة ملفات التطبيق والإعدادات."

read -r -p "حذف سجلات الاستخدام أيضًا (~/.local/share/netspeed-monitor)؟ [y/N] " ans || ans=""
if [[ "${ans:-}" =~ ^(y|Y) ]]; then
  rm -rf "$HOME/.local/share/netspeed-monitor"
  echo "تم حذف سجلات الاستخدام."
else
  echo "تم الاحتفاظ بالسجلات في ~/.local/share/netspeed-monitor/stats.db"
fi
