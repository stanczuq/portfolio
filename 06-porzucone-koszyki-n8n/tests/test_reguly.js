// Test reguł kampanii bez n8n: uruchamia kod węzła „Reguły kampanii” na danych z data/koszyki.csv
// z atrapami $input i $('Ustawienia') i porównuje decyzje z tests/oczekiwane.csv.
// Uruchom:  python data/generuj_koszyki.py && node tests/test_reguly.js   (wymaga: npm i luxon)
const fs = require('fs');
const path = require('path');
const { DateTime } = require('luxon');

const root = path.join(__dirname, '..');
const code = fs.readFileSync(path.join(root, 'src', 'reguly-kampanii.js'), 'utf8');

function parseCsv(text) {
  const rows = [];
  let row = [], cell = '', q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; } else if (c === '"') q = false; else cell += c; }
    else if (c === '"') q = true;
    else if (c === ',') { row.push(cell); cell = ''; }
    else if (c === '\n') { row.push(cell.replace(/\r$/, '')); rows.push(row); row = []; cell = ''; }
    else cell += c;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  const [head, ...body] = rows.filter((r) => r.length > 1);
  return body.map((r) => Object.fromEntries(head.map((h, i) => [h, r[i]])));
}

const ustawienia = {
  tryb_testowy: true, email_testowy: 'test@example.com', godzin_do_maila_1: 1, godzin_do_maila_2: 24,
  godzin_do_zamkniecia: 72, prog_rabatu_pln: 200, prog_vip_pln: 400, niedostepne_sku: 'KRE-500',
  link_sklepu: 'https://sklep.vitaforge.example',
};

function run(rows, cfg = ustawienia) {
  const $input = { all: () => rows.map((json) => ({ json })) };
  const $ = (name) => { if (name !== 'Ustawienia') throw new Error(name); return { first: () => ({ json: cfg }) }; };
  return new Function('$input', '$', 'DateTime', code)($input, $, DateTime).map((i) => i.json);
}

const koszyki = parseCsv(fs.readFileSync(path.join(root, 'data', 'koszyki.csv'), 'utf8'));
const oczekiwane = parseCsv(fs.readFileSync(path.join(__dirname, 'oczekiwane.csv'), 'utf8'));
const wynik = Object.fromEntries(run(koszyki).map((r) => [r.id_koszyka, r]));

function opis(r) {
  if (!r) return 'pomin';
  if (r.akcja === 'zamknij') return `zamknij:${r.nowy_status}`;
  if (r.akcja === 'mail_1') return r.niedostepne_w_koszyku ? 'mail_1:niedostepne' : 'mail_1';
  return `mail_2:${r.oferta_typ}${r.vip ? ':vip' : ''}`;
}

let bledy = 0;
for (const { id_koszyka, oczekiwana_akcja } of oczekiwane) {
  const r = wynik[id_koszyka];
  const got = opis(r);
  const ok = got === oczekiwana_akcja;
  if (!ok) bledy++;
  console.log(`${ok ? 'OK  ' : 'BŁĄD'} ${id_koszyka}  oczekiwano ${oczekiwana_akcja.padEnd(24)} wynik ${got}${r && r.kod_rabatowy ? '  kod ' + r.kod_rabatowy : ''}`);
}

// Dodatkowe przypadki brzegowe
const dodatkowe = [
  ['data jako numer seryjny Google Sheets', { ...koszyki[0], utworzono: DateTime.now().setZone('Europe/Warsaw').minus({ hours: 3 }).diff(DateTime.fromObject({ year: 1899, month: 12, day: 30 }, { zone: 'Europe/Warsaw' }), 'days').days }, 'mail_1'],
  ['data w formacie 6.12.2026 01:30', { ...koszyki[0], utworzono: DateTime.now().setZone('Europe/Warsaw').minus({ hours: 3 }).toFormat('d.M.yyyy HH:mm') }, 'mail_1'],
  ['nieczytelna data utworzenia', { ...koszyki[0], utworzono: 'wczoraj' }, 'pomin'],
  ['niepoprawny e-mail', { ...koszyki[0], email: 'anna(at)example' }, 'pomin'],
  ['zgoda „TAK” wielkimi literami', { ...koszyki[0], zgoda_marketingowa: 'TAK' }, 'mail_1'],
  ['wartość z przecinkiem 250,00', { ...koszyki[2], wartosc_pln: '250,00' }, 'mail_2:rabat_10'],
];
for (const [nazwa, row, ocz] of dodatkowe) {
  const got = opis(run([row])[0]);
  const ok = got === ocz;
  if (!ok) bledy++;
  console.log(`${ok ? 'OK  ' : 'BŁĄD'} ${nazwa}: oczekiwano ${ocz}, wynik ${got}`);
}

// Tryb testowy: wszystkie maile idą na adres testowy, a bez niego workflow się zatrzymuje
const adresaci = new Set(run(koszyki).map((r) => r.adresat));
const testOk = adresaci.size === 1 && adresaci.has('test@example.com');
if (!testOk) bledy++;
console.log(`${testOk ? 'OK  ' : 'BŁĄD'} tryb testowy kieruje wszystkie maile na adres testowy`);
let zatrzymal = false;
try { run(koszyki, { ...ustawienia, email_testowy: '' }); } catch (e) { zatrzymal = /email_testowy/.test(e.message); }
if (!zatrzymal) bledy++;
console.log(`${zatrzymal ? 'OK  ' : 'BŁĄD'} tryb testowy bez adresu zatrzymuje workflow`);

console.log(bledy ? `\n${bledy} błędów` : '\nWszystkie testy przeszły');
process.exit(bledy ? 1 : 0);
