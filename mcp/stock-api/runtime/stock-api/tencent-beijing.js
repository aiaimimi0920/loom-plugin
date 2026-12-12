"use strict";

// Extend the pinned provider's missing Beijing symbol mapping, not its other markets.
const { requireString } = require("./helpers.js");
const { quoteNumber } = require("./parsers.js");
const { fetchTencentQuoteText } = require("./transport.js");
const { createMissingStock } = require("../vendor/stock-api/dist/stocks/shared/provider.js");

const isBeijing = (code) => typeof code === "string" && /^BJ\d{6}$/i.test(code.trim());
const isCurrentBeijing = (code) => /^BJ920\d{3}$/.test(code);
const MAX_QUOTE_CODES = 100;

function handlesBeijingQuote(name, args) {
  if (![undefined, "tencent", "auto"].includes(args.source)) return false;
  return name === "get_stock"
    ? isBeijing(args.code)
    : name === "get_stocks" && Array.isArray(args.codes) && args.codes.some(isBeijing);
}

function observedAt(value) {
  const parts = /^(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})$/.exec(value);
  if (!parts) return null;
  const [, year, month, day, hour, minute, second] = parts;
  const civil = `${year}-${month}-${day}T${hour}:${minute}:${second}`;
  const utc = Date.parse(`${civil}Z`);
  // Date.parse can roll invalid days into the next month.
  if (!Number.isFinite(utc) || new Date(utc).toISOString().slice(0, 19) !== civil) return null;
  return new Date(utc - 8 * 60 * 60 * 1000).toISOString();
}

function positivePrice(field) {
  const value = quoteNumber(field);
  return value !== null && value > 0 ? value : null;
}

function parseBeijingRows(body, codes) {
  const expected = new Set(codes);
  const stocks = new Map();
  for (const statement of body.split(/[;\r\n]+/)) {
    const match = /^v_bj(920\d{3})="([^"\r\n]*)"$/.exec(statement.trim());
    if (!match) continue;
    const code = `BJ${match[1]}`;
    if (!expected.has(code)) continue;
    const fields = match[2].split("~");
    const now = positivePrice(fields[3]);
    const time = observedAt(fields[30]);
    const name = fields[1]?.trim();
    if (fields[2] !== match[1] || !name || name === "---" || now === null || time === null) continue;
    const yesterday = positivePrice(fields[4]);
    stocks.set(code, {
      code,
      name,
      now,
      yesterday,
      low: positivePrice(fields[34]),
      high: positivePrice(fields[33]),
      percent: yesterday === null ? null : now / yesterday - 1,
      observedAt: time,
      source: "tencent",
    });
  }
  return stocks;
}

async function fetchBeijing(codes) {
  if (codes.length === 0) return new Map();
  const symbols = codes.map((code) => code.toLowerCase()).join(",");
  const body = await fetchTencentQuoteText(new URL(`https://qt.gtimg.cn/q=${symbols}`));
  return parseBeijingRows(body, codes);
}

async function fetchOtherMarkets(request, codes, upstreamHandle) {
  if (codes.length === 0) return [];
  const reply = await upstreamHandle({
    ...request,
    params: { ...request.params, arguments: { ...request.params.arguments, codes } },
  });
  const data = reply?.result?.structuredContent?.response?.stocks;
  if (reply?.error || reply?.result?.isError || !Array.isArray(data)) {
    throw new Error("Stock quote provider did not return a batch");
  }
  return data;
}

async function executeBeijingQuote(request, name, args, upstreamHandle) {
  const source = args.source ?? "auto";
  if (name === "get_stock") {
    const code = requireString(args.code, "code").toUpperCase();
    if (!isCurrentBeijing(code)) throw new Error("Use the current Beijing Exchange 920-series symbol");
    const stock = (await fetchBeijing([code])).get(code);
    if (!stock) throw new Error(`Tencent did not return a valid quote for ${code}`);
    return { input: { code, source }, response: { stock } };
  }

  if (args.codes.length > MAX_QUOTE_CODES) throw new Error(`Expected at most ${MAX_QUOTE_CODES} codes`);
  const codes = [...new Set(args.codes.map((code) => requireString(code, "codes").toUpperCase()))];
  const [beijing, other] = await Promise.allSettled([
    fetchBeijing(codes.filter(isCurrentBeijing)),
    fetchOtherMarkets(request, codes.filter((code) => !isBeijing(code)), upstreamHandle),
  ]);
  if (beijing.status === "rejected" && !(other.value?.length > 0)) throw beijing.reason;
  if (other.status === "rejected" && !beijing.value?.size) throw other.reason;
  const byCode = beijing.value ?? new Map();
  for (const stock of other.value ?? []) {
    if (typeof stock?.code === "string" && !isBeijing(stock.code)) byCode.set(stock.code.toUpperCase(), stock);
  }
  // Match the upstream batch contract: missing slots are marked, never deleted or reordered.
  const stocks = codes.map((code) => byCode.get(code) ?? createMissingStock(code));
  return { input: { codes, source }, response: { count: stocks.length, stocks } };
}

module.exports = Object.freeze({ handlesBeijingQuote, executeBeijingQuote });
