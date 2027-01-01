// Node.js 22+. This example targets FindAhead's stateless Streamable HTTP endpoint.
import { randomUUID } from 'node:crypto';
import { json } from 'node:stream/consumers';
import { parseArgs } from 'node:util';

const { values } = parseArgs({
  options: {
    allowance: { type: 'boolean' },
    'prepare-monitor': { type: 'boolean' },
    'interval-minutes': { type: 'string' },
    'target-max-price': { type: 'string' },
    result: { type: 'string' },
    search: { type: 'string' },
    view: { type: 'string' },
    'max-price': { type: 'string' },
    'request-id': { type: 'string' }
  }
});

const headers = {
  'Content-Type': 'application/json',
  Accept: 'application/json, text/event-stream'
};

async function send(message) {
  const response = await fetch('https://findahead.ru/mcp', {
    method: 'POST',
    headers,
    body: JSON.stringify({ jsonrpc: '2.0', ...message }),
    redirect: 'error',
    signal: AbortSignal.timeout(320_000)
  });
  if (!response.ok) {
    throw new Error(`MCP HTTP ${response.status}. Check guest availability and limits.`);
  }
  if (message.id === undefined) {
    return;
  }

  // FindAhead finishes the response after the JSON-RPC reply.
  const text = await response.text();
  const messages = response.headers.get('content-type')?.includes('text/event-stream')
    ? text.split(/\r?\n\r?\n/).map(event => event.split(/\r?\n/)
      .filter(line => line.startsWith('data:')).map(line => line.slice(5)).join('\n'))
    : [text];
  for (const data of messages) {
    if (!data) {
      continue;
    }
    const reply = JSON.parse(data);
    if (reply.id === message.id) {
      if (reply.error) {
        throw new Error('MCP error ' + reply.error.code);
      }
      return reply.result;
    }
  }
  throw new Error('Missing MCP reply.');
}

const uuid4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

async function readPreviews() {
  if (process.stdin.isTTY) {
    throw new Error('Pipe a JSON array of selected continueUrls on stdin. Keep these links private.');
  }
  try {
    const links = await json(process.stdin);
    const ids = links.map(link => {
      const url = new URL(link);
      const prefix = '#search?';
      const previews = new URLSearchParams(url.hash.slice(prefix.length)).getAll('preview');
      if (url.origin !== 'https://findahead.ru' || url.username || url.password ||
          !url.hash.startsWith(prefix) || previews.length !== 1 || !uuid4.test(previews[0])) {
        throw new Error();
      }
      return previews[0].toLowerCase();
    });
    if (ids.length > 0 && ids.length === new Set(ids).size) {
      return ids;
    }
  } catch {
    // JSON and URL parser errors can contain private links.
  }
  throw new Error('Expected distinct FindAhead first-page links with previews on stdin.');
}

async function main() {
  const prepare = values['prepare-monitor'];
  if ([values.allowance, values.result, values.search, prepare].filter(value => value !== undefined).length > 1) {
    throw new Error('Choose one of --allowance, --result, --search or --prepare-monitor.');
  }
  if (!prepare && (values['interval-minutes'] !== undefined || values['target-max-price'] !== undefined)) {
    throw new Error('--interval-minutes and --target-max-price require --prepare-monitor.');
  }
  if (values.search === undefined && (values.view !== undefined || values['max-price'] !== undefined || values['request-id'] !== undefined)) {
    throw new Error('--view, --max-price and --request-id require --search.');
  }
  if (values.view !== undefined && !['table', 'compare', 'prices', 'monitor', 'python'].includes(values.view)) {
    throw new Error('Choose table, compare, prices, monitor or python for --view.');
  }

  const id = values.result ?? values['request-id'];
  if (id !== undefined && !uuid4.test(id)) {
    throw new Error('Use the private UUIDv4 from the original guest search.');
  }

  const args = {};
  if (prepare) {
    args.previewIds = await readPreviews();
    for (const [option, field] of [['interval-minutes', 'intervalMinutes'], ['target-max-price', 'targetMaxPrice']]) {
      const value = values[option];
      if (value !== undefined) {
        if (!/^\d+$/.test(value) || !Number.isSafeInteger(Number(value))) {
          throw new Error('Use a non-negative integer for --' + option + '.');
        }
        args[field] = Number(value);
      }
    }
  }

  const hello = await send({
    id: 1, method: 'initialize',
    params: {
      protocolVersion: '2025-06-18', capabilities: {},
      clientInfo: { name: 'avito-parser-mcp-example', version: '1.0.0' }
    }
  });
  headers['MCP-Protocol-Version'] = hello.protocolVersion;
  await send({ method: 'notifications/initialized' });
  const { tools } = await send({ id: 2, method: 'tools/list', params: {} });
  const names = tools.map(tool => tool.name);
  let name;
  if (prepare) {
    name = 'prepare_monitor';
    const tool = tools.find(item => item.name === name);
    if (!tool?.inputSchema?.properties?.previewIds) {
      throw new Error('This server does not support guest groups.');
    }
  } else if (values.allowance) {
    name = 'get_guest_allowance';
  } else if (values.result !== undefined) {
    name = 'get_guest_result';
    args.requestId = values.result;
  } else if (values.search !== undefined) {
    name = 'guest_search';
    args.requestId = values['request-id'] ?? randomUUID();
    args.query = values.search;
    if (values.view !== undefined) {
      args.view = values.view;
    }
    if (values['max-price'] !== undefined) {
      if (!/^\d+$/.test(values['max-price']) || !Number.isSafeInteger(Number(values['max-price']))) {
        throw new Error('Use a non-negative integer in RUB for --max-price.');
      }
      args.maxPrice = Number(values['max-price']);
    }
  } else {
    const guest = tools.find(tool => tool.name === 'guest_search');
    console.log(JSON.stringify({
      instructions: hello.instructions, tools: names, tool: guest?.name, input: guest?.inputSchema
    }, null, 2));
    return;
  }

  if (!names.includes(name)) {
    throw new Error(`${name} is unavailable. Check https://findahead.ru/en/mcp/`);
  }
  if (name === 'guest_search' && process.stderr.isTTY) {
    console.error(`Keep this UUID private. For free recovery on the same network, use --result ${args.requestId}`);
  }

  const result = await send({
    id: 3, method: 'tools/call', params: { name, arguments: args }
  });
  const payload = result.structuredContent ?? JSON.parse(result.content[0].text);
  // The JSON already includes the private action. Do not duplicate its URL on stderr.
  console.log(JSON.stringify(payload, null, 2));
  if (result.isError) {
    process.exitCode = 1;
  }
}

await main().catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});
