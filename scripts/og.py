"""共有用の画像（1200×630）。Pillow と Noto Serif CJK JP がなければ呼び出し側が共通の画像を使う。

`python3 scripts/og.py` は共通の画像 og.png を作り直す。書体は OBATAHI_FONT で指せる。
"""
from pathlib import Path
import os
import re

ROOT = Path(__file__).resolve().parents[1]
SIZE = (1200, 630)
PAPER, INK, MOSS = '#f1f0e9', '#16241b', '#45654e'
LEFT = 96
WIDTH = SIZE[0] - LEFT * 2
# 大きい順。(文字の大きさ, その大きさで許す行数)
STEPS = ((72, 3), (56, 3), (44, 4), (36, 4), (30, 5))
NO_START = '、。，．・：；？！」』）】〕〉》ーぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮ…‥々〜～”’,.)]!?:;'
NO_END = '「『（【〔〈《“‘(['
FONTS = ('/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc',)


def font_loader():
    from PIL import ImageFont
    for path in ([os.environ['OBATAHI_FONT']] if os.environ.get('OBATAHI_FONT') else FONTS):
        if not os.path.exists(path):
            continue
        # 一つのファイルに各国の字形が入っているので、名前で日本語を選ぶ。
        for index in range(16):
            try:
                family = ImageFont.truetype(path, 30, index=index).getname()[0]
            except OSError:
                break
            if family == 'Noto Serif CJK JP':
                return lambda size: ImageFont.truetype(path, size, index=index)
    raise OSError('Noto Serif CJK JP がありません')


def chunks(text):
    """改行できる単位に分ける。英数字の語は割らず、行頭と行末の禁則を守る。"""
    joined = []
    for token in re.findall(r'[A-Za-z0-9][A-Za-z0-9\'’.,\-]*|.', text, re.S):
        if joined and (token[0] in NO_START or joined[-1][-1] in NO_END):
            joined[-1] += token
        else:
            joined.append(token)
    return joined


def wrap(text, font):
    lines = ['']
    for chunk in chunks(text):
        if font.getlength((lines[-1] + chunk).rstrip()) <= WIDTH:
            lines[-1] += chunk
        elif font.getlength(chunk) <= WIDTH:
            lines.append(chunk.lstrip())
        else:
            return None
    return [line.rstrip() for line in lines if line.strip()]


def fit(title, font_of):
    for size, limit in STEPS:
        lines = wrap(title, font_of(size))
        if lines and len(lines) <= limit:
            return size, lines
    return None


def canvas():
    from PIL import Image, ImageDraw
    image = Image.new('RGB', SIZE, PAPER)
    return image, ImageDraw.Draw(image)


def render(units, folder):
    """units は (番号, 日付, 題)。描けた番号の集合を返す。題が収まらない単位は含めない。"""
    font_of = font_loader()
    small = font_of(30)
    folder.mkdir(parents=True, exist_ok=True)
    drawn = set()
    for number, date, title in units:
        path = folder / (number + '.png')
        try:
            fitted = fit(title, font_of)
            if not fitted:
                continue
            size, lines = fitted
            image, draw = canvas()
            draw.text((LEFT, 108), f'No. {number}　{date}', font=small, fill=MOSS, anchor='ls')
            draw.text((LEFT, 554), 'obatahi', font=small, fill=MOSS, anchor='ls')
            font = font_of(size)
            leading = round(size * 1.65)
            top = 315 - leading * len(lines) / 2
            for row, line in enumerate(lines):
                draw.text((LEFT, top + leading * (row + 0.5)), line, font=font, fill=INK, anchor='lm')
            image.save(path, optimize=True)
            drawn.add(number)
        except Exception as error:
            path.unlink(missing_ok=True)
            print(f'No. {number} の画像は作れません: {error}')
    return drawn


if __name__ == '__main__':
    image, draw = canvas()
    draw.text((LEFT, 315), 'obatahi', font=font_loader()(72), fill=MOSS, anchor='lm')
    image.save(ROOT / 'og.png', optimize=True)
    print('Wrote ' + str(ROOT / 'og.png'))
