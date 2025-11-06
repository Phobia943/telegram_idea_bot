# Grizzly Simgineering Telegram Ideen-Bot

Ein intelligenter Telegram Bot, der Ideen automatisch kategorisiert, mit Tags versieht und direkt in dein Obsidian Vault speichert.

## Features

- **KI-basierte Kategorisierung**: Nutzt Anthropic API zur automatischen Kategorisierung von Ideen
- **Tag-Extraktion**: Extrahiert automatisch 3-5 relevante Tags pro Idee
- **Obsidian-optimiert**: Einzelne Markdown-Dateien mit YAML Frontmatter
- **Zwei-Repo-System**: Bot-Code und Ideensammlung getrennt
- **Automatische Dateinamen**: Format `YYYY-MM-DD-slug.md`
- **Git Integration**: Automatisches Commit & Push ins Ideensammlung-Repository
- **Erweiterte Statistiken**: Übersicht mit Tag-Häufigkeiten und letzten Ideen
- **Docker-Support**: Einfaches Deployment via Docker Compose

## Kategorien

Der Bot kategorisiert Ideen automatisch in:

- **Technik** (💻): Technische Ideen, Software, Hardware, IT-Infrastruktur
- **Marketing** (📣): Marketing, Werbung, Social Media, Branding
- **Produkt** (🚀): Produktideen, Features, Produktentwicklung
- **Business** (💼): Geschäftsmodelle, Strategie, Finanzen, Partnerschaften
- **Sonstiges** (📝): Alles andere

## Zwei-Repository-System

Der Bot arbeitet mit **zwei separaten Git-Repositories**:

1. **Bot-Code Repository**: `telegram_idea_bot.git`
   - Enthält den Bot-Code, Dockerfile, docker-compose.yml
   - Wird bei Bot-Updates gepusht

2. **Ideensammlung Repository**: `Ideensammlung.git`
   - Separates Repository für die Ideen (Obsidian Vault)
   - Der Bot schreibt alle Ideen hierhin
   - Kann als Obsidian Vault verwendet werden
   - Wird nach jeder neuen Idee automatisch committed & gepusht

### Warum zwei Repositories?

- **Separation of Concerns**: Code und Daten getrennt
- **Obsidian Integration**: Das Ideensammlung-Repo kann direkt als Obsidian Vault geöffnet werden
- **Flexible Zugriffsrechte**: Verschiedene Personen können nur auf die Ideen zugreifen, ohne Bot-Code zu sehen
- **Einfaches Backup**: Ideen können unabhängig vom Bot gesichert werden

## Installation

### Voraussetzungen

- Docker & Docker Compose
- Telegram Bot Token (von [@BotFather](https://t.me/BotFather))
- Anthropic API Key (von [console.anthropic.com](https://console.anthropic.com/))
- Ein separates Git Repository für die Ideensammlung

### Setup

#### 1. Ideensammlung Repository erstellen

Erstelle zuerst das separate Repository für deine Ideen:

```bash
# Erstelle das Ideensammlung-Verzeichnis
mkdir -p /pfad/zum/ideensammlung
cd /pfad/zum/ideensammlung

# Initialisiere Git Repository
git init

# Erstelle ideen-Verzeichnis
mkdir ideen

# Erstelle README
echo "# Ideensammlung" > README.md
git add README.md
git commit -m "Initial commit"

# Füge Remote hinzu (optional, für Backup)
git remote add origin git@github.com:username/Ideensammlung.git
git push -u origin main
```

#### 2. Bot-Repository klonen

```bash
git clone git@github.com:Phobia943/telegram_idea_bot.git
cd telegram_idea_bot
```

#### 3. Environment Variables konfigurieren

Kopiere `.env.example` zu `.env` und fülle die Werte aus:

```bash
cp .env.example .env
nano .env
```

**Erforderliche Variablen:**
```env
TELEGRAM_TOKEN=your_telegram_bot_token_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
GIT_USER_NAME=Your Name
GIT_USER_EMAIL=your.email@example.com
IDEEN_REPO_PATH=/pfad/zum/ideensammlung  # WICHTIG: Absoluter Pfad!
```

#### 4. Docker Compose anpassen

Passe die `docker-compose.yml` an, um das Ideensammlung-Repo zu mounten:

```yaml
volumes:
  - .:/app
  - /pfad/zum/ideensammlung:/ideen:rw
```

Dann setze in `.env`:
```env
IDEEN_REPO_PATH=/ideen
```

**Oder** verwende einen absoluten Host-Pfad direkt:
```env
IDEEN_REPO_PATH=/home/user/ideensammlung
```

#### 5. Docker Container starten

```bash
docker-compose up -d --build
```

#### 6. Logs überwachen

```bash
docker-compose logs -f telegram-bot
```

## Bot-Befehle

- `/start` - Zeigt Willkommensnachricht und Anleitung
- `/stats` - Zeigt erweiterte Statistiken:
  - Gesamtanzahl Ideen
  - Anzahl pro Kategorie
  - Top 5 häufigste Tags
  - Letzte 5 Ideen mit Dateinamen

## Verwendung

1. Starte einen Chat mit deinem Bot auf Telegram
2. Sende `/start` um die Willkommensnachricht zu sehen
3. Schicke einfach eine Textnachricht mit deiner Idee
4. Der Bot wird:
   - Die Idee mit KI analysieren und kategorisieren
   - 3-5 relevante Tags extrahieren
   - Eine Zusammenfassung erstellen
   - Eine neue Datei im Format `YYYY-MM-DD-slug.md` erstellen
   - Die Datei mit YAML Frontmatter versehen
   - Automatisch ins Ideensammlung-Repository committen
   - (Optional) Die Änderung zum Remote Repository pushen

## Obsidian Integration

### Obsidian Vault Setup

1. Öffne Obsidian
2. Wähle "Open folder as vault"
3. Wähle dein Ideensammlung-Verzeichnis
4. Fertig! Alle Ideen sind jetzt in Obsidian verfügbar

### Dateiformat

Jede Idee wird als separate Markdown-Datei gespeichert:

**Dateiname:** `ideen/2025-11-06-ki-telegram-bot.md`

**Inhalt:**
```markdown
---
kategorie: Technik
datum: 2025-11-06
zeit: 14:30:45
tags: ["ki", "automation", "telegram", "bot"]
zusammenfassung: "KI-gestützter Telegram Bot für Ideensammlung"
status: neu
---

## Idee

Entwickle einen Telegram Bot, der automatisch Ideen kategorisiert
und in Obsidian speichert mit Tags und Metadaten.

## KI-Analyse

**Kategorie:** Technik
**Zusammenfassung:** KI-gestützter Telegram Bot für Ideensammlung
**Tags:** ki, automation, telegram, bot
```

### YAML Frontmatter Felder

- `kategorie`: Die vom Bot ermittelte Kategorie
- `datum`: Datum im Format YYYY-MM-DD
- `zeit`: Uhrzeit im Format HH:MM:SS
- `tags`: Array von Tags (JSON-Format)
- `zusammenfassung`: Kurze Zusammenfassung der Idee
- `status`: Status der Idee (standardmäßig "neu")

### Nützliche Obsidian-Plugins

Für die beste Erfahrung empfehlen wir folgende Obsidian-Plugins:

1. **Dataview**: Ermöglicht Abfragen über alle Ideen
   ```dataview
   TABLE kategorie, tags, datum
   FROM "ideen"
   WHERE kategorie = "Technik"
   SORT datum DESC
   ```

2. **Tag Wrangler**: Besseres Tag-Management

3. **Calendar**: Kalender-Ansicht basierend auf Datums-Frontmatter

4. **Kanban**: Ideen als Kanban-Board mit status-Feld

### Beispiel Dataview-Queries

**Alle Ideen nach Kategorie:**
```dataview
TABLE summary as "Zusammenfassung", tags as "Tags"
FROM "ideen"
WHERE kategorie = "Technik"
SORT datum DESC
```

**Top Tags:**
```dataview
TABLE length(rows) as "Anzahl"
FROM "ideen"
FLATTEN tags as tag
GROUP BY tag
SORT length(rows) DESC
LIMIT 10
```

**Neue Ideen (letzte 7 Tage):**
```dataview
TABLE kategorie, zusammenfassung
FROM "ideen"
WHERE datum >= date(today) - dur(7 days)
SORT datum DESC
```

## Dateistruktur

```
telegram_bot/                    # Bot-Code Repository
├── telegram_bot.py             # Hauptprogramm
├── requirements.txt            # Python Dependencies
├── Dockerfile                  # Docker Image Definition
├── docker-compose.yml          # Docker Compose Konfiguration
├── .env                        # Environment Variables (nicht in Git)
├── .env.example                # Template für .env
├── .gitignore                  # Git Ignore Regeln
└── README.md                   # Diese Datei

/pfad/zum/ideensammlung/        # Ideensammlung Repository (separates Repo!)
├── .git/                       # Git Repository
├── ideen/                      # Ideen-Verzeichnis
│   ├── 2025-11-06-ki-bot.md
│   ├── 2025-11-05-marketing-kampagne.md
│   └── ...
└── README.md                   # Beschreibung der Ideensammlung
```

## Git Integration

### Bot-Code Repository

Das Bot-Code Repository (`telegram_idea_bot.git`) enthält nur den Code:
- Wird bei Bot-Updates gepusht
- Enthält keine Ideen
- Separate Versionierung

### Ideensammlung Repository

Das Ideensammlung Repository wird vom Bot verwaltet:
- Automatischer Commit nach jeder Idee
- Commit-Message: `"Neue Idee: [Zusammenfassung]"`
- Optional: Automatischer Push zum Remote

**Um automatisches Pushen zu aktivieren**, füge im Ideensammlung-Repo einen Remote hinzu:

```bash
cd /pfad/zum/ideensammlung
git remote add origin git@github.com:username/Ideensammlung.git
```

Bei SSH musst du den SSH-Key im Container verfügbar machen:

```yaml
# In docker-compose.yml
volumes:
  - ~/.ssh:/root/.ssh:ro
```

## Fehlerbehandlung

Der Bot ist robust gegen:

- **API-Fehler**: Fällt auf Standardkategorie "Sonstiges" zurück
- **Git-Fehler**: Speichert die Idee trotzdem und loggt den Fehler
- **Fehlende Konfiguration**: Klare Fehlermeldungen
- **Netzwerkprobleme**: Ausführliches Logging für Debugging
- **Duplikate**: Dateinamen werden automatisch nummeriert (-2, -3, etc.)

## Logging

Der Bot loggt alle wichtigen Ereignisse:

```bash
# Logs in Echtzeit anschauen
docker-compose logs -f telegram-bot

# Letzte 100 Zeilen
docker-compose logs --tail=100 telegram-bot
```

## Entwicklung

### Lokales Testen (ohne Docker)

```bash
# Virtual Environment erstellen
python3 -m venv venv
source venv/bin/activate

# Dependencies installieren
pip install -r requirements.txt

# .env erstellen und ausfüllen
cp .env.example .env

# IDEEN_REPO_PATH setzen
export IDEEN_REPO_PATH=/pfad/zum/ideensammlung

# Bot starten
python telegram_bot.py
```

### Anpassungen

**Kategorien ändern:**
- Bearbeite die Kategorieliste in der `categorize_idea()` Funktion
- Passe den Prompt entsprechend an

**Tag-Anzahl ändern:**
- Ändere den Prompt in `categorize_idea()` (Zeile 149)
- Beispiel: "3-7 Tags" statt "3-5 Tags"

**Frontmatter-Felder erweitern:**
- Füge neue Felder in `save_idea()` Funktion hinzu
- Aktualisiere `scan_all_ideas()` zum Lesen der neuen Felder

**Model ändern:**
- Ändere `model` Parameter in `categorize_idea()` (Zeile 159)
- Siehe [Anthropic Docs](https://docs.anthropic.com/claude/docs/models-overview)

## Troubleshooting

### Bot startet nicht

```bash
# Prüfe ob .env existiert und Werte enthält
cat .env

# Prüfe Container Logs
docker-compose logs telegram-bot
```

### "IDEEN_REPO_PATH not set" Fehler

Stelle sicher, dass:
- `IDEEN_REPO_PATH` in `.env` gesetzt ist
- Der Pfad absolut ist (nicht relativ)
- Das Verzeichnis existiert
- Es ein Git-Repository ist (`git init` ausgeführt wurde)

### Keine KI-Kategorisierung

Prüfe ob `ANTHROPIC_API_KEY` korrekt gesetzt ist:
```bash
docker-compose exec telegram-bot env | grep ANTHROPIC
```

### Git Push funktioniert nicht

- Prüfe ob Remote im Ideensammlung-Repo konfiguriert ist
- Bei HTTPS: Verwende Personal Access Token
- Bei SSH: Stelle sicher, dass SSH-Keys verfügbar sind
- Prüfe ob das Remote Repository existiert und zugänglich ist

### Permissions-Fehler

```bash
# Im Ideensammlung-Verzeichnis
chmod -R 755 .
```

### Slug-Generierung schlägt fehl

Falls Zusammenfassungen zu kurz oder nur Sonderzeichen enthalten:
- Der Bot verwendet "idee" als Fallback-Slug
- Dateinamen werden automatisch nummeriert bei Duplikaten

## Sicherheit

- **Speichere niemals** `.env` in Git (bereits in `.gitignore`)
- **Verwende Tokens** statt Passwörter für Git-Zugriff
- **Beschränke Bot-Zugriff** auf vertrauenswürdige Nutzer via Telegram Bot Settings
- **Rotiere API-Keys** regelmäßig
- **SSH-Keys**: Nur read-only mounten (`:ro`)

## Performance

- Der Bot verarbeitet Ideen sequenziell
- KI-Analyse dauert ca. 1-3 Sekunden
- Git-Operationen sind schnell (< 1 Sekunde)
- Bei vielen Ideen (1000+) kann `/stats` etwas länger dauern

## License

Dieses Projekt ist für den internen Gebrauch bei Grizzly Simgineering entwickelt.

## Support

Bei Fragen oder Problemen:
1. Prüfe die Logs: `docker-compose logs -f telegram-bot`
2. Validiere die `.env` Datei
3. Teste den Bot mit `/start` Befehl
4. Prüfe ob beide Git-Repositories korrekt eingerichtet sind

## Changelog

### Version 3.0 (2025-11-06) - Obsidian Integration

**Breaking Changes:**
- Neues Zwei-Repo-System (Bot-Code vs. Ideensammlung)
- `IDEEN_REPO_PATH` Environment Variable erforderlich
- Alte Kategorie-Dateien werden nicht mehr verwendet

**Neue Features:**
- Einzelne Dateien pro Idee (statt append)
- YAML Frontmatter mit strukturierten Metadaten
- Automatische Tag-Extraktion (3-5 Tags pro Idee)
- Dateinamen im Format `YYYY-MM-DD-slug.md`
- Erweiterte `/stats` mit Tag-Häufigkeiten und letzten Ideen
- Vollständige Obsidian-Optimierung
- Slug-Generierung mit Umlaut-Unterstützung
- Automatische Duplikat-Vermeidung bei Dateinamen

**Verbesserungen:**
- Robusteres Error Handling für beide Repositories
- Bessere Logging-Messages
- Ausführliche Setup-Dokumentation
- Dataview-Query-Beispiele in README

**Migration von Version 2.0:**
1. Erstelle Ideensammlung-Repository (siehe Setup)
2. Setze `IDEEN_REPO_PATH` in `.env`
3. Alte Ideen bleiben in Kategorie-Dateien erhalten
4. Neue Ideen werden als einzelne Dateien gespeichert

### Version 2.0 (2025-11-06)
- API Integration für intelligente Kategorisierung
- Git Auto-Commit & Push Funktionalität
- Strukturierte Speicherung in separaten Kategorie-Dateien
- `/stats` Command für Ideenstatistiken
- Robustes Error Handling
- Umfassendes Logging

### Version 1.0 (2025-11-03)
- Basis Telegram Bot
- Einfache Ideenspeicherung in IDEEN.md
- Docker Support
