# /// script
# dependencies = ["aiohttp", "mido", "python-rtmidi"]
# ///
"""Middle C server: links the page to the piano (MIDI) and to Claude Code (pty). Listens on this machine only."""
import asyncio, ctypes, datetime, fcntl, json, os, pathlib, pty, signal, struct, sys, termios, time
import mido
from aiohttp import web, WSMsgType

CONG = int(os.environ.get('PIANO_APP_PORT', 8777))
TEN_DAN = os.environ.get('PIANO_MIDI', '').lower()
LENH = os.environ.get('PIANO_TEACHER', 'claude "start the lesson"')
GOC = pathlib.Path(__file__).resolve().parent.parent
APP, BAI, GHI = GOC / 'app', GOC / 'songs', pathlib.Path(os.environ.get('PIANO_LOG', GOC / 'log'))
NGUON = f'http://127.0.0.1:{CONG}'

@web.middleware
async def chan_la(req, handler):
    # The lower pane is a real terminal: a foreign web page that got in could run any command.
    if req.host != f'127.0.0.1:{CONG}':
        raise web.HTTPForbidden()
    if (req.method != 'GET' or req.path.startswith('/ws')) and req.headers.get('Origin') != NGUON:
        raise web.HTTPForbidden()
    return await handler(req)

# ---------- piano ----------
khach = set()
vao = ra = None
CF = ctypes.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
CF.CFRunLoopRunInMode.argtypes = [ctypes.c_void_p, ctypes.c_double, ctypes.c_bool]
MODE = ctypes.c_void_p.in_dll(CF, 'kCFRunLoopDefaultMode')

def bao(d):
    s = json.dumps(d)
    for w in list(khach):
        asyncio.ensure_future(gui(w, s))

async def gui(w, s):
    try:
        await w.send_str(s)
    except Exception:
        khach.discard(w)

van = dict(toc=70, phai=100, trai=100, pedal=1)  # the teacher's knobs; a new one goes here, in TEN_NUT and in VAN in index.html
TEN_NUT = dict(toc='speed', phai='right', trai='left', pedal='pedal')
GIOI_HAN = dict(toc=(20, 150), phai=(0, 150), trai=(0, 150), pedal=(0, 1))
keu = set()  # notes the app is holding down

def danh(m, tay=None):
    """Send one message to the piano, applying the per-hand volume knobs."""
    if m.type == 'note_on' and m.velocity:
        if tay is not None: m = m.copy(velocity=max(0, min(127, round(m.velocity * van[('phai', 'trai')[tay]] / 100))))
        if not m.velocity: return
        keu.add(m.note)
    elif m.type in ('note_on', 'note_off'):
        if m.note not in keu: return
        keu.discard(m.note)
    elif m.type == 'control_change' and m.control == 64 and not van['pedal'] and m.value: return
    ra.send(m)

def nha_het():
    """Release only held notes: 88 note-offs at once would clog Bluetooth and delay the next note."""
    if ra:
        for n in list(keu): ra.send(mido.Message('note_off', note=n))
        ra.send(mido.Message('control_change', control=64, value=0))
    keu.clear()

viec_phat = None

def doc_mid(f):
    """MIDI file -> [(seconds, beat, hand, message)], keeping its tempo, velocities and pedal."""
    m = mido.MidiFile(f); tay = [t for t in m.tracks if any(x.type == 'note_on' for x in t)]
    ev = []
    for t in m.tracks:
        a, k = 0, min(tay.index(t), 1) if t in tay else 0
        for x in t:
            a += x.time
            if x.type in ('note_on', 'note_off', 'set_tempo') or x.type == 'control_change' and x.control == 64:
                ev.append((a, x.type == 'note_on' and x.velocity > 0, k, x))
    ev.sort(key=lambda e: e[:2])  # at the same tick, release before pressing
    ra_, giay, truoc, tempo = [], 0.0, 0, 500000
    for a, _, k, x in ev:
        giay += (a - truoc) / m.ticks_per_beat * tempo / 1e6; truoc = a
        if x.type == 'set_tempo': tempo = x.tempo
        else: ra_.append((giay, a / m.ticks_per_beat, k, x))
    return ra_

async def phat_mid(w, d):
    try:
        ev = [e for e in doc_mid(BAI / pathlib.Path(d['phat']).name) if d['tay'] in (2, e[2])]
        co_pedal = any(e[3].type == 'control_change' for e in ev)
        ev = [e for e in ev if d['tu'] - .01 <= e[1] <= d['den'] + .01 and not (e[1] > d['den'] - .01 and e[3].type == 'note_on' and e[3].velocity)]
        if ev:
            luc, truoc = time.monotonic() + .15, ev[0][0]
            vach = [] if co_pedal else sorted(d['vach'])  # no pedal in the file: re-pedal at every bar
            q_cu = None
            for giay, q, k, x in ev:
                luc += (giay - truoc) / van['toc'] * 100; truoc = giay  # a speed change applies mid-song
                await asyncio.sleep(max(0, luc - time.monotonic()))
                if not ra: break
                if x.type == 'note_on' and x.velocity:
                    while vach and q >= vach[0] - .01:
                        vach.pop(0)
                        danh(mido.Message('control_change', control=64, value=0))
                        asyncio.get_running_loop().call_later(.05, lambda: ra and viec_phat and danh(mido.Message('control_change', control=64, value=127)))
                    if q != q_cu:
                        q_cu = q; asyncio.ensure_future(gui(w, json.dumps({'q': q})))
                danh(x.copy(channel=0), k)
            await asyncio.sleep(.6)
        nha_het(); await gui(w, json.dumps({'het': 1}))
    except asyncio.CancelledError:
        raise
    except Exception as e:
        print('playback:', repr(e), file=sys.stderr); nha_het(); await gui(w, json.dumps({'het': 1}))

def ngung_phat():
    global viec_phat
    if viec_phat: viec_phat.cancel(); viec_phat = None
    nha_het()

async def canh_dan():
    global vao, ra
    loop = asyncio.get_running_loop()
    def nhan(m):
        if m.type in ('note_on', 'note_off'):
            loop.call_soon_threadsafe(bao, {'n': m.note, 'v': m.velocity if m.type == 'note_on' else 0})
    while True:
        CF.CFRunLoopRunInMode(MODE, 0, False)  # without pumping the run loop CoreMIDI misses plug/unplug
        tim = lambda ds: next((c for c in ds if TEN_DAN in c.lower()), None)
        i, o = tim(mido.get_input_names()), tim(mido.get_output_names())
        try:
            if vao and not i:
                vao.close(); vao = None
                if ra: ra.close(); ra = None
                bao({'dan': None})
            elif i and not vao:
                vao = mido.open_input(i, callback=nhan)
                ra = mido.open_output(o) if o else None
                bao({'dan': i})
        except Exception as e:
            print('MIDI:', e, file=sys.stderr)
        await asyncio.sleep(1.5)

async def ws_dan(req):
    global viec_phat
    w = web.WebSocketResponse(heartbeat=20); await w.prepare(req); khach.add(w)
    await w.send_json({'dan': vao.name if vao else None})
    async for m in w:
        if m.type != WSMsgType.TEXT: continue
        d = json.loads(m.data)
        if 'van' in d: van.update({k: v for k, v in d['van'].items() if k in van})
        elif 'js_xong' in d:
            if cho_kq and not cho_kq.done(): cho_kq.set_result(d['js_xong'])
        elif ra:
            if 'im' in d: ngung_phat()
            elif 'phat' in d:
                ngung_phat(); viec_phat = asyncio.create_task(phat_mid(w, d))
            elif 'midi' in d: ra.send(mido.Message.from_bytes(d['midi']))
            elif 'pedal' in d: danh(mido.Message('control_change', control=64, value=127 if d['pedal'] else 0))
            elif 'n' in d: danh(mido.Message('note_on', note=d['n'], velocity=d['v']), d.get('tay'))
    khach.discard(w)
    if not khach: ngung_phat()
    return w

# ---------- Claude Code ----------
class May:
    fd = pid = None; dem = b''; xem = set()
may = May()

def mo_may():
    env = {k: v for k, v in os.environ.items() if not k.startswith(('CLAUDE', 'ANTHROPIC'))}
    env.update(TERM='xterm-256color', COLORTERM='truecolor', LANG='en_US.UTF-8')
    may.pid, may.fd = pty.fork()
    if may.pid == 0:
        # never fall back to a shell: the app types what it hears, and that must not run as commands
        os.chdir(GOC); os.execvpe('/bin/zsh', ['zsh', '-lic', f'while true; do {LENH}; print "\nThe teacher has left. Press Enter to call them back."; read -r || exit; done'], env)
    may.dem = b''
    asyncio.get_running_loop().add_reader(may.fd, doc_may)

def doc_may():
    try:
        b = os.read(may.fd, 65536)
    except OSError:
        b = b''
    if not b:
        asyncio.get_running_loop().remove_reader(may.fd); os.close(may.fd)
        os.waitpid(may.pid, 0); may.fd = may.pid = None
        return
    may.dem = (may.dem + b)[-300000:]
    for w in list(may.xem):
        asyncio.ensure_future(gui_b(w, b))

async def gui_b(w, b):
    try:
        await w.send_bytes(b)
    except Exception:
        may.xem.discard(w)

async def ws_may(req):
    w = web.WebSocketResponse(heartbeat=20); await w.prepare(req)
    if may.fd is None: mo_may()
    elif may.dem: await w.send_bytes(may.dem)
    may.xem.add(w)
    async for m in w:
        if may.fd is None: mo_may()
        if m.type == WSMsgType.BINARY:
            os.write(may.fd, m.data)
        elif m.type == WSMsgType.TEXT:
            d = json.loads(m.data)
            fcntl.ioctl(may.fd, termios.TIOCSWINSZ, struct.pack('HHHH', d['hang'], d['cot'], 0, 0))
    may.xem.discard(w)
    return w

# ---------- songs ----------
async def ds_bai(req):
    for f in BAI.glob('*.mid'):
        if not f.with_suffix('.musicxml').exists():
            p = await asyncio.create_subprocess_exec('uv', 'run', str(APP / 'make_sheet.py'), str(f))
            await p.wait()
    return web.json_response(sorted(f.name for f in BAI.iterdir() if f.suffix in ('.musicxml', '.abc')))

cho_kq = None

async def lenh(req):
    d = await req.json()
    if d.get('bai'):
        co = json.loads((await ds_bai(req)).text)
        d['bai'] = next((f for f in co if f.rsplit('.', 1)[0] == d['bai'].rsplit('.', 1)[0]), None)
        if not d['bai']:
            raise web.HTTPNotFound(text=f'No such song. Available: {co}')
    if not khach:
        raise web.HTTPConflict(text='The app window is not open.')
    for k, v in (d.get('van') or {}).items():  # '+10', '-15' are relative to the current value
        a, b = GIOI_HAN[k]; van[k] = max(a, min(b, int(v) + (van[k] if v[0] in '+-' else 0)))
    if d.get('van'): d['van'] = dict(van)
    global cho_kq
    cho_kq = asyncio.get_running_loop().create_future() if d.get('js') else None
    bao({'lenh': d})
    if cho_kq:
        try: kq = await asyncio.wait_for(cho_kq, 10)
        except asyncio.TimeoutError: raise web.HTTPGatewayTimeout(text='The code ran for over 10 seconds. Do not await long work.')
        if 'loi' in kq: raise web.HTTPBadRequest(text='Code error: ' + kq['loi'])
        return web.Response(text='Done. Result: ' + kq['kq'])
    return web.Response(text='Shown on top. Knobs: ' + ' '.join(f'{TEN_NUT[k]}={v}' for k, v in van.items()))

async def luu(req):
    d = await req.json()
    GHI.mkdir(exist_ok=True)
    (GHI / 'latest.txt').write_text(d['tat'])  # every take of the current exercise, for the teacher
    if d['luot']:
        n = datetime.datetime.now()
        with open(GHI / f'{n:%Y-%m-%d}.txt', 'a') as f:
            f.write(f"== {n:%H:%M}\n{d['luot']}\n\n")
    return web.Response()

async def tu_tat():
    vang = time.time()
    while True:
        await asyncio.sleep(5)
        if khach or may.xem: vang = time.time()
        elif time.time() - vang > 60: os.kill(os.getpid(), signal.SIGTERM)  # quit one minute after the window closes

async def bat(app):
    app['viec'] = [asyncio.create_task(canh_dan()), asyncio.create_task(tu_tat())]

async def tat(app):
    nha_het()
    if may.pid: os.kill(may.pid, signal.SIGHUP)

app = web.Application(middlewares=[chan_la], client_max_size=2**20)
app.on_startup.append(bat); app.on_cleanup.append(tat)
app.add_routes([web.get('/', lambda r: web.FileResponse(APP / 'index.html')), web.get('/ws/dan', ws_dan),
                web.get('/ws/may', ws_may), web.get('/ds', ds_bai), web.post('/luu', luu), web.post('/lenh', lenh),
                web.static('/lib', APP / 'lib'), web.static('/songs', BAI)])
web.run_app(app, host='127.0.0.1', port=CONG, print=None, shutdown_timeout=1)
