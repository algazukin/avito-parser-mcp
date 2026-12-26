# Guest MCP configurations

Connect to `https://findahead.ru/mcp` over Streamable HTTP without an `Authorization` header. Merge the entry into your existing file and reconnect. Do not overwrite other server entries. Check `tools/list` for `guest_search` before using a search.

Скопируйте запись FindAhead в нужный файл, сохранив остальные подключения. Перезапустите клиент. Для гостевого доступа подключите `https://findahead.ru/mcp` через Streamable HTTP без заголовка `Authorization`.

The three guest tools are `search_locations` and `search_categories` for directory lookups and `guest_search` for a fresh page. To read a selection shared from FindAhead, [open its temporary web link](../README.en.md#search-in-a-browser). If the assistant cannot open links, copy the listings as text.

В гостевом режиме доступны три инструмента. `search_locations` и `search_categories` ищут по справочникам, `guest_search` загружает страницу с Авито. Для чтения подборки с сайта [откройте временную ссылку](../README.md#поиск-в-браузере). Если ИИ не открывает ссылки, скопируйте объявления текстом.

| Client | Example | Location |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/mcp/) | [TOML](codex.toml) | `~/.codex/config.toml` |
| [Claude Code](https://code.claude.com/docs/en/mcp) | [JSON](claude-code.json) | `.mcp.json` |
| [Cursor](https://cursor.com/guides/coding-agent-mcp) | [JSON](cursor.json) | `.cursor/mcp.json` |
| [VS Code](https://code.visualstudio.com/docs/copilot/reference/mcp-configuration) | [JSON](vscode.json) | `.vscode/mcp.json` |

[Workspace access in English](https://findahead.ru/en/docs/#connect) | [Подключение с ключом](https://findahead.ru/ru/docs/#connect)
