---
name: ship
description: "Ship current changes — creates branch from the default branch, commits only relevant files, runs QA (Tester + Reviewer), creates PR with issue link, waits for CI, auto-merges and cleans up. Input: optional commit message. Flag --skip-tests to skip test checks."
version: 1.1.0
---

# /ship
# Input: Commit-Message (optional, z.B. "feat(auth): add login flow")
#        Flag --skip-tests (optional): Überspringt Test-Generator und Test-Runner in Phase 2 — nur für reine Dokumentations-Änderungen.
# Output: Branch → committen → QS → PR → lokale CI + CI abwarten → mergen → aufräumen

Du shippst aktuelle Änderungen ohne Issue-Kontext. Führe alle Phasen vollständig durch — keine Bestätigungen und keine Rückfragen, außer bei echten Blockern (rote Tests durch die eigene Änderung, BLOCKING-Findings, rote CI, Merge-Konflikte).

Der Ablauf ist repo-unabhängig: Nichts darin setzt einen bestimmten Branch-Namen, ein Test-Framework oder eine CI voraus.

**Flag-Erkennung:** Prüfe ob `$ARGUMENTS` das Flag `--skip-tests` enthält.
- Falls ja: Setze intern `SKIP_TESTS=true` und entferne `--skip-tests` aus der Commit-Message.
- Falls nein: `SKIP_TESTS=false`.

**Attribution:** Wenn das System (Session-Hinweis) Trailer für Commits oder PR-Texte vorgibt, hänge sie unverändert an jede Commit-Message und jeden PR-Text. Gibt es keine Vorgabe, füge keine hinzu.

---

## Phase 0 — Basis bestimmen

```bash
git fetch origin
BASE=$(gh repo view --json defaultBranchRef --jq .defaultBranchRef.name 2>/dev/null || git symbolic-ref --short refs/remotes/origin/HEAD | sed 's|^origin/||')
```

`BASE` ist der Default-Branch des Repos (meist `main`). Verwende im Folgenden immer `origin/$BASE` als Vergleichsstand — nie ein womöglich veraltetes lokales `main`.

Merke dir außerdem, welche Dienste (Docker, Supabase, Dev-Server, Hintergrundprozesse) **du selbst** in diesem Lauf startest — sie werden in Phase 3 wieder beendet.

---

## Phase 1 — Branch und Commit

**1. Git-Status prüfen**
Führe `git status -sb` und `git log --oneline origin/$BASE..HEAD` aus. Zeige aktuellen Branch, uncommitted Changes und Commits, die dem Branch bereits voraus sind.

**2. Branch sicherstellen**
Entscheide anhand des Stands, ohne nachzufragen, und gib die Entscheidung in einer Zeile aus:

- Aktueller Branch ist `$BASE` oder `develop`: neuen Branch von `origin/$BASE` anlegen.
- Aktueller Branch ist ein anderer Branch **und** hat keine Commits vor `origin/$BASE`: neuen Branch von `origin/$BASE` anlegen (die Working-Tree-Änderungen wandern mit).
- Aktueller Branch hat Commits vor `origin/$BASE`:
  - Gehören sie erkennbar zur selben Aufgabe (gleiche Issue-Nummer/gleiches Thema in Branch-Name, Argument oder Commit-Messages, oder es gibt keine uncommitteten Änderungen und der Branch soll genau so geshippt werden)? Dann Branch behalten.
  - Gehören sie nicht dazu? Dann neuen Branch von `origin/$BASE` anlegen, damit fremde Commits nicht mitgeshippt werden. Nenne die ausgelassenen Commits in der Ausgabe.

```bash
git switch -c <branch-name> origin/$BASE
```

Branch-Name:
- Falls `$ARGUMENTS` vorhanden: daraus ableiten (lowercase, Leerzeichen → Bindestriche, Sonderzeichen entfernen, max. 50 Zeichen). Beispiel: `"feat(auth): add login"` → `feat/add-login`. Steht eine Issue-Nummer darin (`#487`), nimm sie in den Namen auf: `fix/487-<slug>`.
- Falls kein Argument: aus den geänderten Dateipfaden oder `feat/changes-<datum>` ableiten.

Schlägt `git switch -c` wegen Konflikten mit den Working-Tree-Änderungen fehl: stoppe und melde es.

**3. Änderungen committen**
Wenn uncommitted Changes vorhanden sind:
- **Kein `git add -A`.** Stage gezielt die Dateien, die zur Änderung gehören (`git add <pfad> ...`).
- Nicht stagen, aber in der Ausgabe nennen: untracked Verzeichnisse und Dateien, die wie Build-/Cache-/Tool-Artefakte aussehen (z. B. `.vitest/`, `.next/`, `dist/`, `*.log`, `.DS_Store`), sowie alles, was Secrets enthalten könnte (`.env*`, Schlüssel, Credentials). Secrets stagest du nie.
- Zeige `git diff --staged --stat`.
- Commit-Message: `$ARGUMENTS`, falls vorhanden, sonst eine Conventional-Commit-Message aus dem Diff (ausgeben, damit der User sie sieht). Hänge die Attribution-Trailer an.

```bash
git commit -F - <<'EOF'
<message>

<Trailer laut Attribution>
EOF
```

Wenn keine Änderungen vorhanden sind (alles bereits committed): melde dies und fahre direkt mit Phase 2 fort.

---

## Phase 2 — Qualitätssicherung

Alle Diffs laufen gegen `origin/$BASE...HEAD`.

**1. Test Generator**
Falls `SKIP_TESTS=true`: überspringe — melde `Test Generator: SKIPPED (--skip-tests)`.
Falls `SKIP_TESTS=false`: Lese `agents/test-generator.md` vollständig und agiere als Test-Generator-Rolle.
Führe `git diff origin/$BASE...HEAD` aus und prüfe, ob die Änderungen ausreichend Tests haben.
Gib fehlende Tests als Liste aus — Format: `MISSING: [UNIT|INTEGRATION|E2E] test_<behavior>`

**2. Test Runner**
Falls `SKIP_TESTS=true`: überspringe — melde `Test Runner: SKIPPED (--skip-tests)`.
Falls `SKIP_TESTS=false`: Lese `agents/test-runner.md` vollständig und agiere als Test-Runner-Rolle.
Ermittle die Prüfkommandos des Projekts aus `CLAUDE.md`, `package.json`-Scripts, `Makefile` o. Ä. und führe Tests sowie vorhandene Typecheck- und Lint-Schritte aus. Berichte im Format aus `agents/test-runner.md`.

Wenn Tests fehlschlagen, klassifiziere jeden Fehler:
- Prüfe, ob derselbe Test auch auf `origin/$BASE` ohne deine Änderung fehlschlägt. Nutze dafür ein temporäres Worktree (`git worktree add <tmp> origin/$BASE`, Abhängigkeiten per Symlink einbinden) und räume es danach weg. **Kein `git stash`** — es riskiert Verlust uncommitteter Arbeit.
- **Neu** (nur mit deiner Änderung rot): Stoppe und weise auf die Failures hin — fahre nicht mit Schritt 3 fort.
- **Vorbestehend** (auch auf `origin/$BASE` rot): als `PRE-EXISTING` melden, nicht beheben, weitermachen. Lässt sich das nicht prüfen (z. B. Umgebung nicht reproduzierbar), behandle den Fehler als neu.

Brauchst du für die Tests einen Dienst (z. B. lokale Datenbank, Docker), dann starte ihn und notiere ihn für die Aufräum-Phase.

**3. Reviewer**
Lese `agents/reviewer.md` vollständig und agiere als Reviewer-Rolle.
Reviewe `git diff origin/$BASE...HEAD` nach den Prinzipien aus `agents/reviewer.md`.
Format: `[BLOCKING | SUGGESTION] file:line — Problem — Warum — Fix`
Wenn nichts auffällt: explizit bestätigen.

**4. Refactorer (bedingt)**
Wenn der Reviewer BLOCKING-Findings mit Code-Smells enthält:
Lese `agents/refactorer.md` vollständig und agiere als Refactorer-Rolle.
Führe den Refactor durch, dann zurück zu Schritt 3.

**5. Checkpoint-Report**

```
Branch:         <branch-name> (Basis: origin/<BASE>)
Commit:         <message>
Test Runner:    PASS / FAIL (<n> Tests, <n> neue Failures) | SKIPPED (--skip-tests)
Vorbestehend:   <n> Failures auch auf origin/<BASE> / keine
Test Generator: <n> fehlende Tests / keine | SKIPPED (--skip-tests)
Reviewer:       <n> Blocking, <n> Suggestions
Nicht gestaged: <Liste> / keine
```

Wenn neue Test-Failures oder BLOCKING-Findings vorliegen: Stoppe und weise auf die offenen Punkte hin.
Ansonsten: Fahre **automatisch mit Phase 3 fort** — keine Bestätigung erforderlich.

---

## Phase 3 — PR, CI, Merge, Aufräumen

**1. Branch pushen**
```bash
git push -u origin <branch>
```

**2. PR erstellen oder existierenden nutzen**
Prüfe ob für den Branch bereits ein offener PR existiert:

```bash
gh pr list --head <branch> --state open
```

- Falls ja: PR-Nummer merken, keinen neuen PR erstellen.
- Falls nein: PR erstellen.

PR-Titel: Commit-Message.
PR-Body (deutsch, knapp, nur Belegtes):
- `Closes #N`, wenn eine Issue-Nummer in `$ARGUMENTS`, im Branch-Namen oder in den Commit-Messages steht. Keine Nummer erfinden.
- Ursache bzw. Motivation und was geändert wurde (nicht nur `git log --oneline`).
- Tests: was lief, mit Ergebnis; vorbestehende Fehler als solche kennzeichnen.
- Nicht geprüft: was du nicht verifiziert hast.
- Attribution-Zeilen laut Vorgabe am Ende.

```bash
gh pr create --base "$BASE" --title "<titel>" --body-file <datei>
```

**3. CI abwarten**

Es zählen zwei Quellen: eine lokale CI des Projekts (falls vorhanden) und die Checks am PR.

**3a. Lokale CI ausführen (falls vorhanden)**

Ein Projekt hat eine lokale CI, wenn `scripts/ci-local.sh` existiert oder `CLAUDE.md` bzw. `package.json` (`ci:local`) eine nennt. Vertrag von `scripts/ci-local.sh`: `scripts/ci-local.sh --report <pr-number>` prüft den gepushten PR-Stand, meldet ihn als Commit-Status `ci-local` und endet nur bei Erfolg mit 0. Andere Kommandos so aufrufen, wie das Projekt sie dokumentiert.

- Liegt das Skript auf `origin/$BASE`, führe **diese** Version aus (temporäres Worktree von `origin/$BASE`), damit ein PR seine eigene Prüfung nicht abschwächen kann. Sonst die Version des Branches.
- Beende vorher die Dienste, die du selbst gestartet hast. Belegen fremde Dienste (z. B. der Dev-Server des Users) nötige Ports, beende sie nicht, sondern melde das und stoppe.
- Dauert der Lauf länger als das Tool-Timeout, starte ihn im Hintergrund und warte auf das Ende.
- Rot: **nicht mergen.** Nenne den fehlgeschlagenen Schritt und das Log.

**3b. Checks am PR abwarten**

```bash
gh pr checks <pr-number> --watch --fail-fast
```
- Alle Checks grün oder `skipped`: weiter.
- Es gibt keine Checks: weiter.
- Ein Check ist rot: sieh dir mit `gh pr checks <pr-number>` **alle** roten Checks an und prüfe, ob ihre Jobs überhaupt gestartet sind:

```bash
SHA=$(gh pr view <pr-number> --json headRefOid --jq .headRefOid)
gh api "repos/{owner}/{repo}/commits/$SHA/check-runs" --jq '.check_runs[] | select(.conclusion=="failure") | .id' |
  while read id; do gh api "repos/{owner}/{repo}/check-runs/$id/annotations" --jq '.[].message'; done
```

**3c. Entscheiden**

| Lage | Folge |
|---|---|
| Lokale CI (falls vorhanden) und alle PR-Checks grün | mergen |
| Lokale CI grün, und **jeder** rote Check wurde nie gestartet (Annotation `The job was not started because …`, z. B. Actions-Kontingent aufgebraucht) | mergen, im Abschluss nennen |
| Lokale CI rot, oder ein Check ist gelaufen und fehlgeschlagen | **nicht mergen** |
| Jobs nie gestartet und keine lokale CI | **nicht mergen** |

Bei „nicht mergen": Stoppe, nenne den Check und den Fehlergrund (`gh run view --log-failed`), und räume trotzdem in Schritt 5 auf.

Starten keine Actions-Jobs, laufen auch die Workflows nach dem Merge nicht. Ändert der PR etwas, das ein Workflow bei Push auf `$BASE` ausrollen würde (z. B. Datenbank-Migrationen oder ein Deployment, siehe `.github/workflows/`), dann merge nicht von selbst: nenne, was von Hand nachzuholen wäre, und frage.

**4. PR mergen**
```bash
gh pr merge <pr-number> --squash --delete-branch
```
Schlägt der Merge wegen Konflikten oder Branch-Schutzregeln fehl: Stoppe und melde den Grund.

Danach lokal aktualisieren:
```bash
git switch "$BASE" && git pull --ff-only
```

**5. Aufräumen**
Beende alles, was du in diesem Lauf selbst gestartet hast (Datenbank-/Docker-Dienste, Dev-Server, Hintergrundprozesse), und entferne temporäre Worktrees. Ohne Rückfrage. Beende nichts, was du nicht selbst gestartet hast.

**6. Abschluss**
Gib die PR-URL und die Bestätigung des Merges aus (oder, bei Stopp, den offenen Punkt).

> Änderungen geshippt. Führe jetzt `/clear` aus, um den Kontext zurückzusetzen.
