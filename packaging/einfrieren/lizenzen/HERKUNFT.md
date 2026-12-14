# Licence texts kept in the repository · Herkunft der Lizenztexte

The texts the build cannot take from the build venv (Aufgabe 679; decision
F-2 (a) on Bericht 678). `PatchHamster.spec` puts the folders
`Qt-PySide6-shiboken6/` and `supriya-midi/` into `THIRD-PARTY-LICENSES/` of
the package; `supriya-midi/` only where the MIDI module is supriya-midi
(macOS, Windows). `vergleich/` does not go into the package.
`tests/test_lizenzen_679.py` holds every file against this table.

- **Qt, PySide6, shiboken6:** their wheels carry no licence text (Bericht 678,
  B-2); their licence is `LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only`
  (METADATA of the wheels). The three texts are those of Qt's own source tree
  (folder `LICENSES`), as the distribution package `qt6-base` 6.12.0 installs
  them under `/usr/share/licenses/qt6-base/`. Which of the three licences
  applies, and which of the other texts of Qt's source tree belong into the
  package, is open (Bericht 678, section 6, point 1; decision F-8 (b)).
- **RtMidi, nanobind, robin_map:** built into `supriya_midi/rtmidi_ext`; their
  texts stand only in the source archive of supriya-midi (Bericht 678, B-4),
  `supriya_midi-26.10b4.tar.gz` from PyPI, 1 711 802 bytes, sha256
  `1d14756db9d66e53c4da1609932950d80e96e110b3473d1a95f1e71ddf650672` (as in
  Bericht 583). Taken from it on 2026-11-14 and renamed; the archive is not
  kept. The pin in `pyproject.toml`: supriya-midi 26.10b4. Another version
  needs these texts again.
- **`vergleich/`:** the MIT text of supriya-midi from the same archive, byte
  for byte the `licenses/LICENSE` of its wheel. The package takes that text
  from the dist-info of the build venv, not from here.

| file | sha256 | bytes | from |
|---|---|---|---|
| `Qt-PySide6-shiboken6/LGPL-3.0-only.txt` | `da7eabb7bafdf7d3ae5e9f223aa5bdc1eece45ac569dc21b3b037520b4464768` | 7651 | `qt6-base` 6.12.0, `LGPL-3.0-only.txt` |
| `Qt-PySide6-shiboken6/GPL-3.0-only.txt` | `8ceb4b9ee5adedde47b31e975c1d90c73ad27b6b165a1dcd80c7c545eb65b903` | 35147 | `qt6-base` 6.12.0, `GPL-3.0-only.txt` |
| `Qt-PySide6-shiboken6/GPL-2.0-only.txt` | `8177f97513213526df2cf6184d8ff986c675afb514d4e68a404010521b880643` | 18092 | `qt6-base` 6.12.0, `GPL-2.0-only.txt` |
| `supriya-midi/RtMidi-LICENSE` | `7fa091d9c1aa492ebfcafa9f919d27bbce61e4f048ece2dfc3b7f93181e9e364` | 1349 | `supriya_midi-26.10b4/ext/rtmidi/LICENSE` |
| `supriya-midi/nanobind-LICENSE` | `f305091a4e57805870b217a28ea4b1f16610eece8457d2370f822a9696b75836` | 1521 | `supriya_midi-26.10b4/ext/nanobind/LICENSE` |
| `supriya-midi/robin_map-LICENSE` | `11f2c685ba565a31aef1219f63a7a8845602c97bff70016b9e3278dfe51a2ec5` | 1102 | `supriya_midi-26.10b4/ext/nanobind/ext/robin_map/LICENSE` |
| `vergleich/supriya-midi-26.10b4-LICENSE` | `02ede776a0dc8ce57121978ea02878913ba7cd94fad45e58fb02cd47a519f2c4` | 1072 | `supriya_midi-26.10b4/LICENSE` |

Python's text is not kept here: the build takes `LICENSE.txt` of the Python
it runs on (`sysconfig.get_path("stdlib")`, on Windows also `sys.base_prefix`).
