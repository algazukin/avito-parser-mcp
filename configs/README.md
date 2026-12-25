# Guest MCP configurations

Connect to `https://findahead.ru/mcp` over Streamable HTTP without an `Authorization` header. Merge the entry into your existing file and reconnect. Do not overwrite other server entries. Check `tools/list` for `guest_search` before using a search.

Скопируйте запись FindAhead в нужный файл, сохранив остальные подключения. Перезапустите клиент. Для гостевого доступа подключите `https://findahead.ru/mcp` через Streamable HTTP без заголовка `Authorization`.

The guest connection exposes `search_locations` and `search_categories` for directory lookups, `guest_search` for a fresh page and `get_guest_selection` for listings shared on the site. [Browser workflow](../README.en.md#search-in-a-browser)

В гостевом режиме проверьте четыре инструмента. `search_locations` и `search_categories` ищут по справочникам, `guest_search` запускает поиск, `get_guest_selection` читает подтверждённую подборку. [Как работать в браузере](../README.md#поиск-в-браузере)

| Client | Example | Location |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/mcp/) | [TOML](codex.toml) | `~/.codex/config.toml` |
| [Claude Code](https://code.claude.com/docs/en/mcp) | [JSON](claude-code.json) | `.mcp.json` |
| [Cursor](https://cursor.com/guides/coding-agent-mcp) | [JSON](cursor.json) | `.cursor/mcp.json` |
| [VS Code](https://code.visualstudio.com/docs/copilot/reference/mcp-configuration) | [JSON](vscode.json) | `.vscode/mcp.json` |

[Workspace access in English](https://findahead.ru/en/docs/#connect) | [Подключение с ключом](https://findahead.ru/ru/docs/#connect)
