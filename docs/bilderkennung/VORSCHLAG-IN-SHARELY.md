# Idee für später: Bei unklarem Ergebnis den Nutzer fragen

Idee von Christian, 30.12.2026 (Issue #108). Sie kommt in Frage, wird aber erst später angegangen. Nichts davon ist beschlossen oder gebaut.

## Mögliches Verhalten beim Hinzufügen eines Fotos

| Ergebnis | Was die Seite zeigt |
|---|---|
| **Sicher** (Platz 1 mindestens 80 %) | Die Kleidungsart ist vorausgewählt („Erkannt: Hose“) und bleibt änderbar. |
| **Nicht eindeutig** (Platz 1 unter 80 %) | „Ist das ein Kleid oder ein Einteiler?“ mit den zwei wahrscheinlichsten Klassen als Knöpfen und dazu „Etwas anderes“ mit der ganzen Liste. Nichts ist vorausgewählt, der Nutzer entscheidet. |
| **Kein Kleidungsstück gefunden** | Der Nutzer wählt wie bisher aus der Liste. |

Die zwei Klassen sind nicht fest gepaart, sondern immer die Plätze 1 und 2 des Modells.

## Warum 80 %

Nachgerechnet am Test vom 28.12.2026 mit 120 echten Fotos (altes Modell mit 15 Klassen, ohne Tops):

| | Ohne Nachfrage | Mit Nachfrage unter 80 % |
|---|---|---|
| Die KI entscheidet allein | 120 | 72 |
| davon unbemerkt falsch | 37 | 11 |
| Der Nutzer wird gefragt | 0 | 48 |
| davon richtige Klasse unter den zwei Vorschlägen | – | 35 |

Der Abstand zwischen Platz 1 und 2 (unter 70 Prozentpunkten) wirkt fast gleich, die 80 % sind leichter zu erklären.

**80 % ist nur ein Startwert:** Die Stichprobe ist klein, und die Schwelle wurde auf denselben Bildern gewählt und gemessen. Nach dem nächsten Training mit eigenen Testbildern neu bestimmen.

## Grenzen und Datenschutz

- Das Modell liegt manchmal auch bei hoher Sicherheit falsch. Deshalb ist die Klasse immer änderbar.
- Fotos der Nutzer werden nicht ohne ihre Zustimmung zum Trainieren verwendet.
