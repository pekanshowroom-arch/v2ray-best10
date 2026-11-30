# اسکنر کانفیگ V2Ray برای PassWall 2

این پروژه اشتراک عمومی
[V2RayCFGDumper](https://github.com/miladtahanian/V2RayCFGDumper)
را دانلود می‌کند، تک‌تک کانفیگ‌ها را با **هستهٔ واقعی Xray** از روی اینترنت همین کامپیوتر تست می‌کند،
بهترین کانفیگ‌های سالم را انتخاب می‌کند و در قالب **بسته‌های ۱۰تایی** در یک مخزن GitHub منتشر می‌کند.

روتر فقط بستهٔ اول (بهترین ۱۰ کانفیگ) را دریافت می‌کند و بسته‌های بعدی برای دستگاه‌های دیگر استفاده می‌شوند.
اسکن سنگین روی کامپیوتر انجام می‌شود و هیچ اسکنی روی روتر اجرا نمی‌شود.

---

## خروجی‌ها

| فایل | کاربرد |
|---|---|
| `output/sub_base64.txt` | بستهٔ اول (بهترین ۱۰ کانفیگ) — **پیشنهادی برای PassWall 2 روتر** |
| `output/sub-01-base64.txt` … `sub-04-base64.txt` | بسته‌های ۱۰تایی Base64؛ هر دستگاه یک بسته |
| `output/sub-all-base64.txt` | همهٔ کانفیگ‌های انتخاب‌شده در یک اشتراک |
| `output/sub.txt` | لینک‌های سادهٔ بستهٔ اول |
| `output/sub-01.txt` … `sub-04.txt` | لینک‌های سادهٔ هر بسته |
| `output/best10.json` | اطلاعات کامل تست‌ها و فهرست بسته‌ها |
| `output/README.md` | جدول وضعیت آخرین اسکن |

نام هر کانفیگ بعد از تست به شکل زیر بازنویسی می‌شود:

```text
01 | VLESS | 420ms | 12.4Mbps | نام اصلی
```

شماره‌ها سراسری‌اند: بستهٔ اول `01` تا `10`، بستهٔ دوم `11` تا `20` و به همین ترتیب.

## آدرس اشتراک آماده

بستهٔ اول (بهترین ۱۰ کانفیگ) برای PassWall 2 روتر:

```text
https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/sub_base64.txt
```

بسته‌های بعدی برای دستگاه‌های دیگر (فقط شمارهٔ بسته را عوض کنید):

```text
https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/sub-02-base64.txt
https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/sub-03-base64.txt
https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/sub-04-base64.txt
```

همهٔ کانفیگ‌ها در یک اشتراک:

```text
https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/sub-all-base64.txt
```

اگر روتر یا دستگاه به GitHub خام دسترسی ندارد (مثلاً به‌روزرسانی اشتراک با timeout متوقف می‌شود)،
آینهٔ `gh-proxy.org` را جلوی آدرس بگذارید:

```text
https://gh-proxy.org/https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/sub_base64.txt
```

اگر نام کاربری یا نام مخزن را تغییر دادید، الگوی کلی این است:

```text
https://raw.githubusercontent.com/<USER>/<REPO>/refs/heads/main/output/sub-02-base64.txt
```

---

## پیش‌نیازها

- Windows 10 یا 11
- Python **3.11 یا جدیدتر**
- Git
- GitHub CLI (`gh`)
- اینترنت در زمان اسکن
- کامپیوتر در زمان اجرای اسکن روشن باشد (یا اسکن بعدی هنگام روشن شدن انجام شود)

نصب سریع پیش‌نیازهای ویندوز:

```powershell
winget install Python.Python.3.12
winget install Git.Git
winget install GitHub.cli
```

بعد از نصب، یک ترمینال جدید باز کنید تا `python` و `gh` در PATH شناخته شوند.

---

## نصب

در پوشهٔ پروژه، PowerShell را باز کنید و اجرا کنید:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
```

این اسکریپت به‌صورت خودکار:

1. محیط مجازی `.venv` می‌سازد.
2. کتابخانهٔ `httpx[socks]` را نصب می‌کند.
3. Xray-core نسخهٔ `v25.12.8` را در `bin/xray.exe` قرار می‌دهد.
4. یک اسکن اولیه انجام می‌دهد (با `-SkipScan` می‌توانید این مرحله را رد کنید).

> چرا نسخهٔ ۲۵؟ چون نسخهٔ ۲۶ گزینهٔ `allowInsecure` را حذف کرده و بخش زیادی از کانفیگ‌های عمومی به آن وابسته‌اند.

اگر دانلود مستقیم GitHub در شبکهٔ شما قطع می‌شود، `bootstrap.py` به‌طور خودکار از آینه‌های
`ghproxy.net` و `gh-proxy.com` استفاده می‌کند. برای دانلود مجدد:

```powershell
.\.venv\Scripts\python.exe bootstrap.py --force
```

---

## اتصال به GitHub و ساخت مخزن

یک‌بار وارد GitHub شوید:

```powershell
gh auth login --hostname github.com --git-protocol https --web
```

سپس مخزن عمومی بسازید و خروجی را push کنید:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup_repo.ps1
```

نام پیش‌فرض مخزن `v2ray-best10` است. برای تغییر نام:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup_repo.ps1 -RepoName my-v2ray-configs
```

در پایان، آدرس خام `sub_base64.txt` را چاپ می‌کند؛ همان را در PassWall 2 وارد کنید.

> مخزن باید **عمومی** باشد. PassWall نمی‌تواند توکن GitHub را برای دریافت فایل خام بفرستد.
> پس همهٔ ۱۰ کانفیگ برای همه قابل مشاهده خواهند بود. کانفیگ خصوصی یا حساس در این پروژه قرار ندهید.

---

## زمان‌بندی خودکار

برای اجرای خودکار هر ۶ ساعت:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install_task.ps1 -RunNow
```

- زمان‌های اجرا: `00:00`، `06:00`، `12:00`، `18:00`
- اگر کامپیوتر در آن زمان خاموش باشد، اسکن هنگام روشن شدن بعدی انجام می‌شود.
- تسک با اکانت کاربر فعلی و فقط وقتی کاربر logged on باشد اجرا می‌شود.

بررسی وضعیت:

```powershell
Get-ScheduledTaskInfo -TaskName ConfigScanner
Start-ScheduledTask -TaskName ConfigScanner
```

حذف تسک:

```powershell
Unregister-ScheduledTask -TaskName ConfigScanner -Confirm:$false
```

برای تغییر بازه:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install_task.ps1 -IntervalHours 12 -RunNow
```

بازه باید یکی از `1, 2, 3, 4, 6, 8, 12, 24` باشد.

---

## اجرای دستی

ساده‌ترین راه استفاده از `run.cmd` است (نیازی به تغییر Execution Policy ندارد):

```text
run.cmd                    # اسکن کامل + انتشار در GitHub
run.cmd --no-push          # اسکن و نوشتن فایل‌ها، بدون push
run.cmd --limit 20         # فقط ۲۰ کانفیگ اول (تست سریع)
run.cmd --batches 2        # دو بستهٔ ۱۰تایی (۲۰ کانفیگ) منتشر کن
run.cmd --top 10 -v        # ۱۰ کانفیگ در هر بسته + لاگ کامل
```

اگر مستقیم با PowerShell اجرا می‌کنید، دسترسی اجرای اسکریپت را موقتاً باز کنید:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1 --no-push
```

گزینه‌های مفید دیگر:

```text
--source <URL>        تغییر آدرس اشتراک مبدأ
--protocols vless,vmess,trojan,ss
--top 10              تعداد کانفیگ در هر بسته
--batches 4           تعداد بسته‌های اشتراک
--concurrency 8       تعداد تست هم‌زمان
--xray <PATH>         مسیر دیگر برای Xray
--no-prefilter        رد کردن فیلتر سریع TCP
--keep-runtime        نگه‌داشتن فایل‌های موقت Xray
```

لاگ هر اجرا در `logs/scan-YYYYMMDD-HHMMSS.log` ذخیره می‌شود.

---

## تنظیمات

فایل `config.json` را می‌توانید ویرایش کنید. مهم‌ترین کلیدها:

| کلید | پیش‌فرض | توضیح |
|---|---:|---|
| `top_n` | `10` | تعداد کانفیگ در هر بستهٔ اشتراک |
| `batch_count` | `4` | تعداد بسته‌های ۱۰تایی (پیش‌فرض ۴ بسته = ۴۰ کانفیگ) |
| `max_per_host` | `2` | حداکثر کانفیگ از هر سرور برای تنوع |
| `min_speed_mbps` | `0.3` | حداقل سرعت مطلوب برای اولویت‌دهی |
| `concurrency` | `10` | تعداد تست هم‌زمان Xray |
| `speed_timeout` | `12` | حداکثر زمان تست سرعت (ثانیه) |
| `speed_bytes` | `2000000` | حجم دانلود تست سرعت |
| `prefilter` | `true` | فیلتر سریع TCP قبل از اجرای Xray |
| `git.enabled` | `true` | انتشار خودکار در GitHub |
| `source_urls` | `[]` | آدرس‌های جایگزین برای دانلود منبع؛ به ترتیب، پیش از `source_url` امتحان می‌شوند |

مقدار `min_speed_mbps` فقط **اولویت** است؛ اگر تعداد کانفیگ‌های سریع کم باشد، از کانفیگ‌های
کندتر هم برای پر کردن بسته‌ها استفاده می‌شود.

تعداد کل کانفیگ‌ها برابر `top_n × batch_count` است. با پیش‌فرض‌ها، ۴۰ کانفیگ در ۴ بستهٔ
۱۰تایی منتشر می‌شود. اگر تعداد کانفیگ‌های سالم کمتر از این عدد باشد، فقط بسته‌های **کامل ۱۰تایی**
منتشر می‌شوند و باقی‌مانده کنار گذاشته می‌شود؛ مثلاً ۳۴ کانفیگ سالم به ۳ بستهٔ ۱۰تایی تبدیل می‌شود.
اگر حتی ۱۰ کانفیگ سالم نباشد، اسکنر خروجی قبلی را منتشر نمی‌کند و خطا می‌دهد.

اگر `raw.githubusercontent.com` مستقیم در دسترس نباشد، اسکنر ابتدا آینه‌های `source_urls`
(مثل `gh-proxy.org`) و در نهایت `source_url` را امتحان می‌کند. به این ترتیب قطعی موقت GitHub
باعث از کار افتادن کل زمان‌بندی نمی‌شود.

---

## روش انتخاب کانفیگ‌ها

1. اشتراک مبدأ دانلود و خط‌به‌خط تجزیه می‌شود.
2. کانفیگ‌های مخدوش (مثل Base64 چسبیده به ابتدای لینک) هم بازیابی می‌شوند.
3. آدرس‌های خصوصی/لوپ‌بک، پروتکل‌های پشتیبانی‌نشده و تکراری‌ها حذف می‌شوند.
4. یک فیلتر سریع TCP انجام می‌شود.
5. هر کانفیگ در یک پروسهٔ کوتاه‌عمر Xray با inbound محلی SOCKS تست می‌شود:
   - تأخیر: `https://www.gstatic.com/generate_204` و جایگزین Cloudflare
   - سرعت: دانلود ۲ مگابایت از `speed.cloudflare.com` و جایگزین Cachefly
6. امتیاز نهایی: **۸۵٪ سرعت + ۱۵٪ تأخیر**
7. حداکثر ۲ کانفیگ از هر هاست انتخاب می‌شود تا تنوع حفظ شود.

همهٔ تست‌ها از اینترنت همین کامپیوتر انجام می‌شوند؛ بنابراین نتیجه با شرایط شبکهٔ واقعی شما
همخوانی بیشتری دارد تا تست از سرور GitHub Actions.

---

## تنظیم PassWall 2

> **نسخهٔ PassWall:** اگر هستهٔ Xray شما نسخهٔ ۲۶ است، `luci-app-passwall2` باید حداقل
> `26.11.11` باشد. نسخه‌های قدیمی‌تر فیلد حذف‌شدهٔ `proxySettings` را تولید می‌کنند و هسته
> با خطای `The feature outbound "proxySettings" has been removed` بالا نمی‌آید.

1. این آدرس را کپی کنید (آینهٔ `gh-proxy.org` برای شبکه‌هایی که GitHub خام را باز نمی‌کنند):

   ```text
   https://gh-proxy.org/https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/sub_base64.txt
   ```

   اگر شبکه‌تان به GitHub خام دسترسی دارد، می‌توانید مستقیم هم بدهید:

   ```text
   https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/sub_base64.txt
   ```

2. در PassWall 2 به بخش **Node Subscription / اشتراک** بروید.
3. آدرس را اضافه کنید؛ نوع اشتراک **Base64** است. اگر باز نشد، `output/sub.txt` را بدهید.
4. بعد از ذخیره، **Manual subscription** بزنید تا ۱۰ نود (بستهٔ اول) اضافه شوند.
5. در **Basic Settings**:
   - **Main switch** روشن باشد.
   - **Client Proxy** روشن باشد تا دستگاه‌های LAN پروکسی شوند.
   - **Localhost Proxy** روشن باشد تا خود روتر هم برای به‌روزرسانی اشتراک از پروکسی استفاده کند.
   - از لیست **Node** نود **01** (بهترین کانفیگ) را انتخاب و ذخیره کنید.
6. در تنظیمات اشتراک (صفحهٔ ویرایش اشتراک):
   - **Filter keyword mode** روی حالت غیرفعال (`0`) باشد تا نام نودها حذف نشوند.
   - **Update Once on Boot** روشن باشد.
   - **Auto Update Mode** روی **Loop Mode** و بازهٔ **۶ ساعت** باشد.
   - **Subscribe URL Access Method** روی **Auto** بماند.
   - **allowInsecure** روشن نشود.
7. بعد از هر به‌روزرسانی، PassWall نود فعلی را بر اساس `address:port` و گروه با نودهای جدید
   تطبیق می‌دهد. اگر آن سرور در اشتراک جدید نباشد، اولین نود سالم اشتراک انتخاب می‌شود؛ بنابراین
   هسته معمولاً روشن می‌ماند. با این حال بعد از هر اسکن، وضعیت **Core** و نود انتخاب‌شده را
   یک‌بار بررسی کنید.

> **دستگاه‌های دیگر:** به هر دستگاه یکی از بسته‌های `sub-02-base64.txt` تا `sub-04-base64.txt`
> را بدهید تا ترافیک دستگاه‌ها روی نودهای مختلف پخش شود. برای اشتراک همه‌کاره،
> `sub-all-base64.txt` را استفاده کنید.

> Touch Check در صفحهٔ اصلی، اتصال خودِ روتر را تست می‌کند و ممکن است قرمز بماند در حالی که
> دستگاه‌های LAN از پروکسی استفاده می‌کنند. تست واقعی را از یک کلاینت (مثلاً با باز کردن
> Google) انجام دهید.

> با هر اسکن، محتوای فایل عوض می‌شود. روتر فقط همان فایل کوچک را می‌گیرد و هیچ اسکنی روی روتر انجام نمی‌شود.

---

## چند اینترنت هم‌زمان (MultiWAN) + PassWall 2

### وضعیت فعلی روتر

- دو اینترنت داریم: `wan` (اینترنت اصلی) و `wanb` (اینترنت دوم).
- در MultiWAN Manager یک سیاست `balanced` با نسبت **۴ به ۱** (wan 80٪، wanb 20٪) و یک سیاست
  `adsl_failover` (اول wan، بعد wanb) تعریف شده است.
- قاعدهٔ پیش‌فرض (`default_rule_v4`) به `balanced` می‌رود؛ یعنی ترافیک به‌صورت
  **per-connection** بین دو خط پخش می‌شود.
- برای هر دو اینترنت `track_ip` تنظیم شد (`192.168.1.1`/`192.168.0.1` و `1.1.1.1`، `8.8.8.8`) و
  وضعیت هر دو در `mwan3 status` به‌صورت **online و tracking active** دیده شد.
- `mmx_mask` روی `0x3F00` است؛ یعنی mwan3 فقط بسته‌هایی را علامت‌گذاری می‌کند که قبلاً با
  PassWall 2 علامت نخورده‌اند. به همین دلیل این دو کنار هم کار می‌کنند.

### معماری پیشنهادی

```text
دستگاه‌های LAN
      │
      ▼
PassWall 2 (nftables) ──► ترافیک ایران/چین: مستقیم (Direct)
      │                   ترافیک خارج: نود 01 (بهترین کانفیگ)
      ▼
mwan3 (balanced) ──► wan (80٪) + wanb (20٪)
```

- **جداسازی داخل/خارج** کار PassWall 2 است: در نود `rulenode` (شنت)، قاعدهٔ `Iran` روی
  `_direct` و `Default` روی بهترین نود اشتراک تنظیم می‌شود. ترافیک ایرانی از پروکسی رد نمی‌شود
  و ترافیک خارجی از نود 01 عبور می‌کند.
- **استفادهٔ هم‌زمان از دو اینترنت** کار mwan3 است: هر اتصال جدید (هر flow) به‌صورت
  وزن‌دار روی wan یا wanb می‌رود. مرورگر، دانلود چندبخشی، و چند دستگاه هم‌زمان از هر دو خط
  استفاده می‌کنند.

### محدودیت مهم

mwan3 **تجمیع واقعی پهنای‌باند** انجام نمی‌دهد. یک اتصال TCP واحد (مثلاً یک دانلود تک‌رشته‌ای
یا Speedtest) فقط از یک اینترنت استفاده می‌کند و سرعتش از سرعت همان خط بیشتر نمی‌شود.
برای جمع شدن واقعی دو خط در یک اتصال باید از MPTCP استفاده کنید (مثلاً OpenMPTCProuter با
یک VPS). با mwan3 فقط «توزیع بار بین اتصال‌ها» و «فیل‌اور» دارید.

### تنظیم وزن‌ها

وزن‌ها را بر اساس سرعت واقعی دو خط تنظیم کنید. مثال:

| نسبت سرعت | weight در member |
|---|---|
| ۴ برابر | `wan=4`, `wanb=1` |
| ۲ برابر | `wan=2`, `wanb=1` |
| برابر | `wan=1`, `wanb=1` |

اگر یک خط ناپایدار است، از سیاست `adsl_failover` استفاده کنید و قاعدهٔ پیش‌فرض را به آن بدهید
تا فقط وقتی خط اول قطع شد، خط دوم وارد شود.

### پایدار نگه داشتن پروکسی

اتصال Xray به سرور پروکسی هم یک flow است؛ با `balanced` ممکن است هر بار از یک خط خارج شود.
اگر سرور پروکسی به تغییر IP حساس است یا قطعی مکرر دیدید، یکی از این دو کار را بکنید:

1. **پایدار (پیشنهادی برای پروکسی):** یک قاعده در mwan3 بسازید که مقصدش IP سرور پروکسی باشد و
   سیاستش `wan_only` باشد. در این حالت پروکسی همیشه از خط اصلی می‌رود و خط دوم برای ترافیک
   مستقیم/داخلی و دستگاه‌های دیگر می‌ماند.
2. **توزیع‌شده:** همه‌چیز روی `balanced` بماند تا هر اتصال پروکسی به‌صورت تصادفی بین دو خط
   پخش شود (سرعت کل بهتر، ولی IP خروجی پروکسی ممکن است عوض شود).

چون IP سرور پروکسی با هر اسکن عوض می‌شود، قاعدهٔ بند ۱ را بعد از هر اسکن به‌روز کنید یا از
یک نام دامنهٔ ثابت برای نود استفاده کنید.

### تنظیم در LuCI

1. **MultiWAN Manager → Interface**: برای `wan` و `wanb` گزینهٔ tracking را روی ping بگذارید و
   `1.1.1.1` و `8.8.8.8` را اضافه کنید (این کار انجام شده است).
2. **Member**: وزن‌ها را مطابق جدول بالا تنظیم کنید.
3. **Policy**: `balanced` را با memberهای وزن‌دار بسازید؛ `adsl_failover` را برای حالت فیل‌اور
   نگه دارید.
4. **Rule**: قاعدهٔ پیش‌فرض به `balanced` اشاره کند. برای پایدار کردن پروکسی، یک قاعدهٔ
   `dest_ip = <IP سرور پروکسی>` با سیاست `wan_only` اضافه کنید.
5. **PassWall 2 → Node List → rulenode → Edit**: `Iran` را روی `Direct` و `Default` را روی
   بهترین نود اشتراک (01) بگذارید.
6. **PassWall 2 → Basic Settings → Node**: `Xray _shunt：[rulenode]` را انتخاب و ذخیره کنید.
7. بعد از ذخیره، **Core** باید RUNNING باشد. با باز کردن یک سایت خارجی و یک سایت ایرانی از
   یک دستگاه LAN، خروجی درست را بررسی کنید.

> بعد از هر به‌روزرسانی اشتراک، PassWall نودهای شنت را بر اساس `address:port` تطبیق می‌دهد.
> اگر نود 01 عوض شده باشد، ممکن است `Default` به نود دیگری برود؛ یک‌بار در Node List مقدار
> `Default` را بررسی کنید.

---

## عیب‌یابی

### `gh` وارد نشده است

```powershell
gh auth login --hostname github.com --git-protocol https --web
```

### هیچ کانفیگی تست را پاس نکرد

- اتصال اینترنت و دسترسی به `raw.githubusercontent.com` را بررسی کنید.
- اگر دانلود با خطای `handshake timed out` یا `connection reset` متوقف شد، وجود آینه در
  `config.json → source_urls` را بررسی کنید. اسکنر به‌طور خودکار `gh-proxy.org` و سپس منبع
  اصلی را امتحان می‌کند و آدرس‌های جایگزین را در لاگ می‌نویسد.
- اسکن سریع با لاگ کامل:

  ```text
  run.cmd --limit 30 -v
  ```

- در `config.json` مقدار `latency_timeout` را موقتاً بیشتر کنید (مثلاً `10`).
- اگر منبع اصلی خراب/خالی است، آدرس دیگری با `--source` بدهید.

### خطای دانلود Xray

```powershell
.\.venv\Scripts\python.exe bootstrap.py --force
```

### تسک زمان‌بندی اجرا نمی‌شود

- کامپیوتر باید روشن و کاربر logged on باشد.
- خروجی این دستور را بررسی کنید:

  ```powershell
  Get-ScheduledTaskInfo -TaskName ConfigScanner
  ```

- یک‌بار دستی اجرا کنید:

  ```powershell
  Start-ScheduledTask -TaskName ConfigScanner
  ```

- لاگ‌های `logs/` را ببینید.

### لینک خام 404 می‌دهد

- مخزن باید Public باشد.
- نام کاربری/مخزن و شاخهٔ `main` را بررسی کنید.
- مسیر باید به `output/sub_base64.txt` ختم شود.

### سرعت‌ها پایین‌اند

سرعت کانفیگ‌های عمومی معمولاً نوسان دارد. چند نکته:

- اسکن را در ساعتی اجرا کنید که شبکهٔ شما خلوت است.
- `concurrency` را کمی کم کنید تا تست‌ها روی پهنای باند هم رقابت نکنند.
- `speed_bytes` را به `3000000` افزایش دهید (تست دقیق‌تر، اما کندتر).
- اگر تعداد کانفیگ‌های سریع کم است، `min_speed_mbps` را پایین‌تر بیاورید.

---

## ساختار پروژه

```text
bootstrap.py        دانلود و نصب Xray-core
subscription.py     دانلود و تجزیهٔ اشتراک (شامل Base64های چسبیده)
config_parser.py    تبدیل لینک‌ها به outbound JSON و اعتبارسنجی
tester.py           فیلتر TCP + تست واقعی latency/speed با Xray
scanner.py          خط اصلی: دانلود، تست، رتبه‌بندی، خروجی، انتشار
publisher.py        تولید فایل‌های اشتراک و commit/push به Git
config.json          تنظیمات
setup.ps1           نصب اولیه
run.ps1 / run.cmd   اجرای دستی
setup_repo.ps1      ساخت مخزن GitHub و push اولیه
install_task.ps1    ثبت تسک زمان‌بندی ویندوز
```

---

## نکات امنیتی

- کانفیگ‌ها از منبع عمومی شخص ثالث می‌آیند و قابل اعتماد نیستند.
- مخزن GitHub عمومی است؛ آن را فقط برای همین اشتراک نگه دارید.
- اسکنر فقط از Xray رسمی استفاده می‌کند و کانفیگ‌ها را از شبکهٔ شما عبور می‌دهد.
- فایل‌های `bin/`، `.venv/`، `logs/` و `runtime/` در Git نادیده گرفته می‌شوند.

---

## اعتبار

- منبع کانفیگ‌ها: [miladtahanian/V2RayCFGDumper](https://github.com/miladtahanian/V2RayCFGDumper)
- هستهٔ تست: [XTLS/Xray-core](https://github.com/XTLS/Xray-core)
