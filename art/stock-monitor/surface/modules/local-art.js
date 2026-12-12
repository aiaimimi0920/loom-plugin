// Signed Otter operation adapter. The legacy Surface retains its emit channel.
let localArt = false;
let localCall = null;
let symbolDraft = null;

const localSnapshot = (snapshot) => ({
    ...snapshot,
    authoritativeState: { code: "SZ000034", period: "minute", intervalSeconds: DEFAULT_INTERVAL_SECONDS }
});

const applyLocalState = (patch, viewId = snapshotValue.viewId) => render({
    ...snapshotValue,
    revision: Math.max(0, revisionOf(snapshotValue)) + 1,
    viewId,
    authoritativeState: { ...stateOf(snapshotValue), ...patch }
});

const selectLocalView = (value) => {
    if (VIEW_IDS.includes(value)) applyLocalState({}, value);
};

const syncLocalPanels = (view) => {
    if (refs.shell.dataset.view === view) return;
    const watchlist = view === "favorites-summary";
    const parents = [
        [refs.shell, refs.controls, !watchlist],
        [refs.shell, refs.quoteBoard, !watchlist],
        [refs.quoteBoard, refs.chartWrap, !watchlist && view !== "trade-price"],
        [refs.shell, refs.metrics, view === "full"],
        [refs.shell, refs.book, view === "trade-price"],
        [refs.shell, refs.historyBoard, view === "chart-table"],
        [refs.shell, refs.favoritesBoard, watchlist]
    ];
    for (const [parent, node, shown] of parents) {
        if (shown) parent.appendChild(node);
        else if (node.parentNode === parent) parent.removeChild(node);
    }
    refs.shell.appendChild(refs.footer);
};

const serviceState = (state) => {
    const result = {};
    for (const key of ["code", "period", "intervalSeconds", "quote", "marketStatus", "lastTradingDate", "orderBook", "liveTape", "favoriteQuotes"]) {
        if (Object.hasOwn(state, key)) result[key] = state[key];
    }
    // The cached last candle is sufficient for quote metrics and the closed
    // price. The rest of the curve stays local and is not sent on every tick.
    result.history = historyOf(state).slice(-1);
    return result;
};

const executeLocalAction = async (action, payload, call) => {
    try {
        const state = stateOf(snapshotValue);
        const context = serviceState(state);
        let transportAction = action;
        if (action === "stock_period_commit" && !quoteOf(state).price) {
            transportAction = "stock_refresh";
            context.period = payload.value;
        }
        if (action === TICK_ACTION || transportAction === "stock_refresh") {
            // Refresh operates on the committed symbol, never the input's
            // unsaved draft. The runtime validates against authoritative code.
            payload = { code: context.code };
        }
        const reply = await NeuroSurface.service(
            "art-action:" + transportAction, { payload, state: context }, hostBudgetOf(transportAction)
        );
        if (localCall !== call || suspended || disposed) return;
        if (!Array.isArray(reply?.statePatches) || reply.statePatches.length === 0) {
            throw new Error("Stock service did not return a presentation update");
        }
        const patch = Object.assign({}, ...Array.from(reply.statePatches));
        // The native wire decoder gives collections a null prototype. Only
        // restore the arrays the browser renderer iterates; rows are records.
        for (const key of ["history", "favoriteQuotes"]) {
            if (Array.isArray(patch[key])) patch[key] = Array.from(patch[key]);
        }
        if (patch.orderBook) {
            patch.orderBook = { ...patch.orderBook, bids: Array.from(patch.orderBook.bids ?? []),
                asks: Array.from(patch.orderBook.asks ?? []) };
        }
        if (patch.status !== "ready") {
            // Preserve the last successful symbol and chart together.
            throw new Error(text(patch.error, "Stock service did not return a valid quote"));
        }
        if (patch.code === state.code && patch.period === state.period && patch.historyWarning &&
            (!patch.history || patch.history.length <= 1)) {
            delete patch.history;
        }
        if (action === "stock_symbol_commit" || !symbolDraft) symbolDraft = null;
        applyLocalState({
            ...patch, intervalSeconds: stateOf(snapshotValue).intervalSeconds,
            lastRequestId: call.id, lastActionId: action
        });
        const quote = reply.outputs?.quote;
        if (quote && action !== TICK_ACTION) {
            // The workspace result is self-contained, not a reference into a
            // Loom Surface that does not exist on this execution path.
            const current = stateOf(snapshotValue);
            const history = historyOf(current);
            NeuroSurface.commitResult({ quote: { kind: "value", value: {
                ...quote, history: { ...quote.history, rowCount: history.length, rows: history.slice(-8) },
                orderBook: current.orderBook ?? null, liveTape: current.liveTape ?? null,
                favoriteQuotes: favoriteQuotesOf(current)
            } } });
        }
    } catch (error) {
        if (localCall === call && !suspended && !disposed) {
            applyLocalState({ error: text(error?.message, "Stock refresh failed"), lastRequestId: call.id, lastActionId: action });
        }
    } finally {
        if (localCall === call) localCall = null;
    }
};

const emitLocalAction = (action, payload) => {
    if (action === INTERVAL_COMMIT_ACTION) {
        applyLocalState({ intervalSeconds: payload.value });
        return true;
    }
    if (localCall) return false;
    const call = { id: action + "#" + ++requestCounter };
    localCall = call;
    if (action === TICK_ACTION) {
        tickPending = true;
        tickPendingRevision = revisionOf(snapshotValue);
        tickRequestId = call.id;
    } else {
        pending = true;
        pendingRevision = revisionOf(snapshotValue);
        pendingAction = action;
        pendingPeriod = action === "stock_period_commit" ? payload.value : null;
        pendingRequestId = call.id;
    }
    // The host publishes the next frame only after this service settles and
    // owns the in-flight status. Do not reconcile the same frame twice.
    void executeLocalAction(action, payload, call);
    return true;
};
