"""Verify preservation, canonical URLs, internal navigation and sitemap coverage."""
from build import BASE, ROOT, OUT, build, plain
from html.parser import HTMLParser
from html import escape
import re
import xml.etree.ElementTree as ET


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.urls.extend(v for k, v in attrs if k == 'href')


entries = build()
home = (OUT / 'index.html').read_text()
source = (ROOT / 'index.html').read_text()
home_articles = re.findall(r'<article\b[^>]*>.*?</article>',
                           re.sub(r'<!--.*?-->', '', home, flags=re.S), re.S)
assert len(home_articles) == len(entries)
for (number, title, description, article), home_article in zip(entries, home_articles):
    page = (OUT / number / 'index.html').read_text()
    # Individual pages preserve the entire original article byte for byte.
    assert article in page, number
    assert plain(article) == plain(home_article), number
    assert f'href="/{number}/"' in home_article, number
    assert f'<link rel="canonical" href="{BASE}{number}/">' in page, number
    assert '一覧に戻る' not in page, number
    # 本文の後に、前の番号・一覧・次の番号。端の番号にはその側がない。
    nav = re.search(r'<nav class="around" aria-label="前後の単位">.*?</nav>', page, re.S)
    assert nav and page.index('</article>') < nav.start() < page.index('</main>'), number
    around = Links()
    around.feed(nav[0])
    order = sorted((entry[0] for entry in entries), key=int)
    at = order.index(number)
    expected = ([f'/{order[at - 1]}/'] if at else []) + ['/archive/']
    expected += [f'/{order[at + 1]}/'] if at + 1 < len(order) else []
    assert around.urls == expected, number
    expected_title = escape(number + ' ' + title + ' | obatahi', quote=True)
    assert '<title>' + expected_title + '</title>' in page, number
    assert f'<meta property="og:title" content="{expected_title}">' in page, number
    assert f'<meta property="og:url" content="{BASE}{number}/">' in page, number
    assert len(re.findall(r'<article\b', page)) == 1, number
    assert 'noindex' not in page.lower(), number
    parser = Links()
    parser.feed(page)
    for href in parser.urls:
        if href.startswith('/'):
            path, _, fragment = href.partition('#')
            target = OUT / path.lstrip('/')
            if path.endswith('/'):
                target = target / 'index.html'
            assert target.exists(), href
            if fragment:
                assert f'id="{fragment}"' in target.read_text(), href

# 共有用の画像：指した先があり、1200×630。画像がなければ単位も共通の1枚を指す。
def meta(text, name):
    return re.search(f'<meta (?:property|name)="{name}" content="([^"]*)">', text)[1]


own = 0
for path in OUT.rglob('index.html'):
    if path.parent == OUT / 'write':
        continue
    text = path.read_text()
    image = meta(text, 'og:image')
    number = path.parent.name if path.parent.name.isdigit() else None
    assert image in {BASE + 'og.png'} | ({f'{BASE}og/{number}.png'} if number else set()), str(path)
    data = (OUT / image[len(BASE):]).read_bytes()
    assert data.startswith(b'\x89PNG') and data[16:24] == (1200).to_bytes(4, 'big') + (630).to_bytes(4, 'big'), image
    assert (meta(text, 'og:image:width'), meta(text, 'og:image:height')) == ('1200', '630'), str(path)
    assert meta(text, 'twitter:card') == 'summary_large_image' and meta(text, 'og:image:alt'), str(path)
    own += image != BASE + 'og.png'
print(f'Verified: share images ({own} units with their own, the rest common).')

urls = {node.text for node in ET.parse(OUT / 'sitemap.xml').iter()
        if node.tag.endswith('}loc')}
assert urls == {BASE, BASE + 'archive/', BASE + 'nehan/', BASE + 'sakuin/'} | {BASE + number + '/' for number, *_ in entries}
assert (OUT / 'nehan/index.html').read_bytes() == (ROOT / 'nehan/index.html').read_bytes()
assert 'noindex' not in (OUT / 'nehan/index.html').read_text().lower()
assert source.split('</head>', 1)[1].split('<main>', 1)[0] == home.split('</head>', 1)[1].split('<main>', 1)[0]
assert source.split('</main>', 1)[1] == home.split('</main>', 1)[1]
assert 'Sitemap: ' + BASE + 'sitemap.xml' in (OUT / 'robots.txt').read_text()
assert '<meta name="robots" content="noindex">' in (OUT / 'write/index.html').read_text()
assert BASE + 'write/' not in urls
print('Verified: all original entries, visible text, design, canonical URLs, links and sitemap coverage.')

# RSS：新しい30本。題・リンク・guid・日付だけで、書き手の欄はない。
rss = ET.parse(OUT / 'feed.xml').getroot()
assert rss.tag == 'rss' and rss.get('version') == '2.0'
items = rss.findall('channel/item')
newest = sorted((number for number, *_ in entries), key=int, reverse=True)[:30]
assert [item.findtext('link') for item in items] == [BASE + number + '/' for number in newest]
for item in items:
    assert [child.tag for child in item] == ['title', 'link', 'guid', 'pubDate']
    assert item.findtext('guid') == item.findtext('link')
    assert item.findtext('pubDate').endswith('00:00:00 +0900')
    assert (OUT / item.findtext('link')[len(BASE):] / 'index.html').exists()
assert not {'author', 'creator', 'managingEditor'} & {node.tag.split('}')[-1] for node in rss.iter()}
alternate = f'<link rel="alternate" type="application/rss+xml" title="obatahi" href="{BASE}feed.xml">'
for page in OUT.rglob('index.html'):
    assert (alternate in page.read_text()) == (page.parent != OUT / 'nehan'), str(page)
print(f'Verified: feed with {len(items)} items and autodiscovery links.')

archive = (OUT / 'archive/index.html').read_text()
assert f'<link rel="canonical" href="{BASE}archive/">' in archive
assert 'href="/archive/"' in home
rows = re.findall(r'<li>(.*?)</li>', archive, re.S)
assert len(rows) == len(entries)
for row, (number, title, _, article) in zip(rows, entries):
    date = re.search(r'<span>(\d{4}\.\d{2}\.\d{2})</span>', article)[1]
    assert f'href="/{number}/"' in row
    assert plain(row) == number + date + title
assert '<article' not in archive
print('Verified: archive order, dates, titles and links for every entry.')

# 索引：語ごとに番号の小さい順。停止の単位は載せない。件数は出さない。
sakuin = (OUT / 'sakuin/index.html').read_text()
assert f'<link rel="canonical" href="{BASE}sakuin/">' in sakuin
assert 'href="/sakuin/"' in home and '<article' not in sakuin
halts = {number for number, _, _, article in entries if 'halt' in article.split('>', 1)[0]}
for row in re.findall(r'<li>(.*?)</li>', sakuin, re.S):
    links = Links()
    links.feed(row)
    numbers = [href.strip('/') for href in links.urls]
    assert numbers and numbers == sorted(set(numbers), key=int) and not halts & set(numbers), row
    assert all((OUT / number / 'index.html').exists() for number in numbers), row
    assert plain(row).endswith(' '.join(numbers)), row
print('Verified: index rows, links and order.')
