# المساهمة

شكرًا لاهتمامك بالمساهمة في Net Speed Monitor. يُرجى فتح نقاش أو بلاغ قبل
التغييرات الكبيرة، وإرفاق خطوات إعادة الإنتاج عند الإبلاغ عن مشكلة.

## بيئة التطوير

على Ubuntu، ثبّت اعتماديات التطبيق وأدوات الاختبار والبناء:

```bash
sudo apt install python3 python3-pytest python3-gi python3-gi-cairo \
  gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 debhelper dpkg-dev
```

شغّل الاختبارات والتحقق من صياغة Python قبل إرسال التغيير:

```bash
/usr/bin/python3 -m pytest -q
/usr/bin/python3 -m compileall -q netspeed_monitor
```

للتأكد من بناء حزمة Ubuntu محليًا:

```bash
dpkg-buildpackage --build=binary --no-sign
```

## إرشادات طلبات الدمج

- اجعل التغييرات مركزة، وأضف اختبارًا للسلوك الجديد أو المصحح متى أمكن.
- لا ترفق ملفات البناء أو قواعد البيانات أو بيانات الشبكة الشخصية.
- اذكر إصدار Ubuntu وبيئة سطح المكتب (GNOME/Wayland أو X11) عند وصف مشكلة.
- لا تُعلن دعم Windows؛ التطبيق لا يدعمه حاليًا (التفاصيل في README.md).
- حافظ على التوافق مع الرخصة MIT، وتأكد من امتلاك حق نشر أي أصل بصري تضيفه.
