#!/usr/bin/env python3
"""Hazırlık ve afet duyurularını RSS/Atom kaynaklarından toplar, haberler.json yazar.
Yalnızca başlık, kısa etiket, kaynak, tarih ve bağlantı saklanır; haber metni kopyalanmaz.
Yabancı başlıklar ücretsiz MyMemory çeviri servisiyle Türkçeye çevrilir (anahtar gerekmez)."""
import json, re, sys, time, html, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone, timedelta

UA = {'User-Agent': 'Mozilla/5.0 (compatible; AcilDurumToplulugu-haberler/1.0; +https://acildurumtoplulugu.github.io/)'}
GN = 'https://news.google.com/rss/search?hl=tr&gl=TR&ceid=TR:tr&q='
GNE = 'https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q='
SOURCES = [
  # (bölge, etiket, url, dil, en fazla öğe, filtre)
  ('tr', 'AFAD ile ilgili haberler', GN + urllib.parse.quote('AFAD when:7d'), 'tr', 8, None),
  ('tr', 'Kızılay afet haberleri', GN + urllib.parse.quote('Kızılay afet when:7d'), 'tr', 5, None),
  ('tr', 'Meteoroloji uyarıları', GN + urllib.parse.quote('Meteoroloji turuncu kod OR "sarı kod" uyarı when:3d'), 'tr', 6, None),
  ('tr', 'Kandilli ve deprem açıklamaları', GN + urllib.parse.quote('Kandilli deprem açıklama when:7d'), 'tr', 5, None),
  ('dunya', 'GDACS küresel afet uyarısı', 'https://www.gdacs.org/xml/rss.xml', 'en', 10, 'gdacs'),
  ('dunya', 'USGS önemli depremler', 'https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/significant_week.atom', 'en', 6, None),
  ('dunya', 'ReliefWeb afet bildirimleri', 'https://reliefweb.int/disasters/rss.xml', 'en', 8, None),
  ('dunya', 'Dünya Sağlık Örgütü (WHO)', 'https://www.who.int/rss-feeds/news-english.xml', 'en', 5, 'who'),
  ('dunya', 'ABD Afet Yönetimi (FEMA) haberleri', GNE + urllib.parse.quote('FEMA disaster when:7d'), 'en', 4, None),
  ('dunya', 'Dünyadan hazırlık önerileri', GNE + urllib.parse.quote('"emergency preparedness" tips when:7d'), 'en', 5, None),
  ('dunya', 'Japonya afet haberleri', GNE + urllib.parse.quote('Japan earthquake OR tsunami OR typhoon warning when:7d'), 'en', 4, None),
]
WHO_KW = re.compile(r'outbreak|emergenc|disaster|earthquake|flood|cholera|epidemic|pandemic|heat|cyclone|crisis', re.I)

def get(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def clean(s):
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))
    return re.sub(r'\s+', ' ', s).strip()

def pdate(s):
    if not s: return None
    try:
        d = parsedate_to_datetime(s)
    except Exception:
        try: d = datetime.fromisoformat(s.replace('Z', '+00:00'))
        except Exception: return None
    if d.tzinfo is None: d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc)

def parse(raw):
    root = ET.fromstring(raw)
    out = []
    for it in root.iter():
        tag = it.tag.split('}')[-1]
        if tag not in ('item', 'entry'): continue
        f = {}
        for ch in it:
            n = ch.tag.split('}')[-1]
            if n == 'link':
                f['link'] = ch.get('href') or (ch.text or '').strip() or f.get('link')
            elif n in ('title', 'pubDate', 'published', 'updated', 'date', 'alertlevel', 'country'):
                f.setdefault(n, (ch.text or '').strip())
            elif n == 'source':
                f['source'] = (ch.text or '').strip()
        out.append(f)
    return out

def translate(text, cache, budget):
    if text in cache: return cache[text]
    if budget[0] <= 0: return None
    try:
        u = 'https://api.mymemory.translated.net/get?' + urllib.parse.urlencode({'q': text[:450], 'langpair': 'en|tr'})
        j = json.loads(get(u, 20))
        t = clean((j.get('responseData') or {}).get('translatedText') or '')
        if j.get('responseStatus') == 200 and t and 'MYMEMORY WARNING' not in t.upper() and 'QUERY LENGTH' not in t.upper():
            budget[0] -= len(text); cache[text] = t; time.sleep(1); return t
    except Exception as e:
        print('çeviri hatası:', e, file=sys.stderr)
    return None

def main(path='haberler.json'):
    try: old = json.load(open(path, encoding='utf-8'))
    except Exception: old = {}
    cache = old.get('ceviri', {})
    budget = [4000]  # günlük ücretsiz kotayı aşmamak için çalıştırma başına karakter sınırı
    now = datetime.now(timezone.utc)
    items, report = [], []
    for reg, label, url, lang, mx, flt in SOURCES:
        try:
            ents = parse(get(url))
        except Exception as e:
            report.append(f'HATA {label}: {e}'); continue
        n = 0
        print('DEBUG', label, 'öğe:', len(ents), '|', (ents[0] if ents else {}))
        for e in ents:
            title = clean(e.get('title')); link = e.get('link')
            if not title or not link: continue
            if flt == 'gdacs' and e.get('alertlevel', '').lower() == 'green' and 'turkey' not in (title + e.get('country', '')).lower() and n >= 3: continue
            if flt == 'who' and not WHO_KW.search(title): continue
            d = pdate(e.get('pubDate') or e.get('published') or e.get('updated') or e.get('date')) or now
            if now - d > timedelta(days=21): continue
            src = label
            if e.get('source') and 'news.google' in link:
                src = e['source']; title = re.sub(r'\s+-\s+' + re.escape(e['source']) + r'$', '', title)
            it = {'b': reg, 'd': d.strftime('%Y-%m-%dT%H:%MZ'), 'u': link, 'k': src, 'e': label}
            if lang == 'tr':
                it['t'] = title
            else:
                tr = translate(title, cache, budget)
                it['t'] = tr or title; it['o'] = title; it['c'] = bool(tr)
            items.append(it); n += 1
            if n >= mx: break
        report.append(f'{label}: {n}')
    seen, uniq = set(), []
    for it in sorted(items, key=lambda x: x['d'], reverse=True):
        key = it['u'].split('?')[0] if 'news.google' not in it['u'] else it['t'].lower()[:60]
        if key in seen: continue
        seen.add(key); uniq.append(it)
    if not uniq and old.get('haberler'):
        print('Hiç öğe alınamadı; eski veri korunuyor'); return
    used = {it['o'] for it in uniq if it.get('o')}
    cache = {k: v for k, v in cache.items() if k in used}
    data = {'guncelleme': now.strftime('%Y-%m-%dT%H:%MZ'), 'haberler': uniq[:80], 'ceviri': cache}
    json.dump(data, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('\n'.join(report)); print('toplam', len(uniq))

if __name__ == '__main__':
    main(*sys.argv[1:])
