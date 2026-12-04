# pixelcut – Stand

Stand: 03.12.2026 (Betreuungs-Sitzung)

## Version
| lokal (`pyproject.toml`, `pixelcut.py`) | GitHub-Tag | PyPI | Skill `~/.claude/skills/pixelcut` |
|---|---|---|---|
| 1.9.16 | v1.9.16 | 1.9.16 | 1.9.16 |

CI: der rote `tests`-Lauf zu v1.9.15 war der WebKit-Job (macOS-Runner nicht zugeteilt, Kapazität), kein Testfehler; nach Neustart grün.

Synthetischer Prüfstand (`bench/swap_bench.py`, 108 Fälle): 96 innerhalb der Schwellen (1.9.15 und 1.9.16 identisch). Die Zahl 51 von 72 im README stammt aus einer älteren Bench-Konfiguration.

## Erledigt in diesem Durchgang
- **1.9.16: Urteil erkennt abgeschnittene Linien/Kanten** (Fuge, Ader, Blütenrand läuft unter dem Element durch und endet nach der Heilung am Rand). Blinde Menge (vorab eingefroren, `bench/BLIND_URTEIL.md`): verschwiegene Fehler 10 -> 5 von 96, Fehlalarme 8 -> 10. Ein erster Anlauf ist auf der ersten blinden Menge durchgefallen und wurde an der Ursache (Schwelle) korrigiert.
- Verworfen: Texturprüfung richtig messen (trennt nicht, jede Heilung ist glatter als ein Foto).

## Versucht am 04.12.2026, nicht veröffentlicht (Belege in `bench/BLIND_AUSWAHL.md`, `C:\Users\borro\specs\pixelcut-stil-erkennung\BEFUND.md`)
- PatchMatch (MIT) als Ersatz für Telea: kein messbarer Gewinn, weil fast jedes Foto als „drawing“ läuft und der Zeichnungs-Füller die Füllung überschreibt.
- Stil-Erkennung nach Athitsos/Chen (exakt einfarbige Flächen): echte Fotos besser (innerhalb 19 -> 21, verschwiegen 5 -> 3), synthetischer Prüfstand 96 -> 84 (Foto-Pfad weicht den Strähnenrand auf) -> zurückgestellt.
- Auswahl läuft nicht aus (P2): drei Anläufe, jeder mit Nebenwirkung -> zurückgestellt.
- CI: WebKit läuft jetzt auf Ubuntu (macOS-arm64-Runner wurden wiederholt nicht zugeteilt).

## Offen (wichtigstes zuerst)
1. **Stil-Erkennung ist falsch** (`swap_style`): fast alle echten Fotos gelten als Zeichnung. Zuerst den Foto-Pfad reparieren (Strähnenrand 1:1 behalten), dann den Stil-Patch erneut messen; danach PatchMatch als Heil-Adapter (`bench/real_bench.py --scale 3`, Realismus-Maß `dE_low`/`tex_ratio`). Blinde Menge: `--first-seed 90`.
2. **Auswahl läuft aus** (`swap_add_tinted`, 2-4 von 96 ohne Ergebnis): nächster Ansatz über die Form statt die Farbe.
3. **Restliche verschwiegene Fehler im Urteil** (5 von 96 auf Echtfotos): kleine Farbabweichungen in feiner Struktur (Fell, Kies, Netzhaut) und eine Strähne, die im dunklen Grund ihre Form verliert. Nächste blinde Menge: `--first-seed 70`.
4. **Ebene 3 explizit** (Ebenenlogik): Schatten höherer Ebenen auf der Fläche erkennen und beim Tausch übernehmen, statt nur Strähne→Karo.
5. **Wandschatten** (Ebene 5) fehlt.
6. Heilung auf stark strukturierten Fotos (Gras, Kies, Kaffee) ist brauchbar, aber nicht pixelgenau (23 von 96 innerhalb der Schwellen, blinde Menge).
7. Dünne Strähne über dem Element: Haar-Matting/Segmentierung fehlt; mehrere sich kreuzende Strähnen werden nicht sicher erkannt.
