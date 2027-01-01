# Best V2Ray configs — networks

خروجی‌های مستقل برای هر شبکهٔ اینترنت روتر. هر بستهٔ اشتراک دقیقاً ۱۰ کانفیگ دارد و فقط بسته‌های کامل ۱۰تایی منتشر می‌شوند.

Independent scan results for each router internet link. Every subscription batch contains exactly 10 configs.

## Networks

| Network | Folder | Last update (UTC) | Working / tested | Batches | Batch 1 | README |
|---|---|---|---:|---|---|---|
| **ADSL** — ای‌دی‌اس‌ال (سیم/PPPoE)<br>`wan_only` · `5.200.177.153` | `adsl/` | 2027-01-01T19:42:52+00:00 | 35 / 154 | 3 × 10 | [Base64](adsl/sub-01-base64.txt) · [Plain](adsl/sub-01.txt) | [ADSL](adsl/README.md) |
| **MCI** — همراه اول (مودم بی‌سیم / wwan)<br>`wwan_only` · `37.156.154.167` | `mci/` | 2027-01-01T19:42:52+00:00 | 92 / 217 | 4 × 10 | [Base64](mci/sub-01-base64.txt) · [Plain](mci/sub-01.txt) | [MCI](mci/README.md) |
| **Irancell** — ایرانسل (مودم کابلی / wanb)<br>`wanb_only` · `5.125.55.241` | `irancell/` | 2027-01-01T19:42:52+00:00 | 42 / 152 | 4 × 10 | [Base64](irancell/sub-01-base64.txt) · [Plain](irancell/sub-01.txt) | [Irancell](irancell/README.md) |

> Legacy root files (`sub_base64.txt`, `sub.txt`, `sub-*.txt`, `sub-all*.txt`, `best10.json`) mirror the **ADSL** network for backward compatibility.

## Raw subscription URLs (Base64)

| Network | Batch 1 (router) | All selected | Folder |
|---|---|---|---|
| ADSL | <https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/adsl/sub_base64.txt> | <https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/adsl/sub-all-base64.txt> | <https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/adsl/> |
| MCI | <https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/mci/sub_base64.txt> | <https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/mci/sub-all-base64.txt> | <https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/mci/> |
| Irancell | <https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/irancell/sub_base64.txt> | <https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/irancell/sub-all-base64.txt> | <https://raw.githubusercontent.com/pekanshowroom-arch/v2ray-best10/refs/heads/main/output/irancell/> |

## Notes

- Batch 1 (`sub_base64.txt` / `sub-01-base64.txt`) is the best 10 configs for that network.
- Each batch file contains exactly 10 configs; only complete batches are published.
- If raw GitHub is blocked, prefix a raw URL with `https://gh-proxy.org/`.
- The repository is updated automatically by the scanner.

> This file is generated automatically. Do not edit it by hand.
