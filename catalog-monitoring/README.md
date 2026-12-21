# Catalog Monitoring Engine

خط معالجة محلي: تنزيل PDF عبر HTTPS، التحقق من الحجم والترويسة، جرد كل الصفحات، استخراج النص المضمن، OCR عربي/إنجليزي، حفظ صورة لكل صفحة، ومطابقة أسماء العلامات التجارية على نص OCR. ينتج `audit.json` و`visual-review-manifest.csv` وصورة لكل صفحة.

```bash
python -m pip install -e ".[ocr]"
# ثبّت Tesseract مع ara/eng وPoppler على النظام
python catalog-monitoring/run_catalog.py "https://example.org/catalog.pdf" --pdf data/catalog.pdf --output output/catalog-audit --lang eng+ara --brands catalog-monitoring/brands.example.json
```

ملف manifest يضع كل صفحة في حالة `PENDING` للفحص البصري. OCR النصي لا يثبت غياب المنتج ولا يؤكد الشعارات/العبوات بصرياً؛ يجب مراجعة كل صورة صفحة وتسجيل العلامات المؤكدة في manifest. لا تُعلن نتيجة سلبية شاملة إذا كانت صفحات غير متاحة أو لم تُراجع.
