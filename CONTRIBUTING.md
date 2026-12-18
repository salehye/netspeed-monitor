# المساهمة

شكرًا لاهتمامك بالمساهمة في Net Speed Monitor. يُرجى فتح نقاش أو بلاغ قبل
التغييرات الكبيرة، وإرفاق خطوات إعادة الإنتاج عند الإبلاغ عن مشكلة.

## بيئة تطوير Ubuntu

ثبّت اعتماديات التطبيق وأدوات الاختبار والبناء:

```bash
sudo apt install python3 python3-pytest python3-gi python3-gi-cairo \
  gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 debhelper dpkg-dev
```

شغّل الاختبارات والتحقق من صياغة Python قبل إرسال التغيير:

```bash
/usr/bin/python3 -m pytest -q
/usr/bin/python3 -m compileall -q netspeed_monitor
```

لبناء حزمة Ubuntu محليًا:

```bash
dpkg-buildpackage --build=binary --no-sign
```

## تطوير نسخة Windows

على Windows 10/11 ‏64-bit مع Python 3.12، ثبّت اعتماديات النسخة واختبرها:

```powershell
py -3.12 -m pip install -r windows-requirements.txt pytest
py -3.12 -m pytest -q
py -3.12 -m compileall -q netspeed_monitor
```

يُنتج سير عمل GitHub Actions مُثبّت Windows باستخدام PyInstaller وInno Setup.
اختبر المُثبّت وميزات الشبكة والإقلاع التلقائي على Windows فعلي قبل إعلان دعم
الإصدار.

## إرشادات طلبات الدمج

- اجعل التغييرات مركزة، وأضف اختبارًا للسلوك الجديد أو المصحح متى أمكن.
- لا ترفق ملفات البناء أو قواعد البيانات أو بيانات الشبكة الشخصية.
- اذكر إصدار النظام وبيئة سطح المكتب عند وصف مشكلة.
- لا تعلن دعم Windows المستقر قبل اجتياز البناء واختبار المُثبّت على جهاز فعلي؛
  راجع حالة الإصدار في README.md.
- حافظ على التوافق مع الرخصة MIT، وتأكد من امتلاك حق نشر أي أصل بصري تضيفه.
