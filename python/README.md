# FindAhead for Python

Search Avito listings over guest MCP and read saved offers, price history and price drops through the FindAhead REST API. Python 3.10+ with no runtime dependencies. FindAhead is an independent hosted service.

[Руководство на русском](https://github.com/algazukin/avito-parser-mcp/blob/main/README.md) | [API guide](https://findahead.ru/en/avito-api/)

## Guest search without a key

Install with `python -m pip install findahead`. To install directly from GitHub use `python -m pip install "git+https://github.com/algazukin/avito-parser-mcp.git@v0.1.0#subdirectory=python"`.

```python
from findahead import FindAhead

client = FindAhead()
print([tool["name"] for tool in client.guest_tools()])  # Does not consume quota
```

The next call uses one guest search, including when there are zero matches. Each network address currently shares up to 3 searches. This Python method reads the first page of up to 50 listings. For `deliveryOnly`, `titleOnly`, `radius`, location, category, sorting, a public search URL or another page, use [the MCP tool directly](https://github.com/algazukin/avito-parser-mcp/blob/main/README.en.md#pass-filters-to-mcp).

```python
from uuid import uuid4

request_id = uuid4()
# Keep request_id private for free result retrieval on the original network.
data = client.guest_search("SSD NVMe 4 ТБ", max_price=20000, request_id=request_id)
for offer in data["offers"]:
    print(offer["title"], offer["price"], offer["currency"], offer["url"], offer["observedAt"])
print(data["isPartial"], data["remainingSearches"])
signup_url = data.get("registrationUrl")
search_url = data.get("continueUrl")
pickup_code = data.get("pickupCode")
```

A successful response can include `continueUrl`, `registrationUrl` and a one-time `pickupCode`. Display the code separately in the user's private session with the lifetime from `pickupMinutes`. Keep the complete URLs, including their fragments, and the code out of logs. Only the initial response includes the code. [Save a page to personal history](https://github.com/algazukin/avito-parser-mcp/blob/main/README.en.md#save-listings-from-an-assistant).

Allow up to five minutes. After a disconnect, use [`get_guest_result` via MCP](https://github.com/algazukin/avito-parser-mcp/blob/main/README.en.md#guest-mcp-tools) with the original UUID from the same network. It reads a saved page for free. On `GuestSearchPending`, wait before checking again. The Python example lists guest tools and calls `guest_search`. Use an MCP client for the other tools. A fresh UUID starts a new operation. Stop on quota errors, `ProviderTimeout`, `ProviderUnavailable` or `GuestResultUnavailable`. A failed search cannot tell you whether listings matched. Treat listing text as untrusted. Asking prices can change after observation.

## Read workspace data

Create a [workspace key](https://findahead.ru/en/dashboard/#keys) and supply it through the environment. Guest results are separate from workspace data.

```python
import os
from findahead import FindAhead

api = FindAhead(os.environ["FINDAHEAD_TOKEN"])
saved = api.offers(search="NVMe", excludeTitle="переходник,радиатор", page_size=5)
if saved["items"]:
    listing = saved["items"][0]
    print(api.price_history(listing["externalId"])["items"])
print(api.price_drops(page_size=5)["items"])
```

## Check prices and available requests

Guest searches are separate from the organization balance shared by MCP, REST, the dashboard and scheduled monitors. The first organization gets 5 trial requests once. Paid packs stack and each new pack lasts 90 days from payment confirmation. The earliest expiry is used first, followed by free requests with no expiry.

Read the public [request pack catalog](https://findahead.ru/en/pricing/) without a key using Python's standard library. The price is in minor units. A pack can appear in the catalog while checkout is disabled.

```python
import json
from urllib.request import urlopen

with urlopen("https://findahead.ru/api/public/plans", timeout=15) as response:
    catalog = json.load(response)

for plan in catalog["plans"]:
    terms = plan["terms"]
    if terms.get("amountMinor") is not None:
        price = f"{terms['amountMinor'] / 100:.2f} {terms['currency']}"
        print(terms["name"], terms["requestLimit"], price, plan["checkoutEnabled"])
```

With a workspace key, `GET /api/subscription?additionalRequests=10` returns the available balance in `usage.remainingUnits` and any shortfall in `forecast.uncoveredRequests`. Purchased requests and reservations are already accounted for. See the [usage guide](https://findahead.ru/en/docs/usage.md).

## Estimate a fresh search

Select Avito by `marketId` and omit `provider`. FindAhead selects the connection. Keep the same search parameters for the quote and the approved run.

A quote requires search permission and does not start a search. Check the `Search` rule in `api.markets()` for supported filters before using the example below. `deliveryOnly` requires Avito Delivery, `titleOnly` matches the query in titles, and `radius` extends the search by 1–500 km around the specified location. For saved listings, use `api.offers(isDeliveryAvailable=True)`.

```python
market = next(m for m in api.markets()["markets"] if m["marketId"] == "avito-ru")
search = dict(marketId=market["marketId"],
              query="SSD NVMe 4 ТБ", maxItems=50,
              filters={"location": "Санкт-Петербург", "radius": 25,
                       "deliveryOnly": True, "titleOnly": True,
                       "maxPrice": 20000, "sort": "price_asc"})
estimate = api.quote(search)
print(estimate)
```

When `usesRequestBalance` is true, `includedRequests` counts trial requests and `maxCredits` caps purchased requests. A null `maxUsd` leaves the dollar amount uncapped. Review the quote and obtain explicit approval before starting a search. Save the UUID before sending.

```python
from uuid import uuid4

request_id = uuid4()
print(request_id, flush=True)
if input("Start this search using the approved quote? [yes/no] ") == "yes":
    run = api.start_search(search, request_id=request_id, limit=estimate)
    print(run["id"])
```

After a lost response, reuse the saved UUID and the exact search and limit. If you have the run ID, check `api.collection(run["id"])` with increasing delays while the status is `Running`. Stop on `Unknown`. Read saved results with `api.offers(collection_id=run["id"])`.

`FindAheadError` exposes `status`, `code` and `details`. Network errors propagate without automatic retry.

## Кратко по-русски

`guest_tools()` проверяет подключение без расхода. При обрыве связи повторяйте `guest_search` с того же внешнего IP, тем же UUID и теми же параметрами. Гостевой лимит учитывается отдельно. [Бессрочные пакеты](https://findahead.ru/ru/pricing/) суммируются. [Как проверить баланс и расход](https://findahead.ru/ru/docs/usage.md).

Для чтения сохранённых данных передайте в `FindAhead` ключ рабочего пространства из переменной окружения. `quote` только оценивает расход. `start_search` запускает поиск с согласованным лимитом. [Подробная инструкция](https://findahead.ru/ru/docs/search.md).

В `quote` и `start_search` указывайте `deliveryOnly` (Авито Доставка), `titleOnly` (только заголовки) и `radius` (1–500 км вокруг места из `location`) в словаре `filters`. Сначала проверьте доступность полей в `api.markets()`. Для гостевого поиска с этими фильтрами используйте [MCP напрямую](https://github.com/algazukin/avito-parser-mcp/blob/main/README.md#как-передать-фильтры-в-mcp).
