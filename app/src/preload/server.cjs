const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("meeluServer", {
  current: () => ipcRenderer.invoke("server:current"),
  use: (url) => ipcRenderer.invoke("server:use", { url }),
  reset: () => ipcRenderer.invoke("server:reset"),
});
