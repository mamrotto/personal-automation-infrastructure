# Job Search Engine

محرك بحث/تحقق قابل للتوسعة. يستقبل روابط نتائج أو إعلانات مرشحة من مصادر مصرح بها، ثم يفحص كل رابط إعلان مباشرةً ويُخرج أدلة HTTP/صفحة وبيانات وصفية. لا يدّعي اكتمال البحث الشامل ولا يحوّل نتيجة بحث إلى إعلان نشط تلقائياً.

## التشغيل
```bash
python -m pip install -e ".[browser]"
python job-search/verify_jobs.py --input job-search/targets.example.json --output output/jobs-http.json
python -m playwright install chromium
python job-search/verify_jobs_browser.py --input job-search/targets.example.json --output output/jobs-browser.json
```

كل سجل إدخال يحتوي `source`, `url` وحقولاً اختيارية مثل `title`, `company`, `location`, `role`. الفحص read-only ولا يسجل الدخول أو يرسل نماذج. الحالات: `active_evidence`, `not_active_evidence`, `inconclusive`, `unreachable`. صفحة نتائج البحث ليست دليلاً على أن الإعلان ما زال مفتوحاً؛ افحص صفحة الإعلان/ATS المباشرة. المحرك يقرأ نص الصفحة وبيانات JobPosting المنظمة إن وجدت. قد تحتاج بعض المواقع إلى جلسة مصرح بها أو تتعذر بسبب الحماية؛ تسجل حينها inconclusive/unreachable ولا يتم تجاوز الحماية.

## التغطية
أضف رابط صفحة الوظائف/ATS المباشر لكل شركة في ملف الإدخال. منصات LinkedIn وWuzzuf وGlassdoor وNaukriGulf وGoogle Jobs وGreenhouse وLever وWorkday وOracle مدرجة كصفحات عامة لاختبارات الاستجابة فقط؛ لا تمثل هذه الاختبارات فحص كل إعلان أو كل حساب ATS خاص بشركة.
