---
name: issue
description: "Create a GitHub Issue from a free-text description — derives title, body, and labels automatically. Input: issue description."
version: 1.0.0
---

# /issue
# Input: Freitext-Beschreibung des Issues (z.B. "Login schlägt bei leerem Token fehl")
# Output: GitHub Issue anlegen, Effort als Issue Field setzen (org-repos), URL ausgeben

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

## Phase 4 — Effort als Issue Field setzen

Issue Fields sind org-weite Felder die mit dem Issue reisen — keine Projektbindung erforderlich.
API-Version: `2026-03-10` (public preview, erfordert org-owned repo mit aktiviertem Feature).

**1. Verfügbare Field-Schemas abrufen**

```bash
gh api -H "X-GitHub-Api-Version: 2026-03-10" \
  /repos/<owner>/<repo>/issue-field-schemas
```

Falls HTTP 404: Issue Fields nicht verfügbar (kein Org-Repo oder Feature nicht aktiviert) — Phase 4 überspringen, Hinweis ausgeben:
`Effort-Field nicht gesetzt: Issue Fields erfordert ein Org-Repo mit aktiviertem Feature (public preview).`

**2. Effort-Field-ID und Option-ID ermitteln**

Suche im JSON-Output nach dem Objekt mit `name == "Effort"`. Merke dessen `id` (Field-ID) und die Option-ID für `<effort-wert>` (High / Medium / Low) aus dem `options`-Array.

Falls kein "Effort"-Field vorhanden: Phase 4 überspringen, Hinweis ausgeben.

**3. Effort setzen**

```bash
gh api -H "X-GitHub-Api-Version: 2026-03-10" \
  --method POST \
  /repos/<owner>/<repo>/issues/<issue-number>/issue-field-values \
  -f "issue_field_values[][field_id]=<field-id>" \
  -f "issue_field_values[][value]=<effort-wert>"
```

**Ausgabe:**

```
Effort gesetzt: <effort-wert> (High / Medium / Low)
```

Falls das Effort-Field nicht existiert oder die Option nicht gefunden wird: Hinweis ausgeben, Phase beenden.
