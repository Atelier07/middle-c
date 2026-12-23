"""The teacher (Claude) drives the upper pane. Examples in CLAUDE.md.
Notes look like C4 Bb4 F#3, length in beats after /, chords in [], rest is z:
  --right "G4/0.5 A4/0.5 Bb4/1 D5/2" --left "[G2D3]/4" """
import argparse, json, os, pathlib, re, sys, urllib.error, urllib.request
from fractions import Fraction

NUT = dict(speed='toc', right='phai', left='trai', pedal='pedal')
BAC = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)

HINH = [(Fraction(4), 'whole', 0), (Fraction(3), 'half', 1), (Fraction(2), 'half', 0), (Fraction(3, 2), 'quarter', 1), (Fraction(1), 'quarter', 0),
        (Fraction(3, 4), 'eighth', 1), (Fraction(1, 2), 'eighth', 0), (Fraction(1, 4), '16th', 0)]

def tach(dai):
    """Odd lengths (e.g. 2.5 beats) become several tied notes."""
    ra = []
    while dai:
        h = next(h for h in HINH if h[0] <= dai); ra.append(h); dai -= h[0]
    return ra

def mot_tay(chuoi, phach):
    """Note string -> list of bars, each as MusicXML. Clear errors for bad syntax or bar lengths."""
    o_nhip, o, q, doi = [], '', Fraction(0), {}
    for tk in chuoi.replace('|', ' ').split():
        m = re.fullmatch(r'(z|\[(?:[A-G][b#]?\d)+\]|[A-G][b#]?\d)(?:/([\d.]+))?', tk)
        if not m:
            sys.exit(f'Cannot read "{tk}". Write G4/0.5, [C4E4G4]/2, z/1')
        dai = Fraction(m[2] or 1)
        if dai <= 0 or dai % Fraction(1, 4):
            sys.exit(f'"{tk}": length must be a multiple of 0.25 beat.')
        if q + dai > phach:
            sys.exit(f'"{tk}" crosses the bar line (bar {len(o_nhip) + 1}, beat {float(q) + 1}).')
        cao = sorted(re.findall(r'([A-G])([b#]?)(\d)', m[1]), key=lambda c: int(c[2]) * 12 + BAC[c[0]])
        manh = tach(dai)
        for k, (d, hinh, cham) in enumerate(manh):
            duoi = f'<duration>{int(d * 4)}</duration>'
            dang = f'<type>{hinh}</type>' + '<dot/>' * cham
            if not cao:
                o += f'<note><rest/>{duoi}{dang}</note>'
            for n, (c, dau, bat) in enumerate(cao):
                noi = ['stop'] * (k > 0) + ['start'] * (k < len(manh) - 1)
                hoa = {'b': 'flat', '#': 'sharp', '': 'natural' if doi.get((c, bat)) else ''}[dau] if k == 0 else ''
                doi[c, bat] = dau
                o += ('<note>' + '<chord/>' * (n > 0) + f'<pitch><step>{c}</step><alter>{ {"b": -1, "#": 1, "": 0}[dau]}</alter><octave>{bat}</octave></pitch>{duoi}'
                      + ''.join(f'<tie type="{x}"/>' for x in noi) + dang + (f'<accidental>{hoa}</accidental>' if hoa else '')
                      + ('<notations>' + ''.join(f'<tied type="{x}"/>' for x in noi) + '</notations>' if noi else '')
                      + (f'<lyric><text>{cao[-1][0]}{ {"b": "♭", "#": "♯", "": ""}[cao[-1][1]]}</text></lyric>' if k == 0 and n == 0 else '') + '</note>')
        q += dai
        if q == phach:
            o_nhip.append(o); o, q, doi = '', Fraction(0), {}
    if q:
        sys.exit(f'The last bar is {float(phach - q)} beats short.')
    return o_nhip

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--say', dest='noi', default='', help='hint shown in large text above the sheet')
    a.add_argument('--song', dest='bai', help='open a song from songs/')
    a.add_argument('--right', dest='phai', help='write a new exercise: right hand'); a.add_argument('--left', dest='trai', help='write a new exercise: left hand')
    a.add_argument('--beats', dest='phach', type=int, default=4, help='beats per bar of the new exercise')
    a.add_argument('--name', dest='ten', default='exercise', help='file name for the new exercise (a-z, 0-9, hyphen)')
    a.add_argument('--bars', dest='o', help='bars to practise, e.g. 5-7; with --song and no --bars it is the whole song'); a.add_argument('--hand', dest='tay', choices=['right', 'left', 'both'])
    a.add_argument('--fingers', dest='ngon', default='', help='finger for each note, e.g. "1 2 3 5"')
    a.add_argument('--reps', dest='luot', type=int, default=3, help='takes before the app calls the teacher (with --jam: rounds of backing)')
    a.add_argument('--play', dest='nghe', action='store_true', help='let the piano play it first')
    a.add_argument('--hide', dest='che', action='store_true', help='hide the notes: from memory or by ear')
    a.add_argument('--hide-names', dest='giau_ten', action='store_true', help='hide the note names: reading practice')
    a.add_argument('--bpm', dest='nhip', type=int, help='metronome mode, beats per minute')
    a.add_argument('--jam', dest='dem', action='store_true', help='loop the left hand as backing, improvise with the right')
    a.add_argument('--scale', dest='thang', default='', help='notes to improvise with, e.g. "C D E G A"')
    a.add_argument('--set', dest='van', default='', help='knobs, e.g. "speed=50" or "speed=-15 left=60 pedal=0": speed 20-150 %%, right/left volume 0-150 %%, pedal 0/1')
    a.add_argument('--js', default='', help='run JavaScript in the open app and print what it returns; see TRICKS.md')
    d = vars(a.parse_args())
    if any(not re.fullmatch(r'(speed|right|left|pedal)=[+-]?\d{1,3}', x) for x in d['van'].split()):
        sys.exit('--set looks like "speed=50 left=60 pedal=0"; a sign makes it relative, e.g. "speed=-15".')
    d['van'] = {NUT[k]: v for k, v in (x.split('=') for x in d['van'].split())}
    d['tay'] = {'right': 'phai', 'left': 'trai', 'both': 'hai'}.get(d['tay'])
    if d['nhip'] and not 30 <= d['nhip'] <= 200 or not 1 <= d['luot'] <= 20:
        sys.exit('--bpm is 30 to 200, --reps is 1 to 20.')
    if any(not re.fullmatch('[A-G][b#]?', x) for x in d['thang'].split()):
        sys.exit('--scale looks like "C D E G A" or "G Bb C D F".')
    d['chi_noi'] = not any(d[k] for k in ('bai', 'phai', 'trai', 'o', 'tay', 'nhip', 'dem'))  # only talking, knobs or replay: keep the current exercise
    d['thang'] = [(BAC[x[0]] + {'b': -1, '#': 1}.get(x[1:], 0)) % 12 for x in d['thang'].split()]
    phai, trai = d.pop('phai'), d.pop('trai')
    so_o = None
    if phai or trai:
        if not re.fullmatch('[a-z0-9-]+', d['ten']):
            sys.exit('--name takes lowercase a-z, digits and hyphens.')
        tay = [mot_tay(x, d['phach']) if x else None for x in (phai, trai)]
        so_o = max(len(x) for x in tay if x)
        tay = [x or [f"<note><rest measure=\"yes\"/><duration>{d['phach'] * 4}</duration></note>"] * so_o for x in tay]
        if len(tay[0]) != len(tay[1]):
            sys.exit(f'The hands differ in bars: right {len(tay[0])}, left {len(tay[1])}.')
        xml = '<?xml version="1.0" encoding="UTF-8"?><score-partwise version="4.0"><part-list><part-group type="start" number="1"><group-symbol>brace</group-symbol></part-group>'
        xml += ''.join(f'<score-part id="P{k}"><part-name/></score-part>' for k in (1, 2)) + '<part-group type="stop" number="1"/></part-list>'
        for k, (o_nhip, khoa) in enumerate(zip(tay, ('<sign>G</sign><line>2</line>', '<sign>F</sign><line>4</line>')), 1):
            dau = f"<attributes><divisions>4</divisions><key><fifths>0</fifths></key><time><beats>{d['phach']}</beats><beat-type>4</beat-type></time><clef>{khoa}</clef></attributes>"
            xml += f'<part id="P{k}">' + ''.join(f'<measure number="{n}">{dau if n == 1 else ""}{o}</measure>' for n, o in enumerate(o_nhip, 1)) + '</part>'
        f = pathlib.Path(__file__).resolve().parent.parent / 'songs' / (d['ten'] + '.musicxml')
        f.write_text(xml + '</score-partwise>')
        d['bai'] = d['ten']; d['o'] = d['o'] or f'1-{so_o}'
        d['tay'] = d['tay'] or ('hai' if phai and trai else 'phai' if phai else 'trai')
    if d['bai'] and not d['o']:
        d['o'] = '1-999'
    if d['o']:
        tu, _, den = d['o'].partition('-'); d['o'] = [int(tu), int(den or tu)]
    u = f"http://127.0.0.1:{os.environ.get('PIANO_APP_PORT', 8777)}"
    try:
        print(urllib.request.urlopen(urllib.request.Request(u + '/lenh', json.dumps(d).encode(), {'Origin': u}), timeout=60).read().decode())
    except urllib.error.HTTPError as e:
        sys.exit(e.read().decode() or str(e))
    except OSError:
        sys.exit('The app is not running.')

if __name__ == '__main__':
    main()
