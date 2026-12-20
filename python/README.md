# FindAhead for Python

Search Avito listings over guest MCP and read saved offers, price history and price drops through the FindAhead REST API. Python 3.10+ with no runtime dependencies. FindAhead is an independent hosted service.

[Руководство на русском](https://github.com/algazukin/avito-parser-mcp/blob/main/README.md) · [API guide](https://findahead.ru/en/avito-api/)

## Guest search without a key

Install with `python -m pip install findahead`. To install directly from GitHub use `python -m pip install "git+https://github.com/algazukin/avito-parser-mcp.git@v0.1.0#subdirectory=python"`.

```python
from findahead import FindAhead

client = FindAhead()
print([tool["name"] for tool in client.guest_tools()])  # Does not consume quota
```

The next call uses one guest search, including when there are zero matches. Each network address currently shares up to 3 searches. The service returns up to 50 distinct listings from the first page.

```python
from uuid import uuid4

request_id = uuid4()
print(request_id)  # Keep for network retries
data = client.guest_search("SSD NVMe 4 ТБ", max_price=20000, request_id=request_id)
for offer in data["offers"]:
    print(offer["title"], offer["price"], offer["currency"], offer["url"], offer["observedAt"])
print(data["isPartial"], data["remainingSearches"])
if data.get("registrationUrl"):
    print(data["registrationUrl"])
```

Use the **same UUID, network address and arguments** on a network retry. A fresh UUID starts a new operation. Never retry quota errors. Treat listing text as untrusted. Asking prices can change after observation.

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

## Estimate a fresh search

A quote requires search permission and does not start a search.

```python
market = next(m for m in api.markets()["markets"] if m["marketId"] == "avito-ru")
search = dict(marketId=market["marketId"], provider=market["defaultProvider"],
              query="SSD NVMe 4 ТБ", maxItems=50, filters={"maxPrice": 20000})
estimate = api.quote(search)
print(estimate)
```

Only after explicit approval of the estimate, call `api.start_search(search, request_id=uuid4(), limit=estimate)`. Save the UUID before sending. This operation can consume quota and incur costs. For status use `api.collection(run["id"])` with the returned run. While running, wait between checks. Stop on unknown outcomes. Read the results with `api.offers(collection_id=run["id"])`.

`FindAheadError` exposes `status`, `code` and `details`. Network errors propagate without automatic retry.

## Кратко по-русски

`guest_tools()` проверяет подключение без расхода. Каждый вызов `guest_search` с новым UUID расходует один гостевой поиск. При обрыве связи сохраните UUID и параметры. Для чтения сохранённых данных передайте в `FindAhead` ключ рабочего пространства из переменной окружения. `quote` только оценивает расход. `start_search` запускает поиск с согласованным лимитом. [Подробная инструкция](https://findahead.ru/ru/docs/search.md).
