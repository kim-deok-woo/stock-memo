(function () {
  const q = document.getElementById("q");
  const root = document.getElementById("list");
  function render() {
    const needle = (q.value || "").trim().toLowerCase();
    root.innerHTML = "";
    const items = window.GLOSSARY.filter((g) =>
      !needle || (g.term + " " + g.def).toLowerCase().includes(needle)
    );
    if (!items.length) {
      const empty = document.createElement("p");
      empty.className = "empty";
      empty.textContent = "해당하는 용어가 없습니다.";
      root.append(empty);
      return;
    }
    items.forEach((g) => {
      const card = document.createElement("article");
      card.className = "card";
      const dl = document.createElement("dl");
      dl.className = "dt";
      const dt = document.createElement("dt");
      dt.textContent = g.term;
      const dd = document.createElement("dd");
      dd.textContent = g.def;
      dl.append(dt, dd);
      card.append(dl);
      root.append(card);
    });
  }
  q.addEventListener("input", render);
  render();
})();
