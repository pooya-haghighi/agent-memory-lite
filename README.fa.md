# حافظهٔ سبک ایجنت (agent-memory-lite)

[English](README.md)

**حافظهٔ بلندمدت سبک و محلی برای ایجنت‌های هوش مصنوعی.** یک فایل SQLite،
فقط کتابخانهٔ استاندارد پایتون؛ بدون کلید API، بدون دیتابیس برداری، بدون
اینترنت. جست‌وجوی کلیدواژه‌ای که متن فارسی و عربی را هم درست می‌فهمد:
ی/ک عربی، نیم‌فاصله و عددهای فارسی.

## چرا؟

ایجنت‌ها بین هر جلسه همه‌چیز را فراموش می‌کنند. راه‌های معمول سنگین‌اند:
سرویس حافظهٔ ابری، مدل امبدینگ یا دیتابیس برداری. برای یک ایجنت شخصی،
بات یا نمونهٔ اولیه، معمولاً فقط همین لازم است: واقعیت‌ها را ذخیره کن،
بعداً مرتبط‌ها را پیدا کن و کهنه‌ها را فراموش کن.

## نصب

```bash
git clone https://github.com/pooya-haghighi/agent-memory-lite
cd agent-memory-lite
pip install -e .
```

یا بدون نصب: `PYTHONPATH=src python your_script.py` (پایتون ۳٫۱۰ به بالا، بدون وابستگی.)

## شروع سریع

```python
from agent_memory_lite import MemoryStore

store = MemoryStore("agent-memory.db")
store.add("کاربر چای سبز دوست دارد", tags=["preference"], importance=0.8)
store.add("User prefers tea over coffee", tags=["preference"])

# جست‌وجو با ی/ک عربی هم متن فارسی را پیدا می‌کند:
for hit in store.search("كاربر چاي"):
    print(hit.score, hit.text)

store.forget_older_than(90)   # خاطره‌های قدیمی‌تر از ۹۰ روز حذف شوند
store.prune(1000)             # حداکثر ۱۰۰۰ خاطره بماند؛ کم‌اهمیت‌ها اول می‌روند
```

## خط فرمان

```bash
python -m agent_memory_lite --db memory.db add "قرار ملاقات فردا ساعت ۹" --tag کاری
python -m agent_memory_lite --db memory.db search "قرار ملاقات"
python -m agent_memory_lite --db memory.db list --limit 10
```

## محدودیت‌های صادقانه

- **جست‌وجو کلیدواژه‌ای است، نه معنایی.** مترادف‌ها پیدا نمی‌شوند مگر
  همان کلمه‌ها در متن باشند.
- **تک‌پردازشی است.** فایل SQLite را بین چند نویسندهٔ هم‌زمان شریک نشوید.
- **استخراج خودکار ندارد.** خودتان تصمیم می‌گیرید چه چیزی ارزش یادآوری دارد.
- برای هزاران خاطره راحت است، نه میلیون‌ها.

## تست

```bash
PYTHONPATH=src python -m unittest discover -s tests
PYTHONPATH=src python examples/demo.py
```

## لایسنس

MIT — فایل [LICENSE](LICENSE) را ببینید.
