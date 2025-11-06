import os
import datetime
import logging
from pathlib import Path
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from anthropic import Anthropic, APIError
from git import Repo, GitCommandError
import re

# --- CONFIGURATION ---
TOKEN = os.environ.get("TELEGRAM_TOKEN")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")
GIT_USER_NAME = os.environ.get("GIT_USER_NAME", "Telegram Bot")
GIT_USER_EMAIL = os.environ.get("GIT_USER_EMAIL", "bot@example.com")
GIT_REMOTE_URL = os.environ.get("GIT_REMOTE_URL", "")

# Directories and files
IDEAS_DIR = Path("/app/ideen")
CATEGORY_FILES = {
    "technik": IDEAS_DIR / "technik.md",
    "marketing": IDEAS_DIR / "marketing.md",
    "produkt": IDEAS_DIR / "produkt.md",
    "business": IDEAS_DIR / "business.md",
    "sonstiges": IDEAS_DIR / "sonstiges.md"
}

# --- LOGGING SETUP ---
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# --- GLOBAL CLIENTS ---
anthropic_client = None
git_repo = None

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

def init_git_repo():
    """Initialize or open the Git repository."""
    global git_repo
    try:
        repo_path = Path("/app")

        # Check if .git exists
        if not (repo_path / ".git").exists():
            logger.info("Initializing new Git repository...")
            git_repo = Repo.init(repo_path)
        else:
            git_repo = Repo(repo_path)

        # Configure git user
        with git_repo.config_writer() as config:
            config.set_value("user", "name", GIT_USER_NAME)
            config.set_value("user", "email", GIT_USER_EMAIL)

        # Add remote if configured and not already present
        if GIT_REMOTE_URL and "origin" not in [remote.name for remote in git_repo.remotes]:
            logger.info(f"Adding remote origin: {GIT_REMOTE_URL}")
            git_repo.create_remote("origin", GIT_REMOTE_URL)

        logger.info("Git repository initialized successfully.")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize Git repository: {e}")
        return False

def categorize_idea(idea_text: str) -> tuple[str, str]:
    """
    Categorize an idea using Claude API.
    Returns: (category, summary)
    """
    if not anthropic_client:
        logger.warning("Anthropic client not available. Using default category.")
        return "sonstiges", idea_text[:100]

    try:
        prompt = f"""Analysiere die folgende Idee und kategorisiere sie in GENAU EINE der folgenden Kategorien:
- technik (technische Ideen, Software, Hardware, IT-Infrastruktur)
- marketing (Marketing, Werbung, Social Media, Branding)
- produkt (Produktideen, Features, Produktentwicklung)
- business (Geschäftsmodelle, Strategie, Finanzen, Partnerschaften)
- sonstiges (alles andere)

Erstelle außerdem eine prägnante Zusammenfassung (max. 100 Zeichen).

Idee: "{idea_text}"

Antworte NUR im folgenden Format (keine zusätzlichen Erklärungen):
KATEGORIE: [kategorie]
ZUSAMMENFASSUNG: [zusammenfassung]"""

        message = anthropic_client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=200,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        response_text = message.content[0].text.strip()
        logger.info(f"Claude response: {response_text}")

        # Parse response
        category_match = re.search(r'KATEGORIE:\s*(\w+)', response_text, re.IGNORECASE)
        summary_match = re.search(r'ZUSAMMENFASSUNG:\s*(.+)', response_text, re.IGNORECASE)

        category = category_match.group(1).lower() if category_match else "sonstiges"
        summary = summary_match.group(1).strip() if summary_match else idea_text[:100]

        # Validate category
        if category not in CATEGORY_FILES:
            logger.warning(f"Invalid category '{category}' received. Using 'sonstiges'.")
            category = "sonstiges"

        return category, summary

    except APIError as e:
        logger.error(f"Anthropic API error: {e}")
        return "sonstiges", idea_text[:100]
    except Exception as e:
        logger.error(f"Error during categorization: {e}")
        return "sonstiges", idea_text[:100]

def save_idea(category: str, idea_text: str, summary: str) -> bool:
    """Save an idea to the appropriate category file."""
    try:
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Create entry
        entry = f"""
## {timestamp}

**Kategorie:** {category.capitalize()}

**Zusammenfassung:** {summary}

**Originaltext:**
{idea_text}

---
"""

        # Append to file
        file_path = CATEGORY_FILES[category]
        with open(file_path, "a", encoding="utf-8") as f:
            f.write(entry)

        logger.info(f"Idea saved to {file_path}")
        return True

    except Exception as e:
        logger.error(f"Error saving idea: {e}")
        return False

def git_commit_and_push(category: str) -> tuple[bool, str]:
    """
    Commit and push changes to Git.
    Returns: (success, message)
    """
    if not git_repo:
        return False, "Git repository not initialized."

    try:
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Stage the specific category file
        file_path = CATEGORY_FILES[category]
        git_repo.index.add([str(file_path)])

        # Check if there are changes to commit
        if not git_repo.index.diff("HEAD"):
            logger.info("No changes to commit.")
            return True, "Keine Änderungen zum committen."

        # Commit
        commit_message = f"Neue Idee: [{category.capitalize()}] - {timestamp}"
        git_repo.index.commit(commit_message)
        logger.info(f"Committed: {commit_message}")

        # Push if remote is configured
        if GIT_REMOTE_URL and "origin" in [remote.name for remote in git_repo.remotes]:
            try:
                origin = git_repo.remote("origin")
                origin.push()
                logger.info("Changes pushed to remote successfully.")
                return True, "Commit und Push erfolgreich!"
            except GitCommandError as e:
                logger.error(f"Failed to push to remote: {e}")
                return True, f"Commit erfolgreich, aber Push fehlgeschlagen: {e}"
        else:
            return True, "Commit erfolgreich (kein Remote konfiguriert)."

    except Exception as e:
        logger.error(f"Git operation failed: {e}")
        return False, f"Git Fehler: {e}"

def count_ideas() -> dict:
    """Count ideas in each category file."""
    counts = {}
    for category, file_path in CATEGORY_FILES.items():
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
                # Count occurrences of ## timestamp pattern
                count = len(re.findall(r'^## \d{4}-\d{2}-\d{2}', content, re.MULTILINE))
                counts[category] = count
        except Exception as e:
            logger.error(f"Error counting ideas in {category}: {e}")
            counts[category] = 0
    return counts

# --- BOT HANDLERS ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Sends a welcome message when the /start command is issued."""
    welcome_message = """
Willkommen beim Grizzly Simgineering Ideen-Bot!

Schick mir einfach deine Ideen und ich werde sie:
- Mit KI kategorisieren (Technik, Marketing, Produkt, Business, Sonstiges)
- Strukturiert speichern
- Automatisch in Git committen

Verfügbare Befehle:
/start - Zeigt diese Nachricht
/stats - Zeigt Statistiken über deine Ideen
"""
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=welcome_message
    )

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show statistics about saved ideas."""
    try:
        counts = count_ideas()
        total = sum(counts.values())

        stats_message = f"Ideenstatistiken:\n\n"
        stats_message += f"Gesamt: {total} Ideen\n\n"

        for category in sorted(counts.keys()):
            count = counts[category]
            emoji = {
                "technik": "💻",
                "marketing": "📣",
                "produkt": "🚀",
                "business": "💼",
                "sonstiges": "📝"
            }.get(category, "📌")

            stats_message += f"{emoji} {category.capitalize()}: {count}\n"

        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=stats_message
        )

    except Exception as e:
        logger.error(f"Error in stats command: {e}")
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=f"Fehler beim Abrufen der Statistiken: {e}"
        )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles any text message that is not a command."""
    idea_text = update.message.text

    try:
        # Send processing message
        processing_msg = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="Analysiere deine Idee..."
        )

        # Categorize with AI
        category, summary = categorize_idea(idea_text)

        # Save idea
        if not save_idea(category, idea_text, summary):
            await context.bot.edit_message_text(
                chat_id=update.effective_chat.id,
                message_id=processing_msg.message_id,
                text="Fehler beim Speichern der Idee."
            )
            return

        # Git commit and push
        git_success, git_message = git_commit_and_push(category)

        # Send confirmation
        emoji = {
            "technik": "💻",
            "marketing": "📣",
            "produkt": "🚀",
            "business": "💼",
            "sonstiges": "📝"
        }.get(category, "📌")

        success_message = f"{emoji} Idee gespeichert!\n\n"
        success_message += f"Kategorie: {category.capitalize()}\n"
        success_message += f"Zusammenfassung: {summary}\n\n"
        success_message += f"Git: {git_message}"

        await context.bot.edit_message_text(
            chat_id=update.effective_chat.id,
            message_id=processing_msg.message_id,
            text=success_message
        )

    except Exception as e:
        logger.error(f"Error handling message: {e}")
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=f"Fehler bei der Verarbeitung: {e}"
        )

def main():
    """Starts the bot."""
    if not TOKEN:
        logger.critical("FATAL: TELEGRAM_TOKEN environment variable not set.")
        return

    # Initialize clients
    anthropic_initialized = init_anthropic_client()
    git_initialized = init_git_repo()

    if not anthropic_initialized:
        logger.warning("Bot will run without AI categorization.")

    if not git_initialized:
        logger.warning("Bot will run without Git integration.")

    # Create ideas directory if it doesn't exist
    IDEAS_DIR.mkdir(exist_ok=True)

    # Create category files if they don't exist
    for category, file_path in CATEGORY_FILES.items():
        if not file_path.exists():
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(f"# {category.capitalize()} Ideen\n\n")
                f.write(f"Hier werden alle {category}-Ideen gesammelt.\n\n---\n")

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
