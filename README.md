# Grizzly Simgineering Telegram Ideen-Bot

Ein intelligenter Telegram Bot, der Ideen automatisch kategorisiert, strukturiert speichert und in Git versioniert.

## Features

- **KI-basierte Kategorisierung**: Nutzt Claude API (Anthropic) zur automatischen Kategorisierung von Ideen
- **Strukturierte Speicherung**: Separate Markdown-Dateien für jede Kategorie
- **Git Integration**: Automatisches Commit & Push nach jeder neuen Idee
- **Statistiken**: Übersicht über alle gespeicherten Ideen pro Kategorie
- **Docker-Support**: Einfaches Deployment via Docker Compose

## Kategorien

Der Bot kategorisiert Ideen automatisch in:

- **Technik** (💻): Technische Ideen, Software, Hardware, IT-Infrastruktur
- **Marketing** (📣): Marketing, Werbung, Social Media, Branding
- **Produkt** (🚀): Produktideen, Features, Produktentwicklung
- **Business** (💼): Geschäftsmodelle, Strategie, Finanzen, Partnerschaften
- **Sonstiges** (📝): Alles andere

## Installation

### Voraussetzungen

- Docker & Docker Compose
- Telegram Bot Token (von [@BotFather](https://t.me/BotFather))
- Anthropic API Key (von [console.anthropic.com](https://console.anthropic.com/))
- (Optional) Git Repository für Remote-Backup

### Setup

1. **Repository klonen oder Dateien kopieren**

```bash
cd /pfad/zum/telegram_bot
```

2. **Environment Variables konfigurieren**

Kopiere `.env.example` zu `.env` und fülle die Werte aus:

```bash
cp .env.example .env
nano .env
```

Erforderliche Variablen:
```env
TELEGRAM_TOKEN=your_telegram_bot_token_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
GIT_USER_NAME=Your Name
GIT_USER_EMAIL=your.email@example.com
GIT_REMOTE_URL=  # Optional, z.B. https://TOKEN@github.com/user/repo.git
```

3. **Docker Container starten**

```bash
docker-compose up -d --build
```

4. **Logs überwachen**

```bash
docker-compose logs -f telegram-bot
```

## Bot-Befehle

- `/start` - Zeigt Willkommensnachricht und Anleitung
- `/stats` - Zeigt Statistiken über gespeicherte Ideen

## Verwendung

1. Starte einen Chat mit deinem Bot auf Telegram
2. Sende `/start` um die Willkommensnachricht zu sehen
3. Schicke einfach eine Textnachricht mit deiner Idee
4. Der Bot wird:
   - Die Idee mit Claude API analysieren und kategorisieren
   - Eine Zusammenfassung erstellen
   - Die Idee in der entsprechenden Kategorie-Datei speichern
   - Automatisch einen Git Commit erstellen
   - (Optional) Die Änderung zum Remote Repository pushen

## Dateistruktur

```
telegram_bot/
├── ideen/                  # Ideen-Verzeichnis
│   ├── technik.md         # Technische Ideen
│   ├── marketing.md       # Marketing Ideen
│   ├── produkt.md         # Produkt Ideen
│   ├── business.md        # Business Ideen
│   └── sonstiges.md       # Sonstige Ideen
├── telegram_bot.py        # Hauptprogramm
├── requirements.txt       # Python Dependencies
├── Dockerfile            # Docker Image Definition
├── docker-compose.yml    # Docker Compose Konfiguration
├── .env                  # Environment Variables (nicht in Git)
├── .env.example          # Template für .env
├── .gitignore           # Git Ignore Regeln
└── README.md            # Diese Datei
```

## Format der gespeicherten Ideen

Jede Idee wird im folgenden Format gespeichert:

```markdown
## 2025-11-06 18:30:45

**Kategorie:** Technik

**Zusammenfassung:** KI-gestützte Code-Review-Automatisierung

**Originaltext:**
Entwickle ein Tool, das automatisch Pull Requests analysiert und
Verbesserungsvorschläge macht.

---
```

## Git Integration

### Lokale Commits

Wenn `GIT_REMOTE_URL` nicht gesetzt ist, werden Änderungen nur lokal committed.

### Remote Push

Um automatisches Pushen zu aktivieren, setze `GIT_REMOTE_URL`:

**Mit Personal Access Token (GitHub):**
```env
GIT_REMOTE_URL=https://YOUR_TOKEN@github.com/username/repo.git
```

**Mit SSH:**
```env
GIT_REMOTE_URL=git@github.com:username/repo.git
```

Bei SSH musst du den SSH-Key im Container verfügbar machen:

```yaml
# In docker-compose.yml
volumes:
  - .:/app
  - ~/.ssh:/root/.ssh:ro
```

### Commit-Format

Commits folgen diesem Format:
```
Neue Idee: [Kategorie] - 2025-11-06 18:30:45
```

## Fehlerbehandlung

Der Bot ist robust gegen:

- **API-Fehler**: Fällt auf Standardkategorie "Sonstiges" zurück
- **Git-Fehler**: Speichert die Idee trotzdem und loggt den Fehler
- **Fehlende Konfiguration**: Läuft auch ohne Claude API oder Git
- **Netzwerkprobleme**: Ausführliches Logging für Debugging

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

# Bot starten
python telegram_bot.py
```

### Anpassungen

**Kategorien ändern:**
- Bearbeite die `CATEGORY_FILES` Dictionary in `telegram_bot.py`
- Passe den Prompt in `categorize_idea()` an
- Erstelle entsprechende .md Dateien

**Claude Model ändern:**
- Ändere `model` Parameter in `categorize_idea()` Funktion
- Verfügbare Models: siehe [Anthropic Docs](https://docs.anthropic.com/claude/docs/models-overview)

## Troubleshooting

### Bot startet nicht

```bash
# Prüfe ob .env existiert und Werte enthält
cat .env

# Prüfe Container Logs
docker-compose logs telegram-bot
```

### Keine KI-Kategorisierung

Prüfe ob `ANTHROPIC_API_KEY` korrekt gesetzt ist:
```bash
docker-compose exec telegram-bot env | grep ANTHROPIC
```

### Git Push funktioniert nicht

- Prüfe `GIT_REMOTE_URL` Format
- Bei HTTPS: Verwende Personal Access Token
- Bei SSH: Stelle sicher, dass SSH-Keys verfügbar sind
- Prüfe ob das Remote Repository existiert und zugänglich ist

### "No module named 'anthropic'" Fehler

```bash
# Container neu bauen
docker-compose down
docker-compose up -d --build
```

## Sicherheit

- **Speichere niemals** `.env` in Git (bereits in `.gitignore`)
- **Verwende Tokens** statt Passwörter für Git-Zugriff
- **Beschränke Bot-Zugriff** auf vertrauenswürdige Nutzer via Telegram Bot Settings
- **Rotiere API-Keys** regelmäßig

## License

Dieses Projekt ist für den internen Gebrauch bei Grizzly Simgineering entwickelt.

## Support

Bei Fragen oder Problemen:
1. Prüfe die Logs: `docker-compose logs -f telegram-bot`
2. Validiere die `.env` Datei
3. Teste den Bot mit `/start` Befehl

## Changelog

### Version 2.0 (2025-11-06)
- Claude API Integration für intelligente Kategorisierung
- Git Auto-Commit & Push Funktionalität
- Strukturierte Speicherung in separaten Kategorie-Dateien
- `/stats` Command für Ideenstatistiken
- Robustes Error Handling
- Umfassendes Logging

### Version 1.0 (2025-11-03)
- Basis Telegram Bot
- Einfache Ideenspeicherung in IDEEN.md
- Docker Support
