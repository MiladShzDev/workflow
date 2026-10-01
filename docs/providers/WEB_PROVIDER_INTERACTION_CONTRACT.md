# قرارداد تعامل Declarative برای Web Providerهای Dynamic

## هدف

هر Web Provider که کاربر تعریف می‌کند باید بتواند بدون شناخت vendor، domain یا Provider ID خاص توسط runtime اجرا شود.

`web_interaction` تنها قرارداد declarative برای تعامل Desktop با DOM Provider است و بخشی از `ProviderDefinition.configuration` است.

## ساختار

```json
{
  "web_interaction": {
    "version": 1,
    "input_selectors": ["..."],
    "submit_selectors": ["..."],
    "submit_action": "click",
    "response_selectors": ["..."],
    "response_mode": "last_visible_text"
  }
}
```

## قرارداد اجرا

- `input_selectors`: حداکثر 16 CSS selector و حداکثر 512 کاراکتر برای هر selector.
- `submit_selectors`: برای `submit_action = "click"` حداقل یک selector الزامی است.
- `submit_action`: فقط `click` یا `enter`.
- `response_selectors`: حداکثر 16 selector؛ حداقل یک مورد برای قرارداد Web الزامی است.
- `response_mode`: در این slice فقط `last_visible_text`.

وقتی `web_interaction` تعریف شده است، runtime فقط همین selectorها و action تعریف‌شده را برای interaction استفاده می‌کند. اگر composer یا submit control پیدا نشود، request fail-closed می‌شود و generic submit heuristic جایگزین آن نمی‌شود.

## اصل مهم

هیچ‌یک از موارد زیر منبع انتخاب adapter نیستند:

- Provider ID
- display name
- endpoint host/domain
- نام vendor
- کلاس مخصوص یک vendor

Desktop فقط یک Web interaction runtime عمومی دارد و قرارداد `web_interaction` همان Provider آن را پیکربندی می‌کند.

## رفتار بدون قرارداد

Providerهای Web قدیمی که `web_interaction` ندارند می‌توانند از generic provider-neutral fallback فعلی استفاده کنند. این fallback vendor را حدس نمی‌زند.

## امنیت

- اجرای JavaScript دلخواه کاربر مجاز نیست.
- selectorها bounded و validate می‌شوند.
- credential در configuration ذخیره نمی‌شود.
- خروجی WebView untrusted است و از مسیر canonical ProviderBridge و response validation عبور می‌کند.
