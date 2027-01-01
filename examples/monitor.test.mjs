import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { Readable } from 'node:stream';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';

const monitorId = randomUUID();
const runId = randomUUID();

async function runExample(t, file, args, replies, stdin = []) {
  const calls = [];
  const output = [];
  const errors = [];
  const { argv, exitCode, env } = process;
  const stream = Readable.from([JSON.stringify(stdin)]);
  t.mock.getter(process, 'stdin', () => stream);
  t.mock.method(console, 'log', text => output.push(text));
  t.mock.method(console, 'error', text => errors.push(text));
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    calls.push({ url: new URL(url), ...options });
    const data = replies.shift();
    return data === null ? new Response(null, { status: 202 }) : Response.json(data);
  });

  try {
    process.env = { FINDAHEAD_TOKEN: 'test' };
    process.argv = ['node', file, ...args];
    process.exitCode = 0;
    await import('./' + file + '?case=' + randomUUID());
    return { calls, output, errors, status: process.exitCode };
  } finally {
    process.argv = argv;
    process.exitCode = exitCode;
    process.env = env;
    t.mock.restoreAll();
  }
}

test('the guest command sends only selected preview IDs and preserves the private draft', async t => {
  // Arrange
  const ids = [randomUUID(), randomUUID(), randomUUID()];
  const links = ids.map(id => 'https://findahead.ru/en/?utm_source=chat#search?q=ssd&guest=' + randomUUID() + '&preview=' + id);
  const draft = { monitorUrl: 'https://findahead.ru/en/dashboard#monitors/new?guest=1&previews=example' };
  const tool = { name: 'prepare_monitor', inputSchema: { properties: { previewIds: { type: 'array' } } } };
  const replies = [
    { id: 1, result: { protocolVersion: '2025-06-18' } }, null,
    { id: 2, result: { tools: [tool] } }, { id: 3, result: { structuredContent: draft } }
  ];

  // Act
  const result = await runExample(t, 'guest.mjs',
    ['--prepare-monitor', '--interval-minutes', '1440', '--target-max-price', '11000'], replies, [links[0], links[2]]);

  // Assert
  assert.deepEqual(result.errors, []);
  assert.equal(result.calls.length, 4);
  for (const call of result.calls) {
    assert.equal(call.url.href, 'https://findahead.ru/mcp');
    assert.equal(call.headers.Authorization, undefined);
    assert.equal(call.redirect, 'error');
  }
  assert.deepEqual(JSON.parse(result.calls.at(-1).body).params, {
    name: 'prepare_monitor', arguments: { previewIds: [ids[0], ids[2]], intervalMinutes: 1440, targetMaxPrice: 11000 }
  });
  assert.deepEqual(JSON.parse(result.output[0]), draft);
});

test('bad links stop before MCP without printing the input', async t => {
  // Arrange
  const privateLink = 'https://findahead.ru.example/#search?preview=' + randomUUID();

  // Act
  const result = await runExample(t, 'guest.mjs', ['--prepare-monitor'], [], [privateLink]);

  // Assert
  assert.equal(result.calls.length, 0);
  assert.equal(result.status, 1);
  assert.deepEqual(result.output, []);
  assert.ok(!result.errors.join('').includes(privateLink));
});

test('quote-group only estimates and refuses a response from a server without group support', async t => {
  // Arrange
  const group = JSON.parse(await readFile(new URL('./search.json', import.meta.url), 'utf8'));
  const quote = { maxRequests: 3, requestsPerSearch: [1, 2] };

  // Act
  const old = await runExample(t, 'workspace.mjs', ['quote-group'], [{ maxRequests: 1 }]);
  const result = await runExample(t, 'workspace.mjs', ['quote-group'], [quote]);

  // Assert
  assert.match(old.errors[0], /quote every search/);
  assert.equal(result.calls.length, 1);
  assert.equal(result.calls[0].url.pathname, '/api/collections/quote');
  assert.deepEqual(JSON.parse(result.calls[0].body), group);
  assert.deepEqual(JSON.parse(result.output[0]), quote);
});

test('forecast sends the example unchanged and refuses an estimate for just the first search', async t => {
  // Arrange
  const supplied = JSON.parse(await readFile(new URL('./monitor.json', import.meta.url), 'utf8'));

  // Act
  const result = await runExample(t, 'workspace.mjs', ['forecast'], [{ unitsPerRun: 1 }]);

  // Assert
  assert.equal(result.calls.length, 1);
  assert.equal(result.calls[0].url.pathname, '/api/monitors/forecast');
  assert.equal(result.calls[0].method, 'POST');
  assert.deepEqual(JSON.parse(result.calls[0].body), supplied);
  assert.equal(result.status, 1);
  assert.deepEqual(result.output, []);
  assert.match(result.errors[0], /quote every search/);
});

test('read a finished check with a stable snapshot and get the complete monitor catalog separately', async t => {
  // Arrange
  const changes = { sources: [], items: [{ monitorRunId: runId, reasons: ['PriceDecreased', 'TargetReached'] }] };
  const offers = { items: [{ matchedCollectionIds: [randomUUID()] }] };

  // Act
  const history = await runExample(t, 'workspace.mjs', ['runs', monitorId], [{ items: [] }]);
  const events = await runExample(t, 'workspace.mjs', ['changes', monitorId, runId, '2', '45'], [changes]);
  const catalog = await runExample(t, 'workspace.mjs', ['all', monitorId], [offers]);

  // Assert
  for (const result of [history, events, catalog]) {
    assert.equal(result.status, 0);
    assert.equal(result.calls.length, 1);
    assert.equal(result.calls[0].method, 'GET');
    assert.equal(result.calls[0].headers.Authorization, 'Bearer test');
    assert.equal(result.calls[0].redirect, 'error');
  }
  assert.equal(history.calls[0].url.pathname, '/api/monitors/' + monitorId + '/runs');
  assert.deepEqual(Object.fromEntries(events.calls[0].url.searchParams), {
    monitorId, monitorRunId: runId, changesOnly: 'true', page: '2', pageSize: '25', snapshot: '45'
  });
  assert.deepEqual(JSON.parse(events.output[0]), changes);
  assert.equal(catalog.calls[0].url.pathname, '/api/offers');
  assert.deepEqual(Object.fromEntries(catalog.calls[0].url.searchParams), { monitorId, page: '1', pageSize: '25' });
});

test('unscoped replies are never presented as results of one monitor', async t => {
  // Arrange
  const legacy = { items: [{ title: 'Unrelated listing' }] };

  // Act
  const result = await runExample(t, 'workspace.mjs', ['all', monitorId], [legacy]);

  // Assert
  assert.equal(result.status, 1);
  assert.deepEqual(result.output, []);
});

test('n8n reads a single check and keeps combined reasons, both searches and paging', async () => {
  // Arrange
  const workflow = JSON.parse(await readFile(new URL('../n8n/monitor-changes.json', import.meta.url), 'utf8'));
  const [, http, code] = workflow.nodes;
  const filters = Object.fromEntries(http.parameters.queryParameters.parameters.map(p => [p.name, p.value]));
  const event = {
    id: 'one', monitorId, monitorRunId: runId, matchedCollectionIds: ['a', 'b'],
    priceDelta: -1600, reasons: ['PriceDecreased', 'TargetReached'], isPartial: true
  };
  const page = {
    sources: [{ id: 'b', query: 'Exos', filters: { maxPrice: 15000 } }, { id: 'a', query: 'HDD' }],
    snapshot: 7, page: 1, hasMore: true, totalCount: 51, items: [event]
  };
  const run = () => runInNewContext('(() => {\n' + code.parameters.jsCode + '\n})()', {
    $input: { first: () => ({ json: page }) }
  })[0].json;

  // Act
  const output = run();
  page.items = [];
  page.hasMore = false;
  const empty = run();

  // Assert
  assert.equal(workflow.active, false);
  assert.equal(workflow.nodes[0].type, 'n8n-nodes-base.manualTrigger');
  assert.equal(http.parameters.url, 'https://findahead.ru/api/monitors/events');
  assert.equal(http.parameters.method ?? 'GET', 'GET');
  assert.equal(http.parameters.options.redirect.redirect.followRedirects, false);
  assert.equal(http.credentials, undefined);
  assert.equal(filters.changesOnly, 'true');
  assert.ok(filters.monitorId && filters.monitorRunId);
  assert.equal(output.changes.length, 1);
  assert.equal(output.changes[0].searches[0].query, 'HDD');
  assert.equal(output.changes[0].searches[1].filters.maxPrice, 15000);
  assert.deepEqual(output.changes[0].reasons, event.reasons);
  assert.equal(output.changes[0].priceDelta, -1600);
  assert.equal(output.changes[0].isPartial, true);
  assert.equal(output.snapshot, 7);
  assert.equal(output.nextPage, 2);
  assert.equal(empty.changes.length, 0);
  assert.equal(empty.nextPage, null);
});

for (const name of ['README.md', 'README.en.md']) {
  test(name + ' matches the runnable forecast and keeps guest IDs separate', async () => {
    // Arrange
    const doc = await readFile(new URL('../' + name, import.meta.url), 'utf8');
    const sample = JSON.parse(await readFile(new URL('./monitor.json', import.meta.url), 'utf8'));

    // Act
    const examples = [...doc.matchAll(/\x60{3}json\r?\n([\s\S]*?)\x60{3}/g)].map(match => JSON.parse(match[1]));
    const forecast = examples.find(body => body.settings?.additionalSearches);
    const draft = examples.find(body => body.previewIds);

    // Assert
    assert.deepEqual(forecast, sample);
    assert.deepEqual(draft, { previewIds: ['<preview-1>', '<preview-3>'], intervalMinutes: 1440, targetMaxPrice: 11000 });
    assert.ok(doc.includes('get_agent_budget.executed') && doc.includes('ValidationFailed'));
  });
}
