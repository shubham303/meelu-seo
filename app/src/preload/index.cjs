const { contextBridge, ipcRenderer } = require("electron");

const bridge = {
  runTurn: (payload) => ipcRenderer.invoke("agent:turn", payload),
  onEvent: (callback) => {
    const listener = (_event, message) => callback(message);
    ipcRenderer.on("agent:event", listener);
    return () => ipcRenderer.removeListener("agent:event", listener);
  },
  crawlSite: (payload) => ipcRenderer.invoke("site:crawl", payload),
  stopCrawl: (jobId) => ipcRenderer.invoke("site:crawlStop", { jobId }),
  searchSync: (payload) => ipcRenderer.invoke("site:searchSync", payload),
  stopSearchSync: (payload) => ipcRenderer.invoke("site:searchSyncStop", payload),
  indexCheck: (payload) => ipcRenderer.invoke("site:indexCheck", payload),
  checkContent: (payload) => ipcRenderer.invoke("content:check", payload),
  inspectPageUrl: (payload) => ipcRenderer.invoke("site:inspectUrl", payload),
  gscProperties: (domain) => ipcRenderer.invoke("site:gscProperties", { domain }),
  trafficSync: (payload) => ipcRenderer.invoke("site:trafficSync", payload),
  stopTrafficSync: (payload) => ipcRenderer.invoke("site:trafficSyncStop", payload),
  gaProperties: () => ipcRenderer.invoke("site:gaProperties"),
  localSync: (payload) => ipcRenderer.invoke("site:localSync", payload),
  describeSite: (siteId) => ipcRenderer.invoke("site:describe", { siteId }),
  onSiteSummaryEvent: (callback) => {
    const listener = (_event, message) => callback(message);
    ipcRenderer.on("site-summary:event", listener);
    return () => ipcRenderer.removeListener("site-summary:event", listener);
  },
  onBillingBlocked: (callback) => {
    const listener = (_event, message) => callback(message);
    ipcRenderer.on("billing:blocked", listener);
    return () => ipcRenderer.removeListener("billing:blocked", listener);
  },
  crawlToken: (domain) => ipcRenderer.invoke("site:crawlToken", { domain }),
  onCrawlEvent: (callback) => {
    const listener = (_event, message) => callback(message);
    ipcRenderer.on("crawl:event", listener);
    return () => ipcRenderer.removeListener("crawl:event", listener);
  },
  renderSite: (payload) => ipcRenderer.invoke("site:render", payload),
  stopRender: (jobId) => ipcRenderer.invoke("site:renderStop", { jobId }),
  onRenderEvent: (callback) => {
    const listener = (_event, message) => callback(message);
    ipcRenderer.on("render:event", listener);
    return () => ipcRenderer.removeListener("render:event", listener);
  },
  abort: (turnId) => ipcRenderer.invoke("agent:abort", turnId),
  openServerSettings: () => ipcRenderer.invoke("server:open"),
  sessionUsage: () => ipcRenderer.invoke("usage:session"),
  appUpdate: () => ipcRenderer.invoke("app:update"),
  checkUpdate: () => ipcRenderer.invoke("app:checkUpdate"),
  downloadUpdate: () => ipcRenderer.invoke("app:downloadUpdate"),
  onAppUpdate: (callback) => {
    const listener = (_event, update) => callback(update);
    ipcRenderer.on("app:update-event", listener);
    return () => ipcRenderer.removeListener("app:update-event", listener);
  },
  respondPermission: (requestId, decision) =>
    ipcRenderer.invoke("agent:permission", { requestId, decision }),
  getConnectors: () => ipcRenderer.invoke("connectors:list"),
  removeConnector: (provider) => ipcRenderer.invoke("connectors:remove", provider),
  connectGsc: () => ipcRenderer.invoke("connectors:connectGsc"),
  connectGa4: () => ipcRenderer.invoke("connectors:connectGa4"),
  connectGbp: () => ipcRenderer.invoke("connectors:connectGbp"),
  getOwnKeys: () => ipcRenderer.invoke("llm:ownKeys"),
  saveOwnAnthropic: (payload) => ipcRenderer.invoke("llm:saveOwnAnthropic", payload),
  ownModels: () => ipcRenderer.invoke("llm:ownModels"),
  saveTextFile: (params) => ipcRenderer.invoke("files:saveText", params),
};

contextBridge.exposeInMainWorld("meeluAgent", bridge);
contextBridge.exposeInMainWorld("meelu", bridge);

if (process.argv.includes("--meelu-dev-annotator")) {
  contextBridge.exposeInMainWorld("meeluAnnotator", {
    capture: (payload) => ipcRenderer.invoke("annotator:capture", payload),
  });
}
