/*
 * Symulacja backendu działająca w przeglądarce.
 *
 * Udostępnia ten sam interfejs co prawdziwy klient API (js/api.js), więc reszta aplikacji
 * nie wie, z którym z nich rozmawia. Odpowiedzi mają format z kontraktu API w README.
 * Zamiast modelu językowego używa prostych wyrażeń regularnych, a zamiast products.json
 * – małego katalogu z fikcyjnymi produktami. Służy do pracy nad interfejsem i do demonstracji.
 */
(function () {
  'use strict';

  const CATEGORIES = {
    sluchawki: {
      label: 'słuchawki',
      attributes: ['typ', 'lacznosc', 'kolor'],
      required: ['typ', 'lacznosc', 'budget_max'],
      questions: {
        typ: 'Wolisz słuchawki douszne czy nauszne?',
        lacznosc: 'Mają być bezprzewodowe czy przewodowe?',
        budget_max: 'Ile chcesz maksymalnie wydać?',
      },
      chips: {
        typ: ['Douszne', 'Nauszne'],
        lacznosc: ['Bezprzewodowe', 'Przewodowe'],
        budget_max: ['Do 150 zł', 'Do 300 zł'],
        'typ+lacznosc': ['Nauszne, bezprzewodowe', 'Douszne, bezprzewodowe'],
      },
    },
    buty: {
      label: 'buty sportowe',
      attributes: ['przeznaczenie', 'rozmiar', 'kolor'],
      required: ['przeznaczenie', 'rozmiar', 'budget_max'],
      questions: {
        przeznaczenie: 'Do czego mają służyć: do biegania, na siłownię czy na co dzień?',
        rozmiar: 'Jaki nosisz rozmiar?',
        budget_max: 'Ile chcesz maksymalnie wydać?',
      },
      chips: {
        przeznaczenie: ['Do biegania', 'Na siłownię', 'Na co dzień'],
        rozmiar: ['Rozmiar 39', 'Rozmiar 42', 'Rozmiar 44'],
        budget_max: ['Do 250 zł', 'Do 400 zł'],
        'przeznaczenie+rozmiar': ['Do biegania, rozmiar 42', 'Na co dzień, rozmiar 39'],
      },
    },
    laptopy: {
      label: 'laptopy',
      attributes: ['przeznaczenie', 'ekran'],
      required: ['przeznaczenie', 'budget_max'],
      questions: {
        przeznaczenie: 'Do czego będzie Ci służył: do nauki, do pracy czy do gier?',
        budget_max: 'Jaki masz budżet?',
      },
      chips: {
        przeznaczenie: ['Do nauki', 'Do pracy', 'Do gier'],
        budget_max: ['Do 2500 zł', 'Do 4000 zł', 'Do 6000 zł'],
        'przeznaczenie+budget_max': ['Do nauki, do 3000 zł', 'Do gier, do 5000 zł'],
      },
    },
  };

  const CATALOG = [
    // słuchawki
    { id: 's1', category: 'sluchawki', name: 'Nordtone H3', price: 189, rating: 4.6, attributes: { typ: 'nauszne', lacznosc: 'bezprzewodowe', kolor: 'czarny' }, features: ['do 40 h na baterii', 'składany pałąk'] },
    { id: 's2', category: 'sluchawki', name: 'Nordtone H1', price: 139, rating: 4.1, attributes: { typ: 'nauszne', lacznosc: 'bezprzewodowe', kolor: 'czarny' }, features: ['do 28 h na baterii', 'lekka konstrukcja'] },
    { id: 's3', category: 'sluchawki', name: 'Echo Arc 200', price: 159, rating: 4.3, attributes: { typ: 'nauszne', lacznosc: 'bezprzewodowe', kolor: 'niebieski' }, features: ['do 32 h na baterii', 'mikrofon do rozmów'] },
    { id: 's4', category: 'sluchawki', name: 'Pulse Go ANC', price: 279, rating: 4.7, attributes: { typ: 'nauszne', lacznosc: 'bezprzewodowe', kolor: 'szary' }, features: ['aktywna redukcja szumów', 'do 30 h na baterii'] },
    { id: 's5', category: 'sluchawki', name: 'Brzmik Studio One', price: 129, rating: 4.4, attributes: { typ: 'nauszne', lacznosc: 'przewodowe', kolor: 'czarny' }, features: ['kabel 3,5 mm', 'zamknięta konstrukcja'] },
    { id: 's6', category: 'sluchawki', name: 'Echo Buds Lite', price: 99, rating: 4.0, attributes: { typ: 'douszne', lacznosc: 'bezprzewodowe', kolor: 'biały' }, features: ['etui ładujące', 'odporne na zachlapania'] },
    { id: 's7', category: 'sluchawki', name: 'Nordtone Pods 2', price: 179, rating: 4.5, attributes: { typ: 'douszne', lacznosc: 'bezprzewodowe', kolor: 'czarny' }, features: ['redukcja szumów', 'do 24 h z etui'] },
    { id: 's8', category: 'sluchawki', name: 'Pulse Sport Fit', price: 149, rating: 4.2, attributes: { typ: 'douszne', lacznosc: 'bezprzewodowe', kolor: 'zielony' }, features: ['zaczepy na uszy', 'odporne na pot'] },
    { id: 's9', category: 'sluchawki', name: 'Brzmik In 5', price: 49, rating: 3.9, attributes: { typ: 'douszne', lacznosc: 'przewodowe', kolor: 'czarny' }, features: ['pilot z mikrofonem'] },
    // buty
    { id: 'b1', category: 'buty', name: 'Trakt Run 5', price: 329, rating: 4.6, sizes: [39, 46], attributes: { przeznaczenie: 'do biegania', kolor: 'czarny' }, features: ['amortyzowana podeszwa', 'siateczkowa cholewka'] },
    { id: 'b2', category: 'buty', name: 'Trakt Run Lite', price: 249, rating: 4.3, sizes: [36, 44], attributes: { przeznaczenie: 'do biegania', kolor: 'niebieski' }, features: ['waga 240 g', 'oddychająca cholewka'] },
    { id: 'b3', category: 'buty', name: 'Trakt Trail X', price: 449, rating: 4.7, sizes: [40, 47], attributes: { przeznaczenie: 'do biegania', kolor: 'zielony' }, features: ['bieżnik terenowy', 'wzmocniony nosek'] },
    { id: 'b4', category: 'buty', name: 'Miejski Krok', price: 199, rating: 4.2, sizes: [37, 45], attributes: { przeznaczenie: 'na co dzień', kolor: 'biały' }, features: ['skórzana cholewka', 'wyjmowana wkładka'] },
    { id: 'b5', category: 'buty', name: 'Miejski Krok Mid', price: 259, rating: 4.1, sizes: [40, 46], attributes: { przeznaczenie: 'na co dzień', kolor: 'szary' }, features: ['za kostkę', 'ocieplana wyściółka'] },
    { id: 'b6', category: 'buty', name: 'Siła Pro', price: 289, rating: 4.5, sizes: [38, 46], attributes: { przeznaczenie: 'na siłownię', kolor: 'czarny' }, features: ['płaska, stabilna podeszwa', 'pasek na śródstopiu'] },
    { id: 'b7', category: 'buty', name: 'Siła Base', price: 179, rating: 4.0, sizes: [36, 44], attributes: { przeznaczenie: 'na siłownię', kolor: 'czerwony' }, features: ['elastyczna podeszwa'] },
    // laptopy
    { id: 'l1', category: 'laptopy', name: 'Nova Book 15', price: 1899, rating: 4.0, attributes: { przeznaczenie: 'do nauki', ekran: '15,6 cala', kolor: 'szary' }, features: ['8 GB RAM', 'dysk 512 GB'] },
    { id: 'l2', category: 'laptopy', name: 'Nova Book 14', price: 2299, rating: 4.3, attributes: { przeznaczenie: 'do nauki', ekran: '14 cali', kolor: 'srebrny' }, features: ['16 GB RAM', 'waga 1,3 kg'] },
    { id: 'l3', category: 'laptopy', name: 'Orbis Air 13', price: 3499, rating: 4.6, attributes: { przeznaczenie: 'do nauki', ekran: '13,3 cala', kolor: 'srebrny' }, features: ['16 GB RAM', 'do 15 h na baterii'] },
    { id: 'l4', category: 'laptopy', name: 'Nova Book 15 Plus', price: 3199, rating: 4.4, attributes: { przeznaczenie: 'do pracy', ekran: '15,6 cala', kolor: 'szary' }, features: ['16 GB RAM', 'klawiatura numeryczna'] },
    { id: 'l5', category: 'laptopy', name: 'Orbis Pro 16', price: 5999, rating: 4.8, attributes: { przeznaczenie: 'do pracy', ekran: '16 cali', kolor: 'szary' }, features: ['32 GB RAM', 'matryca o wysokiej rozdzielczości'] },
    { id: 'l6', category: 'laptopy', name: 'Kruk G15', price: 4599, rating: 4.5, attributes: { przeznaczenie: 'do gier', ekran: '15,6 cala', kolor: 'czarny' }, features: ['karta graficzna do gier', 'ekran 144 Hz'] },
    { id: 'l7', category: 'laptopy', name: 'Kruk G17', price: 6999, rating: 4.6, attributes: { przeznaczenie: 'do gier', ekran: '17,3 cala', kolor: 'czarny' }, features: ['32 GB RAM', 'ekran 165 Hz'] },
  ];

  // Mała baza wiedzy symulacji: odpowiedzi i źródła odpowiadają dokumentom z backend/knowledge.
  const KB_SLUCHAWKI = 'Jak wybrać słuchawki';
  const KB_BUTY = 'Jak wybrać buty sportowe';
  const KB_LAPTOPY = 'Jak wybrać laptopa';
  const KNOWLEDGE = [
    { re: /zwrot|zwróci|oddać|odda[ćm]/, reply: 'Na zwrot masz 30 dni od otrzymania przesyłki, bez podawania przyczyny. Słuchawki douszne można zwrócić tylko w nieotwartym opakowaniu, a wymiana butów na inny rozmiar jest bezpłatna.',
      sources: [{ title: 'Zwroty', section: '', path: 'sklep/zwroty.txt' }] },
    { re: /dostaw|kurier|paczkomat|wysył|przesył/, reply: 'Dostawa kurierem trwa zwykle 1–2 dni robocze i kosztuje 14,99 zł, do paczkomatu 9,99 zł. Przy zamówieniach od 199 zł dostawa jest bezpłatna.',
      sources: [{ title: 'Dostawa', section: '', path: 'sklep/dostawa.txt' }] },
    { re: /gwarancj|reklamac/, reply: 'Wszystkie produkty mają 24 miesiące gwarancji producenta. Do laptopa można dokupić przedłużenie do 36 miesięcy za 199 zł.',
      sources: [{ title: 'Gwarancja i reklamacje', section: '', path: 'sklep/gwarancja.txt' }] },
    { re: /\brat[yach]*\b|płatno|zapłac|blik|faktur/, reply: 'Możesz zapłacić BLIK-iem, kartą, przelewem albo przy odbiorze. Od 1000 zł są dostępne raty 0% w 10 ratach.',
      sources: [{ title: 'Płatności', section: '', path: 'sklep/platnosci.txt' }] },
    { re: /redukcj|\banc\b|szum/, reply: 'Aktywna redukcja szumów to mikrofony i elektronika, które wytwarzają falę dźwiękową wygaszającą hałas. Najlepiej tłumi jednostajny, niski szum, na przykład w autobusie lub samolocie.',
      sources: [{ title: KB_SLUCHAWKI, section: `${KB_SLUCHAWKI} › Aktywna redukcja szumów (ANC)`, path: 'poradniki/sluchawki.md' },
        { title: 'Słownik pojęć', section: 'Słownik pojęć › Słuchawki', path: 'slownik.md' }] },
    { re: /kodek|ldac|aptx/, reply: 'Do muzyki najlepiej sprawdzają się kodeki aptX i LDAC, bo przesyłają więcej danych niż SBC. Muszą je jednak obsługiwać i słuchawki, i telefon.',
      sources: [{ title: KB_SLUCHAWKI, section: `${KB_SLUCHAWKI} › Kodeki Bluetooth`, path: 'poradniki/sluchawki.md' }] },
    { re: /\bdrop/, reply: 'Drop to różnica wysokości podeszwy pod piętą i pod palcami. Drop 8–12 mm jest typowy dla butów treningowych, niski drop wymaga przyzwyczajenia.',
      sources: [{ title: KB_BUTY, section: `${KB_BUTY} › Buty do biegania`, path: 'poradniki/buty-sportowe.md' }] },
    { re: /rozmiar|stop[ayę]\b|centymetr|\bcm\b/, reply: 'Zmierz stopę wieczorem od ściany do najdłuższego palca. Stopa 27 cm to rozmiar 42; jeśli wynik wypada między rozmiarami, wybierz większy.',
      sources: [{ title: KB_BUTY, section: `${KB_BUTY} › Jak dobrać rozmiar`, path: 'poradniki/buty-sportowe.md' }] },
    { re: /wymieni.*but|but.*wymieni/, reply: 'Buty do biegania warto wymienić po około 600–800 kilometrach albo gdy bieżnik jest starty, a pianka zgnieciona.',
      sources: [{ title: KB_BUTY, section: `${KB_BUTY} › Kiedy wymienić buty`, path: 'poradniki/buty-sportowe.md' }] },
    { re: /\bram\b|pamię/, reply: 'Do nauki wystarczy 8 GB RAM, ale 16 GB daje zapas na wiele kart i programów. 32 GB przydaje się przy montażu wideo i najnowszych grach.',
      sources: [{ title: KB_LAPTOPY, section: `${KB_LAPTOPY} › Pamięć RAM`, path: 'poradniki/laptopy.md' }] },
    { re: /kart[aęy] graficzn/, reply: 'Do nowych gier potrzebna jest osobna karta graficzna. Zintegrowana wystarczy do nauki, pracy i prostych gier.',
      sources: [{ title: KB_LAPTOPY, section: `${KB_LAPTOPY} › Laptop do gier`, path: 'poradniki/laptopy.md' }] },
    { re: /obsług|kontakt|telefon|e-?mail|godzin.*otwar|salon/, reply: 'Obsługa klienta odpowiada od poniedziałku do piątku w godzinach 8:00–18:00 i w soboty 9:00–14:00. Salon w Krakowie jest otwarty od poniedziałku do soboty w godzinach 10:00–20:00.',
      sources: [{ title: 'O sklepie i kontakt', section: '', path: 'sklep/o-sklepie.txt' }] },
  ];
  const NO_KNOWLEDGE = 'Nie mam tej informacji w bazie wiedzy. Mogę pomóc w wyborze słuchawek, butów sportowych lub laptopa albo odpowiedzieć na pytania o dostawę, zwroty, gwarancję i płatności.';

  // Pytanie bez związku z zakupami (np. o pogodę) to prośba spoza zakresu, a nie pytanie do bazy wiedzy.
  const SHOPPING_WORDS = /sklep|zamówien|produkt|towar|cen[aęy]|koszt|płac|dostaw|zwrot|gwaranc|ekran|bateri|wag[aię]|waż|model|rozmiar|kolor|salon|obsług|rabat|promocj/;
  const isQuestion = (raw, t) => /\?\s*$/.test(raw) || /^(czym|czy|jak|jaki|jaka|jakie|ile|co|kiedy|gdzie|dlaczego|który|która|które)\b/.test(t);

  const MAX_QUESTIONS = 3;
  const MAX_FAILED = 3;
  const ANY = 'dowolny';

  const EXAMPLES = ['Słuchawki do 200 zł', 'Buty do biegania, rozmiar 42', 'Laptop do nauki do 3000 zł'];
  const MOCK_TRANSCRIPTS = [
    'Chcę słuchawki do 200 zł.',
    'Nauszne, bezprzewodowe, czarne.',
    'Coś tańszego.',
    'Szukam butów do biegania, rozmiar 42.',
    'Do 400 zł.',
    'Laptop do nauki do 3000 zł.',
  ];

  // ---------- rozpoznawanie wypowiedzi (w prawdziwym systemie robi to LLM) ----------

  const norm = (text) => text.toLowerCase().replace(/\s+/g, ' ').trim();

  function detectCategory(t) {
    if (/słuchaw|sluchaw|nauszn|douszn|pchełk/.test(t)) return 'sluchawki';
    if (/\bbut(y|ów|ach)?\b|obuwi|adidas|sneaker/.test(t)) return 'buty';
    if (/laptop|notebook|komputer/.test(t)) return 'laptopy';
    return null;
  }

  function detectBudget(t, askingBudget) {
    const m = t.match(/(?:do|max|maks\.?|maksymalnie|poniżej|budżet(?:em)?|około|ok\.?)\s*(\d[\d\s]{0,6})\s*(?:zł|zl|pln|złotych)?/)
      || t.match(/(\d[\d\s]{0,6})\s*(?:zł|zl|pln|złotych)/);
    if (m) return parseInt(m[1].replace(/\s/g, ''), 10);
    if (askingBudget) {
      const bare = t.match(/^\D*(\d{2,6})\D*$/);
      if (bare && parseInt(bare[1], 10) >= 50) return parseInt(bare[1], 10);
    }
    return null;
  }

  function detectColor(t) {
    const map = [
      [/czarn/, 'czarny'], [/biał|bial/, 'biały'], [/szar|grafit/, 'szary'], [/srebrn/, 'srebrny'],
      [/niebiesk|granat/, 'niebieski'], [/czerwon/, 'czerwony'], [/zielon/, 'zielony'], [/różow|rozow/, 'różowy'],
    ];
    const hit = map.find(([re]) => re.test(t));
    return hit ? hit[1] : null;
  }

  function detectAttributes(category, t, asking) {
    const found = {};
    if (category === 'sluchawki') {
      if (/douszn|dokanałow|pchełk/.test(t)) found.typ = 'douszne';
      else if (/nauszn|wokółuszn|nakładan/.test(t)) found.typ = 'nauszne';
      if (/bezprzewod|bluetooth|\bbt\b/.test(t)) found.lacznosc = 'bezprzewodowe';
      else if (/przewod|kabl|jack/.test(t)) found.lacznosc = 'przewodowe';
    }
    if (category === 'buty') {
      if (/biega|bieg|run|trail/.test(t)) found.przeznaczenie = 'do biegania';
      else if (/siłown|silown|trening|ćwicz/.test(t)) found.przeznaczenie = 'na siłownię';
      else if (/co dzień|codzien|miast|spacer/.test(t)) found.przeznaczenie = 'na co dzień';
      const size = t.match(/rozmiar\w*\s*(\d{2})/) || (asking.includes('rozmiar') && t.match(/\b(3[4-9]|4[0-9])\b/));
      if (size) found.rozmiar = parseInt(size[1], 10);
    }
    if (category === 'laptopy') {
      if (/nauk|studi|szkoł|szkol/.test(t)) found.przeznaczenie = 'do nauki';
      else if (/gier|\bgry\b|gaming|granie/.test(t)) found.przeznaczenie = 'do gier';
      else if (/prac|biur/.test(t)) found.przeznaczenie = 'do pracy';
      const screen = t.match(/(13|14|15|16|17)(?:[,.]\d)?\s*(?:cal|"|”)/);
      if (screen) found.ekran = `${screen[1]} cali`;
    }
    const color = detectColor(t);
    if (color && category !== 'laptopy') found.kolor = color;
    return found;
  }

  const isEndIntent = (t) => /rezygnuj|rezygnacj|zakończ|zakoncz|\bkoniec\b|anuluj|to wszystko|nie chcę już|nie chce juz/.test(t);
  const isDontKnow = (t) => /nie wiem|obojętn|obojetn|dowoln|wszystko jedno|bez znaczenia|nieważne|niewazne/.test(t);
  const isCheaper = (t) => /tańsz|tansz|taniej|za drogo|za drogie/.test(t);

  // ---------- sesje ----------

  const sessions = new Map();

  function newSession() {
    return { category: null, budget_max: null, budgetAny: false, attributes: {}, asked: 0, asking: [], failed: 0, lastProducts: [], lastActivity: Date.now() };
  }

  function getSession(id, cfg) {
    let s = sessions.get(id);
    if (!s) { s = newSession(); sessions.set(id, s); }
    if (Date.now() - s.lastActivity > cfg.sessionTimeoutMs) {
      sessions.delete(id);
      throw new window.ApiError('session_expired');
    }
    s.lastActivity = Date.now();
    return s;
  }

  function missingOf(s) {
    if (!s.category) return [];
    return CATEGORIES[s.category].required.filter((key) => {
      if (key === 'budget_max') return s.budget_max == null && !s.budgetAny;
      return s.attributes[key] == null;
    });
  }

  function requirementsOf(s) {
    const attributes = {};
    if (s.category) CATEGORIES[s.category].attributes.forEach((k) => { attributes[k] = s.attributes[k] ?? null; });
    return { category: s.category, budget_max: s.budget_max, attributes };
  }

  // ---------- wyszukiwanie (w prawdziwym systemie: recommender.py) ----------

  function matches(p, s, ignoreBudget) {
    if (p.category !== s.category) return false;
    if (!ignoreBudget && s.budget_max != null && p.price > s.budget_max) return false;
    const req = CATEGORIES[s.category].required.filter((k) => k !== 'budget_max');
    return req.every((k) => {
      const want = s.attributes[k];
      if (want == null || want === ANY) return true;
      if (k === 'rozmiar') return p.sizes && want >= p.sizes[0] && want <= p.sizes[1];
      return p.attributes[k] === want;
    });
  }

  function score(p, s) {
    let points = p.rating;
    const color = s.attributes.kolor;
    if (color && color !== ANY && p.attributes.kolor === color) points += 2;
    if (s.attributes.ekran && p.attributes.ekran && p.attributes.ekran.startsWith(s.attributes.ekran.slice(0, 2))) points += 1.5;
    if (s.budget_max) points += 0.8 * (p.price / s.budget_max); // lepszy sprzęt w ramach budżetu
    return points;
  }

  const fmt = (n) => `${n.toLocaleString('pl-PL')} zł`;

  function reasonFor(p, s) {
    const parts = [];
    if (s.budget_max) {
      const left = s.budget_max - p.price;
      parts.push(left > 0 ? `${fmt(left)} poniżej budżetu` : 'dokładnie w budżecie');
    }
    const color = s.attributes.kolor;
    if (color && color !== ANY) {
      parts.push(p.attributes.kolor === color ? `ma wybrany kolor (${color})` : `jest w kolorze ${p.attributes.kolor}, a nie ${color}`);
    }
    if (p.features && p.features[0]) parts.push(p.features[0]);
    const text = parts.join(', ');
    return text.charAt(0).toUpperCase() + text.slice(1) + '.';
  }

  function publicProduct(p, s) {
    const attributes = { ...p.attributes };
    if (p.sizes) attributes.rozmiar = `${p.sizes[0]}–${p.sizes[1]}`;
    return { id: p.id, category: p.category, name: p.name, price: p.price, rating: p.rating, attributes, features: p.features || [], reason: reasonFor(p, s), image: null };
  }

  // ---------- odpowiedzi ----------

  function response(s, extra) {
    return Object.assign({
      reply: '',
      state: 'asking',
      requirements: requirementsOf(s),
      missing: missingOf(s),
      asking_about: [],
      products: [],
      suggestions: [],
      sources: [],
      failed_attempts: s.failed,
    }, extra);
  }

  function askNext(s) {
    const missing = missingOf(s);
    const cat = CATEGORIES[s.category];
    const asking = missing.slice(0, 2);
    s.asking = asking;
    s.asked += 1;
    const question = asking.map((k) => cat.questions[k]).join(' ');
    const lead = s.asked === 1 ? `Jasne, szukamy: ${cat.label}. ` : '';
    const chips = (cat.chips[asking.join('+')] || cat.chips[asking[0]] || []).concat(['Nie wiem']);
    return response(s, { reply: lead + question, state: 'asking', asking_about: asking, suggestions: chips });
  }

  async function search(s, onStatus, wait) {
    onStatus('searching');
    await wait();
    const found = CATALOG.filter((p) => matches(p, s, false))
      .sort((a, b) => score(b, s) - score(a, s))
      .slice(0, 3);
    s.asking = [];

    if (!found.length) {
      const nearest = CATALOG.filter((p) => matches(p, s, true)).sort((a, b) => a.price - b.price)[0];
      if (nearest && s.budget_max != null) {
        return response(s, {
          state: 'no_results',
          reply: `Nie mam takich produktów do ${fmt(s.budget_max)}. Najtańszy pasujący, ${nearest.name}, kosztuje ${fmt(nearest.price)}. Podnieść budżet?`,
          suggestions: [`Tak, do ${fmt(nearest.price)}`, 'Zmień wymagania'],
        });
      }
      return response(s, {
        state: 'no_results',
        reply: 'Nie mam produktów o takich parametrach. Spróbuj zmienić rozmiar, przeznaczenie albo typ.',
        suggestions: ['Zmień wymagania'],
      });
    }

    onStatus('writing');
    await wait();
    s.lastProducts = found;
    const best = found[0];
    const count = found.length === 1 ? 'jedną propozycję' : `${found.length} propozycje`;
    const budget = s.budget_max ? ` w Twoim budżecie` : '';
    return response(s, {
      state: 'recommending',
      reply: `Mam ${count}${budget}. Najlepiej pasuje ${best.name}: ${reasonFor(best, s).charAt(0).toLowerCase() + reasonFor(best, s).slice(1)}`,
      products: found.map((p) => publicProduct(p, s)),
      suggestions: ['Coś tańszego', 'Zmień wymagania'],
    });
  }

  function summaryText(s) {
    if (!s.category) return '';
    const parts = [CATEGORIES[s.category].label];
    if (s.budget_max) parts.push(`do ${fmt(s.budget_max)}`);
    Object.values(s.attributes).forEach((v) => { if (v != null && v !== ANY) parts.push(String(v)); });
    return parts.join(', ');
  }

  // ---------- klient ----------

  function createMockApi(cfg) {
    const debug = { failNetwork: false, failLlm: false, slow: false, failStt: false, noSpeech: false, failTts: false };
    let sttTurn = 0;
    const wait = () => {
      const [min, max] = cfg.mockDelayMs;
      const ms = debug.slow ? 4000 : min + Math.random() * (max - min);
      return new Promise((r) => setTimeout(r, ms));
    };

    async function guard(onStatus) {
      onStatus('analyzing');
      await wait();
      if (debug.failNetwork) throw new window.ApiError('network');
      if (debug.failLlm) {
        onStatus('retrying');
        await wait();
        throw new window.ApiError('llm_unavailable');
      }
    }

    async function sendMessage({ sessionId, message }, { onStatus = () => {} } = {}) {
      await guard(onStatus);
      const s = getSession(sessionId, cfg);
      const t = norm(message);

      if (isEndIntent(t)) {
        const summary = summaryText(s);
        sessions.delete(sessionId);
        return response(newSession(), {
          state: 'ended',
          end_reason: 'user',
          reply: summary ? `Rozumiem, kończę wyszukiwanie. Zebrane wymagania: ${summary}. Do zobaczenia!` : 'Rozumiem, kończę rozmowę. Do zobaczenia!',
        });
      }

      // pytanie o wiedzę: odpowiedź z bazy wiedzy ze źródłami (w backendzie: RAG)
      if (isQuestion(message.trim(), t)) {
        const entry = KNOWLEDGE.find((k) => k.re.test(t));
        const looksLikeSearch = detectCategory(t) && /szuka|chc[ęe]|macie|w ofercie|polec|pokaż|potrzebuj|do \d/.test(t);
        const aboutShopping = detectCategory(t) || SHOPPING_WORDS.test(t);
        if (entry || (aboutShopping && !looksLikeSearch)) {
          onStatus('retrieving');
          await wait();
          s.failed = 0;
          return response(s, {
            state: 'answering',
            reply: entry ? entry.reply : NO_KNOWLEDGE,
            sources: entry ? entry.sources : [],
            suggestions: s.category ? [] : EXAMPLES,
          });
        }
      }

      // zmiana kategorii oznacza nowe wyszukiwanie
      const category = detectCategory(t);
      if (category && category !== s.category) {
        const keptBudget = s.category === null ? s.budget_max : null;
        Object.assign(s, newSession(), { category, budget_max: keptBudget, lastActivity: Date.now(), failed: 0 });
      }

      let understood = Boolean(category);
      const budget = detectBudget(t, s.asking.includes('budget_max'));
      if (budget) { s.budget_max = budget; s.budgetAny = false; understood = true; }

      if (s.category) {
        const attrs = detectAttributes(s.category, t, s.asking);
        if (Object.keys(attrs).length) { Object.assign(s.attributes, attrs); understood = true; }

        if (isDontKnow(t) && s.asking.length) {
          s.asking.forEach((k) => {
            if (k === 'budget_max') { if (s.budget_max == null) s.budgetAny = true; }
            else if (s.attributes[k] == null) s.attributes[k] = ANY;
          });
          understood = true;
        }

        if (isCheaper(t) && s.lastProducts.length) {
          const cheapest = Math.min(...s.lastProducts.map((p) => p.price));
          s.budget_max = Math.max(0, cheapest - 1);
          understood = true;
        }

        if (/zmień wymagania|zmien wymagania/.test(t)) {
          return response(s, { reply: 'Jasne. Napisz, co zmienić, np. budżet, kolor albo typ.', state: 'asking', suggestions: [] });
        }
      }

      if (!understood) {
        s.failed += 1;
        if (s.failed >= MAX_FAILED) {
          sessions.delete(sessionId);
          return response(newSession(), {
            state: 'ended',
            end_reason: 'failed_attempts',
            reply: 'Nie udało mi się ustalić, czego szukasz, więc przerywam wyszukiwanie. Zacznij nową rozmowę i napisz na przykład „słuchawki do 200 zł”.',
            failed_attempts: MAX_FAILED,
          });
        }
        const reply = s.category
          ? `Nie zrozumiałem odpowiedzi. ${s.asking.length ? CATEGORIES[s.category].questions[s.asking[0]] : 'Napisz, co mam zmienić.'}`
          : 'Pomagam w wyborze słuchawek, butów sportowych i laptopów. Napisz, czego szukasz i ile chcesz wydać.';
        return response(s, {
          state: 'out_of_scope',
          reply,
          suggestions: s.category ? (CATEGORIES[s.category].chips[s.asking[0]] || []).concat(['Nie wiem']) : EXAMPLES,
          asking_about: s.asking,
        });
      }

      s.failed = 0;
      if (!s.category) {
        return response(s, {
          state: 'asking',
          reply: 'Czego szukasz: słuchawek, butów sportowych czy laptopa?',
          suggestions: ['Słuchawki', 'Buty sportowe', 'Laptop'],
        });
      }
      if (missingOf(s).length && s.asked < MAX_QUESTIONS) return askNext(s);
      return search(s, onStatus, wait);
    }

    async function selectProduct({ sessionId, productId }, { onStatus = () => {} } = {}) {
      await guard(onStatus);
      const s = getSession(sessionId, cfg);
      const product = CATALOG.find((p) => p.id === productId);
      if (!product) throw new window.ApiError('server');
      return response(s, {
        state: 'selected',
        reply: `Dobry wybór. ${product.name} za ${fmt(product.price)} spełnia Twoje wymagania.`,
        selected_product: publicProduct(product, s),
      });
    }

    async function endSession(sessionId) {
      sessions.delete(sessionId);
    }

    // Symulacja rozpoznawania mowy: zwraca kolejne zdania przykładowej rozmowy,
    // niezależnie od treści nagrania. Prawdziwe rozpoznawanie daje tryb stt: 'api'.
    async function transcribe(blob, { onStatus = () => {} } = {}) {
      onStatus('transcribing');
      await wait();
      if (debug.failNetwork) throw new window.ApiError('network');
      if (debug.failStt) throw new window.ApiError('stt_unavailable', 'Model rozpoznawania mowy nie jest załadowany.');
      if (!blob || !blob.size) throw new window.ApiError('audio_invalid', 'Plik jest pusty.');
      if (debug.noSpeech) throw new window.ApiError('no_speech', 'W nagraniu słychać tylko ciszę.');
      const text = MOCK_TRANSCRIPTS[sttTurn % MOCK_TRANSCRIPTS.length];
      sttTurn += 1;
      return { text, language: 'pl', confidence: 0.93, duration_s: null, processing_ms: 600 };
    }

    // Symulacja syntezy mowy: zamiast pliku WAV zwraca tekst dla syntezatora przeglądarki.
    async function synthesize({ text, speed }) {
      await new Promise((r) => setTimeout(r, debug.slow ? 2000 : 150));
      if (debug.failNetwork) throw new window.ApiError('network');
      if (debug.failTts) throw new window.ApiError('tts_unavailable', 'Model syntezy mowy nie jest załadowany.');
      if (!text || !text.trim()) throw new window.ApiError('text_empty', 'Brak tekstu do przeczytania.');
      if (text.length > (cfg.maxTtsChars || 1000)) throw new window.ApiError('text_too_long', 'Tekst jest za długi.');
      return { audio_url: null, duration_s: null, cached: false, speech: { text, rate: speed || 1 } };
    }

    async function health() {
      if (debug.failNetwork) throw new window.ApiError('network');
      return { ok: true };
    }

    function expireSession(sessionId) {
      const s = sessions.get(sessionId);
      if (s) s.lastActivity = 0;
    }

    return { kind: 'mock', sendMessage, selectProduct, endSession, transcribe, synthesize, health, debug, expireSession };
  }

  window.createMockApi = createMockApi;
})();
