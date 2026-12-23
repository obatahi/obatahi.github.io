"""RSS（/feed.xml）を書く。"""
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
import re
import xml.etree.ElementTree as ET


def write(entries, description, base, out):
    """RSS 2.0。新しい30本の題・リンク・日付だけ。本文と書き手は入れない。"""
    rss = ET.Element('rss', version='2.0')
    channel = ET.SubElement(rss, 'channel')
    for tag, value in (('title', 'obatahi'), ('link', base), ('description', description)):
        ET.SubElement(channel, tag).text = value
    jst = timezone(timedelta(hours=9))
    for number, title, _, article in sorted(entries, key=lambda e: int(e[0]), reverse=True)[:30]:
        date = re.search(r'<span>(\d{4}\.\d{2}\.\d{2})</span>', article)[1]
        item = ET.SubElement(channel, 'item')
        for tag, value in (('title', 'No. ' + number + ' ' + title), ('link', base + number + '/'),
                           ('guid', base + number + '/'),
                           ('pubDate', format_datetime(datetime.strptime(date, '%Y.%m.%d').replace(tzinfo=jst)))):
            ET.SubElement(item, tag).text = value
    ET.ElementTree(rss).write(out / 'feed.xml', encoding='utf-8', xml_declaration=True)
