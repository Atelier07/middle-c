# /// script
# dependencies = ["playwright", "mido", "python-rtmidi"]
# ///
"""End-to-end check with a virtual piano and no Claude: uv run test/test_app.py"""
import asyncio, os, pathlib, subprocess, sys, tempfile
import mido
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = '8791'
env = dict(os.environ, PIANO_APP_PORT=PORT, PIANO_MIDI='fake piano', PIANO_TEACHER='head -n 1', PIANO_LOG=tempfile.mkdtemp())
piano = mido.open_output('fake piano', virtual=True)
heard = []
_in = mido.open_input('fake piano in', virtual=True, callback=heard.append)
server = subprocess.Popen(['uv', 'run', str(ROOT / 'app/server.py')], env=env)
notes = lambda: [m.note for m in heard if m.type == 'note_on' and m.velocity]

async def teach(*a):
    r = await asyncio.to_thread(subprocess.run, [sys.executable, str(ROOT / 'app/teach.py'), *a], env=env, capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(channel='chrome')
        page = await browser.new_page(viewport={'width': 1280, 'height': 860})
        errors = []; page.on('pageerror', lambda e: errors.append(str(e)))
        for _ in range(80):
            try: await page.goto(f'http://127.0.0.1:{PORT}/'); break
            except Exception: await asyncio.sleep(.3)
        await page.wait_for_selector('#sheet .measure'); await asyncio.sleep(2)

        async def say(words):
            await page.evaluate('w => { ngheNoi(w) }', words); await asyncio.sleep(.3)
        speed = lambda: page.inner_text('#toc')

        # wrong note, then the right ones, are judged and logged
        assert 'Shown' in await teach('--song', 'ode-to-joy', '--bars', '1-1', '--hand', 'right', '--say', 'Play E E F G'), 'teach'
        await asyncio.sleep(.8)
        for n in (62, 64, 64, 65, 67):
            piano.send(mido.Message('note_on', note=n, velocity=60)); await asyncio.sleep(.08)
            piano.send(mido.Message('note_off', note=n)); await asyncio.sleep(.08)
        await asyncio.sleep(.5)
        log = (pathlib.Path(env['PIANO_LOG']) / 'latest.txt').read_text()
        assert 'right first time 3/4' in log and 'WRONG, needed E4' in log and 'too low' in log, log

        # knobs and spoken commands
        assert 'speed=50 right=100 left=60' in await teach('--set', 'speed=50 left=60'), 'knobs'
        for words, want in (('slow down a bit please', '35%'), ('faster', '50%'), ("that's too slow", '65%'), ('80 percent', '80%'), ('normal speed', '100%'), ('why do I play so slow', '100%')):
            await say(words); assert await speed() == want, (words, await speed())
        await say('hide the notes'); assert 'che' in await page.get_attribute('#sheet', 'class')
        await say('show the notes'); assert 'che' not in (await page.get_attribute('#sheet', 'class') or '')

        # the whole song reaches the piano note for note
        await page.evaluate('stop(); knobs({speed: 1000}); 0'); heard.clear()
        await say('play the whole song'); await asyncio.sleep(7)
        want = [m.note for m in mido.MidiFile(ROOT / 'songs/ode-to-joy.mid') if m.type == 'note_on' and m.velocity]
        assert sorted(notes()) == sorted(want), (len(notes()), len(want))
        await say('go back'); assert await page.input_value('#den') == '1', 'go back'

        # free code: value, error, exercise written from scratch
        assert '"song":"ode-to-joy.musicxml"' in await teach('--js', 'return state()'), 'js'
        assert 'Code error' in await teach('--js', 'nope()'), 'js error'
        assert 'short' in await teach('--right', 'C4/1 D4/1'), 'bar check'
        assert 'Shown' in await teach('--right', 'C4/1 D4/1 E4/2', '--name', 'test-exercise', '--say', 'x'), 'write'
        # once the teacher has quit, typed text must never reach a shell
        trap = pathlib.Path(env['PIANO_LOG']) / 'ran'
        for _ in range(4):
            await page.evaluate('c => ghi(c)', f'touch {trap}\r'); await asyncio.sleep(.4)
        assert not trap.exists(), 'text ran as a shell command'
        assert not errors, errors
        await browser.close()
        print('all good')

try: asyncio.run(main())
finally:
    server.terminate(); server.wait(5)
    (ROOT / 'songs/test-exercise.musicxml').unlink(missing_ok=True)
