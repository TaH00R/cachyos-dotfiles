# Ambient home workspace

Design spec for a CachyOS + Hyprland home workspace at 1920×1080. All sizes are in px at scale 1.

Reference mockup: https://claude.ai/artifact/3a6k19xC84m7Svt4HF5nRE (private until its owner shares it)

## Concept

A year of GitHub contributions drawn as a city at night. Each building is one day. Code rain falls onto the roofs under a moon made of terminal characters. The city is the loud part; every other tile stays flat, solid and quiet.

### Rules

1. **Do not change the sidebar.** Keep the existing bar exactly as it is.
2. Tiles are opaque. No blur or transparency behind text.
3. Coral means "now": the current streak, and small live accents. Do not use it for general decoration.
4. Every graphic shows real data. The exceptions are the moon, the vinyl and the waveform shape.
5. Sentence case everywhere. No all-caps labels outside the existing sidebar.

## Layout

| Tile | x | y | width | height |
|---|---|---|---|---|
| Sidebar (existing) | 0 | 0 | 53 | 1080 |
| Contribution city | 67 | 14 | 1365 | 724 |
| Terminal | 67 | 752 | 640 | 314 |
| Session | 721 | 752 | 711 | 314 |
| Clock | 1446 | 14 | 460 | 250 |
| Player | 1446 | 278 | 460 | 788 |

- Gap between tiles and at screen edges: 14
- Corner radius: 14 on tiles, 6 on the album sleeve, 2 on small bars
- Tile padding: 28 left and right, 24 to 28 top and bottom

At other resolutions, keep the sidebar at 53 and the right column at 460, and let the city and session tiles take the remaining width.

## Color

| Token | Hex | Use |
|---|---|---|
| `tile` | `#1C1026` | Tile background |
| `terminal` | `#120A1A` | Terminal background |
| `text` | `#F6EAF7` | Main text |
| `text-muted` | `#CDB3D1` | Labels, secondary text |
| `track` | `#4A3158` | Unplayed waveform, inactive parts |
| `orchid` | `#EFB0F0` | Clock tile, play button |
| `orchid-light` | `#F3BDF4` | Played waveform, gradient end |
| `orchid-key` | `#D48FD8` | Terminal keys |
| `violet` | `#7A5CFF` | Gradient start |
| `coral` | `#FF7D7F` | Gradient accent, record label |
| `coral-text` | `#FF9A94` | Streak number, prompt |
| `selected` | `#3D2450` | Background of an active toggle |

Text on `orchid` is always `tile`, never white.

### Contribution levels

| Level | Normal day | Day in current streak |
|---|---|---|
| 0 | `#33223F` | `#33223F` |
| 1 | `#653E76` | `#8A3A4E` |
| 2 | `#935BA1` | `#BC5061` |
| 3 | `#C27DCA` | `#EC6D76` |
| 4 | `#F3BDF4` | `#FFB0A9` |

### Wallpaper

Diagonal bands at 118deg with hard edges and no blending. Only the gaps show it.

| From | To | Color |
|---|---|---|
| 0% | 14% | `#3B3FA0` |
| 14% | 31% | `#7A3FB0` |
| 31% | 38% | `#C24F9B` |
| 38% | 57% | `#4A2A86` |
| 57% | 63% | `#F0607A` |
| 63% | 80% | `#8E3FA6` |
| 80% | 86% | `#FF8F8C` |
| 86% | 100% | `#4B3AA6` |

## Type

- **Instrument Sans** for the interface. Large numbers use weight 600 at 75% width with tabular figures.
- **Sometype Mono** for the terminal, rain and moon only.

Both are on Google Fonts.

| Element | Size | Weight | Notes |
|---|---|---|---|
| Clock | 190 | 600 | 75% width, letter spacing -0.04em |
| Contribution total | 168 | 600 | 75% width, letter spacing -0.03em |
| Session timer | 76 | 600 | 75% width, letter spacing -0.02em |
| City stats | 36 | 600 | |
| Track title | 34 | 600 | |
| Total caption, session totals | 26 | 400 / 600 | |
| Date | 25 | 500 | |
| Artist | 19 | 400 | |
| Terminal | 18 | 400 | Line height 29 |
| Labels | 17 | 400 | |
| Month labels | 14 | 500 | Smallest text allowed |

## Tiles

### Contribution city

**Text**, top left: account name with refresh button, total, caption, then three stats (today, last 7 days, current streak). Add "your longest" to the streak label only when the current streak equals the longest.

**Data:** 53 weeks × 7 days, level 0 to 4 per day. GitHub's GraphQL `contributionCalendar` returns `contributionCount` and `contributionLevel` for each day.

**Projection**, relative to the tile's top left:

```
x = 32  + week * 22.8 + day * 12
y = 592 - week * 3.6  + day * 9.6 - height
```

**Buildings**

- Footprint: 0.84 of a cell on both axes
- Height by level: 2, 24, 52, 88, 132. Add 0 to 14 at random when the level is above 0. Seed the random values so heights stay the same between redraws.
- Roof: level color
- Front face: level color at 72% brightness at the top, fading to 34% at the base
- Left face: level color at 30% brightness
- Windows, on buildings taller than 20: 3 columns, 2.6 × 3.6 each, a row every 8, about 58% lit. Of the lit ones, 30% are `#FFF1E0` and the rest are white at 33% opacity.
- Draw order: day 0 to 6, and within each day, week 52 down to 0
- Reflection, below the front row only: level color from 40% opacity to 0, length `14 + height * 0.8`

**Moon**, behind the buildings

- Center (985, 232), radius 188
- Characters from dark to bright: `.:-=+*#%@`
- Grid 9 × 12, font size 13, weight 600
- Vertical gradient: `#F3BDF4`, `#D77FD0` at 55%, `#FF7D7F`
- Brighter on the left, with five darker craters and a soft `#C24F9B` glow

**Rain**, in front of everything except the text

- Drops per week: that week's levels added up, divided by 5, rounded up
- Each drop lands on the roof of a random active day in its week
- Trail of 9 to 17 characters spaced 15 apart, fading toward the tail
- White head, `#DDA0E2` trail, or `#FF9A94` over the streak
- Moves 8 to 17 px every 60 ms
- On landing: a white ripple that grows and fades over 7 frames
- Left of x = 600, use 4-character trails that start 90 px above the roof, so rain never crosses the headline

### Terminal

A real, focused terminal window running `fastfetch`, with a live prompt below it.

- Rows: os, wm, session, battery, playing
- ASCII crescent moon at top right, with a gradient from `#F3BDF4` to `#FF7D7F`
- Six 20 × 20 color swatches at bottom right: `#4A3158`, `#7A5CFF`, `#C27DCA`, `#F3BDF4`, `#FF7D7F`, `#FFB0A9`
- 3 px rotating gradient border (see Hyprland)

### Session

- Label with the start time, then the running timer
- Totals for today and this week on the right
- Gauge: one bar per 10 minutes. Active bars come first at 58 tall, blending from `violet` to `orchid-light`. Idle bars follow at 45% height in `#5A3E69`.
- The gauge shows totals, not when the idle time happened. Keep the "1 bar is 10 minutes" caption.

### Clock

- `orchid` background, the only light tile
- Time in 24-hour format, date below
- 24 ticks at bottom right, one per hour, 2 wide. Every sixth is 24 tall and the rest are 14. Hours that have started are solid; the rest are at 31% opacity.

### Player

- Album sleeve: 330 × 330, left aligned, real cover art
- Vinyl: 314 diameter, right aligned behind the sleeve. One turn every 6 seconds while playing; holds its position when paused.
- Title, artist, album. Leave "Remastered" out of the title when the album name already says it.
- Waveform: 58 bars, up to 62 tall, played part in `orchid-light`. The shape is decorative and only the fill shows progress.
- Controls: shuffle, previous, play/pause, next, repeat. Play/pause is 112 × 64 and the others are 48 × 48.
- Data and controls: MPRIS, for example through `playerctl`

## Motion

| Element | Timing |
|---|---|
| Rain | 60 ms per frame |
| Vinyl | 6 s per turn, linear |
| Terminal border | 8 s per turn, linear |
| Cursor blink | 1.1 s |

Nothing else moves by itself. Provide a reduced-motion setting that stops all four and leaves the rain as a still frame.

## Performance

- Draw the moon, buildings, reflections and labels once to an off-screen image. Redraw it only when contribution data changes.
- On each frame, draw that image and then the rain.
- Pause the rain when the workspace is hidden or the screen is locked.
- On battery, slow the rain or stop it. A rotating border also makes Hyprland redraw constantly, so stop that too.
- Refresh GitHub data every 15 to 30 minutes, not every minute. If a refresh fails, keep showing the last data.

## Hyprland

Starting point. Config syntax changes between Hyprland versions, so check it against the wiki for the installed one. These values are global: they affect every workspace.

```ini
general {
    gaps_in = 7
    gaps_out = 14
    border_size = 3
    col.active_border = rgba(F3BDF4ff) rgba(7A5CFFff) rgba(FF7D7Fff) rgba(F3BDF4ff) 45deg
    col.inactive_border = rgba(1C1026ff)
}

decoration {
    rounding = 14
}

animations {
    enabled = true
    bezier = linear, 0, 0, 1, 1
    # speed is in units of 100 ms, so 80 = 8 seconds
    animation = borderangle, 1, 80, linear, loop
}
```

If the bar reserves its own 53 px, tiled windows start after it and `gaps_out` gives the correct 14 px offset.

The terminal is a normal tiled window. The other tiles can be layer-shell widgets or windows, depending on the widget tool in use.

## Build order

1. Wallpaper, gaps, rounding and border
2. Clock and session tiles
3. Player with MPRIS
4. City as a still image from real GitHub data
5. Rain, then the pause and battery rules

## Still to decide

- **Widget tool:** Quickshell, AGS, Eww or other. Match whatever draws the current panels.
- **Clock tile:** it repeats the time in the sidebar. If it goes, the player takes the full 1052 height.
- **Mockup data:** building heights in the mockup were read by eye from a screenshot. Use live GitHub data in the build.

## Done when

- The sidebar matches the original exactly
- The total, streak and today's count match GitHub
- All text is readable over the city, including while rain is falling
- Pausing music stops the vinyl and the waveform
- Rain uses no CPU when the workspace is hidden