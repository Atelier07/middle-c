# Middle C

**Learn the piano by saying what you want.** Sheet music and a keyboard on top, a real Claude Code session below. It hears every key you press, answers in large text, and changes the lesson, the music or the app itself to fit what you asked for.

No course to follow and no menus to learn. Sit down, open it, play, talk.

![Sheet music and keyboard on top, Claude Code below](docs/demo.png)

<sub>Two bars of a song I am learning. It is not included in this repository.</sub>

Named after the first key every beginner looks for.

## Just say it

| You want to… | Say something like |
|---|---|
| **Start from zero** | "I have never touched a piano" · "teach me the next thing" |
| **Learn a song** | "I want to play this song" · "just the left hand" · "only the bar I keep getting wrong" |
| **Practise** | "slower" · "again" · "hide the notes" · "give me a metronome at 60" · "make it harder" |
| **Train your ear** | "play me four notes and let me find them" · "is this one major or minor?" |
| **Understand** | "why does this part sound so sad?" · "what chord is that?" |
| **Make it yours** | "give me a backing and let me improvise" · "how can I play this more like film music?" |
| **Just listen** | "play the whole song" |
| **Change the app** | "put a five minute timer in the corner" · "make the notes blue" · "loop it three times" |
| **Have a bad day** | "I'm bored" · "this is too hard" · "I only have five minutes" |

These are examples, not commands. Say it your own way, by voice or by typing. If there is no button for it, Claude writes a few lines of code into the open window; a reload wipes them.

And if you have no idea what to ask, say nothing: it picks up where you left off and hands you the next exercise.

## What is under it

- **Follows your playing** over MIDI. Right notes turn green, wrong ones red, and it waits for you.
- **Plays on your own piano**, one phrase or the whole song, while the sheet scrolls along.
- **Live mode.** Leave the laptop on the piano and talk. It answers in text, never with a voice over your music.
- **Exercises written for you**, on the spot, from what you just stumbled on: by sight, from memory, by ear, in time, or improvising.
- **Any song you have as MIDI.** Drop the file in and it becomes sheet music you can practise.
- **Remembers you.** Progress is a plain Markdown file you can read and edit.
- **Yours to reshape.** How it teaches is in `CLAUDE.md` and `LESSONS.md`, in plain English. Want a jazz teacher, or a strict one? Edit the text.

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
