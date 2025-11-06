import os
import datetime
import logging
import re
import json
from pathlib import Path
from collections import Counter
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from anthropic import Anthropic, APIError
from git import Repo, GitCommandError

# --- CONFIGURATION ---
TOKEN = os.environ.get("TELEGRAM_TOKEN")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")
GIT_USER_NAME = os.environ.get("GIT_USER_NAME", "Telegram Bot")
GIT_USER_EMAIL = os.environ.get("GIT_USER_EMAIL", "bot@example.com")
IDEEN_REPO_PATH = os.environ.get("IDEEN_REPO_PATH", "")

# Directories and files
IDEAS_DIR = Path(IDEEN_REPO_PATH) / "ideen" if IDEEN_REPO_PATH else Path("/app/ideen")

# --- LOGGING SETUP ---
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# --- GLOBAL CLIENTS ---
anthropic_client = None
ideen_git_repo = None

# --- HELPER FUNCTIONS ---

def init_anthropic_client():
    """Initialize the Anthropic API client."""
    global anthropic_client
    if not ANTHROPIC_API_KEY:
        logger.warning("ANTHROPIC_API_KEY not set. AI categorization will be disabled.")
        return False
    try:
        anthropic_client = Anthropic(api_key=ANTHROPIC_API_KEY)
        logger.info("Anthropic client initialized successfully.")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize Anthropic client: {e}")
        return False

def init_ideen_git_repo():
    """Initialize or open the Ideensammlung Git repository."""
    global ideen_git_repo

    if not IDEEN_REPO_PATH:
        logger.error("IDEEN_REPO_PATH not set. Cannot initialize Ideensammlung repository.")
        return False

    try:
        repo_path = Path(IDEEN_REPO_PATH)

        # Check if path exists
        if not repo_path.exists():
            logger.error(f"IDEEN_REPO_PATH does not exist: {IDEEN_REPO_PATH}")
            logger.error("Please create the directory and initialize it as a git repository.")
            return False

        # Check if .git exists
        if not (repo_path / ".git").exists():
            logger.error(f"No git repository found at: {IDEEN_REPO_PATH}")
            logger.error("Please run 'git init' in the Ideensammlung directory first.")
            return False

        ideen_git_repo = Repo(repo_path)

        # Configure git user
        with ideen_git_repo.config_writer() as config:
            config.set_value("user", "name", GIT_USER_NAME)
            config.set_value("user", "email", GIT_USER_EMAIL)

        logger.info(f"Ideensammlung repository initialized successfully: {IDEEN_REPO_PATH}")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize Ideensammlung repository: {e}")
        return False

def generate_slug(text: str, max_length: int = 50) -> str:
    """
    Generate a URL-friendly slug from text.
    Returns lowercase, kebab-case string with only a-z, 0-9, and hyphens.
    """
    # Convert to lowercase
    slug = text.lower()

    # Replace umlauts
    slug = slug.replace('ä', 'ae').replace('ö', 'oe').replace('ü', 'ue').replace('ß', 'ss')

    # Remove everything except letters, numbers, spaces, and hyphens
    slug = re.sub(r'[^a-z0-9\s-]', '', slug)

    # Replace spaces and multiple hyphens with single hyphen
    slug = re.sub(r'[\s-]+', '-', slug)

    # Remove leading/trailing hyphens
    slug = slug.strip('-')

    # Limit length
    if len(slug) > max_length:
        slug = slug[:max_length].rsplit('-', 1)[0]

    return slug

def generate_unique_filename(date_str: str, slug: str) -> Path:
    """
    Generate a unique filename for an idea.
    Format: YYYY-MM-DD-slug.md
    If file exists, append -2, -3, etc.
    """
    base_filename = f"{date_str}-{slug}"
    file_path = IDEAS_DIR / f"{base_filename}.md"

    counter = 2
    while file_path.exists():
        file_path = IDEAS_DIR / f"{base_filename}-{counter}.md"
        counter += 1

    return file_path

def categorize_idea(idea_text: str) -> tuple[str, str, list[str]]:
    """
    Categorize an idea using API and extract tags.
    Returns: (category, summary, tags)
    """
    if not anthropic_client:
        logger.warning("Anthropic client not available. Using default values.")
        return "Sonstiges", idea_text[:100], ["ungekategorisiert"]

    try:
        prompt = f"""Analysiere die folgende Idee und gib mir:

1. KATEGORIE (genau eine aus dieser Liste):
   - Technik (technische Ideen, Software, Hardware, IT-Infrastruktur)
   - Marketing (Marketing, Werbung, Social Media, Branding)
   - Produkt (Produktideen, Features, Produktentwicklung)
   - Business (Geschäftsmodelle, Strategie, Finanzen, Partnerschaften)
   - Sonstiges (alles andere)

2. ZUSAMMENFASSUNG (prägnant, max. 80 Zeichen)

3. TAGS (3-5 spezifische, relevante Tags - nicht zu generisch)

Idee: "{idea_text}"

Antworte NUR im folgenden Format (keine zusätzlichen Erklärungen):
KATEGORIE: [kategorie]
ZUSAMMENFASSUNG: [zusammenfassung]
TAGS: [tag1, tag2, tag3, tag4, tag5]"""

        message = anthropic_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=300,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        response_text = message.content[0].text.strip()
        logger.info(f"AI response: {response_text}")

        # Parse response
        category_match = re.search(r'KATEGORIE:\s*(.+)', response_text, re.IGNORECASE)
        summary_match = re.search(r'ZUSAMMENFASSUNG:\s*(.+)', response_text, re.IGNORECASE)
        tags_match = re.search(r'TAGS:\s*\[?(.+?)\]?$', response_text, re.IGNORECASE | re.MULTILINE)

        category = category_match.group(1).strip() if category_match else "Sonstiges"
        summary = summary_match.group(1).strip() if summary_match else idea_text[:80]

        # Parse tags
        tags = []
        if tags_match:
            tags_str = tags_match.group(1)
            tags = [tag.strip() for tag in re.split(r',\s*', tags_str)]
            # Clean up tags (remove quotes, brackets)
            tags = [re.sub(r'["\'\[\]]', '', tag).lower() for tag in tags if tag.strip()]

        if not tags:
            tags = ["ungekategorisiert"]

        # Validate category (ensure it's capitalized correctly)
        category_lower = category.lower()
        valid_categories = ["technik", "marketing", "produkt", "business", "sonstiges"]
        if category_lower in valid_categories:
            category = category_lower.capitalize()
        else:
            logger.warning(f"Invalid category '{category}' received. Using 'Sonstiges'.")
            category = "Sonstiges"

        return category, summary, tags

    except APIError as e:
        logger.error(f"Anthropic API error: {e}")
        return "Sonstiges", idea_text[:80], ["fehler"]
    except Exception as e:
        logger.error(f"Error during categorization: {e}")
        return "Sonstiges", idea_text[:80], ["fehler"]

def save_idea(category: str, idea_text: str, summary: str, tags: list[str]) -> tuple[bool, Path]:
    """
    Save an idea to a new file with YAML frontmatter.
    Returns: (success, file_path)
    """
    try:
        now = datetime.datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%H:%M:%S")

        # Generate slug from summary
        slug = generate_slug(summary)
        if not slug:
            slug = "idee"

        # Generate unique filename
        file_path = generate_unique_filename(date_str, slug)

        # Create YAML frontmatter
        frontmatter = f"""---
kategorie: {category}
datum: {date_str}
zeit: {time_str}
tags: {json.dumps(tags, ensure_ascii=False)}
zusammenfassung: "{summary}"
status: neu
---

## Idee

{idea_text}

## KI-Analyse

**Kategorie:** {category}
**Zusammenfassung:** {summary}
**Tags:** {', '.join(tags)}
"""

        # Write file
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(frontmatter)

        logger.info(f"Idea saved to {file_path}")
        return True, file_path

    except Exception as e:
        logger.error(f"Error saving idea: {e}")
        return False, None

def git_commit_and_push(file_path: Path, summary: str) -> tuple[bool, str]:
    """
    Commit and push changes to the Ideensammlung Git repository.
    Returns: (success, message)
    """
    if not ideen_git_repo:
        return False, "Ideensammlung repository not initialized."

    try:
        # Stage the new file (relative to repo root)
        repo_path = Path(IDEEN_REPO_PATH)
        relative_path = file_path.relative_to(repo_path)
        ideen_git_repo.index.add([str(relative_path)])

        # Commit
        commit_message = f"Neue Idee: {summary}"
        ideen_git_repo.index.commit(commit_message)
        logger.info(f"Committed: {commit_message}")

        # Push if remote is configured
        if "origin" in [remote.name for remote in ideen_git_repo.remotes]:
            try:
                origin = ideen_git_repo.remote("origin")
                origin.push()
                logger.info("Changes pushed to Ideensammlung remote successfully.")
                return True, "Commit und Push erfolgreich!"
            except GitCommandError as e:
                logger.error(f"Failed to push to remote: {e}")
                return True, f"Commit erfolgreich, aber Push fehlgeschlagen: {str(e)[:100]}"
        else:
            return True, "Commit erfolgreich (kein Remote konfiguriert)."

    except Exception as e:
        logger.error(f"Git operation failed: {e}")
        return False, f"Git Fehler: {str(e)[:100]}"

def scan_all_ideas() -> list[dict]:
    """
    Scan all idea files and extract metadata.
    Returns list of dicts with: {file, date, category, tags, summary}
    """
    ideas = []

    if not IDEAS_DIR.exists():
        return ideas

    for file_path in IDEAS_DIR.glob("*.md"):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            # Extract YAML frontmatter
            frontmatter_match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
            if not frontmatter_match:
                continue

            frontmatter = frontmatter_match.group(1)

            # Parse frontmatter fields
            date_match = re.search(r'datum:\s*(.+)', frontmatter)
            category_match = re.search(r'kategorie:\s*(.+)', frontmatter)
            tags_match = re.search(r'tags:\s*(\[.+?\])', frontmatter)
            summary_match = re.search(r'zusammenfassung:\s*"(.+?)"', frontmatter)

            idea_data = {
                'file': file_path.name,
                'date': date_match.group(1).strip() if date_match else "Unknown",
                'category': category_match.group(1).strip() if category_match else "Unknown",
                'tags': json.loads(tags_match.group(1)) if tags_match else [],
                'summary': summary_match.group(1).strip() if summary_match else "No summary"
            }

            ideas.append(idea_data)

        except Exception as e:
            logger.error(f"Error scanning {file_path}: {e}")
            continue

    # Sort by date descending
    ideas.sort(key=lambda x: x['date'], reverse=True)
    return ideas

def get_stats() -> dict:
    """
    Get comprehensive statistics about all ideas.
    Returns dict with: total, by_category, top_tags, recent_ideas
    """
    ideas = scan_all_ideas()

    stats = {
        'total': len(ideas),
        'by_category': Counter(),
        'top_tags': Counter(),
        'recent_ideas': ideas[:5]
    }

    for idea in ideas:
        stats['by_category'][idea['category']] += 1
        for tag in idea['tags']:
            stats['top_tags'][tag] += 1

    return stats

# --- BOT HANDLERS ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Sends a welcome message when the /start command is issued."""
    welcome_message = """
🚀 Willkommen beim Grizzly Simgineering Ideen-Bot!

Dieser Bot hilft dir, deine Ideen strukturiert in Obsidian zu speichern.

**So funktioniert's:**
📝 Schicke mir einfach deine Idee als Textnachricht

Der Bot wird:
🤖 Die Idee mit KI analysieren und kategorisieren
🏷️ Relevante Tags extrahieren
💾 Eine einzelne Markdown-Datei mit YAML Frontmatter erstellen
📁 Die Datei in dein Obsidian Vault speichern
🔄 Automatisch committen und pushen

**Verfügbare Befehle:**
/start - Zeigt diese Nachricht
/stats - Zeigt detaillierte Statistiken über deine Ideen
"""
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=welcome_message
    )

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show comprehensive statistics about saved ideas."""
    try:
        stats_data = get_stats()

        stats_message = "📊 **Ideenstatistiken**\n\n"
        stats_message += f"**Gesamt:** {stats_data['total']} Ideen\n\n"

        # Category breakdown
        if stats_data['by_category']:
            stats_message += "**Nach Kategorie:**\n"
            emoji_map = {
                "Technik": "💻",
                "Marketing": "📣",
                "Produkt": "🚀",
                "Business": "💼",
                "Sonstiges": "📝"
            }
            for category, count in sorted(stats_data['by_category'].items()):
                emoji = emoji_map.get(category, "📌")
                stats_message += f"{emoji} {category}: {count}\n"
            stats_message += "\n"

        # Top tags
        if stats_data['top_tags']:
            stats_message += "**Top 5 Tags:**\n"
            for tag, count in stats_data['top_tags'].most_common(5):
                stats_message += f"🏷️ {tag}: {count}x\n"
            stats_message += "\n"

        # Recent ideas
        if stats_data['recent_ideas']:
            stats_message += "**Letzte 5 Ideen:**\n"
            for idea in stats_data['recent_ideas']:
                stats_message += f"\n📄 `{idea['file']}`\n"
                stats_message += f"   {idea['date']} | {idea['category']}\n"
                stats_message += f"   {idea['summary']}\n"

        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=stats_message,
            parse_mode='Markdown'
        )

    except Exception as e:
        logger.error(f"Error in stats command: {e}")
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=f"❌ Fehler beim Abrufen der Statistiken: {e}"
        )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles any text message that is not a command."""
    idea_text = update.message.text

    try:
        # Send processing message
        processing_msg = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="🤖 Analysiere deine Idee..."
        )

        # Categorize with AI
        category, summary, tags = categorize_idea(idea_text)

        # Save idea
        success, file_path = save_idea(category, idea_text, summary, tags)
        if not success:
            await context.bot.edit_message_text(
                chat_id=update.effective_chat.id,
                message_id=processing_msg.message_id,
                text="❌ Fehler beim Speichern der Idee."
            )
            return

        # Git commit and push
        git_success, git_message = git_commit_and_push(file_path, summary)

        # Send confirmation
        emoji_map = {
            "Technik": "💻",
            "Marketing": "📣",
            "Produkt": "🚀",
            "Business": "💼",
            "Sonstiges": "📝"
        }
        emoji = emoji_map.get(category, "📌")

        success_message = f"{emoji} **Idee gespeichert!**\n\n"
        success_message += f"**Kategorie:** {category}\n"
        success_message += f"**Zusammenfassung:** {summary}\n"
        success_message += f"**Tags:** {', '.join(tags)}\n"
        success_message += f"**Datei:** `{file_path.name}`\n\n"
        success_message += f"🔄 **Git:** {git_message}"

        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=processing_msg.message_id,
            text=success_message,
            parse_mode='Markdown'
        )

    except Exception as e:
        logger.error(f"Error handling message: {e}")
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=f"❌ Fehler bei der Verarbeitung: {e}"
        )

def main():
    """Starts the bot."""
    if not TOKEN:
        logger.critical("FATAL: TELEGRAM_TOKEN environment variable not set.")
        return

    # Initialize clients
    anthropic_initialized = init_anthropic_client()
    ideen_git_initialized = init_ideen_git_repo()

    if not anthropic_initialized:
        logger.warning("Bot will run without AI categorization.")

    if not ideen_git_initialized:
        logger.error("CRITICAL: Ideensammlung repository not initialized!")
        logger.error("Please set IDEEN_REPO_PATH and ensure the repository exists.")
        return

    # Create ideas directory if it doesn't exist
    IDEAS_DIR.mkdir(parents=True, exist_ok=True)
    logger.info(f"Ideas directory: {IDEAS_DIR}")

    # Build application
    application = Application.builder().token(TOKEN).build()

    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("stats", stats))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Bot is running...")
    application.run_polling()

if __name__ == '__main__':
    main()
