// 共用：載入資料、計算、渲染頁首頁尾
const fmt = (n) => (n == null ? "—" : n.toLocaleString("zh-TW"));
const pct = (n, d = 1) => (n == null ? "—" : `${n.toFixed(d)}%`);

async function loadData() {
  const res = await fetch("data/results.json", { cache: "no-store" });
  if (!res.ok) throw new Error(`無法載入資料 (${res.status})`);
  const data = await res.json();
  for (const r of data.races) {
    const known = r.candidates.filter((c) => c.votes != null);
    const total = known.reduce((s, c) => s + c.votes, 0);
    r.candidates.sort((a, b) => (b.votes ?? -1) - (a.votes ?? -1));
    for (const c of r.candidates) c.share = c.votes != null && total ? (c.votes / total) * 100 : null;
    r.total = total || null;
    r.leader = r.candidates[0];
    const [a, b] = r.candidates;
    r.margin = a?.votes != null && b?.votes != null ? a.votes - b.votes : null;
    r.marginPct = a?.share != null && b?.share != null ? a.share - b.share : null;
  }
  return data;
}

function tally(data) {
  const t = {};
  for (const r of data.races) {
    const p = r.leader.party;
    t[p] ??= { declared: 0, leading: 0 };
    if (r.status === "declared") t[p].declared++;
    else if (r.status === "leading") t[p].leading++;
  }
  t.tossup = data.races.filter((r) => r.status === "tossup").length;
  return t;
}

const NAV = [
  ["index.html", "總覽"],
  ["races.html", "縣市長"],
  ["referendum.html", "公投第22案"],
];

function renderChrome(data, current) {
  const header = document.createElement("header");
  header.className = "site";
  header.innerHTML = `<div class="inner">
    <a class="brand" href="index.html">${data.title} 觀察</a>
    <nav>${NAV.map(([h, t]) => `<a href="${h}" ${h === current ? 'aria-current="page"' : ""}>${t}</a>`).join("")}</nav>
  </div>`;
  document.body.prepend(header);

  const footer = document.createElement("footer");
  footer.innerHTML = `<div>資料時間：${data.snapshot}。${data.disclaimer}</div>
    <div style="margin-top:8px">資料來源：</div>
    <ul>${data.sources.map((s) => `<li><a href="${s.url}" target="_blank" rel="noopener">${s.name}</a></li>`).join("")}</ul>`;
  document.querySelector("main").append(footer);
}

function partyName(data, p) { return data.parties[p]?.name ?? p; }

function statusBadge(data, s) { return `<span class="badge ${s}">${data.statusLabels[s]}</span>`; }

async function boot(current, render) {
  try {
    const data = await loadData();
    renderChrome(data, current);
    render(data);
  } catch (e) {
    document.querySelector("main").innerHTML = `<p class="notice">${e.message}</p>`;
  }
}
