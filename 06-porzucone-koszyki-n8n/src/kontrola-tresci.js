// Węzeł Code „Kontrola treści” (tryb: Run Once for Each Item).
// Ostatnia linia obrony przed wysłaniem maila napisanego przez AI:
//  1) drobne poprawki: usuwa podpis dopisany przez model (stopkę dodaje workflow),
//     poprawia temat (wielka litera, bez wykrzykników, max 70 znaków),
//  2) twarde reguły: zakazane sformułowania (oświadczenia zdrowotne, fałszywa presja),
//     kod rabatowy inny niż wyliczony przez reguły, brak kodu w mailu 2, rabat w mailu 1.
//     Jeśli któraś jest złamana, mail AI NIE idzie do klienta: zastępuje go bezpieczny szablon,
//     a powód trafia do logu wysyłek.

const r = $('Reguły kampanii').item.json;
const ai = $json.output || {};

const ZAKAZANE = [
  [/ostatni\w* sztuk/i, 'fałszywa presja: ostatnie sztuki'],
  [/tylko dzi[sś]/i, 'fałszywa presja: tylko dziś'],
  [/\blecz/i, 'oświadczenie zdrowotne: leczy'],
  [/gwarant/i, 'obietnica efektu: gwarancja'],
  [/odpornoś/i, 'oświadczenie zdrowotne: odporność'],
  [/wspier|wspoma|wspomó|wspomog/i, 'oświadczenie zdrowotne: wspiera / wspomaga'],
  [/zadba/i, 'oświadczenie zdrowotne: zadba o…'],
  [/funkcjonowani\w* organizmu/i, 'oświadczenie zdrowotne: funkcjonowanie organizmu'],
  [/wzmacni/i, 'oświadczenie zdrowotne: wzmacnia'],
  [/odchudz|spal\w* tłuszcz/i, 'obietnica efektu: odchudzanie'],
];

let temat = String(ai.temat || '').trim();
let tresc = String(ai.tresc || '').trim();
const poprawki = [];

// 1a. podpis dopisany przez model
const linie = tresc.split('\n');
const podpis = linie.findIndex((l, i) => i > 0 && /^\s*(pozdrawia|z pozdrowieniami|do zobaczenia|zespół vitaforge|ekipa vitaforge|twój zespół|team vitaforge)/i.test(l));
if (podpis > 0) {
  tresc = linie.slice(0, podpis).join('\n').trim();
  poprawki.push('usunięto podpis AI');
}

// 1b. temat
const tematPrzed = temat;
temat = temat.replace(/!+/g, '').replace(/\s+/g, ' ').trim();
if (temat) temat = temat[0].toUpperCase() + temat.slice(1);
if (temat.length > 70) temat = temat.slice(0, 67).trim() + '…';
if (temat !== tematPrzed) poprawki.push('poprawiono temat');

// 2. twarde reguły
const calosc = `${temat}\n${tresc}`;
const bledy = [];
for (const [re, opis] of ZAKAZANE) if (re.test(calosc)) bledy.push(opis);
const kody = calosc.match(/\b[A-Z]{3,}[0-9]*-\d{3,}\b/g) || [];
const obce = [...new Set(kody.filter((k) => k !== r.kod_rabatowy))];
if (obce.length) bledy.push(`kod spoza reguł: ${obce.join(', ')}`);
if (r.akcja === 'mail_2' && !calosc.includes(r.kod_rabatowy)) bledy.push('brak kodu oferty');
if (r.akcja === 'mail_1' && /\d+\s*%|rabat|zniżk|darmow\w* dostaw/i.test(calosc)) bledy.push('rabat w mailu 1');
if (!temat || !tresc) bledy.push('pusta odpowiedź AI');

let kontrola;
if (bledy.length) {
  const niedostepne = r.niedostepne_w_koszyku
    ? `\n\n${r.niedostepne_w_koszyku}: tego produktu chwilowo nie mamy, damy znać, gdy wróci.`
    : '';
  if (r.akcja === 'mail_2') {
    temat = 'Kod dla Ciebie: Twój koszyk w VitaForge';
    tresc = `Cześć ${r.imie},\n\nw Twoim koszyku nadal czekają: ${r.produkty}.${niedostepne}\n\n`
      + `Mamy dla Ciebie ${r.oferta_typ === 'rabat_10' ? '10% rabatu' : 'darmową dostawę'}: wpisz kod ${r.kod_rabatowy} przy zamówieniu. Kod jest ważny 48 godzin.`;
  } else {
    temat = 'Twój koszyk w VitaForge na Ciebie czeka';
    tresc = `Cześć ${r.imie},\n\nw Twoim koszyku nadal czekają: ${r.produkty}.${niedostepne}\n\n`
      + 'Jeśli masz pytania o dobór produktów, odpowiedz na tę wiadomość, chętnie pomożemy.';
  }
  kontrola = `szablon zapasowy (${bledy.join('; ')})`;
} else {
  kontrola = poprawki.length ? `ok, ${poprawki.join(', ')}` : 'ok';
}

return { json: { temat, tresc, argument: String(ai.argument || ''), kontrola, uzyto_szablonu: bledy.length > 0 } };
