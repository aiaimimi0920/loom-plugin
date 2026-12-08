"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");
const { handleWrapperRequest } = require("../mcp/stock-api/runtime/stock-api/server.js");

const request = (name, args, upstream = () => assert.fail("unexpected vendor call")) =>
  handleWrapperRequest({ jsonrpc: "2.0", id: 8, method: "tools/call", params: { name, arguments: args } }, upstream);

function row(code, { embedded = code, price = "10.26", time = "20261207153331" } = {}) {
  const fields = Array(35).fill("");
  fields[0] = "62";
  fields[1] = "name";
  fields[2] = embedded;
  fields[3] = price;
  fields[4] = "10.60";
  fields[30] = time;
  fields[33] = "10.73";
  fields[34] = "10.23";
  return `v_bj${code}="${fields.join("~")}";`;
}

test("get_stock parses GBK, uses the observed Shanghai time and matches the exact symbol", async (t) => {
  t.mock.method(globalThis, "fetch", async (url) => {
    assert.equal(url.href, "https://qt.gtimg.cn/q=bj920047");
    // GBK for 测试, intentionally not UTF-8.
    const raw = Buffer.from(row("920047").replace("name", "\xb2\xe2\xca\xd4"), "latin1");
    return new Response(raw);
  });
  const reply = await request("get_stock", { code: " bj920047 ", source: "tencent" });
  const stock = reply.result.structuredContent.response.stock;
  assert.equal(stock.code, "BJ920047");
  assert.equal(stock.name, "测试");
  assert.equal(stock.source, "tencent");
  assert.equal(stock.observedAt, "2026-12-07T07:33:31.000Z");
  assert.equal(stock.now, 10.26);
  assert.ok(stock.percent < 0);
});

test("invalid or legacy Beijing single symbols do not produce plausible quotes", async (t) => {
  const fetch = t.mock.method(globalThis, "fetch", async () => new Response([
    row("920047", { embedded: "920123" }),
    row("920047", { time: "20260230090000" }),
    row("920047", { price: "0" }),
    row("920123"),
    row("430047"),
  ].join("\n")));
  const invalid = await request("get_stock", { code: "BJ920047" });
  const legacy = await request("get_stock", { code: "BJ430047", source: "tencent" });
  assert.equal(invalid.result.isError, true);
  assert.match(legacy.result.structuredContent.response.message, /920-series/);
  assert.equal(fetch.mock.callCount(), 1);
});

test("mixed get_stocks preserves order, deduplication and missing slots", async (t) => {
  t.mock.method(globalThis, "fetch", async (url) => {
    assert.equal(url.href, "https://qt.gtimg.cn/q=bj920047,bj920123");
    return new Response(row("920123"));
  });
  const reply = await request("get_stocks", {
    codes: ["BJ920047", "SZ000001", "bj920123", "BJ920123", "BJ430047"],
    source: "tencent",
  }, async (call) => {
    assert.deepEqual(call.params.arguments, { codes: ["SZ000001"], source: "tencent" });
    return { result: { structuredContent: { response: { stocks: [{ code: "SZ000001", now: 12 }] } } } };
  });
  const { count, stocks } = reply.result.structuredContent.response;
  assert.equal(count, 4);
  assert.deepEqual(stocks.map((stock) => stock.code), ["BJ920047", "SZ000001", "BJ920123", "BJ430047"]);
  assert.deepEqual(stocks.map((stock) => stock.now), [0, 12, 10.26, 0]);
});

test("Beijing HTTP failure is visible without dropping valid quotes from other markets", async (t) => {
  t.mock.method(globalThis, "fetch", async () => new Response(null, { status: 502 }));
  const invalid = await request("get_stocks", { codes: ["BJ920047"], source: "tencent" });
  assert.match(invalid.result.structuredContent.response.message, /Tencent HTTP 502/);
  const mixed = await request("get_stocks", { codes: ["BJ920047", "SZ000001"] }, async () =>
    ({ result: { structuredContent: { response: { stocks: [{ code: "SZ000001", now: 12 }] } } } }));
  assert.equal(mixed.result.structuredContent.response.stocks[1].now, 12);
});
