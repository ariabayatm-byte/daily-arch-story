# A1mehrazi-DesignStudio — Daily Architectural Story (100% Free)

این پروژه هر روز **ساعت ۹:۰۰ صبح به وقت تهران (`05:30 UTC`)** به‌صورت کاملاً رایگان و ابری (حتی وقتی کامپیوترتان خاموش است) یک استوری `1080×1920` مینیمال از یکی از **۶۰ بنای شاخص معماری ایران و جهان** (یک روز در میان: ایران ← دنیا ← ایران ← دنیا) تولید و مستقیم روی استوری پیج **A1mehrazi-DesignStudio** منتشر می‌کند.

## ویژگی‌ها
- **۱۰۰٪ رایگان:** اجرای زمان‌بندی‌شده با **GitHub Actions** + انتشار رسمی با **Instagram Graph API** (بدون Zapier، بدون هاست پولی، بدون کارت بانکی).
- **طراحی اختصاصی استودیو:** پس‌زمینه سفید معماری، خطوط مویی، مربع/خط آبی فنی (`#2563EB`)، تایپوگرافی **IBM Plex Sans + Mono**، شعار `where fantasy meets Reality` و رعایت کامل ناحیه امن (Safe Zone) اینستاگرام.
- **۶۰ بنای گلچین‌شده (۳۰ ایران + ۳۰ دنیا):** بدون تکرار تا ۲ ماه کامل؛ پس از پایان چرخه به‌صورت خودکار از ابتدا شروع می‌شود.
- **تأمین عکس رایگان با Attribution:** دریافت عکس باکیفیت از **Wikipedia / Wikimedia Commons API** بدون نیاز به کلید API.

---

## مراحل راه‌اندازی (یک‌بار، حدود ۱۰ دقیقه)

### گام ۱ — ساخت ریپازیتوری رایگان و Public در GitHub
1. در [GitHub](https://github.com) یک ریپازیتوری جدید **Public** بسازید (مثلاً `daily-arch-story`).
   - *چرا Public؟* تا Meta بتواند عکس روزانه را از لینک عمومی `raw.githubusercontent.com` به‌صورت رایگان بخواند. نگران رمزها نباشید: **هیچ توکن یا کلیدی داخل کد قرار نمی‌گیرد** و همه‌چیز در **GitHub Secrets** (کاملاً رمزنگاری‌شده و مخفی) ذخیره می‌شود.
2. محتویات همین پوشه `daily-arch-story/` را داخل آن ریپازیتوری آپلود/push کنید.
3. برای **تست فوری تصویر قبل از اتصال اینستاگرام**:
   - در GitHub وارد تب **Actions** شوید ← `Daily Architectural Story` ← **Run workflow**
   - تیک **`dry_run`** را بزنید و اجرا کنید.
   - پس از ~۳۰ ثانیه، عکس استوری در پوشه `published/` ظاهر می‌شود تا طراحی آن را ببینید!

---

### گام ۲ — گرفتن `IG_USER_ID` و `IG_ACCESS_TOKEN` همیشگی (رایگان از Meta)
چون اکانت شما **Business** است و به **Facebook Page** متصل است:

1. **ساخت App رایگان در Meta for Developers:**
   - به [developers.facebook.com](https://developers.facebook.com) بروید ← **My Apps** ← **Create App**.
   - گزینه **Other** ← نوع **Business** را انتخاب کنید و یک اسم مثل `A1mehrazi Story Bot` بگذارید.
   - App در حالت **Development Mode** باقی می‌ماند (چون فقط برای اکانت خودتان منتشر می‌کند، **نیازی به App Review نیست**).

2. **ساخت System User Token (بدون انقضا):**
   - وارد **Meta Business Settings** شوید (`business.facebook.com/settings`).
   - از منوی سمت چپ: **Users** ← **System Users** ← **Add** (نقش: **Admin**).
   - روی System User ساخته‌شده بزنید ← **Add Assets** ← **Pages** و **Instagram Accounts** مربوط به `A1mehrazi-DesignStudio` را با دسترسی **Full Control** اضافه کنید.
   - سپس **Generate New Token** را بزنید، App خود را انتخاب کنید، مدت انقضا را روی **Never** بگذارید و این دسترسی‌ها را تیک بزنید:
     - `instagram_basic`
     - `instagram_content_publish`
     - `pages_show_list`
     - `pages_read_engagement`
   - توکن تولیدشده را همان لحظه کپی کنید (این همان **`IG_ACCESS_TOKEN`** است).

3. **پیدا کردن `IG_USER_ID`:**
   - در [Graph API Explorer](https://developers.facebook.com/tools/explorer/) (یا با مرورگر) با توکن خود این آدرس را صدا بزنید:
     ```text
     https://graph.facebook.com/v21.0/me/accounts?fields=name,instagram_business_account&access_token=YOUR_TOKEN
     ```
   - مقدار عددی داخل `instagram_business_account.id` همان **`IG_USER_ID`** شماست.

---

### گام ۳ — ثبت رمزها در GitHub Secrets
در ریپازیتوری GitHub خود به این مسیر بروید:
**Settings** ← **Secrets and variables** ← **Actions** ← **New repository secret**

این ۲ مورد را بسازید:
- `IG_USER_ID` ← عدد ID اکانت بیزنس اینستاگرام
- `IG_ACCESS_TOKEN` ← توکن بدون انقضای System User

---

### گام ۴ — تست نهایی انتشار و اجرا
1. در تب **Actions** ← `Daily Architectural Story` ← **Run workflow** (این بار `dry_run` را خاموش بگذارید).
2. اگر با موفقیت سبز شد، استوری روی پیج منتشر می‌شود و از فردا **هر روز ساعت ۹:۰۰ صبح به وقت تهران** به‌صورت کاملاً خودکار منتشر خواهد شد!

---

## نکات مهم
- **محدودیت API اینستاگرام:** امکان اضافه کردن استیکرهای تعاملی (نظرسنجی، لینک، لوکیشن) از طریق API وجود ندارد؛ اما عکس کامل `1080×1920` با طراحی تمیز منتشر می‌شود.
- **تاخیر چند دقیقه‌ای GitHub Cron:** زمان‌بندی رایگان GitHub Actions معمولاً بین ۰ تا ۱۰ دقیقه حول ساعت `09:00` اجرا می‌شود (طبیعی و استاندارد GitHub است).
- **ویرایش لیست بناها یا نقل‌قول‌ها:** فایل `data/landmarks.json` را هر زمان خواستید ویرایش کنید یا بناهای جدید اضافه نمایید.
