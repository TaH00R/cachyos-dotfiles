# cachyos-dotfiles

My CachyOS desktop: Hyprland, a hand-written Quickshell interface, and colours that follow the wallpaper. Everything lives in this one repo and is linked into place.

![The ambient workspace: a year of GitHub contributions as a city at night, with a terminal, session tracker, clock and Spotify player](screenshots/ambient.webp)

## Ambient workspace

`Super+A` opens a home screen made of live tiles.

- **City:** a year of GitHub contributions, one building per day. The current streak glows coral.
- **Terminal:** a real terminal, with system details that update in place.
- **Session:** how long this session has run, and how much of it was active.
- **Player:** whatever Spotify is playing, with controls.

The full design is in [DESIGN.md](config/personal/DESIGN.md).

## Screenshots

`Print` freezes the screen and ties threads from its corners to your pointer.

- **Click a window** to capture just that window.
- **Drag** to capture any area.
- `Esc` or right-click cancels.

![The screenshot selector, with threads running from the screen corners to the selected window](screenshots/selector.webp)

The preview card can copy, edit, open or delete the picture. **Text** copies the words in it, and **QR** appears when there is a code to open. Swipe the card right to dismiss it.

| Preview card | Notifications |
|---|---|
| ![Preview card](screenshots/preview-card.webp) | ![Notifications with buttons](screenshots/notifications.webp) |

Click a notification to open its app, use its buttons, or swipe it away.

## Music

`Super+S` opens the music panel. Behind it is [spotify-player](https://github.com/aome510/spotify-player), a lightweight terminal player, in its own window with colours that follow the wallpaper while it plays.

| Keys | Action |
|---|---|
| `Super+S` | Music panel: lyrics on the left, controls and playlists in the middle, queue on the right. Pick a playlist and it plays on shuffle, or click a queued song to skip to it |
| `Super+Shift+P` | Your playlists, in the full player. Press again to hide it |
| `Super+R` | Shuffle again: a new order, without stopping the current song |
| `Super+Shift+Q` | Queue |
| `Super+Shift+L` | Lyrics |
| `L` in the player | Liked songs |

![The music panel: lyrics with the current line glowing, playback controls and playlists, and the queue](screenshots/music.webp)

The lyrics follow the song when timed ones exist. They come from [LRCLIB](https://lrclib.net), which is sent the title and artist of the song.

It needs Spotify Premium. Run `music login` once to connect your account. Until then, or after `music use official`, the same key opens the official app.

## Wallpapers and colours

`Super+Shift+W` opens the wallpaper picker. The bar, terminal, launcher, lock screen, window borders, GTK and Qt apps all take their colours from the picture.

![The wallpaper picker, showing the generated palette](screenshots/wallpaper.webp)

## Launchers

| Apps: tap `Super` | Projects: `Super+O` | Shortcuts: `Super+/` |
|---|---|---|
| ![App launcher](screenshots/launcher.webp) | ![Project picker](screenshots/projects.webp) | ![Shortcut list](screenshots/shortcuts.webp) |

The project picker lists `~/projects`, newest first, with each one's branch and unsaved files. `Enter` opens the editor and a terminal there; `Alt+Enter` opens only the terminal.

## System tools

`Super+X` opens one window with twelve tools: tasks, resources, devices, services, startup apps, events, system info, kernels, diagnostics, environment variables, users and groups, and scheduled tasks. `tools services` opens a page directly.

- `Ctrl+Tab` changes page, `Ctrl+F` searches, `F5` refreshes and `Esc` goes back or closes.
- Anything that needs administrator rights asks for your password first.
- Kernel installs, updates and password changes continue in a terminal, so you see what they do.
- Environment changes apply at the next sign-in. Those and new scheduled tasks stay out of git, because they can hold private values.

It is a separate program from the desktop shell and uses nothing while closed.

## File tools

`Super+Shift+X` opens a second app for files and drives: disk usage, partitions, duplicates, bulk rename, file locks, file integrity, drive health, backups, secure erase, clean up, permissions and folder comparison. `file-tools backup` opens a page directly.

- Removed files go to the trash, except in Secure erase.
- The system drive can't be formatted here, and erasing anything else asks you to type its name.
- Bulk rename shows every new name first, never overwrites a file, and can undo the last run.
- Backups are plain dated folders. Unchanged files are shared between versions, so they take no extra space.
- Overwriting a file on btrfs does not reliably destroy it, and Secure erase says so.

## Network tools

`Super+Alt+X` opens a third app: network monitor, connections, ports, DNS test, speed test, firewall, VPN, data use, devices nearby and the hosts file. `network-tools firewall` opens a page directly.

- Data use is counted every 5 minutes by `personal-traffic.timer`. On a new install, turn it on with Start recording on that page.
- The speed test uses Cloudflare's servers, the DNS test also asks Cloudflare, Google and Quad9, and nothing is sent until you start one.
- Firewall uses ufw. Ports opened by Docker go past it, and Ports points those out.
- Hosts file keeps a copy from before the last change, so it can be undone.

## Desktop tools

`Super+Ctrl+X` opens a fourth app for Hyprland itself: settings, window rules, window layouts, shortcuts, key remapping, mouse, monitors, always on top, a ruler and pointer tools, window profiles, app workspaces and opacity. `desktop-tools shortcuts` opens a page directly.

- Changes are kept in `config/hypr/desktop-tools.json`. `config/hypr/config/desktop-tools.lua` is made from it and loaded last, so the hand-written files are never edited.
- Hyprland checks every change before it is saved, and it is rolled back if a reload reports an error.
- Monitor changes and key remaps undo themselves unless confirmed within 15 seconds.
- Remapped keys also use `~/.config/xkb`, which is not part of this repo. On a new computer, set them again.
- Window profiles stay on this computer, in `~/.local/state/personal/tools/profiles`.

## Sound and screen tools

`Super+Ctrl+Shift+X` opens a fifth app: volume mixer, audio devices, microphone, equalizer, sound connections, brightness, night light, screen colours and a screen recorder. `media-tools mixer` opens a page directly. Sliders can be dragged.

- The equalizer is a PipeWire filter in front of the output in use, run by `personal-equalizer.service` while it is on. Nothing else needs to be chosen as the output.
- The microphone level is only read while you watch it.
- The night light writes its schedule to `config/hypr/hyprsunset.conf`.
- Screen colours makes a colour profile from what you set by eye, or takes one made with a measuring device. A new one has to be confirmed within 15 seconds, or it is undone.
- The recorder asks which screen, window or area to record, and saves mp4 files in `Videos/Recordings`. `~/.config/personal/tools/recorder.py toggle` starts and stops it, and the page can give it a shortcut.

## Shortcuts worth knowing

| Keys | Action |
|---|---|
| `Super+D` / `G` | Discord, Steam (press again to hide) |
| `Super+Z` | Focus session: 25 minutes without notifications. Press again to stop |
| `Super+Shift+C` | Pick a colour on screen and copy its hex code |
| `Super+V` | Clipboard history |
| `Super+N` | Notification centre |
| `Super+L` | Lock |
| `Alt+Tab` | Window switcher |

For another length of focus session, run `focus 50`. `focus status` shows the time left.

## The `dots` command

The files in `~/.config` are links into this repo, so edit them wherever you like and then save.

```
dots status           what changed since the last save
dots save [MESSAGE]   save everything
dots undo             go back to the last save (keeps your changes in a stash)
dots log              earlier saves
dots doctor           check links, services, tools and the desktop shell
dots reload           restart the desktop shell and Hyprland's config
dots edit             open the config in your editor
```

## Cleaning up

| Command | What it does |
|---|---|
| `cache-clean` | Clears app and developer caches that have grown past their size limit |
| `cache-clean -n` | Shows what would be cleared, without changing anything |
| `cache-clean -o npm` | Clears just one of them |
| `cache-clean -a` | Clears every listed cache, whatever its size |
| `cache-clean -s` | Also trims old pacman packages, crash dumps and logs (asks for your password) |
| `tmp-clean` | Removes your own files in `/tmp` that have not been touched for a day |
| `tmp-clean -n` | Shows what would be removed, without changing anything |
| `tmp-clean -d 7` | Only removes files untouched for 7 days |

`cache-clean` also runs by itself once a week. It covers npm, Go, Bun, pip, uv, yay, paru, Brave, Firefox, the official Spotify app, Discord and VS Code. Apps that are open are skipped, and projects, documents, logins and settings are never touched.

`tmp-clean` keeps anything in use, and any folder holding git work that has not been committed or pushed.

## Install

On CachyOS, or Arch with the CachyOS repositories:

```
git clone https://github.com/TaH00R/cachyos-dotfiles ~/cachyos-dotfiles
~/cachyos-dotfiles/install.sh
```

This installs [the packages](setup/packages), links the config and turns on the services. Existing files are moved aside, never overwritten.

A few things are specific to my setup:

- The shell setup expects [HyDE](https://github.com/HyDE-Project/HyDE)'s zsh files. Without them, `~/.zshrc` needs its own loader.
- The city needs `gh auth login`.
- Brave, VS Code and JetBrains Toolbox have shortcuts but are not installed for you.
- Wallpapers are not included. Put yours in `~/Pictures/Wallpapers`.

## Layout

| Folder | What is in it |
|---|---|
| `config/personal/ui` | The interface: `desktop` (bar, notifications, clipboard, switcher, wallpapers, screenshot selector), `ambient`, `snap` (preview card), `tools` (System, File, Network, Desktop, and Sound and screen tools) and `launcher` |
| `config/personal/scripts` | The commands behind the shortcuts |
| `config/personal/tools` | What those five apps read and change |
| `config/personal/theme` | Turns a wallpaper into a palette and applies it |
| `config/hypr` | Hyprland, in Lua |
| `config/systemd/user` | Background services |
| `bin` | `dots`, `cache-clean` (weekly cache tidy) and `tmp-clean` |
| `setup` | Lists of links, packages and services |

## Licence

My own work here is under the [MIT licence](LICENSE), so use whatever you like. These parts came from other projects and are not covered by it:

| Files | From | Licence |
|---|---|---|
| `config/uwsm/env`, `config/uwsm/env-hyprland`, `config/uwsm/env.d/01-gpu.sh`, `config/zsh/user.zsh` | [HyDE](https://github.com/HyDE-Project/HyDE) | [GPL-3.0](LICENSES/GPL-3.0.txt) |
| The base of `config/hypr` | [CachyOS](https://github.com/CachyOS/cachyos-hypr-noctalia) | None stated |
| Instrument Sans and Sometype Mono, in `config/personal/ui/ambient/fonts` | Their authors | SIL Open Font License, included beside the fonts |

The CachyOS logo and the artwork in the screenshots belong to their owners.
