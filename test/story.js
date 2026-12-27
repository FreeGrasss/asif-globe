// STORIES ON THE GLOBE (Freegrass, 27 December 2026: "people can push a button, and then a video about that region pops up"). The globe tells the story itself: every sentence says which map, which year and where to look.
// The first one: the Arctic. Every number in a sentence comes from the same files as the maps; what comes from a paper names the paper. To stop, look around and go on is always possible.
(() => {
  const root = document.getElementById("moving"); if (!root) return;
  const n1 = v => v.toFixed(2), mean = a => a.reduce((p, c) => p + c, 0) / a.length, ARCTIC = [-45, 90, 1.25], CLOSE = [-45, 88, 1.7];
  // a sentence: x the words, k the map, set and y the year (two years: it runs from one to the other), two the years beside each other, cut how the line between them goes, cam where to look, fly in how many seconds, src the source
  const arctic = (M, now) => {
    const low = M.list("years", "low"), high = M.list("years", "high"), old = M.list("age", "march"), F = low[0], L = low.at(-1), H = high.findLast(q => low.some(p => p[0] === q[0])) || high.at(-1), S = low.find(q => q[0] === H[0]) || L, B = low.reduce((p, q) => q[3] < p[3] ? q : p), a = mean(low.slice(0, 10).map(q => q[3])), b = mean(low.slice(-10).map(q => q[3])), uk = Math.round((a - b) / .2436), O = old[0], P = old.at(-1), mid = Math.min(2007, B[0]);
    const nsidc = "NSIDC Sea Ice Index", aged = "NSIDC, sea ice age (Tschudi and others)";
    return [
      { c: "The white lid", s: [
        { x: "This is the Earth, today. You can turn it whenever you like: the story waits for you, and ▶ goes on.", k: "ice", cam: [-30, 38, .62], fly: 2.5 },
        { x: "Let's go to the top. The Arctic is an ocean, with ice floating on it. This ice was measured by satellite.", k: "ice", cam: ARCTIC, fly: 4.5, src: "University of Bremen" },
        { x: "White ice sends most of the sunlight back into space. Dark water takes most of it in. So this lid helps to keep the Earth cool.", k: "ice", cam: CLOSE, fly: 7 }] },
      { c: "Winter and summer", s: [
        { x: `In March, when the winter ends, there is the most ice. In ${H[0]}: ${n1(H[3])} million km².`, k: "years", set: "high", y: H[0], cam: ARCTIC, fly: 2.5, src: nsidc },
        { x: `In September, when the summer ends, there is the least. The same year: ${n1(S[3])} million km².`, k: "years", set: "low", y: S[0], cam: ARCTIC, src: nsidc },
        { x: "That is normal. The ice comes and goes every year. The question is how much of it gets through the summer.", k: "years", set: "low", y: S[0], cam: ARCTIC, src: nsidc }] },
      { c: `Since ${F[0]}`, s: [
        { x: `Back to ${F[0]}, the first summer in this record from space. On the day with the least ice there was ${n1(F[3])} million km².`, k: "years", set: "low", y: F[0], cam: CLOSE, fly: 3, src: nsidc },
        { x: "Now watch that day, year after year. Some years the ice grows back a little.", k: "years", set: "low", y: [F[0], mid], cam: CLOSE, long: 11, src: nsidc },
        { x: `${B[0]}: the least ice ever measured. ${n1(B[3])} million km².`, k: "years", set: "low", y: [mid, B[0]], cam: CLOSE, src: nsidc },
        ...(L[0] > B[0] + 2 ? [{ x: "It has not gone lower since then. But it never came back to where it was either.", k: "years", set: "low", y: [B[0], L[0]], cam: CLOSE, long: 7.5, src: nsidc }] : [])] },
      { c: "Then and now", s: [
        { x: `${F[0]} on the left, ${L[0]} on the right. Each on the day with the least ice. Grab the line and move it yourself.`, k: "years", set: "low", two: [F[0], L[0]], cut: [.97, .5], cam: CLOSE, src: nsidc },
        { x: `One year can be good or bad luck, so take ten. The first ten summers: ${n1(a)} million km² on average. The last ten: ${n1(b)}. That is ${Math.round((1 - b / a) * 100)}% less.`, k: "years", set: "low", two: [F[0], L[0]], cut: [.5, .16, .84, .5], cam: CLOSE, src: nsidc + ", our own average" },
        { x: `What is gone is about as large as ${({ 8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen" })[uk] || uk} times the United Kingdom.`, k: "years", set: "low", two: [F[0], L[0]], cut: [.5, .3, .5], cam: CLOSE, src: nsidc }] },
      ...(O && P ? [{ c: "The old ice", s: [
        { x: `Not all ice is the same. The red ice is more than four years old: thick and hard. In March ${O[0]} there was ${n1(O[3])} million km² of it.`, k: "age", set: "march", y: O[0], cam: CLOSE, src: aged },
        { x: "Young ice is thin and melts easily. Old ice gets through the summer. Watch the red.", k: "age", set: "march", y: [O[0], P[0]], cam: CLOSE, long: 13, src: aged },
        { x: `Now there is ${n1(P[3])} left. ${Math.round((1 - P[3] / O[3]) * 100)}% of the old ice is gone.`, k: "age", set: "march", y: P[0], cam: CLOSE, src: aged }] }] : []),
      { c: "Why?", s: [
        { x: "Because the Earth gets warmer. This is every year since 1880. Red is warmer than normal, blue is colder.", k: "warm", y: [1880, 9999], cam: [-45, 62, .86], fly: 3, long: 13, src: "NASA GISTEMP, against 1951 to 1980. Grey: not measured" },
        { x: "And nowhere does it go as fast as here. Since 1979 the Arctic has warmed nearly four times as fast as the whole Earth.", k: "warm", y: 9999, cam: ARCTIC, fly: 5, src: "Rantanen and others, 2022, doi 10.1038/s43247-022-00498-3" },
        { x: "It feeds itself. Less ice is more dark water. Dark water takes in more sun. And then more ice melts.", k: "years", set: "low", y: L[0], cam: CLOSE, src: nsidc }] },
      { c: "You and the ice", s: [
        { x: "Scientists laid the ice beside all the CO₂ we made. For every tonne, about three square metres of September ice disappeared.", k: "years", set: "low", y: L[0], cam: CLOSE, src: "Notz and Stroeve, 2016, doi 10.1126/science.aag2345" },
        { x: "It works the other way too. Every tonne that we don't make keeps about three square metres of ice in place.", k: "years", set: "low", y: L[0], cam: ARCTIC, fly: 4, src: "After Notz and Stroeve, 2016" }] },
      { c: "Today", s: [
        ...(now ? [{ x: now.x, k: "ice", cam: ARCTIC, src: now.src }] : []),
        { x: "This map is new again tomorrow. It's yours now: turn it, and look for yourself.", k: "ice", cam: ARCTIC, src: "University of Bremen" }] }];
  };
  const today = async home => { try { const j = await (await fetch(home + "charts/records/records.json", { cache: "no-cache" })).json(), s = j.regions.find(q => q.key === "arctic").series.find(q => q.key === "JAXA extent"), r = s.last_rank, n = s.years + 1, d = new Date(s.last_date + "T12:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "long", timeZone: "UTC" }), nth = v => v + (v % 100 > 10 && v % 100 < 14 ? "th" : ["th", "st", "nd", "rd"][v % 10] || "th");
    return { x: `And this is now. On ${d} there was ${n1(s.last_value)} million km² of ice: ${r === 1 ? "the least" : r <= n / 2 ? `the ${nth(r)} lowest` : `number ${r} from below, of ${n} years,`} for that date since ${s.first_year}.`, src: "JAXA" }; } catch (e) { return null; } };

  // Panama, 2025 (morganism brought it to the forum, 27 December 2026; the numbers of the water are our own means of NOAA's maps, tools/panama_maps.py). Nobody knows the cause yet: never say that climate change did it
  const panama = M => {
    const U = window.asifUnits, T = v => `${(U?.us ? v * 1.8 + 32 : v).toFixed(1)} ${U?.us ? "°F" : "°C"}`, Y = M.list("gulf", "years"), N = M.list("gulf", "normal"), of = y => Y.find(q => q[0] === y), normal = M.list("gulf", "pair")[0][3], before = Y.filter(q => q[0] < 2025), second = before.reduce((p, q) => q[3] > p[3] ? q : p), cold = before.reduce((p, q) => q[3] < p[3] ? q : p), gap = (of(2025)[3] - second[3]) * (U?.us ? 1.8 : 1), dec = N[0], low = N.reduce((p, q) => q[3] < p[3] ? q : p);
    const PAN = [-79.6, 8.2, 7.2], SEA = [-80.2, 7.6, 5.4], FAR = [-80, 12, 2.1], crw = "NOAA Coral Reef Watch", first = "O'Dea and others, 2025, doi 10.1073/pnas.2512056122", next = "Sellers and others, 2026, doi 10.1073/pnas.2633722123";
    return [
      { c: "The narrow land", s: [
        { x: "This is Panama: a thin strip of land between two oceans. The moving lines are the wind of right now.", k: "wind", cam: FAR, fly: 4.5, air: 1, city: 1, src: "NOAA GFS" },
        { x: "From January to April the wind often blows from the Caribbean right across the land. It pushes the warm water on the other side out to sea.", k: "wind", cam: SEA, fly: 4, air: 1, src: first }] },
      { c: "Cold water comes up", s: [
        { x: `And then cold water comes up from below. Here is a normal season, month by month. The Gulf of Panama goes from ${T(dec[3])} in December to ${T(low[3])} in ${low[1].split(",")[0]}.`, k: "gulf", set: "normal", y: [0, low[0]], cam: PAN, fly: 3, long: 11, src: crw + ", our mean of 1986 to 2024" },
        { x: "That cold water is full of food. Tiny plants grow in it. The fish eat the plants, and people live from the fish.", k: "gulf", set: "normal", y: low[0], cam: PAN, src: first }] },
      { c: "Forty years", s: [
        { x: "It came every year. Here are February and March of every year since 1985. Blue is the cold water.", k: "gulf", set: "years", y: [1985, 2004], cam: PAN, long: 12, src: crw },
        { x: `Some years it was very cold, like ${cold[0]}, and some years it was weak, like ${second[0]}. But it always came.`, k: "gulf", set: "years", y: [2004, 2024], cam: PAN, long: 12, src: crw }] },
      { c: "2025", s: [
        { x: "Then came 2025. And the cold water stayed away.", k: "gulf", set: "years", y: [2024, 2025], cam: PAN, long: 6.5, src: crw },
        { x: `${T(of(2025)[3])} in February and March. Normal is ${T(normal)}. It was the warmest of all ${Y.length} years, ${gap.toFixed(1)} ${U?.us ? "°F" : "°C"} above the second.`, k: "gulf", set: "years", y: 2025, cam: PAN, src: crw + ", our own mean of the gulf" },
        { x: "On the left a normal year, on the right 2025. Grab the line and move it yourself.", k: "gulf", set: "pair", two: [0, 2025], cut: [.95, .42, .55], cam: PAN, long: 8, src: crw },
        { x: "The wind had let it down. When it blew, it was as strong as ever. But it came 74% less often.", k: "gulf", set: "years", y: 2025, cam: SEA, fly: 3, src: first }] },
      { c: "What it did", s: [
        { x: "Without the cold water there was much less food in the sea. In February the plankton grew 64% less than normal.", k: "gulf", set: "years", y: 2025, cam: SEA, src: next },
        { x: "The anchoveta is a small, fat fish that Panama catches for its oil. In 2025 the catch was 11% of the average: the lowest in sixty years.", k: "gulf", set: "years", y: 2025, cam: PAN, fly: 3, src: next },
        { x: "The few fish they caught had only half their fat. Panama sold 88% less fish oil to the world. All that in one single year.", k: "gulf", set: "years", y: 2025, cam: PAN, src: next }] },
      { c: "Why?", s: [
        { x: "Why did the wind stay away? Nobody knows for sure yet. It may have to do with La Niña, but earlier La Niñas never did this.", k: "gulf", set: "years", y: 2025, cam: FAR, fly: 4, src: first }] },
      { c: "And now", s: [
        { x: `In 2026 the cold water came back, to ${T(of(2026)[3])}. What broke in one year worked again in the next.`, k: "gulf", set: "years", y: [2025, 2026], cam: PAN, fly: 3, long: 8, src: crw },
        { x: "Now a strong El Niño is under way, and nobody can say what the season of 2027 will bring. It starts in January.", k: "wind", cam: SEA, fly: 3, air: 1, src: next },
        { x: "The scientists in Panama follow it live, on upwelling.odealab.com. Go and have a look with them.", k: "wind", cam: FAR, fly: 5, air: 1, src: "Gulf of Panama Watch, O'Dea Lab" }] }];
  };

  // all stories: the words, where the glowing point is, what the globe must have for it, and which maps to fetch at the start
  const ALL = { arctic: { name: "The story of the Arctic", at: [0, 90], need: ["years", "ice", "warm"], make: arctic, pre: [["years", "low"], ["age", "march"]] }, panama: { name: "The cold water that didn't come", at: [-79.3, 8.4], need: ["gulf"], make: panama, pre: [["gulf", "normal"], ["gulf", "years"], ["gulf", "pair"]] } };

  const start = async () => {
    const M = window.asifMap, stage = root.querySelector(".gl-stage"), has = M.has(), mine = Object.entries(ALL).filter(([, o]) => o.need.every(q => has[q])); if (!mine.length) return;
    // a button for every story, and its glowing point on the globe
    const row = document.querySelector("[data-stories]"); const spots = mine.map(([key, o]) => { const b = document.createElement("button"); b.type = "button"; b.className = "tc-full st-start"; b.dataset.story = key; b.textContent = "▶ " + o.name; row?.append(b); const e = document.createElement("button"); e.type = "button"; e.className = "st-spot"; e.innerHTML = `<i></i><span>${o.name}</span>`; e.title = "Let the globe tell it"; e.setAttribute("aria-label", o.name); stage.append(e); b.onclick = e.onclick = q => { q.stopPropagation(); open(key); }; return { e, at: o.at }; }); let told = "";
    let box = null, C = [], line = [], i = 0, el = 0, run = false, last = 0, was = null, ready = null;
    const words = s => s.long || Math.max(4.2, 1.9 + s.x.split(/\s+/).length * .34), $ = q => box.querySelector(q);
    const yearAt = (s, y) => { const F = M.list(s.k, s.set), a = F[0][0], b = F.at(-1)[0]; return (Math.max(a, Math.min(b, y)) - a) * 24; }, ease = v => v * v * (3 - 2 * v);
    const place = () => { const s = line[i], p = Math.min(1, el / (words(s) - 1.2)); if (s.two) { const c = s.cut, u = Math.min(c.length - 1.0001, ease(Math.min(1, el / (words(s) - .8))) * (c.length - 1)), j = Math.floor(u); M.cut(c[j] + (c[j + 1] - c[j]) * ease(u - j)); } else if (s.y) { const [a, b] = Array.isArray(s.y) ? s.y : [s.y, s.y]; const A = yearAt(s, a), B = yearAt(s, b); M.at(A + (B - A) * p + (s.k === "warm" || s.k === "gulf" && s.set !== "years" ? 0 : 4)); } };
    const tell = (k, quick) => { i = Math.max(0, Math.min(line.length - 1, k)); el = 0; const s = line[i]; if (M.kind() !== s.k) { M.choose(s.k); } if (s.set) M.years(s.set, s.two); M.set({ play: false, air: s.k === "ice" || !!s.air, iso: 0, hl: 0, ice: 0, land: 0, city: s.city ? 1 : 0, spots: 0, buoys: 0, fires: 0, names: 0, sun: 0, radar: 0 }); if (!s.y && !s.two && (!line[i - 1] || line[i - 1].k !== s.k)) M.at(M.now()); place(); const h = M.here(), c = s.cam; if (c && [0, 1, 2].some(q => Math.abs(h[q] - c[q]) > .02 && !(q === 0 && c[1] === 90 && h[1] > 89.9))) M.slow(c, quick ? 1.2 : s.fly || 2);
      const x = $(".st-x"); x.textContent = s.x; x.classList.remove("in"); void x.offsetWidth; x.classList.add("in"); $(".st-c").textContent = s.c; $(".st-src").textContent = s.src ? "Source: " + s.src : ""; box.querySelectorAll("[data-ch]").forEach((b, n) => { b.setAttribute("aria-current", n === s.n); b.classList.toggle("done", n < s.n); }); };
    const go = v => { run = v; $(".anim-play").textContent = v ? "❚❚" : "▶"; $(".anim-play").setAttribute("aria-label", v ? "Pause" : "Play"); if (v && i === line.length - 1 && el >= words(line[i])) tell(0); };
    const close = () => { if (!box) return; stage.classList.remove("telling"); root.classList.remove("telling"); box.remove(); box = null; M.lift(null); M.years("today"); M.choose("ice"); M.at(M.now()); M.set({ ...was, play: true }); spots.forEach(q => { q.e.hidden = false; }); };
    const open = async key => { if (box) { if (told === key) return; close(); } const S9 = ALL[key] || ALL.arctic; let now = null; if (key === "arctic") { ready ??= today(M.home); now = await ready; if (box) return; } told = key; C = S9.make(M, now); line = C.flatMap((c, n) => c.s.map(s => ({ ...s, n, c: c.c }))); was = M.marks();
      for (const [k, set] of S9.pre) M.list(k, set).forEach((q, j) => setTimeout(() => fetch(M.file(k, q)).catch(() => { }), 40 * j + (k === "age" ? 2500 : 0)));      // so that the years can run without waiting
      box = document.createElement("div"); box.className = "st-box"; box.innerHTML = `<div class="st-top"><b class="st-c"></b><button data-st="close" aria-label="Close the story" title="Close the story">✕</button></div><p class="st-x" aria-live="polite"></p><small class="st-src"></small><div class="st-bar"><button class="anim-play" data-st="play">❚❚</button><button data-st="back" aria-label="Back" title="Back">‹</button><div class="st-ch">${C.map((c, n) => `<button data-ch="${n}" title="${c.c}" aria-label="${c.c}"><i></i></button>`).join("")}</div><button data-st="next" aria-label="Next" title="Next">›</button></div>`;
      box.addEventListener("click", e => { e.stopPropagation(); const b = e.target.closest("button"); if (!b) return; if (b.dataset.ch) { tell(line.findIndex(s => s.n === +b.dataset.ch), 1); go(true); } else ({ close, play: () => go(!run), next: () => { if (i < line.length - 1) tell(i + 1, 1); }, back: () => tell(el > 2.5 ? i : i - 1, 1) })[b.dataset.st](); }); for (const n of ["dblclick", "pointerdown", "wheel"]) box.addEventListener(n, e => e.stopPropagation());
      stage.prepend(box); stage.classList.add("telling"); root.classList.add("telling"); spots.forEach(q => { q.e.hidden = true; }); run = true; const up = () => box && M.lift(box.offsetHeight + (innerWidth < 640 ? 8 : 16)); up(); new ResizeObserver(up).observe(box); tell(0); go(true); if (stage.getBoundingClientRect().top < 0 || stage.getBoundingClientRect().bottom > innerHeight) stage.scrollIntoView({ block: "center" }); };
    // touching the globe or the line between two years stops the story; ▶ goes on, and brings you back to where it was
    stage.addEventListener("pointerdown", e => { if (box && run && !box.contains(e.target)) { go(false); held = true; $(".st-src").textContent = "The story waits. Look around, and press ▶ to go on."; } }, true); let held = false;
    // one click on the globe goes on again; the map itself must not start to play a map of years
    addEventListener("keydown", e => { if (!box || e.ctrlKey || e.altKey || e.metaKey || e.target.matches?.("input, select, textarea")) return; if (e.key === "ArrowRight") { e.preventDefault(); if (i < line.length - 1) tell(i + 1, 1); } if (e.key === "ArrowLeft") { e.preventDefault(); tell(el > 2.5 ? i : i - 1, 1); } if (e.key === "Escape" && !document.fullscreenElement) close(); });
    const frame = T => { requestAnimationFrame(frame); const dt = Math.min(.1, (T - last) / 1000 || 0); last = T; if (!box) { const b = root.querySelector(".gl-low"), h = M.here()[2]; for (const { e, at } of spots) { const [x, y, z] = M.where(...at), see = z > .9 && h < 2.4 && x > 20 && y > 20 && x < stage.clientWidth - 20 && y < stage.clientHeight - (b?.offsetHeight || 0) - 30; e.style.visibility = see ? "" : "hidden"; if (see) e.style.transform = `translate(${x}px, ${y}px)`; } return; }
      if (!run) { return; } if (held) { held = false; const c = line[i].cam; if (c) M.slow(c, 1.4); $(".st-src").textContent = line[i].src ? "Source: " + line[i].src : ""; } const b = stage.getBoundingClientRect(); if (b.bottom < 60 || b.top > innerHeight - 60) return go(false); el += dt; place(); const p = box.querySelectorAll("[data-ch] i")[line[i].n], mates = line.filter(s => s.n === line[i].n), all = mates.reduce((q, s) => q + words(s), 0), done = mates.slice(0, mates.indexOf(line[i])).reduce((q, s) => q + words(s), 0); p.style.width = `${Math.min(100, (done + el) / all * 100)}%`; if (el >= words(line[i])) { if (i < line.length - 1) tell(i + 1); else go(false); } }; requestAnimationFrame(frame);
    const ask = new URLSearchParams(location.search).get("story"); if (mine.some(q => q[0] === ask)) open(ask); window.asifStory = { open, close, tell: k => tell(k, 1), go, lines: () => line };
  };
  if (window.asifMap) start(); else addEventListener("asif-map", start, { once: true });
})();
