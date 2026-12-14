#!/usr/bin/env python3
"""gen.py [--png DIR]: writes the design diagrams of docs/design.md as SVG files next to this script.

Each diagram is an entry of D: a name, the canvas height, a title and a list of boxes and arrows on a
680-unit-wide canvas. The box classes are the legend: `teal` is implemented in this repository, `todo` is
to be implemented, `out` is outside the stack. To change a diagram, edit its entry and run this script.

--png DIR also renders each diagram to DIR/NAME.png (2x) with a headless Chrome or Chromium, found in
$CHROME or in the usual places. The PNG files are for sharing and are not kept in the repository.
"""
import os
import shutil
import subprocess
import sys
STYLE = """<style>
text{font-family:-apple-system,Helvetica,Arial,sans-serif}
.th{font-size:14px;font-weight:500;fill:#2C2C2A}.ts{font-size:12px;fill:#5F5E5A}
.out rect{fill:#fff;stroke:#888780}
.teal rect{fill:#E1F5EE;stroke:#0F6E56}.teal .th{fill:#085041}.teal .ts{fill:#0F6E56}
.todo rect{fill:#F1EFE8;stroke:#5F5E5A;stroke-dasharray:4 3}.todo .th{fill:#444441}.todo .ts{fill:#5F5E5A}
.arr{stroke:#5F5E5A;stroke-width:1.5;fill:none}
</style><defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M2 1L8 5L2 9" fill="none" stroke="#5F5E5A" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></marker></defs>"""
def box(kind, x, y, w, h, title, *subs):
    cx = x + w / 2
    o = f'<g class="{kind}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" stroke-width="0.8"/>'
    if not subs:
        o += f'<text class="th" x="{cx}" y="{y+h/2}" text-anchor="middle" dominant-baseline="central">{title}</text>'
    else:
        o += f'<text class="th" x="{cx}" y="{y+(18 if len(subs)==1 else 20)}" text-anchor="middle" dominant-baseline="central">{title}</text>'
        for i, s in enumerate(subs):
            yy = y + (38 if len(subs) == 1 else 42 + 16 * i)
            o += f'<text class="ts" x="{cx}" y="{yy}" text-anchor="middle" dominant-baseline="central">{s}</text>'
    return o + '</g>'
def arrow(x1, y1, x2, y2): return f'<line class="arr" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" marker-end="url(#a)"/>'
def path(d): return f'<path class="arr" d="{d}"/>'
def legend(y):
    o = ''
    for x, kind, label in ((50, 'teal', 'Implemented'), (170, 'todo', 'To be implemented'), (330, 'out', 'Outside the stack')):
        o += f'<g class="{kind}"><rect x="{x}" y="{y}" width="14" height="14" rx="3" stroke-width="0.8"/></g><text class="ts" x="{x+22}" y="{y+7}" dominant-baseline="central">{label}</text>'
    return o
D = {}
D['1-overview'] = (538, 'Where each watchdog sits', ''.join([
    box('out', 50, 40, 273, 56, 'Ethereum RPC providers', 'Alchemy, Infura, your own node'),
    box('out', 356, 40, 273, 56, 'Rollups node', 'JSON-RPC: epochs, inputs, outputs'),
    '<rect x="30" y="124" width="620" height="262" rx="12" fill="none" stroke="#888780" stroke-width="0.8" stroke-dasharray="4 4"/>',
    '<text class="th" x="340" y="146" text-anchor="middle" dominant-baseline="central">watchdog-stack</text>',
    arrow(110, 96, 110, 162), arrow(263, 96, 263, 162), arrow(416, 96, 416, 162), arrow(569, 96, 569, 162),
    box('teal', 50, 172, 120, 76, 'Chain', 'RPC heads,', 'signer funds'),
    box('teal', 203, 172, 120, 76, 'crisium', 'replay and', 'dispute state'),
    box('todo', 356, 172, 120, 76, 'Node', 'node vs chain', 'and replay'),
    box('teal', 509, 172, 120, 76, 'Vouchers', 'rules on the', "node's outputs"),
    arrow(328, 210, 350, 210),
    path('M110 248 L110 264 L569 264 L569 248'), path('M263 248 L263 264'), path('M416 248 L416 264'),
    arrow(237, 264, 237, 282), arrow(537, 264, 537, 282),
    box('teal', 50, 292, 375, 56, 'Alert handler', 'adds severity, summary and next step'),
    box('todo', 445, 292, 184, 56, 'Metrics endpoint', '/metrics, Prometheus format'),
    arrow(135, 348, 135, 416), arrow(332, 348, 332, 416), arrow(537, 348, 537, 416),
    box('out', 50, 426, 170, 56, 'Discord or Slack', 'one card per alarm'),
    box('out', 240, 426, 185, 56, 'Log file', 'alerts.jsonl, every alarm'),
    box('out', 445, 426, 184, 56, 'Prometheus', "the operator's alert rules"),
    legend(504)]))
D['2-chain'] = (486, 'Chain watchdog', ''.join([
    box('out', 50, 40, 180, 56, "crisium's RPC", 'for example Alchemy'),
    box('out', 250, 40, 180, 56, 'Second source', 'for example Infura'),
    box('todo', 450, 40, 180, 56, 'Sources 3, 4, 5...', 'own node, other providers'),
    arrow(140, 96, 250, 136), arrow(340, 96, 340, 136), arrow(540, 96, 430, 136),
    box('teal', 190, 146, 300, 56, 'Chain watchdog', 'compares every source with the others'),
    arrow(260, 202, 125, 252), arrow(310, 202, 268, 252), arrow(370, 202, 412, 252), arrow(420, 202, 555, 252),
    box('teal', 50, 262, 130, 76, 'Unreachable', 'a source misses', 'two polls'),
    box('teal', 200, 262, 130, 76, 'Stale', 'head older', 'than 120 s'),
    box('teal', 350, 262, 130, 76, 'Behind', 'over 5 blocks', 'behind the best'),
    box('todo', 500, 262, 130, 76, 'Hash mismatch', 'same height,', 'minority block'),
    path('M115 338 L115 356 L565 356 L565 338'), path('M265 338 L265 356'), path('M415 338 L415 356'),
    arrow(340, 356, 340, 376),
    box('teal', 220, 386, 240, 44, 'Alert handler'),
    legend(452)]))
D['3-vouchers'] = (262, 'Voucher watchdog', ''.join([
    box('out', 255, 30, 170, 56, 'Rules file', 'destinations, limits'),
    arrow(340, 86, 340, 116),
    box('out', 50, 126, 150, 76, 'Rollups node', 'serves each', 'output'),
    arrow(200, 164, 250, 164),
    box('teal', 260, 126, 160, 76, 'Voucher watchdog', 'applies the', 'rules to it'),
    arrow(420, 164, 470, 164),
    box('teal', 480, 126, 150, 76, 'Alert handler', 'alarm names the', 'broken rule'),
    legend(228)]))
D['4-node'] = (454, 'Node watchdog', ''.join([
    box('out', 50, 30, 160, 56, 'Rollups node', 'epochs and hashes'),
    box('out', 260, 30, 160, 56, 'Ethereum RPC', 'inputs on chain'),
    box('teal', 470, 30, 160, 56, 'crisium', 'replayed hashes'),
    arrow(130, 86, 270, 130), arrow(340, 86, 340, 130), arrow(550, 86, 410, 130),
    box('todo', 240, 140, 200, 56, 'Node watchdog', 'compares the three'),
    arrow(300, 196, 220, 240), arrow(380, 196, 460, 240),
    box('todo', 120, 250, 180, 56, 'Node behind', 'inputs or claim late'),
    box('todo', 380, 250, 180, 56, 'Node mismatch', 'a hash differs'),
    path('M210 306 L210 324 L470 324 L470 306'), arrow(340, 324, 340, 344),
    box('teal', 240, 354, 200, 44, 'Alert handler'),
    legend(420)]))
D['5-alerts'] = (582, 'Two ways out for an alarm', ''.join([
    box('teal', 220, 40, 240, 56, 'Watchdogs', 'chain, crisium, vouchers'),
    arrow(290, 96, 200, 136), arrow(390, 96, 480, 136),
    box('teal', 40, 146, 290, 56, 'Alert handler', 'severity, summary, next step'),
    box('todo', 350, 146, 290, 56, 'Metrics endpoint', 'state and alarm counts on /metrics'),
    arrow(85, 202, 85, 242), arrow(185, 202, 185, 242), arrow(285, 202, 285, 242),
    box('out', 40, 252, 90, 76, 'Card', 'Discord or', 'Slack'),
    box('out', 140, 252, 90, 76, 'Log file', 'alerts.jsonl,', 'all fields'),
    box('todo', 240, 252, 90, 76, 'stdout', 'one JSON', 'line each'),
    arrow(495, 202, 495, 242),
    box('out', 385, 252, 220, 76, 'Prometheus', 'scrapes /metrics;', 'a failed scrape alerts too'),
    arrow(495, 328, 495, 358),
    box('out', 385, 368, 220, 56, 'Alertmanager', "the operator's rules and routes"),
    arrow(495, 424, 495, 454),
    box('out', 385, 464, 220, 56, 'Discord, Pushover, Grafana', 'whatever the operator uses'),
    legend(548)]))


def find_chrome():
    for c in (os.environ.get('CHROME'), '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
              shutil.which('google-chrome'), shutil.which('chromium'), shutil.which('chromium-browser')):
        if c and os.path.exists(c):
            return c
    sys.exit('gen.py: --png needs Chrome or Chromium; set CHROME to its path')


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    png = None
    if sys.argv[1:2] == ['--png'] and len(sys.argv) == 3:
        png = os.path.abspath(sys.argv[2])
        os.makedirs(png, exist_ok=True)
    elif sys.argv[1:]:
        sys.exit(__doc__)
    for name, (h, title, body) in D.items():
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="680" height="{h}" viewBox="0 0 680 {h}">'
               f'<title>{title}</title><rect width="680" height="{h}" fill="#FAF9F5"/>{STYLE}{body}</svg>')
        with open(os.path.join(here, f'{name}.svg'), 'w') as f:
            f.write(svg + '\n')
        if png:
            page = os.path.join(png, f'{name}.html')
            with open(page, 'w') as f:
                f.write(f'<body style="margin:0">{svg}</body>')
            subprocess.run([find_chrome(), '--headless=new', '--disable-gpu', '--hide-scrollbars',
                            f'--window-size=680,{h}', '--force-device-scale-factor=2',
                            f'--screenshot={os.path.join(png, name)}.png', f'file://{page}'],
                           capture_output=True, timeout=60, check=False)
            os.remove(page)
        print(name)


if __name__ == '__main__':
    main()
