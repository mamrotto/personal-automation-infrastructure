# قالب Journal Price

المدخلات: CSV يحتوي ItemRelation وAmount، وقوائم AccountRelation تمرر صراحةً عبر سطر الأوامر.

```bash
python -m pip install -e ".[excel]"
python excel-data/journal_price.py templates/journal-price/items.example.csv output/journal-price.xlsx --lists "LIST-A,LIST-B" --from-date 2026-12-01 --to-date 2026-12-31
```

عدد الصفوف = عدد الأصناف × عدد القوائم. كل صنف يظهر مرة واحدة في كل قائمة، والسعر يطابق المصدر. يرفض القالب الأكواد المكررة والفارغة والأسعار السالبة أو غير الرقمية. راجع الناتج بصرياً قبل الاستيراد إلى ERP. عالج كل جدول مصدر في ملف مستقل.
