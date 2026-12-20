// Node.js 22+. Read saved data or estimate a search. No collection or schedule is started.
const [action, value] = process.argv.slice(2);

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
    case 'quote': {
      if (!value) {
        throw new Error('Supply a search phrase.');
      }
      const catalog = await request('markets');
      const market = catalog.markets.find(item => item.marketId === 'avito-ru');
      const source = market?.providers.find(item => item.enabled && item.provider === market.defaultProvider);
      if (!source) {
        throw new Error('Check Avito access in your workspace.');
      }
      return request('collections/quote', {
        marketId: market.marketId, provider: source.provider, query: value, maxItems: 50
      });
    }
    default: {
      throw new Error('Use saved [phrase], history <externalId>, drops or quote <phrase>.');
    }
  }
}

main().then(data => {
  console.log(JSON.stringify(data, null, 2));
}).catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});
