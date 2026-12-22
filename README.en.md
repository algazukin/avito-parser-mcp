# FindAhead — hosted Avito MCP server with free guest search

[Русский](README.md) · [Connect FindAhead](https://findahead.ru/en/mcp/) · [REST API](https://findahead.ru/en/avito-api/) · [Agent guide](https://findahead.ru/en/docs/index.md)

Search Avito listings and compare asking prices with source links. FindAhead hosts the MCP server so you can get started without installing a scraper, running a browser for data collection or setting up a proxy.

**Up to 3 free searches without signup or an API key.** Use `https://findahead.ru/mcp` over Streamable HTTP with authentication disabled. Checking `tools/list` is free. Each successful `guest_search` returns up to 50 first-page listings and uses one search, even if there are no matches.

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

Look for `guest_search` in `tools/list`. It accepts a single `query`, a fresh UUID as `requestId` and optional `minPrice` and `maxPrice` in RUB. Your assistant can filter the returned page locally. A successful search uses one request even if it returns no matches.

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

**Search Avito once** using one guest request.

```sh
node examples/guest.mjs --search "SSD NVMe 4 ТБ" --max-price 20000
```

Inspect `offers`, `isPartial` and `remainingSearches` in the JSON output. Allow up to five minutes. If the connection drops or you receive `GuestSearchPending`, wait and repeat the same command from the same public IP with `--request-id` followed by the UUID printed in the terminal. A new UUID starts a separate search. Stop if you reach a quota limit.

On `ProviderTimeout`, `ProviderUnavailable` or `GuestResultUnavailable`, report that the search failed. Do not retry automatically or conclude that no listings matched.

## Check the request balance

Guest searches have a separate quota. The first organization gets 5 trial requests once. The dashboard, MCP, REST API and scheduled monitors share the organization's balance. Trial requests are spent first. Purchased packs add to the balance and never expire. There is no automatic renewal.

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

Free workspace quote

```json
{"marketId":"avito-ru","query":"SSD NVMe 4 TB","maxItems":50,"filters":{"maxPrice":20000}}
```

Pass this payload to `get_search_quote` or `POST /api/collections/quote`. Guest searches already target Avito.

| Task | MCP tools |
| --- | --- |
| Find the latest saved observation per listing | `get_offers` with `latestOnly=true` |
| Read price history for one listing | `get_price_history` with `marketId` and a string `externalId` |
| Retrieve fresh listings | `get_markets` → `get_search_quote` → approval → `search_listings` → `get_collection` → `get_offers` |
| Check for conflicting details | `compare_offers` with `includeEvidence=true` |
| Schedule checks | `list_monitors` → `get_monitor_forecast` → approval → `create_monitor` |
| Find price drops | `list_monitor_events` with `type="PriceDecreased"` |

> I'd like to track Trek Marlin 6 bikes up to 45,000 RUB daily at 09:00 Moscow time. Check for an existing monitor first. Estimate usage for this month and next month at 50 listings per check. Wait for my approval before scheduling anything.

Monitors use trial requests by default. Before spending purchased requests, agree on [per-check and monthly caps](https://findahead.ru/en/docs/monitor.md) with the user. The monthly cap limits spending. Unused requests carry over.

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
