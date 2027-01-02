// Cập nhật số PSA Pop cho các thẻ đã ghép trong data/psa_pop.json.
// Chạy trong trình duyệt, trên một trang bất kỳ của psacard.com, khi đã đăng nhập PSA
// (PSA chặn truy cập không đăng nhập nên không chạy được trong GitHub Actions).
//
// Mỗi thẻ đã lưu "spec": [[headingID, SpecID], ...]. Script tải lại từng bộ (heading)
// qua /Pop/GetSetItems, lấy Grade10 / Total theo SpecID và cộng lại nếu thẻ có nhiều spec
// (vd Anniversary Set bị PSA tách theo năm). Kết quả trả về là JSON mới của psa_pop.json.
//
// Thẻ SNKRDUNK mới (chưa có trong file) không được ghép ở đây: xem RULES.md mục 2.
(async () => {
  // GitHub API luôn trả bản mới nhất (raw.githubusercontent có cache vài phút)
  const SRC = 'https://api.github.com/repos/vinh-ngoquang/snkrdunk-onepiece/contents/data/psa_pop.json';
  const pop = await fetch(SRC, { headers: { Accept: 'application/vnd.github.raw+json' }, cache: 'no-store' }).then(r => r.json());
  const heads = [...new Set(Object.values(pop.cards).flatMap(e => (e.spec || []).map(s => s[0])))];
  const bySpec = {};
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  for (const [i, h] of heads.entries()) {
    for (let t = 0; t < 5; t++) {
      const fd = new URLSearchParams({ draw: 1, start: 0, length: 1000, search: '', headingID: String(h), categoryID: '156940', isPSADNA: 'false' });
      const r = await fetch('/Pop/GetSetItems', { method: 'POST', body: fd, headers: { 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8', 'X-Requested-With': 'XMLHttpRequest' } });
      const txt = await r.text();
      if (txt.trim().startsWith('{')) {
        for (const x of JSON.parse(txt).data || []) bySpec[x.SpecID] = [x.Grade10, x.Total];
        break;
      }
      await sleep(5000 * (t + 1));           // bị giới hạn tốc độ -> chờ rồi thử lại
    }
    console.log(`PSA ${i + 1}/${heads.length} heading ${h}`);
    await sleep(800);
  }
  let changed = 0, missing = [];
  for (const [id, e] of Object.entries(pop.cards)) {
    if (!e.spec) continue;
    const v = e.spec.map(s => bySpec[s[1]]);
    if (v.some(x => !x)) { missing.push(id); continue; }
    const g10 = v.reduce((a, x) => a + x[0], 0), tot = v.reduce((a, x) => a + x[1], 0);
    if (g10 !== e.g10 || tot !== e.tot) changed++;
    e.g10 = g10; e.tot = tot;
  }
  pop.fetched = new Date().toISOString().slice(0, 10);
  window.__psaPopNew = pop;
  // dạng gọn để chép ra: "id=g10/tot id=g10/tot ..." -> python3 scripts/psa_merge.py <file>
  window.__psaCompact = Object.entries(pop.cards).filter(([, e]) => e.spec).map(([id, e]) => id + '=' + e.g10 + '/' + e.tot).join(' ');
  console.log({ headings: heads.length, changed, missing });
  return JSON.stringify({ headings: heads.length, changed, missing: missing.length });
})();
