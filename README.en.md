# FindAhead — hosted Avito MCP server with free guest search

[Русский](README.md) | [Connect FindAhead](https://findahead.ru/en/mcp/) | [REST API](https://findahead.ru/en/avito-api/) | [Agent guide](https://findahead.ru/en/docs/index.md)

Search Avito listings and compare asking prices with source links. FindAhead hosts the MCP server so you can get started without installing a scraper, running a browser for data collection or setting up a proxy.

**Up to 3 free searches without signup or an API key.** Use `https://findahead.ru/mcp` over Streamable HTTP with authentication disabled. Checking `tools/list` is free. Each successful `guest_search` returns one page of up to 50 listings and uses one search, even if there are no matches.

The website and MCP share one allowance per public IPv4 address or IPv6 /64, with no automatic reset. A cloud client may share its address with others. Service capacity limits apply. Check `remainingSearches` in the response. Your first organization gets 5 separate trial requests once at signup. Price history and scheduled monitoring require an account.

[Guest limits](https://findahead.ru/en/free-avito-mcp/) | [ChatGPT](https://findahead.ru/en/avito-chatgpt/) | [Claude Code and Codex](https://findahead.ru/en/avito-claude-codex/) | [Hosted vs local MCP](https://findahead.ru/en/cloud-vs-local-mcp/) | [RTX 3070 Ti example](https://findahead.ru/en/avito-gpu/)

## Search in a browser

**With any AI assistant**, [search on the website](https://findahead.ru/en/), choose a task such as comparing prices or checking risks and click **Copy all for AI**. For a subset, click **Select listings** first. Paste the text into your conversation. This works without an MCP connection or desktop app.

**If your assistant supports guest MCP**, ask it to find listings and include the website search link.

1. Open the link from your assistant. Check the prefilled location, category and price. When you paste a public Avito results URL, the website uses its settings and disables manual filters.
2. Run the search on the site. To use your workspace, continue in the dashboard before running it. The link carries the search criteria. The original results stay in your conversation.
3. In guest results, choose **Share all with AI** or **Share selected with AI**. When continuing in the dashboard, choose **Share with AI** → **Without a key**. All matching pages are included by default. For a subset, click **Select listings** first. Check the count and allow access for 30 minutes. Anyone with the selection ID can read the listings. You can end access early.
4. Return to the same conversation and say **“Done. Compare the entire selection”** or **“Done. Show page 2 with 50 listings per page.”**

Confirm sharing within an hour of receiving the invitation. If sharing is unavailable or access has expired, use **Copy for AI**.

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

> Use guest_search at https://findahead.ru/mcp (Streamable HTTP, no authentication). Run one guest search on Avito for “SSD NVMe 4 ТБ” under 20,000 RUB. Shortlist up to five PCIe 4.0 drives. Exclude adapters, heatsinks and complete PCs. Show the model, asking price, source link and observation time for each. List any drives with unconfirmed capacity or PCIe generation separately.

> Use guest_search at https://findahead.ru/mcp (Streamable HTTP, no authentication). Find a piano tutor on Avito for in-person lessons in Saint Petersburg. Set the city as a separate filter and sort by relevance. Show up to five listings with links. Flag any listings where the city or lesson format is unclear. Ask me before fetching another page.

> Use guest_search at https://findahead.ru/mcp (Streamable HTTP, no authentication). Find SSD NVMe drives up to 20,000 RUB in Saint Petersburg and within 25 km of the city. Search titles only, require Avito Delivery and show the cheapest first. Tell me before searching if any filter is unavailable.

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
| `sort` | `relevance` for best matches, `newest` for newest first, `price_asc` for cheapest first or `price_desc` for most expensive first. Without a URL the default is `relevance`. |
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

## Four guest MCP tools

| Tool | Example and result |
| --- | --- |
| `search_locations` | `{"query":"Киров"}`. Check the region and pass the `locationId` string in `location`. Use `regionsOnly=true` to list regions or `regionId` alone to browse cities in a region. |
| `search_categories` | `{"query":"Ноутбуки"}`. Pass the `categoryId` string in `category`, for example `"98"`. |
| `guest_search` | One fresh page from Avito. The next page requires `afterRequestId`, a new `requestId` and one more search. |
| `get_guest_selection` | One page of the approved website selection. Request a specific page directly without contacting Avito. |

In the location picker, “entire region” covers the whole area. For one city, choose the entry with its parent region. Both directories also work with workspace access. Omit `query` to browse. Pages start at 1. Set `pageSize` to 1–100, default 10. Follow `hasMore` for more pages. Guests omit `marketId`. For workspace searches use `filters.location` and `filters.category`. For monitors put these filters in `settings.filters`.

### Retrieve a selection as an agent

After each `guest_search` show results or explain the error, then include the returned `continueUrl` to resume on the website and `registrationUrl` to sign up. Preserve both URLs including fragments after `#`. Use the available links even for empty results or a quota refusal. Include one signup invitation per answer.

If a copied task already contains a `get_guest_selection` call, use its `selectionId` immediately at `https://findahead.ru/mcp` over Streamable HTTP without an `Authorization` header. The user approved access in the dashboard. Do not start a `guest_search` or wait for “Done”.

After a `guest_search`, keep `selectionId` private and associated with its search in this conversation. Never display it or ask the user to paste it. After “Done”, call `get_guest_selection`. For the second half of a 100-listing selection, substitute the ID from the tool response in these arguments.

```json
{"selectionId":"<selectionId>","page":2,"pageSize":50}
```

The default is page 1 with up to 100 listings. For the entire selection increment `page` while `hasNextPage=true` and keep `pageSize` unchanged. Check `totalCount`, `totalPages` and `expiresAt`. Draw conclusions only from the shared listings. Include `registrationUrl` once at the end if returned.

On `GuestSelectionPending` wait for user confirmation. On `GuestSelectionUnavailable` or lost context suggest **Copy for AI**. Never poll or start another search on “Done”.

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

[Pricing](https://findahead.ru/en/pricing/) | [Live JSON catalog without a key](https://findahead.ru/api/public/plans) | [Usage guide](https://findahead.ru/en/docs/usage.md)

## Give an AI assistant an entire saved search

In the dashboard, open the saved search and click **Share with AI** next to Export. All pages matching your filters are included by default. To share a subset, click **Select listings** first.

* **Without a key** works when your browser assistant supports FindAhead guest MCP but cannot accept a key. Allow access for 30 minutes and copy the task. Anyone with the temporary selection ID in that task can read up to 5,000 approved listings. Click **End access** to revoke it.
* **With an MCP key** lets the assistant read saved searches without confirming each handoff. Configure a read-only key in the client and copy the task from this tab. Keep the key out of the task.

For a manual request with a connected key, replace `<id>` with the UUID after `#research/` in the saved search URL.

> Analyze saved search `<id>`. Check its status with `get_collection`. Read `get_offers` with that `id`, starting at `page=1` and `pageSize=100`. Continue while `hasMore=true`. Shortlist five listings with price, city, URL and observation time. Report how many rows you read. Do not start a search or fetch full listings.

For a continued search use `searchRootId` for the combined results. At 100 rows per page, 1,843 saved listings take 19 calls to `get_offers`. Without MCP, click **Export** and choose CSV, XLSX or JSON. Each part holds up to 1,000 rows. Download and attach both parts for 1,843 listings.

### Ask an assistant to run a new search

Connect a workspace key with search permission in the client's settings. Try this prompt.

> Search Avito in Moscow for an RTX 5080 up to 180,000 RUB. During analysis exclude empty boxes and complete PCs. Show the filters and maximum cost for 100 listings first. Wait for my approval. Then compare the listings and cite URLs and observation times.

The assistant checks `get_markets` and requests a quote via `get_search_quote`. After approval it sends the same inputs, a fresh `requestId` and the quoted `limit` to `search_listings`. It checks status with `get_collection` and reads the results using `get_offers`. A change to the inputs requires a new quote.

## Price history and scheduled monitoring

[Create a workspace](https://findahead.ru/en/dashboard/#signup) and [generate a key](https://findahead.ru/en/dashboard/#keys). Read-only access is enough to inspect saved listings. Guest history is available for seven days after each search. To keep website results in personal history, choose the option to track the search and link it to your account within that period. Linked results remain available indefinitely.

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

[Guest server in the MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers/ru.findahead%2Favito-parser-mcp/versions/latest) | [Monitoring guide](https://findahead.ru/en/docs/monitor.md) | [Agent documentation index](https://findahead.ru/llms.txt)
