"""Build a self-contained GitHub profile from public data and the current avatar."""
import argparse
import json
import os
import re
import time
from datetime import date
from functools import lru_cache
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
LOGIN = 'Knight5128'
API = f'https://api.github.com/users/{LOGIN}'
BG, TEXT, MUTED = '#101620', '#f5deb0', '#92a2ba'
MINT, CORAL, BLUE = '#7aebcc', '#ff9285', '#a5d9ff'
LEVELS = ['#243142', '#225754', '#258978', '#4ac5a6', '#96f8cb']
S = 2


def fetch(url):
    headers = {'User-Agent': 'Knight5128-profile', 'Accept-Language': 'en-US'}
    if url.startswith('https://api.github.com/') and os.getenv('GITHUB_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GITHUB_TOKEN']
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers=headers), timeout=25) as response:
                return response.read()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if 'data-date' in attr and 'data-level' in attr:
            self.days[date.fromisoformat(attr['data-date'])] = int(attr['data-level'])


def activity(html):
    parser = Calendar()
    parser.feed(html)
    count = re.search(r'([\d,]+)\s+contributions?\s+in the last year', html)
    if not count or len(parser.days) < 365:
        raise ValueError('Incomplete GitHub contribution calendar')
    return int(count[1].replace(',', '')), parser.days


def load(snapshot=None):
    def read(name, url):
        return (snapshot / name).read_bytes() if snapshot else fetch(url)

    user = json.loads(read('user.json', API))
    if user['login'] != LOGIN or not user['avatar_url'].startswith('https://avatars.githubusercontent.com/'):
        raise ValueError('Unexpected GitHub profile')
    repos = []
    page = 1
    while True:
        batch = json.loads(read('repos.json' if page == 1 else f'repos{page}.json',
                                f'{API}/repos?type=owner&per_page=100&page={page}'))
        repos.extend(r for r in batch if not r['private'])
        if len(batch) < 100:
            break
        page += 1
    portrait = read('avatar', user['avatar_url'] + ('&' if '?' in user['avatar_url'] else '?') + 's=460')
    html = read('calendar.html', f'https://github.com/users/{LOGIN}/contributions').decode()
    return user, repos, Image.open(BytesIO(portrait)).convert('RGB'), activity(html)


def stats(user, repos):
    own = [r for r in repos if not r['fork']]
    return [
        ('Public repos', len(repos)), ('Non-forks', len(own)),
        ('Stars earned', sum(r['stargazers_count'] for r in own)),
        ('Forks earned', sum(r['forks_count'] for r in own)),
        ('Followers', user['followers']), ('Following', user['following'])
    ]


@lru_cache(None)
def font(size, bold=False):
    for name in (('DejaVuSansMono-Bold.ttf', 'consolab.ttf') if bold
                 else ('DejaVuSansMono.ttf', 'consola.ttf')):
        try:
            return ImageFont.truetype(name, size * S)
        except OSError:
            pass
    raise RuntimeError('Install DejaVu Sans Mono or Consolas')


class Card:
    def __init__(self):
        self.im = Image.new('RGB', (1200*S, 680*S), BG)
        self.draw = ImageDraw.Draw(self.im)

    def box(self, x, y, w, h, color):
        self.draw.rectangle((x*S, y*S, (x+w)*S-1, (y+h)*S-1), fill=color)

    def text(self, x, y, value, color=TEXT, size=22, bold=False, right=False):
        f = font(size, bold)
        self.draw.text((x*S, y*S), value, font=f, fill=color, anchor='rm' if right else 'lm')
        return self.draw.textlength(value, f) / S

    def row(self, x, end, y, key, value, number=False):
        left = x + self.text(x, y, key, '#eac18e', 21)
        value = f'{value:,}' if number else str(value)
        size = 22
        while font(size, number).getlength(value)/S > end-left-34 and size > 16:
            size -= 1
        if font(size, number).getlength(value)/S > end-left-24:
            raise ValueError(f'Text too wide for {key}')
        right = end-self.text(end, y, value, BLUE if number else TEXT, size, number, True)
        for pos in range(int(left)+12, int(right)-9, 10):
            self.box(pos, y+5, 2, 2, '#566177')

    def section(self, y, label):
        length = self.text(542, y, label, CORAL, 23, True)
        for pos in range(int(560+length), 1154, 13):
            self.box(pos, y, 9, 2, '#455369')

    def portrait(self, image):
        # Rectangular cells compensate for the aspect ratio of monospace glyphs.
        square = ImageOps.fit(image, (448, 448))
        thumb = square.resize((56, 32), Image.Resampling.LANCZOS)
        gray = square.convert('L')
        light = ImageOps.autocontrast(thumb.convert('L'), cutoff=1)
        ramp = " .:;i+*x%#@"
        for j in range(32):
            for i in range(56):
                dx, dy = min(i, 55-i)*8, min(j, 31-j)*14
                if dx + dy < 45:
                    continue
                rgb = thumb.getpixel((i, j))
                lum = light.getpixel((i, j))/255
                glyph = ramp[round(lum*(len(ramp)-1))]
                ink = tuple(min(255, max(0, int(1.5*c - .5*sum(rgb)/3 + 28))) for c in rgb)
                x, y = 43+i*8, 43+j*14
                # Preserve tiny reflections that disappear during downsampling.
                if lum < .55 and gray.crop((i*8, j*14, i*8+8, j*14+14)).getextrema()[1] > 210:
                    glyph, ink = '*', '#fff3e6'
                self.box(x, y, 8, 14, tuple(int(c*.19 + b*.81) for c,b in zip(rgb,(12,18,29))))
                self.draw.text(((x+4)*S,(y+7)*S),glyph,ink,font(14, True),anchor='mm')
        for x, sx in [(39,1), (491,-1)]:
            for y, sy in [(39,1), (491,-1)]:
                self.box(x if sx==1 else x-21,y,24,3,MINT)
                self.box(x,y if sy==1 else y-21,3,24,MINT)

    def calendar(self, count, days):
        self.text(41, 546, f'{count:,} contributions', MINT, 20, True)
        self.text(491, 546, 'past year', MUTED, 18, right=True)
        first = min(days)
        for day, level in days.items():
            offset = (day-first).days + (first.weekday()+1)%7
            self.box(42+offset//7*8, 579+offset%7*9, 6, 7, LEVELS[level])
        for n, color in enumerate(reversed(LEVELS)):
            self.box(485, 580+n*13, 7, 7, color)


def render(user, repos, avatar, calendar):
    card = Card()
    card.portrait(avatar)
    card.calendar(*calendar)
    x = 542
    x += card.text(x, 53, LOGIN, MINT, 29, True)
    x += card.text(x, 53, '@github', '#ecf2fa', 29, True)
    card.box(int(x)+12, 43, 14, 24, MINT)
    card.text(1158, 53, '~/profile', MUTED, 19, right=True)
    identity = {'Name': user['name'], 'University': user['company'], 'Location': user['location'],
                'Website': user['blog'], 'Joined': user['created_at'][:10]}
    for n, (key, value) in enumerate(identity.items()):
        card.row(542, 1158, 102+n*32, key, value or '—')
    card.section(283, 'Tech Stack')
    stack = json.loads((ROOT/'stack.json').read_text(encoding='utf-8'))
    if len(stack) > 6:
        raise ValueError('At most six tech stack rows')
    for n, (key, value) in enumerate(stack.items()):
        card.row(542, 1158, 324+n*32, key, value)
    card.section(537, 'GitHub Stats')
    for n, (key, value) in enumerate(stats(user, repos)):
        pos = 542 + n%2*329
        card.row(pos, pos+287, 576+n//2*30, key, value, True)
    return card.im


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--snapshot', type=Path, help='Use local copies of the public responses')
    args = parser.parse_args()
    output = ROOT/'assets'/'profile.png'
    output.parent.mkdir(exist_ok=True)
    render(*load(args.snapshot)).save(output)
