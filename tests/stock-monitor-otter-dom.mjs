// Compatibility preflight against Otter's actual DOM/bridge JS; this does not
// replace running QuickJS or the desktop/native geometry and event pipeline.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const root = path.dirname(fileURLToPath(import.meta.url));
const art = path.resolve(root, "../art/stock-monitor");
const host = path.resolve(process.argv[2] ?? path.join(root, "../../Otter"), "native/src");
const read = (dir, name) => fs.readFileSync(path.join(dir, name), "utf8");
const engine = read(host, "surface_javascript_engine.rs").split("const BOOTSTRAP: &str = concat!(")[1].split("\n);")[0];
const [bootstrap, ...factories] = [...engine.matchAll(/include_str!\("([^"]+\.js)"\)/g)].map(([, file]) => read(host, file));
assert.ok(factories.length >= 20, "expected the Otter JS bootstrap and native DOM factories");

const entry = "surface/main.js";
const { sourceFiles } = JSON.parse(read(art, entry + ".sources.json"));
const source = '(() => {\n"use strict";\n' + [...sourceFiles, entry].map(file => read(art, file) + "\n;\n").join("") + "\n})();\n";
const context = vm.createContext({});
const bridge = vm.runInContext(`(${bootstrap})(${factories.join(",")})`, context);
let now = 0;
bridge.bindAnimationClock(() => now);
bridge.bindGeometry(() => "[0,0,640,180,640,180,0,0,0,0,0,0]");
const canvasFrames = [];
bridge.bindCanvas(encoded => { canvasFrames.push(JSON.parse(encoded)); return true; });
bridge.bindUtf8Length(value => Buffer.byteLength(value));
vm.runInContext(source, context);

const snapshot = { revision: 1, scene: {}, state: { inputs: {} } };
bridge.beginGeometry("1");
bridge.beginCanvas();
await bridge.apply(JSON.stringify({ type: "mount", snapshot, resources: {} }));
const collect = () => JSON.parse(bridge.collect());
const nodes = (node) => [node, ...(node.children ?? []).flatMap(nodes)];
const labels = () => nodes(collect().scene).map(node => node.props.text).filter(Boolean);
assert.equal(collect().timerDelayMs, 80);
bridge.endServices();

const rows = Array.from({ length: 300 }, (_, i) => ({
    date: new Date(Date.UTC(2025, 0, 1 + i)).toISOString(),
    open: 41, close: 41 + i % 3, high: 45, low: 39, volume: 250
}));
const mockReply = (code, period) => ({
    statePatches: [{ code, period, status: "ready", marketStatus: "closed",
        quote: { name: "Circuit fixture", price: 42, code }, history: rows,
        orderBook: { bids: [{ price: 41, volume: 50 }], asks: [{ price: 43, volume: 50 }], levels: 1 },
        favoriteQuotes: [{ code, name: "Watchlist fixture", price: 42 }] }],
    outputs: { quote: { code, price: 42, history: { period } } }
});
const answer = (action, expected, reply) => {
    const request = JSON.parse(bridge.nextService());
    assert.equal(request.service, "art-action:" + action);
    expected(request.input);
    bridge.settleService(JSON.stringify({ id: request.id, result: { status: "succeeded", output: reply } }));
};
now = 80;
await bridge.apply('{"type":"timerTick"}');
assert.equal(bridge.timerStep(), true);
answer("stock_refresh", ({ state }) => assert.equal(state.code, "SZ000034"), mockReply("SZ000034", "minute"));
await Promise.resolve();
assert.equal(bridge.timerStep(), false);
assert.ok(labels().includes("Circuit fixture"), labels().slice(-5).join(" | "));
assert.match(JSON.stringify(collect().result), /"price":42/);
assert.ok(canvasFrames.at(-1).commands.length > 40, "should draw chart data, not just an empty grid");
bridge.endServices();

const click = async (label, complete) => {
    const target = nodes(collect().scene).find(node => node.props.label === label)?.id;
    assert.ok(target, `missing ${label} button`);
    bridge.beginGeometry("1");
    bridge.beginCanvas();
    const applied = bridge.apply(JSON.stringify({ type: "click", target }));
    for (let i = 0; i < 10; i++) await Promise.resolve();
    complete?.();
    await applied;
    await Promise.resolve();
    const output = collect();
    bridge.endServices();
    return output;
};
const day = await click("1D", () => answer("stock_period_commit", ({state, payload}) => {
    assert.equal(state.history.length, 1);
    assert.equal(state.quote.price, 42);
    assert.equal(payload.value, "day");
}, mockReply("SZ000034", "day")));
assert.match(JSON.stringify(day.result).slice(0, 300), /"period":"day"/);
await click("Chart");
assert.ok(labels().some(text => text.includes("Last 4 rows")));
await click("Watchlist");
assert.ok(labels().includes("Watchlist fixture"));
console.log("Stock Monitor Otter DOM preflight passed: initial quote, canvas, period, watchlist, and formal result");
