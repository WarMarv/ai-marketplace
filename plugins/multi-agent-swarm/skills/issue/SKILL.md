---
name: issue
description: "Create a GitHub Issue from a free-text description — derives title, body, and labels automatically. Input: issue description."
version: 1.0.0
---

# /issue
# Input: Freitext-Beschreibung des Issues (z.B. "Login schlägt bei leerem Token fehl")
# Output: GitHub Issue anlegen, Effort-Field im Projekt setzen, URL ausgeben

## Issue: $ARGUMENTS

Du legst ein GitHub Issue an. Führe alle Phasen vollständig durch — keine Bestätigungen erforderlich.

---

## Phase 1 — Kontext laden

**1. Repo-Labels abrufen**

Führe aus:

```bash
gh label list
```

Merke alle Label-Namen für Phase 2.

**2. Repo ermitteln**

Führe aus:

```bash
gh repo view --json name,owner
```

---

## Phase 2 — Issue ableiten

Leite aus `$ARGUMENTS` folgende Felder ab:

- **Titel**: prägnant, max. 72 Zeichen, Imperativ oder Substantiv-Phrase
- **Beschreibung**: 2–4 Sätze — Kontext + erwartetes vs. tatsächliches Verhalten
- **Labels**: 1–2 aus der in Phase 1 abgerufenen Label-Liste; nur Typ-Labels (`feature` oder `bug`) — keine Effort-Labels; keine Labels wenn nichts passt
- **Effort**: leite aus der Beschreibung ab:
  - `Low` — Kleine Änderung, Typo, Konfiguration, Dokumentation
  - `Medium` — Klares Feature oder Bugfix mit bekannter Lösung
  - `High` — Komplexes Feature, Architekturentscheidung, umfangreicher Refactoring

---

## Phase 3 — Issue anlegen

Falls Labels passen:

```bash
gh issue create --title "<titel>" --body "<beschreibung>" --label "<label>"
```

Falls keine Labels passen:

```bash
gh issue create --title "<titel>" --body "<beschreibung>"
```

Merke die ausgegebene Issue-URL für Phase 4.

**Ausgabe:**

```
Issue angelegt: #<n> — <titel>
<url>
```

---

## Phase 4 — Effort-Field im GitHub Project setzen

**1. Projekt ermitteln**

```bash
gh project list --owner <owner> --format json --limit 10
```

Falls kein Projekt gefunden: Phase 4 überspringen, Hinweis ausgeben dass Effort manuell gesetzt werden muss.

**2. Issue zum Projekt hinzufügen**

```bash
gh project item-add <project-number> --owner <owner> --url <issue-url>
```

Merke die zurückgegebene Item-ID und Project-ID.

**3. Effort-Field-ID und Option-ID ermitteln**

```bash
gh project field-list <project-number> --owner <owner> --format json
```

Suche im JSON-Output nach dem Field mit `name == "Effort"`. Merke dessen `id` (Field-ID) und die Option-ID für `<effort-wert>` (High / Medium / Low) aus dem `options`-Array.

**4. Effort setzen**

```bash
gh project item-edit \
  --id <item-id> \
  --field-id <effort-field-id> \
  --project-id <project-id> \
  --single-select-option-id <option-id>
```

**Ausgabe:**

```
Effort gesetzt: <effort-wert> (High / Medium / Low)
```

Falls das Effort-Field nicht existiert oder die Option nicht gefunden wird: Hinweis ausgeben, Phase beenden.
