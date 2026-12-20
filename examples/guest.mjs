// Node.js 22+. This example targets FindAhead's stateless Streamable HTTP endpoint.
import { randomUUID } from 'node:crypto';
import { parseArgs } from 'node:util';

const { values } = parseArgs({
  options: {
    search: { type: 'string' },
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
        throw new Error(reply.error.message);
      }
      return reply.result;
    }
  }
  throw new Error('Missing MCP reply.');
}

async function main() {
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
  const guest = tools.find(tool => tool.name === 'guest_search');
  if (!guest) {
    throw new Error('Guest search is unavailable. Check https://findahead.ru/en/mcp/');
  }

  if (values.search === undefined) {
    console.log(JSON.stringify({ instructions: hello.instructions, tool: guest.name, input: guest.inputSchema }, null, 2));
    return;
  }

  const requestId = values['request-id'] ?? randomUUID();
  const args = { requestId, query: values.search };
  if (values['max-price'] !== undefined) {
    if (!/^\d+$/.test(values['max-price']) || !Number.isSafeInteger(Number(values['max-price']))) {
      throw new Error('Use a non-negative integer in RUB for --max-price.');
    }
    args.maxPrice = Number(values['max-price']);
  }

  console.error(`For a network retry, keep the same arguments and use --request-id ${requestId}`);
  const result = await send({
    id: 3, method: 'tools/call', params: { name: guest.name, arguments: args }
  });
  const payload = result.structuredContent ?? JSON.parse(result.content[0].text);
  console.log(JSON.stringify(payload, null, 2));
  if (result.content[1]?.text) {
    console.error(result.content[1].text);
  }
  if (result.isError) {
    process.exitCode = 1;
  }
}

main().catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});
