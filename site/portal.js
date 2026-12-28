"use strict";

const theme = document.querySelector("#tema");
const root = document.documentElement;

function readTheme() {
  try {
    const saved = localStorage.getItem("accounting-agent-theme");
    return ["light", "dark"].includes(saved) ? saved : "system";
  } catch {
    return "system";
  }
}

function applyTheme(value) {
  if (value === "system") delete root.dataset.theme;
  else root.dataset.theme = value;
}

theme.value = readTheme();
applyTheme(theme.value);
theme.addEventListener("change", () => {
  applyTheme(theme.value);
  try {
    localStorage.setItem("accounting-agent-theme", theme.value);
  } catch {
    // A preferência continua aplicada nesta página.
  }
});

const assets = [
  {
    url: "https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js",
    integrity: "sha384-CjloA8y00+1SDAUkjs099PVfnY2KmDC2BZnws9kh8D/lX1s46w6EPhpXdqMfjK6i",
  },
  {
    url: "https://cdn.jsdelivr.net/npm/markmap-view@0.18.12/dist/browser/index.js",
    integrity: "sha384-p+gyhsDIg0RmvIKRr9BBGSyJ9NDDkiFsbilRwdZd20Q8mUL2v7e8+orY4pvTV52w",
  },
];

function loadScript(asset) {
  return new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = asset.url;
    script.integrity = asset.integrity;
    script.crossOrigin = "anonymous";
    script.referrerPolicy = "no-referrer";
    script.addEventListener("load", resolve, { once: true });
    script.addEventListener("error", reject, { once: true });
    document.head.append(script);
  });
}

function mapNode(container) {
  const label = container.querySelector(":scope > summary") || container;
  const children = container.querySelector(":scope > .branches");
  return {
    content: label.innerHTML,
    children: children ? Array.from(children.children, mapNode) : [],
    payload: container.dataset.fold === "true" ? { fold: 1 } : {},
  };
}

const activate = document.querySelector("#ativar-mapa");
const status = document.querySelector("#estado-mapa");
const canvas = document.querySelector("#markmap");
activate.hidden = false;
activate.addEventListener("click", async () => {
  activate.disabled = true;
  status.textContent = "Carregando o visual Markmap.";
  try {
    for (const asset of assets) await loadScript(asset);
    const data = mapNode(document.querySelector("#mapa-fonte"));
    canvas.removeAttribute("hidden");
    const map = window.markmap.Markmap.create(canvas, {
      autoFit: true,
      duration: 0,
      fitRatio: 0.88,
      maxWidth: 210,
      spacingHorizontal: 56,
      spacingVertical: 9,
      color: () => "var(--map-branch)",
    });
    await map.setData(data);
    await map.fit();
    status.textContent = "Use os círculos para expandir ramos. A árvore abaixo também funciona com teclado.";
  } catch {
    canvas.setAttribute("hidden", "");
    status.textContent = "O visual Markmap ficou indisponível. Use a árvore expansível abaixo.";
  }
});
