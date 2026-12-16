# Verify-Kontrakt: hass-FindMy (Fork)

Fork von `malmeloo/hass-FindMy`, HA-Custom-Integration `findmy`. Remotes: `upstream` (malmeloo),
`origin` (martinhoess/hass-FindMy). Zielzustand: Branch `mh` = Upstream-`main` (b2e6785, keine Tags
upstream) plus die Fork-Commits (`git log --oneline main..mh`).

Abweichung von Upstream: die offenen Upstream-PRs #69 (Schlüssel-Cache, Suchfenster für nie geortete
AirTags) und #80 (erste Schlüsselberechnung erst nach dem HA-Start), unverändert übernommen. Grund:
Ohne #69 rechnet die lokale Erkennung bei einem seit 2021 gekoppelten AirTag alle 15 Minuten rund
40 s Schlüssel nach (Messung 16.12.). Sobald upstream mergt, `mh` auf `upstream/main` zurückführen.

Eigene Änderung: Option `sources` im Options-Dialog eines AirTags. Sind Bluetooth-Quellen gewählt, zählen
für den Anwesenheitssensor nur deren Pakete (`newest_from_sources` in `local_bluetooth.py`); leer verhält
sich wie Upstream. Grund: Ein AirTag soll nur als anwesend gelten, wenn ein bestimmter Proxy ihn hört.

## Test

Python 3.14 (die Integration nutzt `except A, B:`), FindMy.py wie im Manifest:

```
uv run -q --python 3.14 --no-project --with FindMy==0.10.2 --with pytest python -m pytest -q -p no:cacheprovider tests
```

Erwartet: 3 passed (Stand 16.12.). `tests/test_key_cache.py` lädt nur `key_cache.py` und
`local_bluetooth.py`, ohne HA. Ändert sich `requirements` im Manifest, zieht der Pin hier mit.

## Deploy

- Version im Manifest `0.0.1.2`, GitHub-Release mit Tag `0.0.1.2` auf `mh`.
- Installation per Marketplace als Custom Repository `martinhoess/hass-FindMy`, erst auf der
  Testinstanz, dann auf der Produktiv-Instanz, jeweils mit HA-Neustart.
- Prüfen: `custom_components/findmy/manifest.json` auf der Instanz zeigt `0.0.1.2`,
  `custom_components/findmy/key_cache.py` existiert.
- AirTags mit Ausrichtungsdaten importieren (FindMy.py-JSON aus Accessory- und Key-Alignment-Plist).
  Ohne sie rechnet #69 vom Kopplungstag hoch und sucht nur 8000 Indizes darunter; ein AirTag mit
  größerem Rückstand bleibt dann ohne Fehlermeldung unsichtbar.
