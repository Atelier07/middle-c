# Middle C

**A piano teacher that lives in Claude Code.** The upper half is your sheet music and keyboard. The lower half is a real Claude Code session that opens songs, listens to what you play over MIDI, and decides what comes next.

![Sheet music and keyboard on top, Claude Code below](docs/demo.png)

<sub>Two bars of a song I am learning. It is not included in this repository.</sub>

Named after the first key every beginner looks for.

## What it does

- **Follows your playing.** Connect a MIDI piano; right notes turn green, wrong ones red, and it waits for you.
- **Plays on your own piano.** Hear a phrase, or the whole song while the sheet scrolls along.
- **Live mode.** Leave the laptop on the piano and talk: "play it again", "slower", "go back", "this is too hard". The answer comes back as large text, never as a voice over your music.
- **More than one kind of practice.** Follow the notes, play from memory, by ear, with a metronome, or improvise over a backing.
- **A teacher with free hands.** Ask for something that has no button (a countdown, blue notes, loop it three times) and Claude writes a few lines of JavaScript into the open window. A reload wipes it.
- **Remembers.** Progress is a plain Markdown file that Claude updates after each exercise.

## You need

- macOS (it uses CoreMIDI and a Unix terminal)
- Google Chrome, [uv](https://docs.astral.sh/uv/), and [Claude Code](https://claude.com/claude-code), signed in
- A MIDI piano, by USB or Bluetooth. Only tested with a Kawai ES110 over Bluetooth.

## Start

```sh
git clone https://github.com/Atelier07/middle-c.git
cd middle-c
claude        # once, to trust the folder, then /exit
./app/start.sh
```

For Bluetooth, pair the piano in *Audio MIDI Setup → Window → Show MIDI Studio → Bluetooth*.

The app takes the first MIDI port it finds. To choose one: `PIANO_MIDI="es110" ./app/start.sh`.

Ode to Joy is included. For your own songs, drop a `.mid` file (two tracks, right hand first) into `songs/`. They are ignored by git; please only share music you have the rights to.

## Good to know

- **The lower pane is a real terminal**, and the teacher can run code in the page. The server listens on `127.0.0.1` only and rejects requests from other websites. Do not expose it to a network.
- **Live mode uses Chrome's speech recognition**, which usually sends audio to Google. It listens only while live is on and the app is in front.
- **Lessons use your Claude plan.** Everyday voice commands are handled in the app and cost nothing. The teacher runs on Sonnet; change it in `.claude/settings.json`.
- It sees keys, timing and velocity. It cannot see your hands, so have a human teacher check your posture now and then.
- The interface is English. Many internal variable names are Vietnamese, because that is how it was written.

## How it fits together

| File | Role |
|---|---|
| `app/server.py` | MIDI, the terminal, playback |
| `app/index.html` | everything you see |
| `app/teach.py` | the command Claude uses to drive the upper pane |
| `app/make_sheet.py` | MIDI to MusicXML |
| `CLAUDE.md`, `LESSONS.md` | how to teach, and what |
| `TRICKS.md` | `--js` recipes, which the teacher adds to |

Test without a piano: `uv run test/test_app.py` (needs Chrome).

## License

MIT for this project's code. Bundled libraries keep their own licenses, see [`licenses/`](licenses/README.md). An independent project, not affiliated with Anthropic.
