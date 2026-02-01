import os
import subprocess
import textwrap
from pathlib import Path

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

# Load environment
load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ALLOWED_IDS = {int(x) for x in os.getenv("TELEGRAM_ALLOWED_IDS").split(",")}

# --- Handlers ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ALLOWED_IDS:
        return
    await update.message.reply_text("Clawdbot skeleton is alive")

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ALLOWED_IDS:
        return

    cmd = [
        "python3",
        "/home/ash/projects/orchestrator/runner/orchestrator.py",
        "--read-only"
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30
        )

        output = result.stdout.strip() if result.returncode == 0 else result.stderr.strip()
        if not output:
            output = "No output from orchestrator."

        output = textwrap.shorten(
            output,
            width=3500,
            placeholder="\n…(truncated)…"
        )

        await update.message.reply_text(output)

    except subprocess.TimeoutExpired:
        await update.message.reply_text("Status check timed out.")
    except Exception as e:
        await update.message.reply_text(f"Status error: {e}")

STOP_FILE = Path("/home/ash/projects/orchestrator/.STOP")

async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ALLOWED_IDS:
        return

    try:
        STOP_FILE.touch(exist_ok=True)
        await update.message.reply_text(
            "🛑 STOP engaged.\nAll executions halted until cleared."
        )
    except Exception as e:
        await update.message.reply_text(f"Failed to engage STOP: {e}")

APPROVE_FILE = Path("/home/ash/projects/orchestrator/.APPROVE")

async def approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ALLOWED_IDS:
        return

    if STOP_FILE.exists():
        await update.message.reply_text(
            "❌ Cannot approve while STOP is active.\nClear STOP first."
        )
        return

    try:
        APPROVE_FILE.touch(exist_ok=True)
        await update.message.reply_text(
            "✅ Approval granted.\nNext eligible step may proceed."
        )
    except Exception as e:
        await update.message.reply_text(f"Approval failed: {e}")

async def clear_stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ALLOWED_IDS:
        return
    try:
        STOP_FILE.unlink(missing_ok=True)
        await update.message.reply_text(
            "🟢 STOP cleared. System remains idle until approval."
        )
    except Exception as e:
        await update.message.reply_text(f"Failed to clear STOP: {e}")


# --- App setup ---

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("status", status))
app.add_handler(CommandHandler("stop",stop))
app.add_handler(CommandHandler("approve",approve))
app.add_handler(CommandHandler("clear_stop",clear_stop))

app.run_polling()
