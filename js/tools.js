(function () {
  const fmt = (n) => Number(n).toLocaleString("ko-KR", { maximumFractionDigits: 0 });
  const pct = (n) => (n * 100).toLocaleString("ko-KR", { maximumFractionDigits: 2 }) + "%";

  document.getElementById("compound-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const start = Number(document.getElementById("start").value) || 0;
    const monthly = Number(document.getElementById("monthly").value) || 0;
    const rate = Number(document.getElementById("rate").value) || 0;
    const years = Number(document.getElementById("years").value) || 0;
    const months = Math.round(years * 12);
    const r = rate / 100 / 12;
    let value = start;
    for (let i = 0; i < months; i++) {
      value = value * (1 + r) + monthly;
    }
    const principal = start + monthly * months;
    const gain = value - principal;
    const box = document.getElementById("compound-result");
    box.hidden = false;
    box.innerHTML = "";
    const strong = document.createElement("strong");
    strong.textContent = fmt(value);
    const p = document.createElement("p");
    p.className = "meta";
    p.textContent = "넣은 돈 " + fmt(principal) + " · 늘어난 금액 " + fmt(gain);
    const note = document.createElement("p");
    note.className = "meta";
    note.textContent = "예상치이며, 수수료·세금·실제 수익률은 반영하지 않습니다. 숫자는 저장되지 않습니다.";
    box.append(strong, p, note);
  });

  document.getElementById("return-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const buy = Number(document.getElementById("buy").value);
    const now = Number(document.getElementById("now").value);
    const box = document.getElementById("return-result");
    box.hidden = false;
    box.innerHTML = "";
    if (!buy || buy <= 0 || !Number.isFinite(now)) {
      const p = document.createElement("p");
      p.textContent = "매수가를 0보다 큰 숫자로 넣어 주세요.";
      box.append(p);
      return;
    }
    const change = (now - buy) / buy;
    const strong = document.createElement("strong");
    strong.textContent = (change >= 0 ? "+" : "") + pct(change);
    const p = document.createElement("p");
    p.className = "meta";
    p.textContent = "매수가 " + fmt(buy) + " → 현재가 " + fmt(now);
    const note = document.createElement("p");
    note.className = "meta";
    note.textContent = "수수료와 세금은 넣지 않은 단순 계산입니다. 숫자는 저장되지 않습니다.";
    box.append(strong, p, note);
  });
})();
