# مراقب سرعة الشبكة — Net Speed Monitor

تطبيق مكتبي خفيف لمراقبة سرعة الشبكة بواجهة **عربية RTL كاملة**. نسخة Ubuntu
مبنية بـ **Python + GTK3**، ونسخة Windows مستقلة بواجهة **PySide6/Qt**.

- عدّاد سرعة لحظي **↓ تنزيل / ↑ رفع** في منطقة الإشعارات (AppIndicator على GNOME،
  وأيقونة صينية النظام على Windows) وكذلك في **عنصر عائم** فوق النوافذ.
- تتبّع **استخدام اليوم** و**استخدام الشهر** مع سجل يومي في SQLite وتصفير تلقائي
  عند منتصف الليل (ومنوال من الإعدادات).
- **لوحة معلومات منبثقة**: نوع الاتصال (اسم شبكة الواي فاي أو واجهة الإيثرنت)،
  استهلاك اليوم والشهر، رسم بياني حي لآخر دقيقتين، وسجل آخر 7 أيام + تصدير CSV.
- **إعدادات شاملة**: وحدات KB/s أو Kbps، اختيار الواجهات المراقبة، المظهر
  داكن/فاتح، الإقلاع عند بدء النظام، حد شهري للبيانات مع إشعارات عند 80٪ و100٪،
  وخفوت تلقائي للعنصر العائم في نسخة GTK.

| الوضع الداكن                                      | الوضع الفاتح                                       |
| ------------------------------------------------- | -------------------------------------------------- |
| ![اللوحة الداكنة](screenshots/dashboard-dark.png) | ![اللوحة الفاتحة](screenshots/dashboard-light.png) |

| العنصر العائم                                 | الإعدادات                                   |
| --------------------------------------------- | ------------------------------------------- |
| ![العنصر العائم](screenshots/widget-dark.png) | ![الإعدادات](screenshots/settings-dark.png) |

---

## المتطلبات

- Ubuntu 24.04 (أو توزيعة Linux بجلسة GTK/GNOME + X11 أو Wayland).
- Python 3 مع PyGObject وGTK3 — كلها من مستودعات النظام.
- Windows 10/11 ‏64-bit لنسخة Windows الأولية.

## التثبيت السريع (موصى به)

```bash
cd netspeed-monitor
chmod +x install.sh
./install.sh
```

يقوم السكربت بـ: تثبيت الاعتماديات عبر apt، نسخ التطبيق إلى `~/.local/lib/`،
إنشاء المشغّل `~/.local/bin/netmon`، إضافة أيقونة ومدخل قائمة التطبيقات
«مراقب سرعة الشبكة»، ويسألك عن تفعيل الإقلاع التلقائي.

### حزمة Ubuntu الجاهزة

تُبنى حزمة `.deb` تلقائيًا بواسطة GitHub Actions عند كل تحديث، ويمكن تنزيلها من
قسم **Releases** بعد نشر إصدار. ملفات الاختبار المؤقتة فقط تظهر تحت
**Actions → Ubuntu package → Artifacts**. بعد تنزيل ملف `.deb` من الإصدار، ثبّت
الحزمة عبر:

[تنزيل حزمة Ubuntu 24.04 — الإصدار التجريبي v1.0.0](https://github.com/salehye/netspeed-monitor/releases/download/v1.0.0/netspeed-monitor_1.0.0-1_all.deb)

```bash
sudo apt install ./netspeed-monitor_1.0.0-1_all.deb
```

يحصل هذا التثبيت على الاعتماديات من مستودعات Ubuntu، ويُدار التحديث والحذف عبر
مدير الحزم (`sudo apt remove netspeed-monitor`). لا تزال إعدادات المستخدم وسجلاته
في مجلد المنزل.

### Windows (نسخة أولية)

يتوفر [مُثبّت Windows 10/11 ‏64-bit — الإصدار التجريبي v1.0.0](https://github.com/salehye/netspeed-monitor/releases/download/v1.0.0/netspeed-monitor-setup-1.0.0.exe).
نزّله وشغّله؛ لا يحتاج المستخدم النهائي إلى تثبيت Python. تُبنى هذه النسخة بواجهة
Qt وعدادات الشبكة عبر psutil، بينما تبقى نسخة Ubuntu على GTK واعتماديات النظام.
تدعم الواجهة الحالية العنصر العائم والرسم والسجل والتصدير، لكن بعض تكاملات
GNOME وخفوت العنصر تلقائيًا خاصة بنسخة Linux وليست جزءًا من واجهة Windows بعد.

هذه أول نسخة Windows وما زالت تحتاج اختبارًا على أجهزة Windows فعلية، خصوصًا
سلوك محولات الشبكة وWi-Fi والإقلاع التلقائي والإشعارات. نجح البناء والاختبار
الآليان على GitHub Actions، لكن لا تُعدّ النسخة مستقرة قبل تجربتها على Windows 10/11
فعليًا.
في نسخة Windows: النقر على العنصر العائم يفتح اللوحة، والسحب يغيّر موضعه، وعجلة
الفأرة تبدّل الوحدات، والنقر بالزر الأيمن يفتح اللوحة مباشرة. تُرشّح الواجهات
الفيزيائية عبر Windows PowerShell عند توفره؛ وإلا تُراقب المحولات النشطة غير
الحلقية، وقد يشمل ذلك محول VPN أو محولًا افتراضيًا.
أُرفقت مع المثبّت رخصة المشروع وإشعارات واعتماديات الطرف الثالث. قبل كل إصدار،
راجع [الإشعارات](THIRD_PARTY_NOTICES.md) والملفات التي يجمعها
`tools/collect_windows_licenses.py`، وأرفق نصوص الرخصة والشفرة المصدرية أو معلومات
إعادة الربط التي تتطلبها رخص الاعتماديات.

تُنشر ملفات التثبيت كأصول ضمن **GitHub Releases**. قسم **GitHub Packages** مخصص
لسجلات الحاويات وحزم اللغات/مديري الحزم المدعومين، وليس لاستضافة ملفات `.deb` أو
`.exe` العامة؛ لذلك سيبقى فارغًا ما لم يُضف المشروع نوع حزمة مناسبًا له لاحقًا.

## التثبيت اليدوي والاعتماديات

### عبر apt (الأسهل والأفضل)

```bash
sudo apt update
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 \
                 gir1.2-ayatanaappindicator3-0.1 \
                 network-manager wireless-tools fonts-noto-core
```

### عبر pip (بديل على Linux — يحتاج أدوات بناء)

```bash
sudo apt install libgirepository-1.0-dev libcairo2-dev pkg-config \
                 python3-dev gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1
pip3 install PyGObject pycairo
```

ثم شغّل التطبيق مباشرة من مجلد المصدر:

```bash
./netmon
```

## التشغيل

```bash
netmon                 # من الطرفية أو قائمة التطبيقات: «مراقب سرعة الشبكة»
netmon --background    # بدء في الخلفية دون فتح اللوحة (للإقلاع التلقائي)
netmon --version
```

عند التشغيل يظهر المؤشر في الشريط العلوي بالتسمية الحية `↓ 1.2 MB/s ↑ 320 KB/s`
مع العنصر العائم. النقر على أي منهما يفتح لوحة الشبكة.

## الإقلاع التلقائي عند بدء النظام

### الطريقة الأولى: من داخل التطبيق (الأبسط)

الإعدادات ← «التشغيل عند إقلاع النظام» — ينشئ التطبيق ملف
`~/.config/autostart/netspeed-monitor.desktop` تلقائيًا.

### الطريقة الثانية: خدمة systemd للمستخدم

```bash
mkdir -p ~/.config/systemd/user
cp systemd-user/netspeed-monitor.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now netspeed-monitor.service
```

ملاحظة: هذه الخدمة ترتبط بـ `graphical-session.target`؛ في بعض جلسات GNOME
لا تُهيّئ متغيرات البيئة الرسومية للخدمات، لذا تبقى طريقة `.desktop` (الأولى)
الأكثر موثوقية للتطبيقات الرسومية.

## الاستخدام

### العنصر العائم (Ubuntu)

- **نقرة واحدة**: فتح لوحة الشبكة.
- **سحب**: تحريك العنصر (يُحفظ الموضع تلقائيًا).
- **عجلة الفأرة**: تبديل الوحدات KB/s ↔ Kbps فورًا.
- **نقر يمين**: قائمة (لوحة، إعدادات، البقاء فوق النوافذ، إخفاء، إنهاء).
- **الخفوت التلقائي**: بعد 5 ثوانٍ من السكون تخفت الشفافية وتعود عند لمسه
  (يُعطَّل من الإعدادات).

### لوحة الشبكة

تعرض نوع الاتصال واسم الشبكة وعنوان IP، استخدام اليوم والشهر مفصّلًا (تنزيل/رفع)،
شريط تقدم نسبة استهلاك الحد الشهري إن كان مفعّلًا، الرسم البياني المباشر، وسجل
آخر 7 أيام مع زر **تصدير CSV** وزر **تصفير استخدام اليوم**.

### الإعدادات

| الخيار              | الوصف                                                                                                                       |
| ------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| وحدات السرعة        | كيلوبايت/ثانية (KB/s) أو كيلوبت/ثانية (Kbps) بحساب المزودين                                                                 |
| الواجهات المراقبة   | «تلقائي» يرصد كل الواجهات الفيزيائية (wlan0، wlp2s0، eth0، enp3s0…) ويتجاهل الافتراضية (docker/br-/veth…)، أو حدّدها يدويًا |
| المظهر              | داكن أو فاتح                                                                                                                |
| العنصر العائم       | إظهار، البقاء فوق النوافذ، خفوت تلقائي                                                                                      |
| التشغيل عند الإقلاع | إدارة ملف autostart تلقائيًا                                                                                                |
| حد البيانات الشهري  | بالغيغابايت؛ إشعار عند 80٪ و100٪ (مرة واحدة شهريًا)                                                                         |
| الاحتفاظ بالسجلات   | حذف تلقائي للسجلات الأقدم من N يومًا                                                                                        |
| تصفير الاستخدام     | زرا تصفير اليوم وتصفير الشهر                                                                                                |

## البيانات والملفات

| الملف                 | المسار                                                    |
| --------------------- | --------------------------------------------------------- |
| قاعدة سجل الاستخدام   | `~/.local/share/netspeed-monitor/stats.db` (SQLite + WAL) |
| الإعدادات             | `~/.config/netspeed-monitor/config.json`                  |
| مدخل القائمة          | `~/.local/share/applications/netspeed-monitor.desktop`    |
| مدخل الإقلاع التلقائي | `~/.config/autostart/netspeed-monitor.desktop`            |

التصفير التلقائي عند منتصف الليل يتحقق طبيعيًا لأن كل يوم يُخزَّن بمفتاح تاريخ
مستقل — لا يحتاج مؤقت تصفير. التصفير المنوال من الإعدادات أو اللوحة.

## حل المشكلات

- **لا تظهر أيقونة الشريط العلوي**: تأكد من تثبيت
  `gir1.2-ayatanaappindicator3-0.1` وإضافة AppIndicator مفعّلة في GNOME
  (مثبتة افتراضيًا في أوبونتو المكتبي). على X11 يوجد بديل داخلي تلقائي.
- **سحب العنصر العائم لا يعمل على Wayland**: منصة Wayland تمنع تحريك النوافذ
  برمجيًا؛ انتقل لجلسة «Ubuntu on Xorg» لتحريك حر، أو استخدم موضع الإعدادات.
- **أسماء الشبكات (SSID) لا تظهر**: يتطلب `iwgetid` (حزمة wireless-tools) أو
  `nmcli` (network-manager).
- **الخطوط العربية**: ثبّت `fonts-noto-core` للحصول على Noto Sans Arabic.

## الأداء والتصميم

- القراءة من `/proc/net/dev` كل ثانية عبر مؤقّت GLib في الخيط الرئيسي: استدعاء
  نواة رخيص جدًا (أجزاء من الميلي ثانية) — بلا خيوط أو أقفال، وبأقل استهلاك
  CPU/RAM (نحو 25–35 MB ذاكرة).
- الكتابة إلى SQLite مجمّعة كل 5 ثوانٍ لتقليل الإدخال/الإخراج، مع تنظيف تلقائي
  للسجلات حسب مدة الاحتفاظ.
- لا يعتمد على أي خدمة خلفية خارجية؛ كل شيء Python قياسي + GObject Introspection.

## بنية المشروع

```
netspeed-monitor/
├── netmon                    # مشغّل المصدر
├── install.sh / uninstall.sh # التثبيت والإزالة
├── systemd-user/netspeed-monitor.service
├── installer/windows.iss    # مُثبّت Windows عبر Inno Setup
├── windows_entry.py         # نقطة بناء PyInstaller لنسخة Windows
├── windows-requirements.txt # اعتماديات Qt وعدادات Windows
├── tools/collect_windows_licenses.py
├── .github/workflows/       # اختبارات وحزم Ubuntu وWindows ونشر الإصدارات
├── data/icons/netspeed-monitor.svg
├── screenshots/              # لقطات حقيقية من التطبيق
└── netspeed_monitor/
    ├── app.py                # التجميع + Gtk.Application + الحلقة
    ├── monitor.py            # /proc/net/dev → سرعات وفروقات لكل ثانية
    ├── qt_app.py             # واجهة Windows باستخدام PySide6
    ├── windows_backend.py    # عدادات الشبكة ومعلومات محولات Windows
    ├── stats.py              # SQLite: سجل يومي/شهري + تصدير CSV + تصفير
    ├── netinfo.py            # كشف الواجهات + SSID + IP + نوع الاتصال
    ├── chart.py              # رسم بياني حي بـ cairo
    ├── widget.py             # العنصر العائم الشفاف
    ├── tray.py               # AppIndicator / StatusIcon
    ├── dashboard.py          # لوحة المعلومات
    ├── settings_dialog.py    # نافذة الإعدادات
    ├── autostart.py          # إدارة ملفات .desktop
    ├── notify.py             # إشعارات سطح المكتب
    ├── config.py / i18n.py / format.py
    └── __main__.py           # python3 -m netspeed_monitor
```

## إزالة التثبيت

```bash
bash uninstall.sh
```

يحذف ملفات التطبيق والإعدادات ويترك سجلات الاستخدام إلا إن اخترت حذفها.

## الرخصة

MIT — انظر LICENSE.

## حالة دعم الأنظمة

- **Ubuntu 24.04**: هدف البناء والتحقق الآلي الحالي. يتطلب سطح مكتب GTK؛ قد تختلف
  إتاحة أيقونة الشريط بين جلسات GNOME وWayland.
- **Windows 10/11 ‏64-bit**: يتوفر مسار بناء ومُثبّت أولي باستخدام PySide6 وpsutil.
  نجح البناء والاختبار الآلي على مشغّل Windows في GitHub Actions؛ لم يُختبر بعد
  على أجهزة Windows فعلية، لذلك لا يزال إصدارًا تجريبيًا.
- التثبيت من المصدر متاح لتوزيعات Linux الأخرى التي توفر الاعتماديات المذكورة،
  لكنه ليس هدف البناء الآلي الحالي.

## المساهمة والتحضير للنشر

المشروع مرخّص وفق MIT. قبل الإصدار المستقر، اختبر مُثبّت Windows على أجهزة فعلية،
وراجع حقوق نشر الأيقونة ولقطات الشاشة ومتطلبات تراخيص Qt والاعتماديات. يُنشأ إصدار
تجريبي جديد بإضافة وسم Git يبدأ بـ `v`؛ ويبني سير العمل
[release.yml](.github/workflows/release.yml) حزمة Ubuntu ومُثبّت Windows ثم يرفعهما
إلى GitHub Releases. لبناء حزمة Ubuntu محليًا، استخدم
`dpkg-buildpackage --build=binary --no-sign` بعد تثبيت `build-essential` و`debhelper`
و`dpkg-dev` والاعتماديات اللازمة.

إرشادات إعداد بيئة التطوير وإرسال المساهمات موجودة في [CONTRIBUTING.md](CONTRIBUTING.md).

---

### English quick start

Download the [Ubuntu .deb](https://github.com/salehye/netspeed-monitor/releases/download/v1.0.0/netspeed-monitor_1.0.0-1_all.deb)
or the [Windows installer](https://github.com/salehye/netspeed-monitor/releases/download/v1.0.0/netspeed-monitor-setup-1.0.0.exe)
from the [v1.0.0 preview release](https://github.com/salehye/netspeed-monitor/releases/tag/v1.0.0).
The Windows build is a preview and still needs testing on physical Windows devices.

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 \
                 gir1.2-ayatanaappindicator3-0.1 network-manager \
                 wireless-tools fonts-noto-core
./install.sh && ~/.local/bin/netmon
```

A GTK3 (Python) network speed monitor for Ubuntu GNOME with an Arabic RTL UI:
top-bar indicator + floating always-on-top widget, per-day/per-month SQLite
usage history with automatic midnight rollover, a popup dashboard (connection
info, live 2-minute chart, last-7-days table, CSV export), monthly data-cap
notifications at 80%/100%, dark/light themes, and autostart via .desktop or a
systemd user service. Reads `/proc/net/dev` once per second.
