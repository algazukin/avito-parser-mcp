# FindAhead — hosted Avito MCP server with free guest search

[Русский](README.md) · [Connect FindAhead](https://findahead.ru/en/mcp/) · [REST API](https://findahead.ru/en/avito-api/) · [Agent guide](https://findahead.ru/en/docs/index.md)

Search Avito listings and compare asking prices with source links. FindAhead hosts the MCP server so you can get started without installing a scraper, running a browser for data collection or setting up a proxy.

**Up to 3 free searches without signup or an API key.** Use `https://findahead.ru/mcp` over Streamable HTTP with authentication disabled. Checking `tools/list` is free. Each successful `guest_search` returns one page of up to 50 listings and uses one search, even if there are no matches.

The website and MCP share one allowance per public IPv4 address or IPv6 /64, with no automatic reset. A cloud client may share its address with others. Service capacity limits apply. Check `remainingSearches` in the response. Your first organization gets 5 separate trial requests once at signup. Price history and scheduled monitoring require an account.

[Guest limits](https://findahead.ru/en/free-avito-mcp/) · [ChatGPT](https://findahead.ru/en/avito-chatgpt/) · [Claude Code and Codex](https://findahead.ru/en/avito-claude-codex/) · [Hosted vs local MCP](https://findahead.ru/en/cloud-vs-local-mcp/) · [RTX 3070 Ti example](https://findahead.ru/en/avito-gpu/)

## Search without an API key

Choose one client. If you already use MCP servers, merge the FindAhead entry into your existing configuration.

### [Codex](https://developers.openai.com/codex/mcp/)

Add this section to `~/.codex/config.toml` and restart the client.

```toml
[mcp_servers.findahead]
url = "https://findahead.ru/mcp"
```

### [Claude Code](https://code.claude.com/docs/en/mcp)

```sh
claude mcp add --transport http findahead https://findahead.ru/mcp
```

### [Cursor](https://cursor.com/guides/coding-agent-mcp)

Add the server to your project's `.cursor/mcp.json`.

```json
{
  "mcpServers": {
    "findahead": { "url": "https://findahead.ru/mcp" }
  }
}
```

### Try this prompt

> Run one guest search on Avito for “SSD NVMe 4 ТБ” under 20,000 RUB. Shortlist up to five PCIe 4.0 drives. Exclude adapters, heatsinks and complete PCs. Show the model, asking price, source link and observation time for each. List any drives with unconfirmed capacity or PCIe generation separately.

> Find a piano tutor on Avito for in-person lessons in Saint Petersburg. Set the city as a separate filter and sort by relevance. Show up to five listings with links. Flag any listings where the city or lesson format is unclear. Ask me before fetching another page.

> Find SSD NVMe drives up to 20,000 RUB in Saint Petersburg and within 25 km of the city. Search titles only, require Avito Delivery and show the cheapest first. Tell me before searching if any filter is unavailable.

If you already set filters on Avito, copy the public results URL and ask your assistant to search using that link. Keep account links, private messages and credentials out of the request.

### Pass filters to MCP

Check that `tools/list` includes `guest_search`. For the piano tutor example, use the following arguments. Replace `requestId` with a fresh UUID for each new search.

```json
{
  "requestId": "f65cb603-2914-4601-8c28-3999ece72a04",
  "query": "репетитор по фортепиано",
  "location": "Санкт-Петербург",
  "category": "predlozheniya_uslug",
  "sort": "relevance"
}
```

| Parameter | How to use it |
| --- | --- |
| `query` | Search terms. Pass the city separately. Omit for a category-only search or a URL. |
| `location` | Russian city or region name, Avito URL slug or string ID. For Saint Petersburg use `Санкт-Петербург`, `sankt-peterburg` or `"653240"`. Omit for online lessons available anywhere. |
| `radius` | An integer from 1 to 500 km. Extends the search around the place specified in `location` or the Avito URL. |
| `deliveryOnly` | Set to `true` to keep only listings with confirmed Avito Delivery. |
| `titleOnly` | Set to `true` to search titles only. Provide search terms in `query` or the URL. |
| `category` | Avito category slug such as `avtomobili` or a string ID. Omit if unsure. |
| `sort` | `relevance` for best matches, `newest` for newest first, `price_asc` for cheapest first or `price_desc` for most expensive first. Without a URL the default is `newest`. |
| `minPrice`, `maxPrice` | Lower and upper asking price in RUB. Either bound can be used alone. |
| `link` | Public HTTPS URL of an Avito results or category page. Omit `query`. Explicit filters override URL settings. Omit `sort` to preserve the URL's ordering. |

**Check availability first.** In the `tools/list` response, look at `inputSchema.properties` for `guest_search`. If a field is missing, ask the user before dropping that condition. This check is free.

For the SSD example, pass all arguments at the top level of `guest_search`. Replace `requestId` with a fresh UUID.

```json
{
  "requestId": "b778bcab-c7b7-4e51-9586-d9cc09467dc3",
  "query": "SSD NVMe",
  "location": "Санкт-Петербург",
  "radius": 25,
  "deliveryOnly": true,
  "titleOnly": true,
  "maxPrice": 20000,
  "sort": "price_asc"
}
```

Omit `deliveryOnly`, `titleOnly` and `radius` to keep the URL settings. An explicit `false` disables the corresponding delivery or title restriction.

A public results URL needs just two fields. This example searches for cars in Moscow and keeps Avito's original ordering.

```json
{"requestId":"f02b575d-a5af-4676-b141-a74dac87c34d","link":"https://www.avito.ru/moskva/avtomobili?q=Porsche"}
```

**Next page.** If `hasNextPage=true` and you have searches left, fetch another page only when the user asks. Keep all search settings, pass the previous `requestId` as `afterRequestId` and generate a new `requestId`. This uses another search. For a network retry, reuse the original UUID, arguments and public IP.

Check `offers[].location` and `offers[].locationId`. You can reuse the ID as `location` in another search. Flag unconfirmed locations and report incomplete results when `isPartial=true`.

## Ready-to-use integrations

- [MCP configurations](configs/) for Codex, Claude Code, Cursor and VS Code.
- [n8n workflows](n8n/) to read saved offers and check price drops in the past hour.
- [Python SDK](python/) for guest search, price history and usage estimates. Install from [PyPI](https://pypi.org/project/findahead/) with `python -m pip install findahead`.

## Run from the terminal

Both [examples](examples/) use Node.js 22 or later with no additional packages. Run the commands from the repository root.

**Check the connection** to see the tool, input schema and current limits without using a search.

```sh
node examples/guest.mjs
```

**Search Avito once** using one guest request. The script supports a query, a maximum price and a retry UUID. Use an MCP client for the other filters.

```sh
node examples/guest.mjs --search "SSD NVMe 4 ТБ" --max-price 20000
```

Inspect `offers`, `isPartial` and `remainingSearches` in the JSON output. Allow up to five minutes. If the connection drops or you receive `GuestSearchPending`, wait and repeat the same command from the same public IP with `--request-id` followed by the UUID printed in the terminal. A new UUID starts a separate search. Stop if you reach a quota limit.

On `ProviderTimeout`, `ProviderUnavailable` or `GuestResultUnavailable`, report that the search failed. Do not retry automatically or conclude that no listings matched.

## Check the request balance

Guest searches have a separate quota. The first organization gets 5 trial requests once. The dashboard, MCP, REST API and scheduled monitors share the organization's balance. Purchased packs add to the balance and never expire. There is no automatic renewal.

Fetching one page of fresh results typically uses one request. Fetching a full listing can use another request. Reading saved data and estimating usage are free.

| What to check with a workspace key | MCP call and result |
| --- | --- |
| Available balance after reservations | Read `usage.remainingUnits` from `get_subscription({})`. This already includes purchased requests |
| Whether 10 more requests are covered | Call `get_subscription({"additionalRequests":10})`. Read the shortfall in `forecast.uncoveredRequests` |
| Current prices and purchase availability | Call `get_plans({})`. Only suggest a pack when both `canSelect` and `checkoutEnabled` are true |

[Pricing](https://findahead.ru/en/pricing/) · [Live JSON catalog without a key](https://findahead.ru/api/public/plans) · [Usage guide](https://findahead.ru/en/docs/usage.md)

## Price history and scheduled monitoring

[Create a workspace](https://findahead.ru/en/dashboard/#signup) and [generate a key](https://findahead.ru/en/dashboard/#keys). Read-only access is enough to inspect saved listings. Guest results do not transfer to your workspace automatically.

Store the key in the client's `FINDAHEAD_TOKEN` environment variable. For Codex, add `bearer_token_env_var = "FINDAHEAD_TOKEN"` under the existing `[mcp_servers.findahead]` section. For other clients, configure a Bearer token through their secret store. Reconnect and check which tools are available. Keep keys out of chat and version control.

Choose a marketplace using `get_markets` or `GET /api/markets`. For Avito, set `marketId` to `avito-ru`. FindAhead handles the connection. Omit `provider`. Keep the same marketplace when estimating usage, running a search and scheduling checks.

For a workspace search, check `get_markets` → `searchRules` → `optional` for the `Search` operation. Here is a free quote for the same SSD search.

```json
{
  "marketId": "avito-ru",
  "query": "SSD NVMe",
  "maxItems": 50,
  "filters": {
    "location": "Санкт-Петербург",
    "radius": 25,
    "deliveryOnly": true,
    "titleOnly": true,
    "maxPrice": 20000,
    "sort": "price_asc"
  }
}
```

Send this payload to `get_search_quote` or `POST /api/collections/quote`. After approval, reuse the same `filters` object in `search_listings` and keep it unchanged for subsequent pages. To filter saved listings by delivery, use `isDeliveryAvailable=true` in `get_offers`.

To [search by URL](https://findahead.ru/en/docs/search.md), pass `filters.link` and omit `query` and `additionalQueries`. For scheduled checks, pass the same URL in `settings.filters.link` for the forecast and monitor creation. Check `searchRules` in `get_markets` for page limits. To preserve the original order, call `get_offers` with the run ID and omit `sortBy` and `descending`.

| Task | MCP tools |
| --- | --- |
| Find the latest saved observation per listing | `get_offers` with `latestOnly=true` |
| Read price history for one listing | `get_price_history` with `marketId` and a string `externalId` |
| Retrieve fresh listings | `get_markets` → `get_search_quote` → approval → `search_listings` → `get_collection` → `get_offers` |
| Check for conflicting details | `compare_offers` with `includeEvidence=true` |
| Schedule checks | `list_monitors` → `get_monitor_forecast` → approval → `create_monitor` |
| Find price drops | `list_monitor_events` with `type="PriceDecreased"` |

### Choose a city or region in saved results

In `get_offers` and `list_monitor_events`, use `location` to match part of a name or `hasLocation=false` for listings with no known location.

If `tools/list` shows `includeLocations` and `locationId` on the tool, you can select a city or region by ID. FindAhead looks up the listing's `product.locationId` in the Avito directory and uses the source name if the ID is missing or unknown.

1. Call `get_offers({"latestOnly":true,"includeLocations":true,"pageSize":1})`. The `locations` array covers all pages matching the other filters. Cities have a `region` name. Regions have `isRegion=true`.
2. Pass the selected `marketId` and `locationId` together and omit `location`. For example, `get_offers({"latestOnly":true,"marketId":"avito-ru","locationId":"621557"})` selects Saki. Use `"621550"` for all of Crimea, including Simferopol and Yevpatoria when present.
3. Use a name search for records without an ID. If only a region is known, leave the city unconfirmed. When paging through monitor events, reuse the same `snapshot`.

### Monitoring example

> Track Trek Marlin 6 bikes up to 45,000 RUB in Moscow and within 50 km of the city. Match the model in titles only. Check daily at 09:00 Moscow time. Check for an existing monitor first. Estimate usage for this month and next month at 50 listings per check. Wait for my approval before scheduling anything.

Call `get_monitor_forecast` for a free estimate. Put the search conditions in `settings.filters` and reuse them unchanged in `create_monitor`.

```json
{
  "marketId": "avito-ru",
  "settings": {
    "query": "Trek Marlin 6",
    "filters": {
      "location": "Москва",
      "radius": 50,
      "titleOnly": true,
      "maxPrice": 45000
    },
    "maxItems": 50,
    "timeZone": "Europe/Moscow",
    "localTime": "09:00",
    "intervalMinutes": 1440
  }
}
```

Show the maximum requests per check and the available balance. Confirm the schedule, time zone and use of the shared request balance before passing the approved settings to [create_monitor](https://findahead.ru/en/docs/monitor.md).

Checks run on the server even when the chat is closed. The first run establishes a baseline. A missing listing may have moved to another results page. Each price reflects the seller's asking price at `observedAt` and can change later.

## Use the REST API in your application

The [workspace example](examples/workspace.mjs) reads saved data and estimates usage. It never launches a collection or creates a schedule. Quotes require search permission. Replace `1234567890` with the `externalId` of a saved offer.

```sh
node examples/workspace.mjs saved "NVMe"
node examples/workspace.mjs history 1234567890
node examples/workspace.mjs drops
node examples/workspace.mjs quote "SSD NVMe 4 ТБ"
```

For a [fresh search](https://findahead.ru/en/docs/search.md), show the estimate first. When `usesRequestBalance` is true, `maxCredits` caps the number of purchased requests. After approval, copy `maxRequests`, `maxCredits`, `usesRequestBalance` and `maxUsd` from the quote into `limit` and pass a new UUID in `requestId`. While the status is `Running`, poll by operation ID with increasing delays. Stop on `Unknown`. Reading another page of saved listings uses no marketplace requests.

## About FindAhead

FindAhead is independent of Avito. This repository contains client examples for the hosted service. You can connect without running a server, maintaining proxies or sharing Avito session cookies. [Compare hosted and self-hosted Avito parsers](https://findahead.ru/en/avito-parser/).

[Guest server in the MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers/ru.findahead%2Favito-parser-mcp/versions/latest) · [Monitoring guide](https://findahead.ru/en/docs/monitor.md) · [Agent documentation index](https://findahead.ru/llms.txt)
