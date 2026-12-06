// Test węzła „Kontrola treści” na prawdziwych odpowiedziach Gemini z pierwszego testu (prompt v1)
// oraz na przypadkach sztucznych (obcy kod, rabat w mailu 1, brak kodu w mailu 2).
// Uruchom:  node tests/test_kontrola.js
const fs = require('fs');
const path = require('path');
const code = fs.readFileSync(path.join(__dirname, '..', 'src', 'kontrola-tresci.js'), 'utf8');

function run(regula, output) {
  const $ = (name) => { if (name !== 'Reguły kampanii') throw new Error(name); return { item: { json: regula } }; };
  return new Function('$', '$json', code)($, { output }).json;
}

const { przypadki } = JSON.parse(fs.readFileSync(path.join(__dirname, 'odpowiedzi-ai-prompt-v1.json'), 'utf8'));
const baza = przypadki[1].regula; // mail 2, kod WRACAM10-2003
const sztuczne = [
  { opis: 'obcy kod rabatowy', regula: baza, output: { temat: 'Twój koszyk', tresc: 'Cześć Kasiu,\n\nużyj kodu WRACAM10-2003 albo SUPER20-2003, ważne 48 h.' }, oczekiwane: 'szablon' },
  { opis: 'brak kodu w mailu 2', regula: baza, output: { temat: 'Twój koszyk', tresc: 'Cześć Kasiu,\n\nmamy dla Ciebie rabat 10%.' }, oczekiwane: 'szablon' },
  { opis: 'rabat w mailu 1', regula: przypadki[0].regula, output: { temat: 'Twój koszyk', tresc: 'Cześć Anno,\n\nwróć, a dostaniesz 5% zniżki.' }, oczekiwane: 'szablon' },
  { opis: 'fałszywa presja', regula: przypadki[0].regula, output: { temat: 'Ostatnie sztuki!', tresc: 'Cześć Anno,\n\nzostały ostatnie sztuki białka.' }, oczekiwane: 'szablon' },
  { opis: 'poprawny mail 2', regula: baza, output: { temat: 'Kod na Twój koszyk', tresc: 'Cześć Kasiu,\n\nkod WRACAM10-2003 daje 10% rabatu przez 48 godzin.' }, oczekiwane: 'ok' },
];

// Odpowiedzi po poprawce promptu (v2): powinny przejść bez szablonu zapasowego
const v2 = JSON.parse(fs.readFileSync(path.join(__dirname, 'odpowiedzi-ai-prompt-v2.json'), 'utf8')).przypadki
  .map((p) => ({ opis: `Gemini v2 ${p.id_koszyka}`, regula: przypadki.find((q) => q.regula.id_koszyka === p.id_koszyka).regula, output: { temat: p.temat, tresc: p.tresc }, oczekiwane: 'ok' }));

let bledy = 0;
for (const p of [...przypadki.map((p) => ({ ...p, opis: `Gemini v1 ${p.regula.id_koszyka}` })), ...v2, ...sztuczne]) {
  const w = run(p.regula, p.output);
  const got = w.uzyto_szablonu ? 'szablon' : 'ok';
  const ok = got === p.oczekiwane;
  if (!ok) bledy++;
  console.log(`${ok ? 'OK  ' : 'BŁĄD'} ${p.opis.padEnd(22)} → ${w.kontrola}`);
  if (p.opis.startsWith('Gemini v1') && p.oczekiwane === 'ok') {
    const sprawdz = /^[A-ZĄĆĘŁŃÓŚŹŻ]/.test(w.temat) && !/pozdrawia/i.test(w.tresc);
    if (!sprawdz) { bledy++; console.log('BŁĄD   temat bez wielkiej litery albo podpis nie został usunięty'); }
  }
}
console.log(bledy ? `\n${bledy} błędów` : '\nWszystkie testy przeszły');
process.exit(bledy ? 1 : 0);
