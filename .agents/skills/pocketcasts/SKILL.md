---
name: pocketcasts
description: Use when Dan asks about his podcasts or Pocket Casts - his listening history or stats, a too-long Up Next queue, what to unsubscribe from, organizing folders, podcast or episode recommendations, or making a playlist of episodes - even if he never says "Pocket Casts".
---

# Pocket Casts

Dan's account is reached through the logged-in pocketcasts.com session in his Ardia browser. The scripts in `~/Code/pocketcasts-history` do the reading and writing; your job is the judgment. Every change goes: look at the data, propose, preview, Dan says yes, `--apply`.

## Commands

Run from `~/Code/pocketcasts-history`, one at a time (they share a browser session). `python3 library.py --help` has the plan formats.

| Need | Command |
|---|---|
| Refresh history (do this first) | `./export.sh` → `data/history.csv`, `data/daily.csv` |
| Plays per followed show, with folders | `python3 library.py shows` |
| Up Next with progress, hours left, listening pace | `python3 library.py queue` |
| Show and episode uuids; marks `HEARD` episodes | `python3 library.py find "Show" --match "text"` |
| Subscriptions and folders | `python3 library.py folders PLAN [--apply]` |
| New playlist | `python3 library.py playlist PLAN [--apply]` |
| Clean up Up Next | `python3 library.py upnext PLAN [--apply]` |

Write plans to `data/plans/` (git-ignored, like everything in `data/`). `folders` and `upnext` back up before changing anything and read the result back.

## Up Next cleanup

Sort every episode into one group:

- **keep**: about 15, roughly a week at his pace. Recent episodes and ones he's partway through.
- **later**: doesn't go stale (interviews, music, narrative shows). Goes to the "Listen Later" playlist.
- **remove**: dated. NBA talk, TV recaps and news more than about two weeks old.
- **played**: at least 85% finished.

Show him the groups with counts and hours, and call out the removals he might want to veto.

## Folders and unsubscribing

- Suggest unsubscribing only from shows with no plays in 12 months that were added over 6 months ago. Offer "Someday" for ones he's fond of.
- Start the plan from the current folders in `library.py shows`. The plan is the complete folder list: any folder left out gets deleted, so include the ones that aren't changing.
- New shows go into an existing folder that fits.

## Recommendations

- Work from what he finishes and stars. He follows people across shows, so search by guest too.
- Check every pick with `find`: it has to exist, and not be marked `HEARD`.
- Say picks are based on titles, guests and show notes.

## What the data can't tell you

- History has one row per episode with the last play only. Replays aren't recorded.
- A row doesn't mean he finished it; check `status`.
- `daily.csv` only goes back about two years.

## Limits

- Regular playlists accept shows he doesn't follow. Smart Playlists never include them.
- Smart Playlists can only be renamed or edited in the phone app; the web API refuses.
- After changes, tell him to tap Refresh Now in Profile on his phone before editing Up Next there.
- If a command fails partway, read the current state (`queue` or `shows`) before running it again.
