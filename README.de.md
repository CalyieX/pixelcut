# pixelcut

**Bilder zerschneiden und bearbeiten, ohne die Pixel zu verändern, die du behältst. Füg die Teile zusammen und du bekommst das Original zurück, exakt.**

![license](https://img.shields.io/badge/license-MIT-blue) ![python](https://img.shields.io/badge/python-3.9%2B-informational) ![PyPI](https://img.shields.io/pypi/v/pixelcut) ![tests](https://github.com/CalyieX/pixelcut/actions/workflows/ci.yml/badge.svg)

*Du arbeitest mit 3D-Modellen? Schwesterwerkzeug: [meshcut](https://github.com/CalyieX/meshcut), dieselbe Idee für STL/OBJ/3MF.*

[English](README.md) | **Deutsch**

![Abzeichen entfernt, Stern eingesetzt](examples/swap_showcase.png)

**Sag deiner KI: „Tausche das Abzeichen gegen einen Stern.“** pixelcut führt den Befehl aus (`swap`), der Rest des Bildes bleibt, wie er war.

## Schnellstart

```bash
pip install pixelcut
pixelcut swap mascot.png star.png --at 300,342 --shape star --colour "#ffc83c" --strict
pixelcut split mascot.png parts --gap 0 --edge 0
pixelcut join parts rebuilt.png
pixelcut compare mascot.png rebuilt.png
```

[`mascot.png`](examples/mascot.png) ist der Roboter von oben. `swap` endet mit `verdict: ok`; die letzte Zeile gibt `SSIM 1.0000   mean |diff| 0.000   max |diff| 0` aus.

**[Im Browser ausprobieren, nichts wird hochgeladen: https://calyiex.github.io/pixelcut/](https://calyiex.github.io/pixelcut/)**

## Warum pixelcut

- **Verlustfrei:** `split --gap 0 --edge 0`, dann `join`: Ein deckendes Bild kommt mit 0 Abweichung zurück. Weiche oder halbtransparente Kanten kommen so zurück, wie sie über Weiß aussehen, auf 8 Bit gerundet (höchstens 0,5 von 255; `compare` zeigt 0). Die Transparenz selbst wird nicht wiederhergestellt.
- **Flexible Schnitte:** Keile um eine Mitte mit freien Winkeln, gerader oder gezackter Kante; außerdem Raster, Streifen und beliebige Formen über eine Zuordnungskarte.
- **Echte Transparenz (Color-to-Alpha):** Weißer Hintergrund wird sauber freigestellt, auch weiche Kanten.
- **Trefferflächen:** `parts.json` enthält ein Polygon pro Teil, fertig für Touch-Menüs.
- **Messbar:** `compare` zeigt SSIM und Pixelabweichung, auch für Ergebnisse anderer Werkzeuge.
- **Für KI-Assistenten:** `pixelcut tools` gibt jeden Befehl als Tool-Definition (JSON-Schema) aus, `pixelcut regions` nummeriert die Elemente eines Bildes, damit ein Assistent eines per Nummer wählen kann.

![Zerlegtes Zeichenbild](examples/split_preview.png)

---

## Die Idee in drei Sätzen

Die meisten "Bild nachbauen"-Werkzeuge zeichnen neu, tracen oder skalieren hoch. Das Ergebnis sieht dann nur *ähnlich* aus.
pixelcut macht das Gegenteil: Es behält die Original-Pixel und entscheidet nur, **zu welchem Teil jedes Pixel gehört**.
Legt man die Teile wieder zusammen, kommt das Original zurück, Pixel für Pixel, und das Werkzeug misst das selbst nach (`--verify`, `compare`).

**Bedingung:** Das gilt für 8-Bit-Bilder und mit `--gap 0 --edge 0`. Die Standardwerte (`--gap 2.6 --edge 3.2`) schneiden einen sichtbaren Spalt mit Tintenkante, damit man die Teile sieht. Dann weicht das Ergebnis gewollt ab; `--verify` zeigt beide Zahlen. Transparente Bilder werden über Weiß gelegt (außer bei `trace` und `upscale`: dort bleibt die Transparenz, nur Ziele ohne Transparenz wie JPG und BMP bekommen Weiß, mit Hinweis) und 16-Bit-Bilder auf 8 Bit gebracht, beides mit Hinweis.

---

## Download (ohne Python)

Fertige Programme für Windows, Linux (x64 und ARM) und Mac (Apple Silicon und Intel) gibt es unter [Releases](https://github.com/CalyieX/pixelcut/releases/latest). Jedes Programm wurde vor dem Hochladen auf seinem eigenen System mit einem Rundlauftest geprüft.

---

## Im Browser (iPhone, iPad, Android, jeder Rechner)

**[calyiex.github.io/pixelcut](https://calyiex.github.io/pixelcut/)** – dieselbe Engine läuft direkt im Browser (Pyodide/WebAssembly), nichts wird hochgeladen, nichts muss installiert werden. Bild auswählen, Winkel eintragen, Teile als ZIP speichern; zum Zusammensetzen alle Teile samt `parts.json` wieder auswählen. Nicht dabei: `trace`, `upscale`, `compare`, `key` (nur `split`, `join`, `alpha`).

Bei jedem Commit prüft das CI die Seite in **WebKit (die Engine von Safari/iPhone), Chromium und Firefox**: Bild teilen, wieder zusammensetzen, Abweichung muss 0 sein. Das ist die Safari-Engine unter Linux, kein echtes iPhone.

---

## Installation

Am einfachsten von PyPI (Windows, Mac, Linux, Python ab 3.9), danach gibt es den Befehl `pixelcut`:

```bash
pip install pixelcut
pixelcut --version
```

Oder aus dem Quelltext:

```bash
git clone https://github.com/CalyieX/pixelcut
cd pixelcut
pip install -r requirements.txt     # numpy, opencv, Pillow, scikit-image, vtracer
python pixelcut.py -h
```

Alles ist in `requirements.txt` enthalten, auch `trace` (vtracer) und `compare` (SSIM). Für `upscale` lädt das Tool beim ersten Aufruf von selbst die offizielle Real-ESRGAN-Version (einmalig nach `~/.cache/pixelcut`). Du musst nichts weiter einrichten. Läuft Real-ESRGAN auf dem Rechner nicht (ARM-Linux oder keine Vulkan-Grafikkarte), skaliert das Tool stattdessen mit Lanczos und sagt es dazu.

Getestet bei jedem Commit auf GitHub Actions: Windows, Linux (x64 und ARM) und macOS (Apple Silicon und Intel), mit Python 3.9, 3.12 und 3.13 (Apple Silicon: 3.12 und 3.13). Das Badge oben zeigt den aktuellen Stand. Nur `upscale` mit Real-ESRGAN braucht eine Vulkan-fähige Grafikkarte und x86-64; sonst skaliert das Tool mit Lanczos und sagt das dazu.

---

## Aus Python benutzen

```python
import pixelcut

info = pixelcut.split("bild.png", "teile", angles=[0, 120, 240], gap=0, edge=0, opaque=True)
pixelcut.join("teile", "zurueck.png")
print(pixelcut.compare("bild.png", "zurueck.png"))   # {'ssim': 1.0, 'mean_diff': 0.0, 'max_diff': 0.0}
```

Funktionen: `alpha`, `split`, `labels`, `join`, `key`, `compare`, `trace`, `upscale`, `batch`. Hinweis: Die Schnittstelle leitet während eines Aufrufs die Ausgabe des ganzen Prozesses um; in mehreren Threads gleichzeitig benutzen verschluckt fremde `print`-Zeilen. `verify` hat über die Schnittstelle keine Wirkung (die Zahlen werden nicht ausgegeben), nutze `compare`. Optionen heißen wie die Kommandozeilen-Flags, Bindestriche als Unterstriche (`only_inside=True`). Dieselben Prüfungen und Standardwerte wie in der Kommandozeile, nichts wird gedruckt, Fehler werden zu `pixelcut.PixelcutError`. Hinweise, die man nicht übersehen darf (zum Beispiel ein zurückgebliebenes Backup), kommen als `UserWarning`.

**Zwei Läufe im selben Ordner:** `split` und `key` legen eine versteckte Sperrdatei `.pixelcut_lock` in den Ausgabeordner. Ein zweiter Lauf im selben Ordner bricht mit einer klaren Meldung ab, statt die Ergebnisse des ersten zu zerstören; `join` bricht ebenfalls mit der Bitte ab, es später noch einmal zu versuchen, solange dort geschrieben wird (und liefert nie ein Mischbild aus altem und neuem Satz). Die Datei darf bleiben, sie hält nichts fest, wenn kein Lauf aktiv ist. Wo das Dateisystem keine Sperren kann (manche Netzlaufwerke), fasst pixelcut fremde Sicherungsordner nicht an und sagt es. Nach einem harten Abbruch (Stromausfall, Prozess beendet) räumt der nächste Lauf eine halb fertige Ersetzung von selbst auf; Reste von Arbeitsordnern (`.pixelcut_xxxx`) kann man gefahrlos von Hand löschen, wenn gerade kein Lauf aktiv ist.

## Befehle

### 1. `alpha`: weißen Hintergrund transparent machen, exakt

```bash
python pixelcut.py alpha bild.png bild_alpha.png --verify
```

Standard-Verfahren *Color-to-Alpha* gegen Weiß: Jeder Farbwert wird so in Farbe + Deckkraft zerlegt, dass das Bild **über Weiß wieder genau das Original** ergibt (gemessen: höchstens 0,5 von 255 Abweichung). Auch weiche Kanten und halbtransparente Ränder bleiben richtig. Kein Ausschneiden mit Zauberstab, keine Kantenreste.

### 2. `split`: in Keile oder ein Raster schneiden, mit Zacken und Trefferflächen

```bash
python pixelcut.py split bild.png out --angles 32,148,214,327 --tooth 18 --depth 9 --only-inside --verify
```

- **Keile um eine Mitte.** Die Mitte ist frei wählbar (`--centre x,y`) oder wird automatisch bestimmt (Schwerpunkt der nicht weißen Fläche).
- **Freie Winkel.** `--angles` gibt die Trennlinien an (0 = rechts, 90 = unten). Sie dürfen **ungleich und schräg** sein, also keine Viertel, sondern zum Beispiel ein X, dessen Arme nicht gleich verteilt sind.
- **Gerade oder Zacken.** `--depth 0` = gerade Linie. Mit `--depth` und `--tooth` wird aus der Linie ein Zickzack mit scharfen Zähnen.
- **Spalt und Tintenkante.** `--gap` lässt einen schmalen Spalt zwischen den Teilen, `--edge` zeichnet eine dünne dunkle Kante an die Schnittkante (Comic-Look). Beides lässt sich auf 0 stellen.
- **Nur die Hauptform schneiden.** `--only-inside` schneidet nur den größten zusammenhängenden Bereich. Wolken, Sterne und Punkte drumherum bleiben ganz und gehören jeweils einem einzigen Teil (dem, in dem die meiste Fläche liegt).
- **Trefferflächen.** `parts.json` enthält pro Teil `polygon` (größte Außenkontur), `polygons` (alle getrennten Flächen mit ihren Löchern) und den dicksten Punkt (guter Platz für ein Symbol). Damit baut man Touch-Menüs, Klickflächen und Hotspots. Im Original-Projekt: Android `Path` + `Region`.
- **Raster und Streifen.** `--grid 4x3` schneidet in 4 Spalten mal 3 Reihen statt in Keile, `--grid 1x5` in fünf waagerechte, `--grid 5x1` in fünf senkrechte Streifen. Jedes Pixel gehört genau einer Zelle, es gibt weder Spalt noch Tintenkante, der Rundlauf ist exakt. `parts.json` nennt pro Teil die Zelle (`cell`: Spalte, Reihe). Höchstens 1024 Zellen, und jede braucht mindestens ein Pixel.
- **Zuordnungskarte (Pixelebene).** `pixelcut labels bild.png karte.png --grid 8x6` schreibt EIN Bild, in dem jedes Pixel die Nummer seines Teils trägt (Grauwert, 8 oder 16 Bit). `split bild.png teile --from-labels karte.png` schneidet exakt entlang einer solchen Karte, auch für beliebige Formen: Puzzle, Umrisse, Masken aus einer KI-Auswahl. Die Nummern müssen nicht lückenlos sein, das Bild muss gleich groß sein, höchstens 1024 Teile. Der Rundlauf bleibt exakt. Aus Python: `pixelcut.labels(...)` und `split(..., from_labels=...)`.
- **Fotos.** `--opaque` lässt jedes Pixel deckend, damit helle Bildstellen nicht angetastet werden.

Ausgabe: `part_0.png … part_N.png` (RGBA, gleiche Größe wie das Original, nur die Pixel des Teils sind sichtbar) und `parts.json`.

### 3. `join`: Teile wieder zusammensetzen

```bash
python pixelcut.py join out nachbau.png
```

Das `split`-Beispiel oben nutzt den Standard-Spalt, deshalb weicht dieser Nachbau gewollt ab (auf der Demo: SSIM 0,9642).

Legt alle `part_*.png` über Weiß aufeinander. Das ist der exakte "Nachbau". Mit `--gap 0 --edge 0` geschnitten, ergibt das Ergebnis das Original.

### 4. `compare`: messen statt glauben

```bash
python pixelcut.py compare original.png nachbau.png
# SSIM 1.0000   mean |diff| 0.000   max |diff| 0   (Teile mit --gap 0 --edge 0 geschnitten)
```

Ähnlichkeit (SSIM, 1,0 = identisch), mittlere und größte Pixelabweichung. Nutzbar für jedes Bildpaar, auch für Ergebnisse anderer Werkzeuge.

### 5. `key`: ein Element herausheben, verkleinern, in die Mitte setzen

```bash
python pixelcut.py key bild.png out --box 172,170,428,310 --scale 0.55
```

Hebt ein Element (zum Beispiel ein Wort) aus einer Fläche heraus, **mit den Original-Pixeln**, verkleinert es und setzt es in die Mitte. Die Lücke wird mit der Flächenfarbe gefüllt. Ausgabe: `base.png` (Bild ohne Element), `element.png` (Element auf transparentem Grund), `preview.png`.
Voraussetzung: Der Rand der Box (`--box`) liegt auf **einfarbiger Fläche**, sonst stimmt die Füllfarbe nicht.

### 6. `trace` und `upscale` (nur zum Vergleichen)

```bash
python pixelcut.py trace bild.png bild.svg --render bild_trace.png    # vtracer
python pixelcut.py upscale bild.png gross.png --no-ai    # Lanczos; ohne --no-ai rechnet Real-ESRGAN
```

Zwei Fremdverfahren, damit man selbst messen kann, wie weit sie vom Original abweichen. Beide **ändern Pixel** und sind nicht mehr exakt.

Grenzen von `upscale`: `--scale` 1 bis 8. `join` arbeitet nur mit 8-Bit-Teilen, wie `split` sie schreibt. Bei Bildern mit Transparenz füllt `upscale` vor der KI die Farbe unter komplett durchsichtigen Pixeln mit der Farbe der Nachbarn (der Alpha-Kanal bleibt unverändert), sonst zieht die KI Schwarz in den Rand und es entsteht ein dunkler Ring.

### 7. `batch`: einen Befehl über einen ganzen Ordner

```bash
python pixelcut.py batch alpha  fotos/ freigestellt/
python pixelcut.py batch upscale fotos/ gross/ --scale=2 --no-ai
python pixelcut.py batch split  fotos/ teile/ --grid 4x3 --opaque
python pixelcut.py batch --recursive --overwrite trace logos/ svg/
```

`batch` führt `alpha`, `labels`, `trace`, `upscale`, `split` oder `key` für jedes Bild eines Ordners aus. Alles hinter den Ordnernamen sind die Optionen des Befehls.

- Jedes Bild läuft für sich: Eine kaputte Datei stoppt die anderen nicht, sie wird am Ende mit Namen gemeldet (Exit-Code 1).
- Bestehende Ausgaben werden **nicht** ersetzt, sondern übersprungen, außer mit `--overwrite`. `--recursive` nimmt auch Unterordner mit und behält die Ordnerstruktur. Die Batch-Optionen `--recursive` und `--overwrite` stehen **vor** dem Befehlsnamen.
- `split` und `key` legen pro Bild einen Unterordner an (`teile/foto1/part_0.png …`).
- Gleiche Ausgabenamen (`a.png` und `a.jpg`) werden als Fehler gemeldet statt still überschrieben.
- Versteckte Dateien und Ordner (Name beginnt mit `.`) sowie Ordner, die Links oder Junctions sind, werden übersprungen.
- Ein halbfertiger Ausgabeordner (zum Beispiel nach Strg+C bei `split`) gilt nicht als fertig und wird beim nächsten Lauf neu gemacht.
- Hinweise der einzelnen Läufe (etwa der Wechsel auf Lanczos bei `upscale`) stehen unter dem Bild.
- `--render` ist bei `batch trace` nicht erlaubt, weil jedes Bild dieselbe Datei überschreiben würde.

Aus Python: `pixelcut.batch("upscale", "fotos", "gross", scale=2, no_ai=True)`.

### 8. `swap`: ein Element herausnehmen oder durch eine Form ersetzen, mit Schatten

```bash
python pixelcut.py swap mascot.png ohne.png  --at 300,342                    # Element weg, Stelle geheilt
python pixelcut.py swap mascot.png karo.png  --at 300,342 --shape diamond    # neue Form mit automatischem Schatten
python pixelcut.py swap mascot.png stern.png --at 300,342 --shape star --colour "#ffc83c" --cut badge.png
```

Ein Punkt auf dem Element reicht (`--at x,y`): pixelcut nimmt die zusammenhängende Fläche dieser Farbe (`--tolerance`, `--grow` für den weichen Rand), heilt die Stelle aus der Umgebung und setzt auf Wunsch eine neue Form (`diamond`, `square`, `circle`, `heart`, `star`) dorthin.

- **Schatten:** Den rechnet pixelcut selbst aus der Form: ein enger Kontaktschatten plus ein weicher, Licht von links oben, multiplikativ, damit der Untergrund seine Farbe und Struktur behält (`--shadow 0` schaltet ihn ab).
- **Mehrere Punkte** (`x,y;x,y`) nehmen mehrere Flächen auf, zum Beispiel einen dunkleren Teil über Haar (Ergebnis prüfen: ein zweiter Punkt kann viel mehr erfassen als gemeint).
- **Erst die Analyse:** Vor jeder Änderung analysiert pixelcut das Bild und sagt es in der Zeile `analysis:`: flaches 2D oder 3D-Fläche mit Schattierung, und die Tiefenebenen, also was vor dem Element liegt.
- **Gewölbte Flächen:** Sitzt das Element auf einer gewölbten Fläche (Wange, Kugel, Falte), erkennt pixelcut das bei jedem Aufruf selbst, ohne Hinweis: aus der Helligkeit der Umgebung misst es Neigung und Wölbung und biegt die neue Form entsprechend (Stauchung zur abgewandten Seite, Randverzerrung). Auf ebener Fläche bleibt die Form flach. Die Ausgabe nennt das Ergebnis (`surface: flat` oder `surface: curved ...`); `--flat-surface` schaltet es ab.
- `--cut datei.png` speichert das entfernte Element mit den Original-Pixeln.

Grenzen: Die Heilung füllt aus der Umgebung (glatt, kein Neuzeichnen von Mustern). Deckt das Element etwas Wichtiges ab, ist das Darunterliegende unbekannt und wird nur geschätzt.

**Ein Satz Absicht statt Zahlen:** `pixelcut regions bild.png ordner` nummeriert die Elemente, danach genügt `pixelcut swap bild.png ohne.png --region 3 --regions-dir ordner`, ohne Koordinaten und ohne Toleranz (die findet pixelcut selbst). Die letzte Ausgabezeile ist das ehrliche Urteil, `verdict: ok` oder `verdict: uncertain - <Grund>`; mit `--strict` endet der Aufruf bei "uncertain" mit Exit-Code 3, damit ein Skript oder eine KI es merkt.

**Wo die Grenzen liegen (gemessen, `bench/`):**
- Synthetische Fälle (`bench/swap_bench.py`): 97 von 108 innerhalb der Schwellen.
- Echte Fotos (blinde Mengen, vorab festgelegt in `bench/BLIND_URTEIL.md`): nur 15 bis 23 von 96 Fällen innerhalb der Schwellen. Die Füllung ist dort meist brauchbar, aber nicht pixelgenau; bis zu 5 von 96 Fehlern bleiben verschwiegen.
- Seit 1.9.17 erkennt `swap` Fotos an fehlenden exakt einfarbigen Flächen (vorher galt fast jedes Foto als Zeichnung) und legt nach dem Entfernen den Schatten einer Strähne nur noch dann auf den Untergrund, wenn das Bild ihn dort neben der Strähne zeigt.
- Seit 1.9.16 meldet das Urteil auch, wenn eine Linie oder Kante (Fuge, Ader, Blütenrand), die unter dem Element durchlief, nach der Heilung am Rand abbricht. Was das Urteil weiter nicht erkennt: eine Strähne, die im dunklen Grund ihre Form verliert, und kleine Farbabweichungen in feiner Struktur (Fell, Kies, Netzhaut).
- Deckt das Element große, wichtige Teile ab, wird das Darunterliegende erfunden. Das Urteil sagt dann `uncertain`, es kann es aber nicht reparieren.

---

## Was pixelcut NICHT kann

Bitte vorher lesen, das spart Zeit.

1. **Es erzeugt kein Bild aus dem Nichts.** Es braucht das Original. Es gibt keine Text-zu-Bild-Funktion, kein "male mir so etwas".
2. **Es bildet ein Bild nicht ohne Vorlage nach.** Wer ein Bild "neu aufbauen" will, ohne dass es abweicht, braucht das Original als Quelle. Ein Bild, das nicht vom Original zu unterscheiden sein soll, **ist** das Original. Alles, was neu zeichnet (Hand, KI, Tracer), weicht ab. Die Zahlen unten zeigen, wie viel.
3. **Es macht Bilder nicht größer, ohne Pixel zu erfinden.** Mehr Auflösung geht nur durch Rechnen. `upscale` nutzt dafür Real-ESRGAN, das neue Pixel erfindet. Das Ergebnis ist schärfer, aber nicht mehr exakt.
4. **Keine Form-Erkennung, keine Objekte.** Es schneidet nach Geometrie (Winkel um eine Mitte), nicht nach Inhalt. Es erkennt keine Personen, Gegenstände oder Texte.
5. **Freie Formen nur über eine Karte.** `split` schneidet Keile, ein Raster (`--grid`) oder entlang einer fertigen Zuordnungskarte (`--from-labels`). Pixelcut zeichnet die Karte nicht selbst; dafür braucht es ein Grafikprogramm oder eine KI-Auswahl. Außerdem nur 2D: 3D-Objekte verändert es nicht, ein gerendertes Bild davon lässt sich aber zerlegen.
6. **`key` ist einfach gebaut.** Es erkennt das Element als "alles, was von der Hintergrundfarbe abweicht". Bei Verlauf, Muster oder Foto als Hintergrund liegt es daneben. Das Füllen der Lücke ist eine glatte Fläche (keine Textur, kein Inpainting).
7. **`alpha` ist nur für weiße Hintergründe.** Andere Hintergrundfarben oder Fotos mit weißem Himmel werden nicht sauber freigestellt (bei Fotos `--opaque` benutzen).
8. **Keine Animation, keine Videos, keine Vektorgrafik.** Nur Rastergrafik (PNG, JPEG usw.). Ausgabe ist PNG mit Alphakanal.
9. **Bei Spalt und Tintenkante ist das Ergebnis nicht mehr bit-gleich.** Wer `--gap` und `--edge` benutzt, schneidet bewusst Pixel weg und malt eine Kante. Das ist ein Gestaltungswerkzeug. Exakt zusammensetzen geht mit `--gap 0 --edge 0`.
10. **Kein Farbmanagement.** Es rechnet in sRGB-Werten, ICC-Profile werden ignoriert.
11. **Keine grafische Oberfläche.** Kommandozeile, Python-Schnittstelle und die Browser-Version.

---

## Leitidee

pixelcut ist ein KI-Werkzeug mit Harness, kein Bildeditor zum Selberklicken. Niemand soll stundenlang in Photoshop-Manier Ränder retuschieren und Schattierung nachbauen: Der Assistent nennt das Ziel, pixelcut misst am Original, entscheidet selbst und liefert ein Ergebnis, bei dem man keinen Unterschied merkt. Jede neue Funktion folgt dem: ein Befehl pro Aufgabe, gute Voreinstellungen statt Parameterlisten, eine Prüfzeile zum Schluss.

Gebaut von K&K AI. Entstanden bei einer Handy-App: Ein Comic-Bild sollte zum Menü werden (Blase in vier Teile, Zacken statt Linie, das Wort in der Mitte als Knopf), und es durfte **nicht anders aussehen als das Original**.

## Mit KI-Assistenten bedienen

pixelcut ist dafür gebaut, dass ein KI-Assistent (Claude, ChatGPT, Codex und andere) es steuert: ein Befehl pro Aufgabe, klare Fehlerzeilen, Ergebnisse als Dateien. Sag zum Beispiel:

> „Nimm dem Roboter das Abzeichen ab und setz einen Stern mit Schatten hin.“
> „Schneide das Foto in sechs Zickzack-Keile und füge sie wieder zusammen, dann prüfe, dass es identisch ist.“
> „Mach aus allen Bildern in diesem Ordner transparente PNGs.“

Der Assistent wählt den Befehl (`swap`, `split` + `join` + `compare`, `batch alpha`), pixelcut führt ihn exakt aus. pixelcut selbst versteht keine Sätze, es ist die verlässliche Ausführung dahinter. Stundenlanges Retuschieren in Photoshop-Manier entfällt: der Assistent sagt, was er will, pixelcut erledigt Auswahl, Heilung, Schattierung und Schatten selbst.

Das Werkzeug für Assistenten (Harness):

- `pixelcut regions bild.png out` nummeriert die erkennbaren Elemente (`regions.png` mit Nummern, `regions.json` mit Punkt, Rahmen, Farbe). Der Assistent schaut das Bild an und nennt die Nummer, ohne Pixel zu raten; der Punkt der Region geht direkt an `swap --at`.
- `pixelcut tools` gibt alle Befehle als Tool-Definition (JSON-Schema) aus, die jeder Agent so registrieren kann. Sie wird aus dem Parser erzeugt und bleibt damit immer aktuell.
- `swap` misst am Original selbst, wie das Element schattiert ist, welche Kontur es hat und welchen Schatten es wirft, und gibt das dem Ersatz-Symbol; die Toleranz wählt es selbst. Am Ende steht eine Prüfzeile: wie viele Pixel sich geändert haben und dass der Rest identisch ist. Der Assistent muss keine Parameter mitliefern.

---

## Messungen

### Foto-Test

Foto (Katze, CC0, 451 × 300): jeweils nachgebaut und mit `compare` gegen das Original gemessen.

| Weg | SSIM | Mittlere Abweichung | Maximale Abweichung |
|---|---|---|---|
| **pixelcut** (`split` + `join`) | **1.0000** | **0.000** | **0** |
| Bicubic 4x hoch, Flächenmittel runter (OpenCV) | 0.9956 | 0.661 | 15 |
| vtracer (als Vektor neu gezeichnet) | 0.8686 | 5.263 | 151 |

### Zeichnung (Comic-Bild)

| Verfahren | SSIM |
|---|---|
| [vtracer](https://github.com/visioncortex/vtracer) (Nachzeichnen, Standardwerte des Tools) | 0,96 |
| **pixelcut** (Original-Pixel) | 1,0000 mit `--gap 0 --edge 0` (`compare`: max 0) |

---

## Beispiele

| Zeichnung (Demo) | Zerlegt, Teile über Weiß | Foto (CC0, scikit-image), zerlegt |
|---|---|---|
| ![demo](examples/demo.png) | ![split](examples/split_preview.png) | ![foto](examples/photo_split_preview.png) |

`key` auf der Demo (Wort verkleinert und zentriert, Lücke gefüllt):

![key](examples/key_preview.png)

---

## Tests

```bash
pip install -e ".[test]"
pytest -q
```

Sie prüfen die gespeicherten Dateien: Rundlauf split + join ist exakt (Zeichnung, Foto, gerade und Zickzack), die Teile überlappen nicht, Polygone, Winkel, Mitte, Größe und dickster Punkt stimmen mit den Teilen überein, `compare`, `key` und `alpha` rechnen richtig, `join` verweigert fehlende oder falsch große Teile, `split` fasst fremde Dateien nicht an, und schlechte Eingaben ergeben eine klare Fehlerzeile.

---

## Wie es im Detail funktioniert

- **Color-to-Alpha:** `alpha = 1 − min(R, G, B)`, Farbe = `(Pixel − (1 − alpha)) / alpha`. Über Weiß zusammengesetzt ergibt das wieder den Pixelwert.
- **Keile:** Für jedes Pixel wird der Winkel zur Mitte berechnet. Der Keil ergibt sich aus den sortierten Trennwinkeln.
- **Zacken:** Pro Trennlinie wird die Entfernung des Pixels von der Linie mit einer Dreieckswelle verglichen. Wer links der verschobenen Linie liegt, gehört zum einen Keil, wer rechts liegt, zum anderen. So haben beide Teile dieselbe Zackenkante ohne Lücke (außer dem gewollten Spalt).
- **Trefferflächen:** Aus der Maske jedes Teils wird die Außenkontur gezogen und vereinfacht. Der dickste Punkt kommt aus der Distanztransformation.
- **Key:** Hintergrundfarbe = Median des Box-Rands. Alles, was weiter als `--threshold` davon entfernt ist, gehört zum Element. Löcher darin werden gefüllt, die Lücke danach weich mit der Flächenfarbe überblendet.

---

## Lizenz

MIT. Das Foto stammt aus `skimage.data` (CC0). Die Demo-Grafiken sind selbst erzeugt: der Comic-Stern (`make_demo.py`) und der Roboter im Titelbild und in den `swap`-Beispielen (`make_swap_demo.py`).

Mit Claude Code von K&K AI gebaut.

---

Gefällt dir pixelcut? Ein Kaffee hilft, es weiterzubauen.

[![Unterstützen auf Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/kkwonderland)
