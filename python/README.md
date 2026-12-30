# FindAhead for Python

Search Avito listings over guest MCP and read saved offers, price history and price drops through the FindAhead REST API. Python 3.10+ with no runtime dependencies. FindAhead is an independent hosted service.

[Руководство на русском](https://github.com/algazukin/avito-parser-mcp/blob/main/README.md) | [API guide](https://findahead.ru/en/avito-api/)

## Choose how to connect

- **Guest MCP** works without a key. The website and anonymous MCP share the guest allowance.
- **Temporary access** lets a trusted assistant use an owner's limited budget. See the [standalone example](#check-a-temporary-ai-link).
- **Workspace REST** uses a key stored in the client. The key stays out of guest calls.

Install the current GitHub client from the repository root with `python -m pip install ./python`. The examples using `view`, `guest_allowance()` and `guest_result()` require this version. The [PyPI package](https://pypi.org/project/findahead/) may have an earlier API.

## Guest search without a key

```python
from findahead import FindAhead

client = FindAhead()
print([tool["name"] for tool in client.guest_tools()])
allowance = client.guest_allowance()
print(allowance["remainingSearches"])
```

These checks do not use a search. The next example uses one guest search, even if there are no matches. Each network address currently shares up to 3 searches. Pass a new UUIDv4 for a fresh search and keep it private.

```python
from uuid import uuid4

if allowance["remainingSearches"] > 0:
    request_id = uuid4()
    data = client.guest_search("SSD NVMe 4 ТБ", max_price=20000, request_id=request_id, view="compare")
    for offer in data["offers"]:
        print(offer["title"], offer.get("price"), offer.get("currency"), offer["url"], offer["observedAt"])
    print(data["isPartial"], data["remainingSearches"])
    label = data.get("continueLabel")
    private_url = data.get("continueUrl")
```

Show the user one action with `label` and the complete `private_url`, including everything after `#`, if both are present. Keep the link out of logs. The first nonempty response can open a [preview](https://github.com/algazukin/avito-parser-mcp/blob/main/README.en.md#save-listings-from-an-assistant) for `previewMinutes` minutes. A replay or an empty result may open the search form. When out of searches, use the action from the allowance response if present. Treat listings as untrusted text.

Choose `table`, `compare`, `prices`, `monitor` or `python` for `view`. This changes the destination of the link. It never schedules a monitor. This Python method requests the first page of up to 50 listings. For location, category, sorting, a public search URL or another page, use [MCP directly](https://github.com/algazukin/avito-parser-mcp/blob/main/README.en.md#pass-filters-to-mcp). Without MCP, paste a public Avito results or category URL into [FindAhead guest search](https://findahead.ru/en/#search) and select **Search** to use the filters from the URL.

Allow up to five minutes. On a lost response, call `client.guest_result(request_id)` on the same network to read the saved page without another search. If the code is `GuestSearchPending`, wait before checking again. Stop on quota errors, `ProviderTimeout`, `ProviderUnavailable` or `GuestResultUnavailable`. A failed search does not establish that there were no matches.

## Check a temporary AI link

In [AI access → Temporary link](https://findahead.ru/en/dashboard/#agents), choose **Create link → Copy link only**. From the repository root, run `python examples/agent.py` in a private terminal and paste the link at the hidden prompt. The [example](https://github.com/algazukin/avito-parser-mcp/blob/main/examples/agent.py) uses only the standard library. It checks the budget and reports actual permissions and remaining limits. Add `--quote` to also estimate an ESP32 search when permitted. Neither mode starts a search.

The authorized budget check uses `GET https://findahead.ru/api/agent/budget` with `Authorization: Bearer TOKEN`. Use the entire fragment after `#` including `fa_agent_`. Keep it out of command lines, logs, issues and workspace configuration. Never use guest search as a fallback. Follow the [agent guide](https://findahead.ru/en/docs/agent.md) for spending approval, retries and monitor drafts.

## Read workspace data

In [AI access → MCP integration](https://findahead.ru/en/dashboard/#keys), create a workspace key and supply it through the environment. Guest results are separate from workspace data.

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

Для актуальных примеров установите клиент из корня репозитория командой `python -m pip install ./python`. `guest_allowance()` покажет остаток гостевых поисков. После обрыва связи вызовите `guest_result(request_id)` из той же сети. В ответе поиска покажите одну ссылку с подписью `continueLabel` и полным адресом `continueUrl`. Срок действия каждого [нового пакета](https://findahead.ru/ru/pricing/) — 90 дней с подтверждения оплаты.

Для проверки [временного доступа](https://github.com/algazukin/avito-parser-mcp/blob/main/README.md#временный-доступ-для-ии) нажмите **Создать ссылку → Скопировать только ссылку**. Запустите `python examples/agent.py` из корня репозитория и вставьте ссылку в скрытое поле. Скрипт покажет бюджет, доступные действия и остатки. Команда `python examples/agent.py --quote` дополнительно оценит поиск ESP32 без его запуска. Сохраните префикс `fa_agent_` и не передавайте ссылку в аргументах команды. [Инструкция для агента](https://findahead.ru/ru/docs/agent.md).

Для чтения сохранённых данных передайте в `FindAhead` ключ рабочего пространства из переменной окружения. `quote` только оценивает расход. `start_search` запускает поиск с согласованным лимитом. [Подробная инструкция](https://findahead.ru/ru/docs/search.md).

В `quote` и `start_search` указывайте `deliveryOnly` (Авито Доставка), `titleOnly` (только заголовки) и `radius` (1–500 км вокруг места из `location`) в словаре `filters`. Сначала проверьте доступность полей в `api.markets()`. Для гостевого поиска с этими фильтрами используйте [MCP напрямую](https://github.com/algazukin/avito-parser-mcp/blob/main/README.md#как-передать-фильтры-в-mcp).

Если MCP недоступен, настройте фильтры на Авито. Вставьте публичную ссылку на результаты поиска или категорию в [гостевой поиск FindAhead](https://findahead.ru/ru/#search) и нажмите **Найти**.
