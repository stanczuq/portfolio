// Węzeł Code „Reguły kampanii” (tryb: Run Once for All Items).
// Dla każdego koszyka z arkusza decyduje REGUŁAMI (nie AI), co zrobić w tym przebiegu:
//   mail_1  – pierwsze przypomnienie (bez rabatu),
//   mail_2  – drugie przypomnienie z ofertą wyliczoną z wartości koszyka,
//   zamknij – koniec kampanii (wygasł albo cały koszyk jest niedostępny),
// a koszyki, których to nie dotyczy (brak zgody, za wcześnie, już kupione), pomija.
// Na wyjściu są tylko koszyki, dla których jest akcja.

const cfg = $('Ustawienia').first().json;
const ZONE = 'Europe/Warsaw';
const now = DateTime.now().setZone(ZONE);
if (cfg.tryb_testowy && !emailOkCfg(cfg.email_testowy)) {
  throw new Error('Tryb testowy jest włączony: wpisz swój adres w polu email_testowy w węźle Ustawienia.');
}
function emailOkCfg(e) { return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(e || '').trim()); }

function parseDate(v) {
  if (v === undefined || v === null || v === '') return null;
  if (typeof v === 'number') {
    // numer seryjny daty z Google Sheets (dni od 30.12.1899, czas lokalny)
    return DateTime.fromObject({ year: 1899, month: 12, day: 30 }, { zone: ZONE })
      .plus({ milliseconds: Math.round(v * 86400000) });
  }
  const s = String(v).trim();
  let m = s.match(/^(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T](\d{1,2}):(\d{2}))?/);
  if (m) return DateTime.fromObject({ year: +m[1], month: +m[2], day: +m[3], hour: +(m[4] || 0), minute: +(m[5] || 0) }, { zone: ZONE });
  m = s.match(/^(\d{1,2})[.\/](\d{1,2})[.\/](\d{4})(?:,?\s+(\d{1,2}):(\d{2}))?/);
  if (m) return DateTime.fromObject({ year: +m[3], month: +m[2], day: +m[1], hour: +(m[4] || 0), minute: +(m[5] || 0) }, { zone: ZONE });
  return null;
}

const hoursSince = (d) => (d && d.isValid ? now.diff(d, 'hours').hours : null);
const list = (s) => String(s || '').split(';').map((x) => x.trim()).filter(Boolean);
const niedostepneSku = list(String(cfg.niedostepne_sku || '').replace(/,/g, ';')).map((x) => x.toUpperCase());
const emailOk = (e) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(e || '').trim());

function decide(row) {
  const status = String(row.status || '').trim().toLowerCase();
  if (status !== 'porzucony') return { akcja: 'pomin', powod: `status: ${status || 'brak'}` };
  if (String(row.zgoda_marketingowa || '').trim().toLowerCase() !== 'tak') return { akcja: 'pomin', powod: 'brak zgody marketingowej' };
  if (!emailOk(row.email)) return { akcja: 'pomin', powod: 'niepoprawny e-mail' };

  const sku = list(row.sku).map((x) => x.toUpperCase());
  const nazwy = list(row.produkty);
  const niedostepne = sku.map((s, i) => (niedostepneSku.includes(s) ? (nazwy[i] || s) : null)).filter(Boolean);
  if (sku.length > 0 && niedostepne.length === sku.length) {
    return { akcja: 'zamknij', nowy_status: 'brak_towaru', powod: 'wszystkie produkty niedostępne – nie zachęcamy do zakupu' };
  }

  const etap = Number(row.etap || 0);
  const odUtworzenia = hoursSince(parseDate(row.utworzono));
  const odMaila = hoursSince(parseDate(row.ostatni_mail));
  const base = { niedostepne_w_koszyku: niedostepne.join(', ') };

  if (etap === 0) {
    if (odUtworzenia === null) return { akcja: 'pomin', powod: 'brak daty utworzenia' };
    if (odUtworzenia < cfg.godzin_do_maila_1) return { akcja: 'pomin', powod: 'za wcześnie na mail 1' };
    return { ...base, akcja: 'mail_1', etap_nowy: 1, oferta_typ: 'brak', kod_rabatowy: '', oferta_opis: 'bez rabatu – tylko przypomnienie' };
  }
  if (etap === 1) {
    if (odMaila === null || odMaila < cfg.godzin_do_maila_2) return { akcja: 'pomin', powod: 'za wcześnie na mail 2' };
    const wartosc = Number(String(row.wartosc_pln).replace(',', '.'));
    const nr = String(row.id_koszyka).split('-').pop();
    if (wartosc >= cfg.prog_rabatu_pln) {
      return { ...base, akcja: 'mail_2', etap_nowy: 2, oferta_typ: 'rabat_10', kod_rabatowy: `WRACAM10-${nr}`, oferta_opis: `kod WRACAM10-${nr}: 10% rabatu na ten koszyk, ważny 48 godzin` };
    }
    return { ...base, akcja: 'mail_2', etap_nowy: 2, oferta_typ: 'darmowa_dostawa', kod_rabatowy: `DOSTAWA-${nr}`, oferta_opis: `kod DOSTAWA-${nr}: darmowa dostawa, ważny 48 godzin` };
  }
  if (etap >= 2) {
    if (odMaila === null || odMaila < cfg.godzin_do_zamkniecia) return { akcja: 'pomin', powod: 'czekamy na reakcję po mailu 2' };
    return { akcja: 'zamknij', nowy_status: 'wygasly', powod: `${Math.floor(odMaila)} h bez zakupu po ostatnim mailu` };
  }
  return { akcja: 'pomin', powod: 'nieznany etap' };
}

const out = [];
for (const item of $input.all()) {
  const row = item.json;
  const d = decide(row);
  if (d.akcja === 'pomin') continue;
  const wartosc = Number(String(row.wartosc_pln).replace(',', '.'));
  out.push({
    json: {
      ...row,
      ...d,
      imie: String(row.imie || '').trim(),
      email: String(row.email).trim(),
      adresat: cfg.tryb_testowy ? cfg.email_testowy : String(row.email).trim(),
      wartosc_pln: wartosc,
      vip: wartosc >= cfg.prog_vip_pln,
      link_koszyka: `${cfg.link_sklepu}/koszyk/${row.id_koszyka}`,
      tryb: cfg.tryb_testowy ? 'test' : 'produkcja',
      teraz: now.toFormat('yyyy-MM-dd HH:mm'),
    },
  });
}
return out;
