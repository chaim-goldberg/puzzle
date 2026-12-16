# Music Mapper

Music Mapper shows how the songs in my library are connected: who sampled whom, which
artists share producers, which tracks sit at the same tempo. It has three parts: a Python
engine that does the analysis, a native Mac app that shows the results, and a short demo
video for the launch post. I'd like to borrow as much as I sensibly can and write the parts
that are actually new.

## 1. Engine (Python)

A command-line engine that walks a folder of music files and builds a graph of songs,
artists and relationships, saved as JSON for the app to load.

- **Metadata in and out.** Read the existing tags from MP3, M4A and FLAC files (title,
  artist, album, year, artwork) and write back corrected tags plus a MusicBrainz ID once a
  track is matched. Needs to handle the three formats without me learning each spec.
- **Look things up on MusicBrainz.** For each track, ask MusicBrainz for the recording,
  release, artist credits and relationships (producer, "samples", "covers"). Their API has
  rate limits and a required user agent; I'd rather use a client that already handles that.
- **Tempo.** Estimate each track's BPM from the audio itself, since tags are often missing or
  wrong. Accuracy within a couple of BPM is fine.
- **Sample detection (the core idea).** Given two tracks, find out whether one contains a
  piece of the other, and roughly where (timestamps). MusicBrainz knows some sample
  relationships but most aren't listed, so this has to come from the audio: something like
  the matching trick song-recognition apps use, but run across my own library.
- **Name matching.** Artist and track names differ between my tags and MusicBrainz
  ("Beyonce" vs "Beyoncé", "feat." vs "ft.", remaster suffixes). Need a fast fuzzy matcher
  to line them up before trusting a match.
- **Learn from an existing library manager.** Before designing the matching and tagging
  flow, I want to look at how a mature open-source music library manager that tags from
  MusicBrainz handles imports, matching confidence and plugins.
- Plumbing: progress output while scanning, retrying failed network calls, a JSON writer.
  Nothing special.

## 2. Mac app (Swift)

A native macOS app (SwiftUI) that loads the engine's JSON.

- **Graph view.** The main screen is an interactive graph of artists and songs: nodes you can
  drag and zoom, edges for "sampled", "produced by", "same tempo". Hundreds to a few thousand
  nodes. It's fine if this runs in a web view inside the app if that's the best option.
- **Colors from artwork.** Each artist node and the detail panel take their accent colors
  from the album artwork, so the graph doesn't look like a spreadsheet.
- **What's playing.** Highlight the song currently playing in Apple Music and jump to it in
  the graph.
- **Keyboard shortcuts.** Let the user set their own global shortcut to bring up the app and
  search, from a preferences pane.
- **Updates.** I'll distribute it outside the Mac App Store as a signed download, so it needs
  a standard way to check for and install updates.
- Preferences window, about box, menu bar items: standard SwiftUI, I'll write these.

## 3. Demo video

A 60–90 second video for the launch post and the README.

- **Explain how it works.** An animated walk-through of the engine's architecture, generated
  from the code itself (modules, data flow), with captions, so I don't hand-draw diagrams.
- **Drive the app automatically.** A coding agent should be able to click through the Mac app
  (open a library, search an artist, follow a sample edge) so the recording is repeatable
  instead of me doing takes by hand.
- **Record the screen.** Capture those clicks with smooth zoom into where the action is and
  export a clean MP4.
- **Put it together.** Join the architecture clip, the app recording and a title card into one
  video from a script, so I can regenerate it when the app changes.

## Constraints

- The engine and app will be open source under MIT, published on GitHub.
- Runs locally on a Mac; no paid services.
