// Node.js 22+. Read saved data or estimate a search. No collection or schedule is started.
import { readFile } from 'node:fs/promises';

const [action, value, ...extra] = process.argv.slice(2);
const uuid = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i;

async function request(path, body) {
  const token = process.env.FINDAHEAD_TOKEN;
  if (!token) {
    throw new Error('Set FINDAHEAD_TOKEN in your environment first.');
  }

  const response = await fetch('https://findahead.ru/api/' + path, {
    method: body ? 'POST' : 'GET',
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: 'application/json',
      ...(body && { 'Content-Type': 'application/json' })
    },
    body: JSON.stringify(body),
    redirect: 'error',
    signal: AbortSignal.timeout(30_000)
  });
  if (!response.ok) {
    const problem = await response.json().catch(() => ({}));
    throw new Error(`HTTP ${response.status} ${problem.code ?? response.statusText}`);
  }
  return response.json();
}

async function main() {
  switch (action) {
    case 'saved': {
      const filters = new URLSearchParams({ marketId: 'avito-ru', latestOnly: 'true', pageSize: '5' });
      if (value) {
        filters.set('search', value);
      }
      return request('offers?' + filters);
    }
    case 'history': {
      if (!value || !/^\d+$/.test(value)) {
        throw new Error('Supply the Avito externalId from a saved offer.');
      }
      return request(`offers/avito-ru/${value}/history`);
    }
    case 'drops': {
      return request('monitors/events?type=PriceDecreased&pageSize=5');
    }
    case 'quote-group': {
      const search = JSON.parse(await readFile(new URL('./search.json', import.meta.url), 'utf8'));
      const result = await request('collections/quote', search);
      if (result.requestsPerSearch?.length !== 1 + search.filters.additionalSearches.length) {
        throw new Error('The server did not quote every search. Check support for filters.additionalSearches.');
      }
      return result;
    }
    case 'forecast': {
      const monitor = JSON.parse(await readFile(new URL('./monitor.json', import.meta.url), 'utf8'));
      const result = await request('monitors/forecast', monitor);
      if (result.searches?.length !== 1 + (monitor.settings.additionalSearches?.length ?? 0)) {
        throw new Error('The server did not quote every search. Check group monitoring support.');
      }
      return result;
    }
    case 'runs':
    case 'all':
    case 'changes': {
      if (!uuid.test(value)) {
        throw new Error('Supply a monitor UUID.');
      }
      const [runId, page = '1', snapshot] = action === 'changes' ? extra : [null, ...extra];
      if (!/^[1-9]\d*$/.test(page)) {
        throw new Error('Supply a positive page number.');
      }
      const filters = new URLSearchParams({ page, pageSize: '25' });
      if (action === 'runs') {
        return request('monitors/' + value + '/runs?' + filters);
      }
      filters.set('monitorId', value);
      if (action === 'all') {
        const offers = await request('offers?' + filters);
        if (offers.items.some(row => !row.matchedCollectionIds?.length)) {
          throw new Error('The server did not confirm the monitor scope.');
        }
        return offers;
      }
      if (!uuid.test(runId)) {
        throw new Error('Supply a finished check UUID from runs.');
      }
      filters.set('monitorRunId', runId);
      filters.set('changesOnly', 'true');
      if (page !== '1') {
        if (!/^\d+$/.test(snapshot)) {
          throw new Error('Supply the snapshot from page 1.');
        }
        filters.set('snapshot', snapshot);
      }
      const result = await request('monitors/events?' + filters);
      if (!result.sources || result.items.some(row => !row.reasons?.length || row.monitorRunId !== runId.toLowerCase())) {
        throw new Error('Check support for changes by monitor run.');
      }
      return result;
    }
    case 'quote': {
      if (!value) {
        throw new Error('Supply a search phrase.');
      }
      const catalog = await request('markets');
      const market = catalog.markets.find(item => item.marketId === 'avito-ru');
      if (!market) {
        throw new Error('Check Avito access in your workspace.');
      }
      return request('collections/quote', {
        marketId: market.marketId, query: value, maxItems: 50
      });
    }
    default: {
      throw new Error('Use saved [phrase], history <externalId>, drops, quote <phrase>, quote-group, forecast, runs <monitorId>, changes <monitorId> <runId> or all <monitorId>.');
    }
  }
}

await main().then(data => {
  console.log(JSON.stringify(data, null, 2));
}).catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});
