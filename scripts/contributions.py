"""Draws my GitHub contributions as a grid of pink boxes, in a wide and a phone size.

Usage: python contributions.py <username> <folder>
"""
import datetime as dt
import pathlib
import re
import sys
import urllib.request

COLOURS = ['#1f1735', '#5c2450', '#a5376f', '#ff5fa8', '#ffb8d9']
TEXT, MUTED, PINK = '#f3ecff', '#b3a8d3', '#ff5fa8'
FONT = "Consolas,'SF Mono',Menlo,'DejaVu Sans Mono','Liberation Mono',monospace"


def fetch(user):
    request = urllib.request.Request(f'https://github.com/users/{user}/contributions', headers={'User-Agent': 'Mozilla/5.0'})
    html = urllib.request.urlopen(request, timeout=30).read().decode()
    counts = {}
    for target, text in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]*)', html):
        number = re.match(r'\s*([\d,]+) contribution', text)
        counts[target] = int(number[1].replace(',', '')) if number else 0
    days = {}
    for tag in re.findall(r'<td[^>]*data-date=[^>]*>', html):
        get = lambda name: re.search(rf'\b{name}="([^"]*)"', tag)[1]
        days[dt.date.fromisoformat(get('data-date'))] = (counts[get('id')], int(get('data-level')))
    if len(days) < 300:
        sys.exit('GitHub sent an unexpected page, so the old picture is kept')
    return days


def streak(days):
    """Days in a row up to now. Today only counts once it has a contribution."""
    day = max(days)
    if not days[day][0]:
        day -= dt.timedelta(days=1)
    length = 0
    while days.get(day, (0,))[0]:
        length, day = length + 1, day - dt.timedelta(days=1)
    return length


def draw(days, phone):
    width, weeks, step, box, left, top = (360, 13, 23, 19, 47, 124) if phone else (804, 26, 28, 24, 56, 106)
    last = max(days)
    start = last - dt.timedelta(days=(last.weekday() + 1) % 7, weeks=weeks - 1)
    shown = {d: v for d, v in days.items() if d >= start}
    total = sum(c for c, _ in shown.values())
    best = max(shown, key=lambda d: (shown[d][0], d))
    boxes, months, previous = [], [], None
    for day in sorted(shown):
        week, row = divmod((day - start).days, 7)
        x, y = left + week * step, top + row * step
        boxes.append(f'<rect x="{x}" y="{y}" width="{box}" height="{box}" rx="4" fill="{COLOURS[shown[day][1]]}"/>')
        if row == 0 and day.month != previous:
            # A label needs room, so skip a month that only has its last week here
            if (previous is not None or day.day <= 14) and week < weeks - 1:
                months.append(f'<text x="{x}" y="{top - 11}" class="m">{day:%b}</text>')
            previous = day.month
    names = ''.join(f'<text x="16" y="{top + r * step + box / 2 + 5:.0f}" class="m">{n}</text>' for r, n in ((1, 'Mon'), (3, 'Wed'), (5, 'Fri')))
    run = streak(days)
    facts = [(f'{total}', f'in {weeks // 4} months'), (f'{run}', 'day streak'), (f'{shown[best][0]}', f'on {best:%b} {best.day}, my best')]
    bottom = top + 7 * step + 22
    if phone:
        facts[2] = (f'{shown[best][0]}', f'on {best:%b} {best.day}')
    places = (16, 148, 258) if phone else (16, 236, 448)
    head = ''.join(f'<text x="{x}" y="42" class="n">{n}</text><text x="{x}" y="64" class="m">{what}</text>' for x, (n, what) in zip(places, facts))
    edge = width - 16
    key = ''.join(f'<rect x="{edge - 44 - 5 * 20 + i * 20 - 2}" y="{bottom - 12}" width="15" height="15" rx="4" fill="{c}"/>' for i, c in enumerate(COLOURS))
    height = bottom + 20
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{total} contributions in the last {weeks // 4} months, {run} day streak, busiest day {best:%b} {best.day} with {shown[best][0]}">
<style>
text {{ font-family: {FONT}; font-size: 14px; fill: {TEXT}; font-variant-numeric: tabular-nums slashed-zero }}
.m {{ fill: {MUTED} }} .n {{ fill: {PINK}; font-size: 24px; font-weight: 700 }}
.in {{ animation: in .8s ease-out both }}
@keyframes in {{ from {{ opacity: 0 }} }}
@media (prefers-reduced-motion: reduce) {{ .in {{ animation: none }} }}
</style>
<rect x=".75" y=".75" width="{width - 1.5}" height="{height - 1.5}" rx="12" fill="#0b0913" stroke="#3a2c5c" stroke-width="1.5"/>
{head}<g class="in">{''.join(months)}{names}{''.join(boxes)}</g>
<text x="{edge - 44 - 110}" y="{bottom}" text-anchor="end" class="m">Less</text>{key}<text x="{edge}" y="{bottom}" text-anchor="end" class="m">More</text>
</svg>
'''


if __name__ == '__main__':
    calendar, folder = fetch(sys.argv[1]), pathlib.Path(sys.argv[2])
    for name, phone in (('contributions.svg', False), ('contributions-phone.svg', True)):
        (folder / name).write_text(draw(calendar, phone), encoding='utf-8', newline='\n')
