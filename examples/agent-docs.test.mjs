import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import {runInNewContext} from 'node:vm';

for (const name of ['README.md', 'README.en.md']) {
  const document = await readFile(new URL('../' + name, import.meta.url), 'utf8');
  const scripts = [...document.matchAll(/\x60{3}js\r?\n([\s\S]*?)\x60{3}/g)].map(match => match[1]);

  test(name + ' checks the link without quoting or starting a search', async () => {
    // Arrange
    const calls = [];
    const budget = {remainingRequests: 10, limits: {allowSearch: true}};
    const window = {findAhead: {
      async start() {
        calls.push('start');
        return budget;
      },
      async call(action) {
        calls.push(action);
      }
    }};

    // Act
    const result = await runInNewContext('(async () => {\n' + scripts[0] + '\nreturn budget;\n})()', {window});

    // Assert
    assert.deepEqual(calls, ['start']);
    assert.equal(result, budget);
  });

  test(name + ' builds approval from the actual quote, including a zero-cost cache hit', () => {
    // Arrange
    const quotes = [
      {quoteId: 'paid', maxRequests: 3, remainingBefore: 12, remainingAfter: 9},
      {quoteId: 'cached', maxRequests: 0, remainingBefore: 5, remainingAfter: 5}
    ];

    // Act
    const approvals = quotes.map(quote => runInNewContext(scripts[1] + '\nJSON.stringify(approval)', {quote}));

    // Assert
    assert.deepEqual(approvals.map(item => JSON.parse(item)), [
      {quoteId: 'paid', approvedRequests: 3, remainingAfter: 9},
      {quoteId: 'cached', approvedRequests: 0, remainingAfter: 5}
    ]);
  });
}
