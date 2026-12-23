# /// script
# dependencies = ["music21", "mido"]
# ///
"""MIDI -> MusicXML with note names under the staff: uv run app/make_sheet.py songs/x.mid"""
import sys, pathlib, tempfile, mido
from music21 import converter, clef, metadata, layout
f = pathlib.Path(sys.argv[1])

# MuseScore exports notes ~5% short, which litters the sheet with rests: stretch each note to the next half beat.
m = mido.MidiFile(f); nua = m.ticks_per_beat // 2
for i, t in enumerate(m.tracks):
    a, ev = 0, []
    for x in t:
        a += x.time; ev.append([a, x])
    dau = sorted({a for a, x in ev if x.type == 'note_on' and x.velocity})
    for e in ev:
        if e[1].type == 'note_off' or (e[1].type == 'note_on' and not e[1].velocity):
            dich = min([-(-e[0] // nua) * nua] + [d for d in dau if d >= e[0]][:1])
            if dich - e[0] <= nua * 0.6:
                e[0] = dich
    ev.sort(key=lambda e: (e[0], e[1].type == 'end_of_track', e[1].type == 'note_on' and e[1].velocity > 0))
    moi, truoc = mido.MidiTrack(), 0
    for a, x in ev:
        moi.append(x.copy(time=a - truoc)); truoc = a
    m.tracks[i] = moi
with tempfile.TemporaryDirectory() as d:
    m.save(d + '/a.mid')
    s = converter.parse(d + '/a.mid', quantizePost=True, quarterLengthDivisors=(4, 3))

s.metadata = metadata.Metadata(title=f.stem)
parts = list(s.parts)[:2]
for i, p in enumerate(parts):
    p.partName = p.partAbbreviation = ''
    for c in list(p.recurse().getElementsByClass(clef.Clef)):
        c.activeSite.remove(c)
    p.getElementsByClass('Measure')[0].insert(0, clef.BassClef() if i else clef.TrebleClef())
    p.makeAccidentals(inPlace=True, overrideStatus=True)
    for n in p.recurse().notes:
        if n.tie is None or n.tie.type == 'start':  # no second name on tied notes
            t = max(n.pitches).name; n.addLyric(t[0] + t[1:].replace('-', '♭').replace('#', '♯'))
if len(parts) == 2:
    s.insert(0, layout.StaffGroup(parts, symbol='brace'))
s.write('musicxml', f.with_suffix('.musicxml'))
