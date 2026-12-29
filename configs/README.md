# Guest MCP configurations

Connect to `https://findahead.ru/mcp` over Streamable HTTP without an `Authorization` header. Merge the entry into your existing file and reconnect. Do not overwrite other server entries. Check `tools/list` for `guest_search` before using a search.

Скопируйте запись FindAhead в нужный файл, сохранив остальные подключения. Перезапустите клиент. Для гостевого доступа подключите `https://findahead.ru/mcp` через Streamable HTTP без заголовка `Authorization`.

Check the allowance for free with `get_guest_allowance`. Only `guest_search` uses a search. [See all eight guest tools](../README.en.md#guest-mcp-tools). To read a selection shared from FindAhead, [open its temporary web link](../README.en.md#search-in-a-browser). If the assistant cannot open links, attach the TXT file instead. For [temporary AI access](../README.en.md#temporary-ai-access), send the private link directly to the trusted agent. Keep it out of these configuration files.

Проверьте остаток бесплатно через `get_guest_allowance`. Только `guest_search` расходует попытку. [Все восемь гостевых инструментов](../README.md#гостевые-инструменты-mcp). Для чтения подборки с сайта [откройте временную ссылку](../README.md#поиск-в-браузере). Если ИИ не открывает ссылки, приложите файл TXT. Для [временного доступа к поиску](../README.md#временный-доступ-для-ии) отправьте ссылку доверенному агенту в личном чате. Не сохраняйте её в этих файлах конфигурации.

| Client | Example | Location |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/mcp/) | [TOML](codex.toml) | `~/.codex/config.toml` |
| [Claude Code](https://code.claude.com/docs/en/mcp) | [JSON](claude-code.json) | `.mcp.json` |
| [Cursor](https://cursor.com/guides/coding-agent-mcp) | [JSON](cursor.json) | `.cursor/mcp.json` |
| [VS Code](https://code.visualstudio.com/docs/copilot/reference/mcp-configuration) | [JSON](vscode.json) | `.vscode/mcp.json` |

[Workspace access in English](https://findahead.ru/en/docs/#connect) | [Подключение с ключом](https://findahead.ru/ru/docs/#connect)
