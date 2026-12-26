"use strict";

const byId = id => document.getElementById(id);
const buttons = [...document.querySelectorAll("button[data-example]")];

function clauseRow(text) {
  const item = document.createElement("li");
  item.textContent = text;
  return item;
}

function toolRow(tool) {
  const item = document.createElement("li");
  const title = document.createElement("strong");
  const description = document.createElement("span");
  title.textContent = tool.definition.name;
  description.textContent = tool.definition.description;
  item.append(title, description);
  return item;
}

function showExample(key) {
  const example = examples[key];
  byId("input").textContent = example.request;
  byId("clauses").replaceChildren(...example.clauses.map(clauseRow));
  byId("top-tools").replaceChildren(...example.tools.slice(0, 3).map(toolRow));
  byId("more-tools").replaceChildren(...example.tools.slice(3).map(toolRow));
  byId("more").open = false;
  byId("more-label").textContent = `Show all ${example.tools.length} tools`;
  for (const button of buttons) {
    button.setAttribute("aria-pressed", String(button.dataset.example === key));
  }
}

for (const button of buttons) {
  button.addEventListener("click", () => showExample(button.dataset.example));
}
showExample("issues");
