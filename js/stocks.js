(function () {
  const KEY_CUSTOM = "stock-memos";
  const KEY_ATTACHED = "stock-memos-by-name";
  const STOCKS = window.STOCKS;
  const loadCustom = () => JSON.parse(localStorage.getItem(KEY_CUSTOM) || "[]");
  const saveCustom = (memos) => localStorage.setItem(KEY_CUSTOM, JSON.stringify(memos));
  const loadAttached = () => JSON.parse(localStorage.getItem(KEY_ATTACHED) || "{}");
  const saveAttached = (map) => localStorage.setItem(KEY_ATTACHED, JSON.stringify(map));
  const state = { type: "all", kind: "all", q: "" };

  document.querySelector(".chips").addEventListener("click", (e) => {
    const btn = e.target.closest(".chip");
    if (!btn) return;
    const filter = btn.dataset.filter;
    const value = btn.dataset.value;
    if (filter === "type") {
      state.type = value;
      document.querySelectorAll('.chip[data-filter="type"]').forEach((el) => {
        el.setAttribute("aria-pressed", String(el.dataset.value === value));
      });
    } else {
      state.kind = state.kind === value ? "all" : value;
      document.querySelectorAll('.chip[data-filter="kind"]').forEach((el) => {
        el.setAttribute("aria-pressed", String(el.dataset.value === state.kind));
      });
    }
    renderBoards();
  });

  document.getElementById("q").addEventListener("input", (e) => {
    state.q = e.target.value.trim().toLowerCase();
    renderBoards();
  });

  function matches(stock) {
    if (state.type !== "all" && stock.type !== state.type) return false;
    if (state.kind !== "all" && stock.kind !== state.kind) return false;
    if (!state.q) return true;
    return [stock.name, stock.ticker, stock.note, stock.market, stock.kind, stock.theme]
      .join(" ").toLowerCase().includes(state.q);
  }

  function stockCard(stock) {
    const attached = loadAttached()[stock.name] || "";
    const card = document.createElement("article");
    card.className = "card";
    const top = document.createElement("div");
    top.className = "card-top";
    const left = document.createElement("div");
    const h3 = document.createElement("h3");
    h3.textContent = stock.name;
    const meta = document.createElement("p");
    meta.className = "meta";
    meta.textContent = [stock.ticker, stock.market, stock.kind, stock.theme].filter(Boolean).join(" · ");
    left.append(h3, meta);
    const tag = document.createElement("span");
    tag.className = "tag " + stock.type;
    tag.textContent = stock.type;
    top.append(left, tag);
    const note = document.createElement("p");
    note.className = "note";
    note.textContent = stock.note;
    const mine = document.createElement("div");
    mine.className = "mine";
    const preview = document.createElement("p");
    if (attached) preview.textContent = attached;
    else preview.style.display = "none";
    const actions = document.createElement("div");
    actions.className = "row-actions";
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.textContent = attached ? "내 메모 수정" : "내 메모 적기";
    actions.append(toggle);
    const editor = document.createElement("div");
    editor.hidden = true;
    const ta = document.createElement("textarea");
    ta.rows = 3;
    ta.value = attached;
    ta.placeholder = "이 종목에 대한 메모. 이 브라우저에만 저장됩니다.";
    const saveRow = document.createElement("div");
    saveRow.className = "row-actions";
    const saveBtn = document.createElement("button");
    saveBtn.type = "button";
    saveBtn.className = "primary";
    saveBtn.textContent = "저장";
    saveRow.append(saveBtn);
    editor.append(ta, saveRow);
    toggle.addEventListener("click", () => {
      editor.hidden = !editor.hidden;
      if (!editor.hidden) ta.focus();
    });
    saveBtn.addEventListener("click", () => {
      const map = loadAttached();
      const value = ta.value.trim();
      if (value) map[stock.name] = value;
      else delete map[stock.name];
      saveAttached(map);
      renderBoards();
    });
    mine.append(preview, actions, editor);
    card.append(top, note, mine);
    return card;
  }

  function renderBoards() {
    const root = document.getElementById("boards");
    root.innerHTML = "";
    const filtered = STOCKS.filter(matches);
    const groups = [
      { title: "보유 주식", items: filtered.filter((s) => s.type === "보유" && s.kind === "주식") },
      { title: "보유 ETF", items: filtered.filter((s) => s.type === "보유" && s.kind === "ETF") },
      { title: "후보·관심", items: filtered.filter((s) => s.type !== "보유") }
    ].filter((g) => g.items.length);
    if (!groups.length) {
      const empty = document.createElement("p");
      empty.className = "empty";
      empty.textContent = "해당하는 종목이 없습니다.";
      root.append(empty);
      return;
    }
    groups.forEach((group) => {
      const sec = document.createElement("section");
      const h2 = document.createElement("h2");
      h2.append(document.createTextNode(group.title + " "));
      const count = document.createElement("span");
      count.textContent = group.items.length + "개";
      h2.append(count);
      const list = document.createElement("div");
      list.className = "list";
      group.items.forEach((s) => list.append(stockCard(s)));
      sec.append(h2, list);
      root.append(sec);
    });
  }

  function renderCustom() {
    const list = document.getElementById("list");
    list.innerHTML = "";
    const memos = loadCustom();
    if (!memos.length) {
      const empty = document.createElement("p");
      empty.className = "empty";
      empty.textContent = "아직 직접 추가한 메모가 없습니다.";
      list.append(empty);
      return;
    }
    memos.forEach((m, i) => {
      const div = document.createElement("article");
      div.className = "card";
      const top = document.createElement("div");
      top.className = "card-top";
      const h3 = document.createElement("h3");
      h3.textContent = m.name;
      top.append(h3);
      const p = document.createElement("p");
      p.className = "note";
      p.textContent = m.note;
      const small = document.createElement("p");
      small.className = "meta";
      small.textContent = m.date || "";
      const actions = document.createElement("div");
      actions.className = "row-actions";
      const del = document.createElement("button");
      del.type = "button";
      del.className = "danger";
      del.textContent = "삭제";
      del.addEventListener("click", () => {
        const next = loadCustom();
        next.splice(i, 1);
        saveCustom(next);
        renderCustom();
      });
      actions.append(del);
      div.append(top, p, small, actions);
      list.append(div);
    });
  }

  document.getElementById("form").addEventListener("submit", (e) => {
    e.preventDefault();
    const memos = loadCustom();
    memos.unshift({
      name: document.getElementById("name").value.trim(),
      note: document.getElementById("note").value.trim(),
      date: new Date().toLocaleDateString("ko-KR")
    });
    saveCustom(memos);
    e.target.reset();
    renderCustom();
  });

  renderBoards();
  renderCustom();
})();
