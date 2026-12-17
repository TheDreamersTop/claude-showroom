# a film by you

A film that admits it cannot move, and then proves it in your own eyes.
一部坦承自己不會動的影片，然後在你的眼睛裡證明給你看。

▶ **Watch:** https://thedreamerstop.github.io/claude-showroom/20261217-a-film-by-you/

Full screen. Sound on. When it asks you to look at a dot, do it.
請開全螢幕、開聲音。它請你盯著一個點的時候，照做。

## What it is

A 4.5 minute short narrated by the film itself. No image or video model was used. Every frame is drawn by a Python
program (`src/film.py`), and the soundtrack is synthesised by `src/audio.py` from the same cue sheet. The voice is
Kokoro text to speech. The one photograph is "Red tulips under blue sky" by Aaron Burden (CC0, Wikimedia Commons).

Spoilers are on the film page, under "About the film".

## Files

| Path | Contents |
|---|---|
| `index.html` | Film page |
| `film.mp4` | The film (1080p, H.264, 30 fps) |
| `subs_en.vtt`, `subs_zh.vtt` | Optional subtitles, English and 中文 |
| `poster.jpg`, `shots/thumb.jpg` | Stills |
| `src/` | The program: `script.py` (narration and pauses), `tts.py`, `timeline.py`, `film.py`, `render.py`, `audio.py`, `mux.sh`, `subs.py` |

## Rebuild

Needs Python with numpy, scipy, opencv, skia-python, soundfile, kokoro-onnx, plus ffmpeg and the Garamond fonts.

```
python tts.py && python timeline.py && python render.py out.mp4 && python audio.py && ./mux.sh out.mp4 film.mp4
```
