# Job Search Engine

يتكون من ثلاثة أجزاء: اكتشاف وظائف من لوحات ATS العامة، والتحقق من روابط الإعلانات مباشرة، واختبار صفحة الإعلان باستخدام Playwright.

## اكتشاف ATS

ملف `filters.example.json` يوفّر بداية لقائمة عناوين AR/Credit Control بمستوى Manager/Head ونطاق جغرافي داخل مصر. عدّل قوائم العناوين/المواقع حسب الشركة واللغة التي تنشر بها؛ لا يُحذف السجل غير المطابق على أنه إعلان غير نشط، بل لا يدخل shortlist فقط.
يدعم حالياً واجهات اللوحات العامة:
- Greenhouse Boards API
- Lever Postings API
- Ashby Job Board API

انسخ `ats_boards.example.json` إلى `ats_boards.json` واستبدل القيم بمعرّفات لوحات الشركات المستهدفة. شغّل:
```bash
python job-search/discover_ats.py --config job-search/ats_boards.json --output output/ats-discovered.json
```
الاكتشاف لا يثبت أن الإعلان ما زال مفتوحاً؛ كل رابط ينتقل إلى حالة `found_unverified`.

## التحقق من الإعلان
```bash
python -m pip install -e ".[browser]"
python -m playwright install chromium
python job-search/verify_jobs_browser.py --input output/ats-discovered.json --output output/verified-jobs.json
```
التحقق يقرأ الصفحة المباشرة، نص الإغلاق، زر التقديم وبيانات JobPosting المنظمة (مثل validThrough). لا يسجل الدخول أو يرسل طلبات توظيف أو يتجاوز CAPTCHA. الحالات: `active_evidence`, `not_active_evidence`, `inconclusive`, `unreachable`.

## حدود التغطية
أضف معرّفات لوحات الشركات الحقيقية. Greenhouse/Lever/Ashby مدعومة كواجهات عامة؛ Workday وOracle وغيرها تحتاج روابط ATS خاصة بكل شركة، ولا يمكن الادعاء باختبارها من الصفحة الرئيسية للمنتج. LinkedIn وWuzzuf وGlassdoor وNaukriGulf وGoogle Jobs تُفحص صفحاتها العامة في smoke workflow فقط، وليس كل نتائجها أو كل الإعلانات.
