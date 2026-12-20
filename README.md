# Парсер Авито и мониторинг цен через MCP

Hosted Avito MCP server for listing search, price history and monitoring. Try a guest search without an API key.

[English](README.en.md) · [Подключить FindAhead](https://findahead.ru/ru/mcp/) · [REST API](https://findahead.ru/ru/avito-api/) · [Инструкции для ИИ](https://findahead.ru/ru/docs/index.md)

**FindAhead** — облачный MCP-сервер для поиска объявлений на Авито. Подключите его к Codex, Claude Code или Cursor, чтобы получить цены и ссылки, сравнить предложения или следить за новыми объявлениями.

**Для первого поиска достаточно адреса `https://findahead.ru/mcp`**. Выберите транспорт Streamable HTTP и оставьте авторизацию пустой. Гостю доступны до 3 поисков с одного сетевого адреса, до 50 уникальных объявлений за поиск. Действует общий лимит сервиса.

## Первый поиск без ключа

Выберите один клиент. Если вы уже настроили другие серверы, добавьте только запись FindAhead.

### [Codex](https://developers.openai.com/codex/mcp/)

Добавьте в `~/.codex/config.toml` и перезапустите клиент.

```toml
[mcp_servers.findahead]
url = "https://findahead.ru/mcp"
```

### [Claude Code](https://code.claude.com/docs/en/mcp)

```sh
claude mcp add --transport http findahead https://findahead.ru/mcp
```

### [Cursor](https://cursor.com/guides/coding-agent-mcp)

В файле `.cursor/mcp.json` проекта укажите адрес сервера.

```json
{
  "mcpServers": {
    "findahead": { "url": "https://findahead.ru/mcp" }
  }
}
```

### Что спросить у ассистента

> Сделай один гостевой поиск на Авито по фразе «SSD NVMe 4 ТБ» до 20 000 ₽. Среди результатов выбери до пяти накопителей PCIe 4.0. Исключи переходники, радиаторы и компьютеры в сборе. Для каждого укажи модель, цену, ссылку и время проверки. Если объём или поколение PCIe нельзя подтвердить, вынеси вариант в отдельный список.

Клиент должен видеть `guest_search` в `tools/list`. Инструмент принимает одну фразу `query`, новый UUID в `requestId` и необязательные границы цены `minPrice` и `maxPrice` в рублях. Ассистент отбирает подходящие варианты из полученной страницы. Успешный поиск с пустой выдачей тоже расходует один запрос.

## Готовые интеграции

- [Настройки Codex, Claude Code, Cursor и VS Code](configs/) для подключения без ключа.
- [Сценарии n8n](n8n/) для чтения объявлений и проверки снижений цен за последний час.
- [Python SDK](python/) с примерами гостевого поиска, истории цены и оценки расхода. Установка из [PyPI](https://pypi.org/project/findahead/) через `python -m pip install findahead`.

## Проверить из терминала

Для обоих [примеров](examples/) нужен Node.js 22 или новее. Устанавливать пакеты не требуется. Запускайте команды из корня репозитория.

**Проверка подключения** выводит доступный инструмент, его аргументы и актуальные лимиты без расхода поиска.

```sh
node examples/guest.mjs
```

**Один поиск на Авито** расходует один гостевой запрос.

```sh
node examples/guest.mjs --search "SSD NVMe 4 ТБ" --max-price 20000
```

В JSON смотрите `offers`, `isPartial` и `remainingSearches`. При обрыве связи повторите ту же команду с того же сетевого адреса, добавив `--request-id` с UUID из терминала. При исчерпании лимита остановитесь.

## История цен и мониторинг

[Создайте рабочее пространство](https://findahead.ru/ru/dashboard/#signup) и [выпустите ключ](https://findahead.ru/ru/dashboard/#keys). Для чтения сохранённых объявлений достаточно прав на чтение. Гостевые результаты в кабинет автоматически не переносятся.

Сохраните ключ в переменной окружения `FINDAHEAD_TOKEN` на стороне клиента. В Codex добавьте строку `bearer_token_env_var = "FINDAHEAD_TOKEN"` в ту же секцию `[mcp_servers.findahead]`. В других клиентах настройте Bearer-токен через хранилище секретов. Переподключитесь и проверьте список инструментов. Не вставляйте ключ в переписку и файлы репозитория.

| Задача | Инструменты MCP |
| --- | --- |
| Найти сохранённые объявления без повторов | `get_offers` с `latestOnly=true` |
| Посмотреть историю цены одного объявления | `get_price_history` с `marketId` и строковым `externalId` |
| Получить свежие результаты | `get_markets` → `get_search_quote` → после согласия `search_listings` → `get_collection` → `get_offers` |
| Проверить условия и расхождения в карточках | `compare_offers` с `includeEvidence=true` |
| Настроить мониторинг Авито | `list_monitors` → `get_monitor_forecast` → после согласия `create_monitor` |
| Найти снижения цен | `list_monitor_events` с `type="PriceDecreased"` |

> Хочу отслеживать Trek Marlin 6 до 45 000 ₽ каждый день в 09:00 по Москве. Проверь, есть ли уже такое расписание. Оцени расход на текущий и следующий месяц для 50 объявлений за проверку. Дождись моего согласия перед запуском.

Мониторинг выполняется на сервере, даже когда чат закрыт. Первая проверка даёт базу для сравнения. Если объявление пропало из выборки, оно могло переместиться на другую страницу. Цена отражает предложение продавца на момент `observedAt` и со временем может измениться.

## REST API для своего приложения

[Скрипт для рабочего пространства](examples/workspace.mjs) читает данные и оценивает расход. Он не запускает сборы и не создаёт расписания. Для оценки нужен ключ с разрешением на поиск. Замените `1234567890` на `externalId` из сохранённых результатов.

```sh
node examples/workspace.mjs saved "NVMe"
node examples/workspace.mjs history 1234567890
node examples/workspace.mjs drops
node examples/workspace.mjs quote "SSD NVMe 4 ТБ"
```

Для [нового поиска](https://findahead.ru/ru/docs/search.md) покажите пользователю оценку расхода. После подтверждения передайте согласованные лимиты в `limit` и новый UUID в `requestId`. Пока статус `Running`, проверяйте операцию по её ID с увеличивающимися паузами. При `Unknown` остановитесь. Чтение сохранённых страниц не расходует запросы к площадке.

## Как устроен сервис

FindAhead работает независимо от Авито. В этом репозитории собраны клиенты и примеры для облачного сервиса. Для подключения не нужны собственный сервер, прокси и cookies аккаунта Авито. Если выбираете между облаком и локальным парсером, [сравните варианты](https://findahead.ru/ru/avito-parser/).

[Гостевой сервер в MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers/ru.findahead%2Favito-parser-mcp/versions/latest) · [Мониторинг](https://findahead.ru/ru/docs/monitor.md) · [Справка для агентов](https://findahead.ru/llms.txt)
