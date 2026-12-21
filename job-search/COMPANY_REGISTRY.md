# Egyptian Employer & ATS Registry

هذا السجل نقطة بداية قابلة للتوسع، وليس ادعاءً بحصر كل صاحب عمل في مصر. يحتوي على شركات محلية ودولية لديها عمليات توظيف/وظائف في مصر، مع روابط صفحاتها الرسمية.

## حالات الثقة
- `verified`: تم العثور على رابط ATS خاص بالشركة ومصدر رسمي/إعلان وظيفي يثبت الارتباط.
- `vendor-confirmed; endpoint pending`: الشركة تصرح باسم المنصة، لكن عنوان بوابة ATS المستقلة لم يُثبت بعد.
- `careers-page verified; ATS pending`: صفحة التوظيف رسمية، لكن لا نخمن مزود ATS.

## الاختبار
شغّل من جذر المستودع:
```bash
python -m pip install "playwright>=1.50,<2"
python -m playwright install chromium
python job-search/company_ats_smoke.py job-search/egypt_company_registry.json output/egypt-company-ats-smoke.json
```
كل شركة تُفحص في سجل مستقل: صفحة التوظيف الرسمية، ثم عنوان ATS الخاص بالشركة إذا كان معروفاً. يتم تسجيل HTTP status والرابط النهائي والمنصة المكتشفة وروابط ATS الموجودة في الصفحة.

## ضوابط
- لا تسجيل دخول، لا إرسال نماذج، لا تقديم وظائف، لا تجاوز CAPTCHA أو الحماية.
- `reachable` يعني استجابة HTTP فقط؛ لا يعني وجود إعلان نشط.
- لا يُسجّل ATS على أنه معروف إلا بعد رصد رابط الشركة الفعلي أو مصدر رسمي يحدد المنصة.
- الشركات ذات ATS غير المعروف تبقى Pending ولا يتم اختلاق روابط بوابات لها.

## التوسع
أضف سجلاً لكل شركة في `egypt_company_registry.json` مع رابط careers الرسمي، ومزود ATS ورابطه فقط عند ثبوت ذلك. شغّل workflow وراجع `egypt-company-ats-evidence` قبل ترقية حالة أي سجل.
