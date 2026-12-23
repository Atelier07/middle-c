# `--js` tricks: things without a button

`python3 app/teach.py --js 'code' --say "..."`. Single quotes around the code, double quotes inside. `return` a value to see it. A reload wipes everything, so nothing can break for good. For long work use `setTimeout`/`setInterval`; do not `await` over 10 seconds.

## Ready to use
- `play()` play or stop the example · `stop()` · `restart()` back to the first note · `playAll()` whole song · `goBack()` previous exercise
- `state()` song, bars, step, speed, whether it is playing
- `knobs({speed:50,right:100,left:40,pedal:0})`
- `send({n:60,v:70})` press a key on the real piano (60 is middle C), `v:0` releases it · `send({midi:[192,number]})` raw MIDI
- `status("...")` line under the keyboard · `$("#loi")` big hint · `$("#sheet")` · `$("#phim")` keyboard · `keys[60]` one key on screen · `noteName(60)` · `light(60,"toi")` make a key yellow, `light(60,"toi",false)` undo

## Tested
- Loop the example 3 times: `let k=0;const h=setInterval(()=>{if(state().playing)return;if(k++>=3)return clearInterval(h);play()},700)`
- Bigger hint: `$("#loi").style.cssText="font-size:40px;line-height:50px"`
- Colour of the note to play: `document.documentElement.style.setProperty("--toi","#4da6ff")`
- Play a chord: `[55,58,62].forEach(n=>send({n,v:60}));setTimeout(()=>[55,58,62].forEach(n=>send({n,v:0})),1500)`
- Where are we: `return state()`
