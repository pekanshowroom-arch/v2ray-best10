# اسکنر کانفیگ V2Ray برای سه اینترنت روتر

این پروژه اشتراک عمومی
[V2RayCFGDumper](https://github.com/miladtahanian/V2RayCFGDumper)
را یک‌بار دانلود می‌کند و سپس **هر خط اینترنت روتر را جداگانه و مستقل** اسکن می‌کند:

| شبکه | مسیر روتر | سیاست mwan3 | پوشهٔ خروجی |
|---|---|---|---|
| **ADSL** (سیم/PPPoE) | `wan` | `wan_only` | `output/adsl/` |
| **MCI / همراه اول** (مودم بی‌سیم) | `wwan` | `wwan_only` | `output/mci/` |
| **Irancell / ایرانسل** (مودم کابلی) | `wanb` | `wanb_only` | `output/irancell/` |

برای هر شبکه، کانفیگ‌ها از روی همان اینترنت تست می‌شوند و نتیجهٔ همان شبکه به‌صورت مستقل
منتشر می‌شود. **اشتراک مشترک یا اشتراکی از کانفیگ‌های موفق در همهٔ شبکه‌ها ساخته نمی‌شود.**
هر شبکه خروجی مخصوص خودش را دارد و بهترین ۱۰ کانفیگ آن شبکه در بستهٔ اول قرار می‌گیرد.

هر بستهٔ اشتراک **دقیقاً ۱۰ کانفیگ** دارد. با تنظیمات پیش‌فرض، برای هر شبکه تا **۴ بستهٔ ۱۰تایی**
(۴۰ کانفیگ) منتشر می‌شود و فقط بسته‌های کامل ۱۰تایی منتشر می‌شوند؛ باقی‌ماندهٔ کمتر از ۱۰ کنار
گذاشته می‌شود. بستهٔ اول برای روتر است و بسته‌های بعدی برای دستگاه‌های دیگر.

اسکن سنگین روی همین کامپیوتر ویندوز انجام می‌شود. اسکنر برای هر شبکه سیاست mwan3 مربوط به
IP همین کامپیوتر را روی روتر عوض می‌کند، تست‌ها را انجام می‌دهد و در پایان سیاست پیش‌فرض
(`adsl_failover`) را برمی‌گرداند. روتر فقط فایل اشتراک نهایی را دانلود می‌کند و هیچ اسکنی روی
روتر اجرا نمی‌شود.

---

## خروجی‌ها

ساختار پوشهٔ `output/`:

```text
output/
├── README.md                  # فهرست وضعیت هر سه شبکه + آدرس‌های خام
├── adsl/                      # خروجی مستقل ADSL
│   ├── sub_base64.txt         # بستهٔ اول (بهترین ۱۰ کانفیگ) — Base64
│   ├── sub-01-base64.txt … sub-04-base64.txt
│   ├── sub-01.txt … sub-04.txt
│   ├── sub.txt / sub-all.txt / sub-all-base64.txt
│   ├── best10.json            # آمار، شبکه، IP خروجی و فهرست کامل
│   └── README.md
├── mci/                       # همان ساختار، مستقل برای همراه اول
└── irancell/                  # همان ساختار، مستقل برای ایرانسل
```

فایل‌های ریشهٔ `output/` (مثل `output/sub_base64.txt`، `output/sub-02-base64.txt` و
`output/best10.json`) فقط برای **سازگاری با اشتراک قدیمی روتر** نگه داشته می‌شوند و آینهٔ
خروجی **ADSL** هستند. خروجی مستقل هر شبکه همیشه در پوشهٔ خودش قرار دارد.

نام هر کانفیگ بعد از تست شامل نام شبکه هم می‌شود:

```text
01 | ADSL | VLESS | 420ms | 12.4Mbps | نام اصلی
01 | MCI | VLESS | 520ms | 4.2Mbps | نام اصلی
01 | Irancell | VLESS | 480ms | 6.1Mbps | نام اصلی
```

شماره‌ها در هر شبکه جداگانه‌اند: بستهٔ اول `01` تا `10`، بستهٔ دوم `11` تا `20` و به همین ترتیب.

---

## آدرس اشتراک آماده

آدرس‌های خام GitHub (شاخهٔ `main`):

| شبکه | بستهٔ اول (Base64) | همهٔ کانفیگ‌ها | همهٔ بسته‌ها (پوشه) |
|---|---|---|---|
| ADSL | `https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/adsl/sub_base64.txt` | `.../output/adsl/sub-all-base64.txt` | `.../output/adsl/` |
| MCI | `https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/mci/sub_base64.txt` | `.../output/mci/sub-all-base64.txt` | `.../output/mci/` |
| Irancell | `https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/irancell/sub_base64.txt` | `.../output/irancell/sub-all-base64.txt` | `.../output/irancell/` |

بسته‌های دوم تا چهارم هر شبکه (فقط شمارهٔ بسته را عوض کنید؛ `02` تا `04`):

```text
https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/adsl/sub-02-base64.txt
https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/mci/sub-02-base64.txt
https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/irancell/sub-02-base64.txt
```

آینهٔ قدیمی ریشه (ADSL):

```text
https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/sub_base64.txt
```

اگر روتر یا دستگاه به GitHub خام دسترسی ندارد (مثلاً به‌روزرسانی اشتراک با timeout متوقف
می‌شود)، آدرس `gh-proxy.org` را جلوی کل آدرس خام بگذارید:

```text
https://gh-proxy.org/https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/adsl/sub_base64.txt
https://gh-proxy.org/https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/mci/sub_base64.txt
https://gh-proxy.org/https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/irancell/sub_base64.txt
```

الگوی کلی (برای بسته‌های دیگر `sub-02-base64.txt` تا `sub-04-base64.txt`):

```text
https://raw.githubusercontent.com/<USER>/<REPO>/refs/heads/main/output/<NETWORK>/sub-01-base64.txt
```

---

## پیش‌نیازها

- Windows 10 یا 11
- Python **3.11 یا جدیدتر**
- Git
- GitHub CLI (`gh`)
- Xray-core **v25.12.8** (توسط `setup.ps1` نصب می‌شود)
- دسترسی SSH بدون رمز به روتر OpenWrt (`192.168.31.1`) با کلید
  `%USERPROFILE%\.ssh\configscaner_router`
- فعال بودن mwan3 روی روتر با سیاست‌های `wan_only`، `wwan_only`، `wanb_only` و
  `adsl_failover`

نصب سریع پیش‌نیازهای ویندوز:

```powershell
winget install Python.Python.3.12
winget install Git.Git
winget install GitHub.cli
```

بعد از نصب، یک ترمینال جدید باز کنید تا `python` و `gh` در PATH شناخته شوند.

> **نسخهٔ Xray:** روی `v25.12.8` ثابت است؛ نسخه‌های ۲۶ گزینهٔ `allowInsecure` را حذف کرده‌اند
> و بخش زیادی از کانفیگ‌های عمومی به آن وابسته‌اند. اسکنر به‌صورت خودکار `allowInsecure` را
> به کانفیگ‌ها اضافه نمی‌کند.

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

اگر دانلود مستقیم GitHub قطع می‌شود، `bootstrap.py` از آینه‌های `ghproxy.net` و
`gh-proxy.com` استفاده می‌کند. برای دانلود مجدد:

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

در پایان، آدرس‌های خام هر سه شبکه و آدرس قدیمی ریشه چاپ می‌شوند.

> مخزن باید **عمومی** باشد، چون کلاینت‌ها هنگام دریافت فایل خام توکن GitHub نمی‌فرستند.
> پس همهٔ کانفیگ‌ها برای همه قابل مشاهده خواهند بود. کانفیگ خصوصی یا حساس در این پروژه قرار
> ندهید.

---

## کنترل روتر با SSH

اسکنر برای تغییر اینترنت خروجی خودش، سیاست mwan3 قاعدهٔ `pin_host_112` را عوض می‌کند.
این قاعده فقط ترافیک IP کامپیوتر اسکنر (`192.168.31.112`) را هدف می‌گیرد و تنظیمات بقیهٔ
دستگاه‌های LAN یا سیاست پیش‌فرض روتر را تغییر نمی‌دهد.

کلید SSH باید بدون رمز روی روتر مجاز باشد:

```powershell
ssh -i "$env:USERPROFILE\.ssh\configscaner_router" root@192.168.31.1 "uci -q get mwan3.pin_host_112.use_policy"
```

خروجی باید نام یکی از سیاست‌ها (مثلاً `adsl_failover`) باشد. اگر کلید وجود ندارد:

```powershell
ssh-keygen -t ed25519 -f "$env:USERPROFILE\.ssh\configscaner_router"
Get-Content "$env:USERPROFILE\.ssh\configscaner_router.pub"
```

محتوای کلید عمومی را در `/etc/dropbear/authorized_keys` روتر (از LuCI یا SSH فعلی) اضافه کنید.
مسیر کلید، کاربر، پورت، قاعده و سیاست پیش‌فرض در `config.json` بخش `router` قابل تغییر است.

رفتار اسکنر:

1. قبل از شروع، سیاست پیش‌فرض (`adsl_failover`) و خروجی اینترنت را بررسی و برقرار می‌کند.
2. منبع کانفیگ‌ها را یک‌بار با اینترنت پیش‌فرض دانلود می‌کند.
3. برای هر شبکه، سیاست همان شبکه را روی قاعدهٔ `pin_host_112` قرار می‌دهد و بعد از
   `mwan3 reload` وضعیت interface و IP خروجی عمومی را بررسی می‌کند.
4. تست‌های آن شبکه را کاملاً مستقل انجام می‌دهد.
5. در پایان هر شبکه (و همچنین در خطا یا توقف) سیاست `adsl_failover` را با چند بار تلاش
   برمی‌گرداند.
6. فقط بعد از اطمینان از برگشت سیاست پیش‌فرض، خروجی‌ها را می‌نویسد و یک‌بار در GitHub
   منتشر می‌کند.

> هنگام اسکن، WiFi 2 ویندوز باید فقط به مودم ADSL برای مدیریت وصل باشد و اینترنت اصلی
> ویندوز از Ethernet به روتر بیاید. مسیر پیش‌فرض ویندوز نباید از مودم‌های موبایل عبور کند؛
> در غیر این صورت سیاست mwan3 روی ترافیک اسکنر اثر ندارد. `metric` اتصال Ethernet باید
> کمتر از WiFi باشد.

سیاست‌های mwan3 مورد نیاز روی روتر:

| شبکه | Policy | Interface |
|---|---|---|
| ADSL | `wan_only` | `wan` |
| MCI | `wwan_only` | `wwan` |
| Irancell | `wanb_only` | `wanb` |
| پیش‌فرض/بازگشت | `adsl_failover` | — |

---

## اجرای دستی

ساده‌ترین راه استفاده از `run.cmd` است (نیازی به تغییر Execution Policy ندارد):

```text
run.cmd                    # اسکن کامل هر سه شبکه + انتشار در GitHub
run.cmd --no-push          # اسکن کامل و نوشتن فایل‌ها، بدون push
run.cmd --network adsl     # فقط ADSL
run.cmd --network mci      # فقط MCI (همراه اول)
run.cmd --network irancell # فقط ایرانسل
run.cmd --network mci,irancell
run.cmd --limit 30 --network mci --no-push   # تست سریع یک شبکه
```

اگر مستقیم با PowerShell اجرا می‌کنید:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1 --no-push
powershell -NoProfile -ExecutionPolicy Bypass -File .\run.ps1 --network adsl --limit 20 --no-push
```

گزینه‌های مفید:

```text
--network <ID>         انتخاب شبکه: adsl، mci، irancell (تکرارشدنی یا با کاما)
--no-router-control    بدون تغییر سیاست mwan3 روتر (فقط با اینترنت فعلی)
--source <URL>         تغییر آدرس اشتراک مبدأ
--protocols vless,vmess,trojan,ss
--limit <N>            فقط N کانفیگ اول (تست سریع)
--top 10               تعداد کانفیگ در هر بسته
--batches 4            تعداد بسته‌های هر شبکه
--concurrency 8        تعداد تست هم‌زمان Xray
--xray <PATH>          مسیر دیگر برای Xray
--no-prefilter         رد کردن فیلتر سریع TCP
--no-push              نوشتن خروجی بدون commit/push
--keep-runtime         نگه‌داشتن فایل‌های موقت Xray
--verbose / -v         لاگ کامل
```

بدون `--network`، همهٔ شبکه‌های `enabled` در `config.json` به ترتیب اسکن می‌شوند. اگر یک
شبکه خطا بدهد، بقیهٔ شبکه‌ها ادامه پیدا می‌کنند، خروجی شبکه‌های موفق منتشر می‌شود و اسکنر
با کد خطای غیرصفر (`3`) تمام می‌شود. اگر هیچ شبکه‌ای موفق نشود، خروجی‌های قبلی دست نمی‌خورند.

لاگ هر اجرا در `logs/scan-YYYYMMDD-HHMMSS.log` ذخیره می‌شود.

---

## زمان‌بندی خودکار

برای اجرای خودکار هر ۶ ساعت (همهٔ شبکه‌ها):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install_task.ps1 -RunNow
```

- زمان‌های اجرا: `00:00`، `06:00`، `12:00`، `18:00`
- اگر کامپیوتر در آن زمان خاموش باشد، اسکن هنگام روشن شدن بعدی انجام می‌شود.
- تسک با اکانت کاربر فعلی و فقط وقتی کاربر logged on باشد اجرا می‌شود.
- محدودیت زمانی هر اجرا ۲ ساعت است.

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

## تنظیمات

فایل `config.json` را می‌توانید ویرایش کنید. مهم‌ترین کلیدها:

| کلید | پیش‌فرض | توضیح |
|---|---:|---|
| `top_n` | `10` | تعداد کانفیگ در هر بستهٔ اشتراک |
| `batch_count` | `4` | تعداد بسته‌های هر شبکه (۴ بسته = ۴۰ کانفیگ) |
| `max_per_host` | `2` | حداکثر کانفیگ از هر سرور برای تنوع |
| `min_speed_mbps` | `0.3` | حداقل سرعت مطلوب برای اولویت‌دهی |
| `concurrency` | `10` | تعداد تست هم‌زمان Xray |
| `speed_timeout` | `12` | حداکثر زمان تست سرعت (ثانیه) |
| `speed_bytes` | `2000000` | حجم دانلود تست سرعت |
| `prefilter` | `true` | فیلتر سریع TCP قبل از اجرای Xray |
| `legacy_root_network` | `"adsl"` | شبکه‌ای که در ریشهٔ `output/` آینه می‌شود |
| `legacy_root_mirror` | `true` | نگه‌داشتن آینهٔ قدیمی ریشه برای سازگاری |
| `git.enabled` | `true` | انتشار خودکار در GitHub |
| `source_urls` | `[]` | آدرس‌های جایگزین دانلود منبع؛ قبل از `source_url` امتحان می‌شوند |

### شبکه‌ها

بخش `networks` فهرست شبکه‌هاست:

```json
{
  "id": "adsl",
  "label": "ADSL",
  "label_fa": "ای‌دی‌اس‌ال (سیم/PPPoE)",
  "policy": "wan_only",
  "interface": "wan",
  "transport": "Ethernet / PPPoE (wan)",
  "folder": "adsl",
  "enabled": true
}
```

- `id`: شناسهٔ شبکه برای `--network`.
- `label`: برچسب انگلیسی که در نام نودها، README، metadata و commit استفاده می‌شود.
- `label_fa`: توضیح فارسی برای README.
- `policy` / `interface`: سیاست mwan3 و نام interface برای بررسی آنلاین بودن.
- `folder`: نام پوشه در `output/`.
- `enabled`: فعال/غیرفعال کردن اسکن شبکه در اجرای کامل.

هر شبکه می‌تواند تنظیمات تست خودش را هم داشته باشد؛ این کلیدها مقدارهای سراسری را برای همان
شبکه بازنویسی می‌کنند: `concurrency`، `prefilter`، `prefilter_concurrency`،
`prefilter_timeout`، `xray_start_timeout`، `latency_timeout`، `speed_timeout`،
`speed_bytes`، `min_speed_bytes`، `min_speed_mbps`، `top_n`، `batch_count`،
`max_per_host`، `latency_urls` و `speed_urls`.

در تنظیمات پیش‌فرض، شبکه‌های موبایل (`mci` و `irancell`) برای مصرف کمتر داده:

- `speed_bytes = 1000000` (۱ مگابایت برای هر تست سرعت)
- `min_speed_bytes = 16000`
- `speed_timeout = 10`
- `concurrency = 8`

اگر مصرف داده مهم نیست، می‌توانید این مقادیر را بردارید تا از تنظیمات سراسری استفاده کنند.

### روتر

بخش `router` تنظیمات SSH و mwan3 را نگه می‌دارد:

```json
{
  "enabled": true,
  "host": "192.168.31.1",
  "port": 22,
  "user": "root",
  "key_path": "~/.ssh/configscaner_router",
  "rule": "pin_host_112",
  "default_policy": "adsl_failover",
  "settle_seconds": 2.0,
  "verify_attempts": 8,
  "verify_delay_seconds": 1.5,
  "verify_urls": ["https://icanhazip.com", "https://ipv4.icanhazip.com"],
  "verify_timeout": 8.0,
  "connect_timeout": 10,
  "command_timeout": 30.0,
  "restore_retries": 3
}
```

`verify_urls` باید سرویسی باشد که IP عمومی را به‌صورت متن برمی‌گرداند. بعد از هر تغییر سیاست،
اسکنر تا `verify_attempts` بار سیاست قاعده، آنلاین بودن interface و IP خروجی را بررسی می‌کند.

### قواعد بسته‌ها

تعداد کل کانفیگ‌های هر شبکه برابر `top_n × batch_count` است. با پیش‌فرض‌ها، ۴۰ کانفیگ در
۴ بستهٔ ۱۰تایی برای هر شبکه منتشر می‌شود. اگر تعداد کانفیگ‌های سالم کمتر باشد، فقط بسته‌های
**کامل ۱۰تایی** منتشر می‌شوند؛ مثلاً ۳۴ کانفیگ سالم به ۳ بستهٔ ۱۰تایی تبدیل می‌شود. اگر حتی
۱۰ کانفیگ سالم نباشد، آن شبکه خطا می‌دهد و خروجی قبلی‌اش دست نمی‌خورد.

اگر `raw.githubusercontent.com` مستقیم در دسترس نباشد، اسکنر ابتدا آدرس‌های `source_urls`
(مثل `gh-proxy.org`) و در نهایت `source_url` را امتحان می‌کند.

---

## روش انتخاب کانفیگ‌ها

1. اشتراک مبدأ یک‌بار دانلود و خط‌به‌خط تجزیه می‌شود.
2. کانفیگ‌های مخدوش (مثل Base64 چسبیده به ابتدای لینک) هم بازیابی می‌شوند.
3. آدرس‌های خصوصی/لوپ‌بک، پروتکل‌های پشتیبانی‌نشده و تکراری‌ها حذف می‌شوند.
4. برای هر شبکه جداگانه:
   - سیاست mwan3 همان شبکه اعمال و خروجی آن تأیید می‌شود.
   - فیلتر سریع TCP از روی همان اینترنت انجام می‌شود.
   - هر کانفیگ در یک پروسهٔ کوتاه‌عمر Xray با inbound محلی SOCKS تست می‌شود:
     - تأخیر: `https://www.gstatic.com/generate_204` و جایگزین Cloudflare
     - سرعت: دانلود از `speed.cloudflare.com` و جایگزین Cachefly (برای موبایل ۱ مگابایت)
   - امتیاز نهایی: **۸۵٪ سرعت + ۱۵٪ تأخیر**
   - حداکثر ۲ کانفیگ از هر هاست انتخاب می‌شود تا تنوع حفظ شود.
   - فقط بسته‌های کامل ۱۰تایی نگه داشته می‌شوند.
5. سیاست پیش‌فرض روتر برگردانده می‌شود.
6. خروجی هر شبکه در پوشهٔ خودش نوشته می‌شود و همه با هم در یک commit برچسب‌دار منتشر می‌شوند.

همهٔ تست‌ها از اینترنت همین کامپیوتر و از مسیر همان شبکه انجام می‌شوند؛ بنابراین نتیجه با
شرایط واقعی همان خط اینترنت همخوانی بیشتری دارد تا تست از سرور GitHub Actions.

---

## عیب‌یابی

### خطای SSH یا کنترل روتر

- کلید و مجوز آن را بررسی کنید:

  ```powershell
  ssh -i "$env:USERPROFILE\.ssh\configscaner_router" root@192.168.31.1 "uci -q get mwan3.pin_host_112.use_policy"
  ```

- وضعیت interfaceها و سیاست‌ها را روی روتر ببینید:

  ```powershell
  ssh -i "$env:USERPROFILE\.ssh\configscaner_router" root@192.168.31.1 "mwan3 status"
  ```

- اگر IP کامپیوتر اسکنر عوض شده، قاعدهٔ mwan3 یا `router.rule` در `config.json` را اصلاح کنید.
- برای تست بدون تغییر سیاست روتر از `--no-router-control` استفاده کنید (برچسب شبکه ممکن است با
  اینترنت واقعی مطابقت نداشته باشد).

### یک شبکه اسکن نشد

- با `--network <id> --limit 30 --no-push -v` همان شبکه را جداگانه اجرا کنید.
- در لاگ ببینید سیاست شبکه روی `pin_host_112` اعمال شده، interface آنلاین بوده و IP خروجی
  عمومی برگشته است.

  ```powershell
  ssh -i "$env:USERPROFILE\.ssh\configscaner_router" root@192.168.31.1 "mwan3 status"
  ```

- اگر مودم موبایل خاموش یا بدون اینترنت است، mwan3 آن interface را آفلاین نشان می‌دهد و اسکنر
  همان شبکه را خطا می‌دهد؛ بقیهٔ شبکه‌ها ادامه پیدا می‌کنند.
- اگر یک شبکه کانفیگ سالم کافی ندارد (کمتر از ۱۰)، چیزی برای آن شبکه منتشر نمی‌شود و خروجی
  قبلی‌اش حفظ می‌شود.

### هیچ کانفیگی تست را پاس نکرد

- اتصال اینترنت و دسترسی به `raw.githubusercontent.com` را بررسی کنید.
- اگر دانلود با خطای `handshake timed out` یا `connection reset` متوقف شد، وجود آینه در
  `config.json → source_urls` را بررسی کنید.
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
- مسیر باید به `output/<network>/sub_base64.txt` یا `output/<network>/sub-01-base64.txt`
  ختم شود (مثلاً `output/adsl/sub_base64.txt`).

### سرعت‌ها پایین‌اند یا دادهٔ موبایل زیاد مصرف می‌شود

- اسکن را در ساعتی اجرا کنید که شبکه خلوت است.
- `concurrency` را کم کنید تا تست‌ها روی پهنای باند رقابت نکنند.
- در `config.json` بخش `networks` برای `mci` و `irancell` مقدار `speed_bytes` را کمتر کنید
  (مثلاً `500000`) یا تعداد بسته‌ها را کم کنید.
- اگر تعداد کانفیگ‌های سریع کم است، `min_speed_mbps` را پایین‌تر بیاورید.
- برای تست کم‌مصرف: `run.cmd --network mci --limit 30 --no-push`.

---

## ساختار پروژه

```text
bootstrap.py        دانلود و نصب Xray-core v25.12.8
subscription.py     دانلود و تجزیهٔ اشتراک (شامل Base64های چسبیده)
config_parser.py    تبدیل لینک‌ها به outbound JSON و اعتبارسنجی
tester.py           فیلتر TCP + تست واقعی latency/speed با Xray
router_control.py   کنترل SSH و mwan3 برای انتخاب اینترنت هر شبکه
scanner.py          خط اصلی: دانلود، اسکن مستقل هر شبکه، رتبه‌بندی، خروجی، انتشار
publisher.py        تولید فایل‌های هر شبکه، README، metadata و commit/push به Git
config.json         تنظیمات شبکه‌ها، روتر و تست
setup.ps1           نصب اولیه
run.ps1 / run.cmd   اجرای دستی
setup_repo.ps1      ساخت مخزن GitHub و push اولیه
install_task.ps1    ثبت تسک زمان‌بندی ویندوز
```

---

## نکات امنیتی

- این پروژه دیگر تنظیمات PassWall را تغییر نمی‌دهد؛ فقط خروجی‌های اشتراک را می‌سازد.
- کانفیگ‌ها از منبع عمومی شخص ثالث می‌آیند و قابل اعتماد نیستند.
- مخزن GitHub عمومی است؛ آن را فقط برای همین اشتراک نگه دارید.
- اسکنر فقط از Xray رسمی استفاده می‌کند و کانفیگ‌ها را از شبکهٔ شما عبور می‌دهد.
- فایل‌های `bin/`، `.venv/`، `logs/`، `tmp/` و `runtime/` در Git نادیده گرفته می‌شوند.
- کلید SSH روتر را در جای امن نگه دارید و آن را در مخزن قرار ندهید.

---

## اعتبار

- منبع کانفیگ‌ها: [miladtahanian/V2RayCFGDumper](https://github.com/miladtahanian/V2RayCFGDumper)
- هستهٔ تست: [XTLS/Xray-core](https://github.com/XTLS/Xray-core)
