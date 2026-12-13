# pixelcut – Stand

Stand: 04.12.2026 (Betreuungs-Sitzung)

## Version
| lokal (`pyproject.toml`, `pixelcut.py`) | GitHub-Tag | PyPI | Skill `~/.claude/skills/pixelcut` |
|---|---|---|---|
| 1.9.18 (lokal, nicht veröffentlicht) | v1.9.17 | 1.9.17 | 1.9.17 |

CI: der rote `tests`-Lauf zu v1.9.15 war der WebKit-Job (macOS-Runner nicht zugeteilt, Kapazität), kein Testfehler; nach Neustart grün.

Synthetischer Prüfstand (`bench/swap_bench.py`, 108 Fälle): 97 innerhalb der Schwellen (1.9.17; 1.9.15/1.9.16: 96). Die Zahl 51 von 72 im README stammt aus einer älteren Bench-Konfiguration.

## Erledigt am 08.–13.12.2026 (1.9.18, lokal)
- **Geisterrand beim Tausch:** Die Farbauswahl endet, wo das Rot verblasst. Weicher Rand und heller Schein eines weichen Elements blieben deshalb als Umriss stehen, und Telea füllte das Loch aus diesem Rand (rosa Abdruck). Neu ist `swap_soft_rim`. Die Oberfläche wird von weiter außen vorhergesagt, und pro Richtung zählt jeder Ring zum Rand, der im Median noch davon abweicht. Ein Ring an Haar oder Struktur zählt nur mit Mischpixeln, ausreißende Richtungen (Strähne) werden gekappt. Der Rand wird nur genommen, wenn ein weicher Rand oder Schein gemessen ist. Bei scharfen Kanten bleibt alles wie in 1.9.17. Vorbild: Masken-Dilatation vor dem Inpainting (Inpaint-Anything `dilate_mask`), hier gemessen statt fest.
- **Urteil beim Tausch:** Es ist nie besser als die Heilung des freigelegten Teils außerhalb der neuen Form (`swap_verdict(..., only=)`). 1.9.17 meldete bei `--shape diamond` „ok“ trotz sichtbarem Heilrest.
- Zahlen: Prüfstand 97/108 -> 97/108, kein Fall geändert. Fremdbild 12/72, ehrlich 68, verschwiegen 4 -> unverändert. Nur ein Fall weicht ab: china heart 5402, dE 25,4 -> 26,1, war schon durchgefallen. Synthetisches Glanzherz: Ring 9,2 -> 1,2 dE, innen 16,4 -> 2,0.
- Offen: `docs/pixelcut.py` noch nicht nachgezogen (`test_web_copy_is_the_same_file`). Rechte Herzhälfte in `herz_vorher.png`: Die Strähne wird dort nicht als Deckschicht erkannt, weil außen nur ein Ende liegt. Der Haarrand zeigt die Lappenform. Ein zweiter `--at`-Punkt läuft ins Haar aus, weil die Auto-Toleranz für alle Punkte gemeinsam gilt.

## Erledigt am 04.12.2026
- **1.9.17: Foto-Pfad.** (a) Ursache des Verlusts auf dem synthetischen Prüfstand belegt: nicht Telea, sondern `--shape none` malte im Foto-Pfad den Strähnenschatten ungeprüft auf den Untergrund. Neu `swap_surface_cast`: nur der Schatten, den das Bild neben der Strähne außerhalb des Elements zeigt. (b) Stil-Erkennung nach Athitsos 1997 / Chen 2006 (exakt einfarbige 3x3-Umgebungen ohne Element). Kriterium vorab in `bench/BLIND_STIL.md`: synthetisch 96 -> 97, blinde Menge 5 (`--first-seed 90`): innerhalb 15 = 15, verschwiegen 7 -> 5, realistisch 35 -> 36 (gepaart nicht aufgelöst, p = 1).

## Erledigt am 03.12.2026
- **1.9.16: Urteil erkennt abgeschnittene Linien/Kanten** (Fuge, Ader, Blütenrand läuft unter dem Element durch und endet nach der Heilung am Rand). Blinde Menge (vorab eingefroren, `bench/BLIND_URTEIL.md`): verschwiegene Fehler 10 -> 5 von 96, Fehlalarme 8 -> 10. Ein erster Anlauf ist auf der ersten blinden Menge durchgefallen und wurde an der Ursache (Schwelle) korrigiert.
- Verworfen: Texturprüfung richtig messen (trennt nicht, jede Heilung ist glatter als ein Foto).

## Versucht am 04.12.2026, nicht veröffentlicht (Belege in `bench/BLIND_AUSWAHL.md`, `C:\Users\borro\specs\pixelcut-stil-erkennung\BEFUND.md`)
- PatchMatch (MIT) als Ersatz für Telea: kein messbarer Gewinn, weil fast jedes Foto als „drawing“ läuft und der Zeichnungs-Füller die Füllung überschreibt.
- Stil-Erkennung nach Athitsos/Chen (exakt einfarbige Flächen): echte Fotos besser (innerhalb 19 -> 21, verschwiegen 5 -> 3), synthetischer Prüfstand 96 -> 84 (Foto-Pfad weicht den Strähnenrand auf) -> zurückgestellt.
- Auswahl läuft nicht aus (P2): drei Anläufe, jeder mit Nebenwirkung -> zurückgestellt.
- CI: WebKit läuft jetzt auf Ubuntu (macOS-arm64-Runner wurden wiederholt nicht zugeteilt).

## Offen (wichtigstes zuerst)
0. **Spock-Prüfung 1.9.17** (`C:\Users\borro\specs\spock-pruefung-1.9.17\BERICHT.md`): Zahlen bestätigt. Befunde: (a) Strähnenkante im Foto-Pfad schlechter: blinde Menge 5 `edge_px` 12 neu durch, 2 neu bestanden (p = 0,013), synthetische Foto-Fälle dE 2,23 -> 2,80; die Zählung „innerhalb“ verdeckt das -> Strähnenrand im Foto-Pfad 1:1 behalten (Ebenenlogik), Kriterium vorab inkl. `edge_px` gepaart. (b) Zweig „gemessenen Untergrund-Schatten zeichnen“ (`swap_surface_cast` > 0) greift fast nie (nur 8-10 px Strähne außerhalb); End-to-end-Test bauen, sonst den Zweig entfernen (Ansage nötig). (c) Stil-Grenze 0,75 kippt JPEG-/kleine Zeichnungen auf „Foto“ (an 24 JPEG-Zeichnungen neutral); JPEG-Zeichnungen in einen Prüfstand aufnehmen. (d) 11 von 19 Mutanten überleben (Schwellen 0,3/0,75, Element-Ausschluss).
1. **PatchMatch als Heil-Adapter**: gemessen am 04.12. (`bench/BLIND_PATCHMATCH.md`): realistisch 14 -> 32 von 96, innerhalb 9 -> 14, aber verschwiegen 1 -> 2 -> nicht veröffentlicht (Patch in `C:\Users\borro\specs\pixelcut-stil-erkennung\`). Vorher das Urteil für Texturfüllungen nachziehen (die Schmier-Prüfung wird bei echter Textur blind), dann neu auf `--first-seed 110`.
2. **Auswahl läuft aus** (`swap_add_tinted`, 2-4 von 96 ohne Ergebnis): nächster Ansatz über die Form statt die Farbe.
3. **Restliche verschwiegene Fehler im Urteil** (5 von 96 auf Echtfotos): kleine Farbabweichungen in feiner Struktur (Fell, Kies, Netzhaut) und eine Strähne, die im dunklen Grund ihre Form verliert. Verbrauchte blinde Mengen: 50, 60, 70, 80, 90, 100; nächste freie: 110.
4. **Ebene 3 explizit** (Ebenenlogik): Schatten höherer Ebenen auf der Fläche erkennen und beim Tausch übernehmen, statt nur Strähne→Karo.
5. **Wandschatten** (Ebene 5) fehlt.
6. Heilung auf stark strukturierten Fotos (Gras, Kies, Kaffee) ist brauchbar, aber nicht pixelgenau (23 von 96 innerhalb der Schwellen, blinde Menge).
7. Dünne Strähne über dem Element: Haar-Matting/Segmentierung fehlt; mehrere sich kreuzende Strähnen werden nicht sicher erkannt.
