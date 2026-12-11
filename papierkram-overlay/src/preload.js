const { contextBridge, ipcRenderer, webUtils } = require("electron");

const on = (ch, fn) => ipcRenderer.on(ch, (_e, d) => fn(d));

contextBridge.exposeInMainWorld("pk", {
  view: (view, h, focus) => ipcRenderer.invoke("view", { view, h, focus }),
  dragStart: (pt) => ipcRenderer.send("drag:start", pt),
  dragMove: (pt) => ipcRenderer.send("drag:move", pt),
  dragEnd: () => ipcRenderer.send("drag:end"),
  api: (p) => ipcRenderer.invoke("api", p),
  files: (fileList) => ipcRenderer.invoke("files", [...fileList].map((f) => webUtils.getPathForFile(f))),
  fillForm: (form) => ipcRenderer.invoke("form:fill", form),
  saveForm: (file, values) => ipcRenderer.invoke("form:save", { file, values }),
  reveal: (p) => ipcRenderer.invoke("reveal", p),
  openWeb: (q) => ipcRenderer.invoke("open:web", q),
  chat: (history, screen, voice) => ipcRenderer.invoke("chat", { history, screen, voice }),
  voiceStart: (lang) => ipcRenderer.invoke("voice:start", { lang }),
  voicePcm: (buf) => ipcRenderer.send("voice:pcm", buf),
  voiceEnd: () => ipcRenderer.invoke("voice:end"),
  voiceStop: () => ipcRenderer.invoke("voice:stop"),
  lookScreen: () => ipcRenderer.invoke("screen:look"),
  fillPerm: (prompt) => ipcRenderer.invoke("fill:perm", prompt),
  fillTarget: () => ipcRenderer.invoke("fill:target"),
  fillField: (request) => ipcRenderer.invoke("fill:field", request),
  fillScan: () => ipcRenderer.invoke("fill:scan"),
  fillType: (values, tab) => ipcRenderer.invoke("fill:type", { values, tab }),
  openItem: (item) => ipcRenderer.invoke("open:item", item),
  menu: () => ipcRenderer.invoke("menu"),
  on,
});
