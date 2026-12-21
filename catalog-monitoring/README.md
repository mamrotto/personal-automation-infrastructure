# Catalog Monitoring Engine

خط معالجة محلي قابل للتدقيق: تنزيل PDF عبر HTTPS، التحقق من ترويسة PDF وحجم الملف، جرد كل الصفحات، استخراج النص المضمن، OCR عربي/إنجليزي، حفظ صورة لكل صفحة، ثم مطابقة أسماء العلامات على النص. أمر التشغيل:

```bash
python -m pip install -e ".[ocr]"
# ثبّت Tesseract وملفات اللغة ara وeng وPoppler على النظام
python catalog-monitoring/run_catalog.py "https://example.org/catalog.pdf" --pdf data/catalog.pdf --output output/catalog-audit --lang eng+ara
```

ينتج `audit.json` وصورة `page-001.png` لكل صفحة. OCR لا يثبت غياب العلامة، ولا يقوم هذا البرنامج وحده بفحص بصري للشعارات/المنتجات. يجب مراجعة كل صورة صفحة وتوثيق الصفحات التي لم تُراجع. راجع `docs/INTEGRATION_TEST_MATRIX.md` لسجل ما يثبته اختبار التكامل الحي.
