"""索引の語と、その語が出る単位。"""
import re
import unicodedata

STYLE = """<style>
.archive-title { font-size: 16px; font-weight: 400; margin: 0 0 2.5em; }
.sakuin-list { list-style: none; margin: 0; padding: 0; }
.sakuin-list li { display: grid; grid-template-columns: 12em minmax(0,1fr); gap: 1em;
  align-items: baseline; padding: .4em 0; border-bottom: 1px solid rgba(22,36,27,.12); }
.sakuin-numbers { display: flex; flex-wrap: wrap; column-gap: .4em; }
.sakuin-numbers a { display: inline-flex; align-items: center; min-width: 44px; min-height: 44px;
  font-family: "Helvetica Neue",Arial,sans-serif; font-size: 11px; letter-spacing: .08em; border-bottom: none; }
.sakuin-numbers a:focus-visible { outline: 2px solid var(--moss); outline-offset: 4px; }
@media (max-width: 640px) {
  .sakuin-list li { grid-template-columns: minmax(0,1fr); gap: 0; padding: .8em 0 .2em; }
}
</style>
"""


def reading_key(reading):
    """読みの五十音順。濁点と半濁点を外し、小書きは大書き、長音は前の母音に読み替える。"""
    base = unicodedata.normalize('NFD', reading).replace('\u3099', '').replace('\u309a', '')
    base = base.translate(str.maketrans('ぁぃぅぇぉっゃゅょゎ', 'あいうえおつやゆよわ'))
    vowels = {'あ': 'あかさたなはまやらわ', 'い': 'いきしちにひみり', 'う': 'うくすつぬふむゆる',
              'え': 'えけせてねへめれ', 'お': 'おこそとのほもよろを'}
    key = ''
    for char in base:
        if char == 'ー' and key:
            char = next((vowel for vowel, row in vowels.items() if key[-1] in row), char)
        key += char
    return key, reading


def rows(entries, plain, table):
    """sakuin.tsv の語が題か本文に出る単位を引く。停止の単位は入れない。"""
    texts = []
    for number, title, _, article in sorted(entries, key=lambda e: int(e[0])):
        if 'halt' in article.split('>', 1)[0]:
            continue
        body = re.sub(r'<div class="meta label">.*?</div>|<h2\b[^>]*>.*?</h2>', '', article, flags=re.S)
        texts.append((number, (title, plain(body))))
    found = []
    for line in table.read_text().splitlines()[1:]:
        word, reading, matches, excludes = (line.split('\t') + [''] * 4)[:4]
        matches = [match for match in matches.split(',') if match]
        excludes = [exclude for exclude in excludes.split(',') if exclude]
        numbers = []
        for number, parts in texts:
            for part in parts:
                for exclude in excludes:
                    part = part.replace(exclude, '\n')
                if any(match in part for match in matches):
                    numbers.append(number)
                    break
        if word and numbers:
            found.append((reading_key(reading), word, numbers))
    return [(word, numbers) for _, word, numbers in sorted(found)]
