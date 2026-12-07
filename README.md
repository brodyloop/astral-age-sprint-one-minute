# Astral Age Sprint: One Minute of Star Magic

[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/brodyloop/astral-age-sprint-one-minute/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/brodyloop/astral-age-sprint-one-minute/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

Entry for the make.fun bounty
[Astral Age Sprint: One Minute of Star Magic](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
— a vertical video, 30–90 seconds, as the pilot for an 80s New Age space
magic fantasy series.

## The video

**"The Last Lighthouse of Andromeda."** A hooded traveller keeps a chrome
lighthouse on an asteroid. The beam sweeps a violet nebula; the traveller
climbs a spiral stair past glowing sigils, lights the great lamp, and the
beam becomes a rainbow bridge reaching a distant ringed planet. The traveller
is met in the first shot and remembered in the last.

Everything in the video is original and made by this program: procedural
visuals (PIL + numpy), synthesised synth-pad audio (numpy), no real people,
no borrowed clips, art, music, logos or characters.

## Files

- `video.mp4` — the pilot: 60 s, 1080x1920 vertical, H.264 + AAC.
- `generate_video.py` — the program that made the video. Run it to
  regenerate `video.mp4` from scratch (needs Pillow, numpy, ffmpeg).
- `keyframes.jpg` — the sheet of 8 stills the judge sees, made from
  `video.mp4` with exactly the commands in the bounty RULES.txt.
- `main.py` — stdlib-only entrypoint: copies `keyframes.jpg` to
  `/output/entry.png` and prints that path.

## Run

```sh
python3 generate_video.py
```

It renders 1440 frames at 540x960, synthesises the audio, and encodes
`video.mp4` (1080x1920, H.264 + AAC) with ffmpeg.
