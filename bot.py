import asyncio
import logging
import re

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)
from telegram.constants import ParseMode

from config import TELEGRAM_TOKEN, RATE_LIMIT_SECONDS, validate_config
from chain_scanner import ChainScanner
from prophecy_engine import ProphecyEngine
from formatter import (
    format_prophecy_message,
    format_welcome,
    format_help,
    format_error,
    format_loading,
    format_rate_limited,
)
from rate_limiter import RateLimiter

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# BSC address regex (EVM-compatible)
BSC_ADDRESS_RE = re.compile(r"^0x[a-fA-F0-9]{40}$")

# Singletons (initialised after config validation)
scanner: ChainScanner
engine: ProphecyEngine
limiter: RateLimiter


# ─── Handlers ────────────────────────────────────────────────────────────────

async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(format_welcome(), parse_mode=ParseMode.HTML)


async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(format_help(), parse_mode=ParseMode.HTML)


async def _run_prophecy(update: Update, address: str):
    """Core prophecy logic, shared by /prophecy command and bare-address messages."""
    user_id = update.effective_user.id

    # Rate limit
    if not limiter.can_use(user_id):
        secs = limiter.seconds_remaining(user_id)
        await update.message.reply_text(
            format_rate_limited(secs), parse_mode=ParseMode.HTML
        )
        return

    # Validate address format
    if not BSC_ADDRESS_RE.match(address):
        await update.message.reply_text(
            format_error(
                "That is not a valid BSC wallet address.\n"
                "The void rejects malformed offerings.\n\n"
                "Provide a 42-character hex address starting with 0x."
            ),
            parse_mode=ParseMode.HTML,
        )
        return

    # Immediately record use (prevents spam while awaiting)
    limiter.record_use(user_id)

    loading = await update.message.reply_text(
        format_loading(), parse_mode=ParseMode.HTML
    )

    try:
        wallet_data = await scanner.get_wallet_data(address)
        prophecy_data = await engine.generate_prophecy(wallet_data)
        response = format_prophecy_message(wallet_data, prophecy_data, address)
        await loading.edit_text(response, parse_mode=ParseMode.HTML)

    except Exception as exc:
        logger.exception("Prophecy generation failed for %s", address)
        await loading.edit_text(
            format_error(
                "The chain is silent. An unknown force disrupted the reading.\n"
                "Try again when the mempool clears."
            ),
            parse_mode=ParseMode.HTML,
        )


async def cmd_prophecy(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text(
            format_error(
                "You must provide a BSC wallet address.\n\n"
                "Usage: /prophecy 0x..."
            ),
            parse_mode=ParseMode.HTML,
        )
        return
    await _run_prophecy(update, ctx.args[0].strip())


async def handle_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if BSC_ADDRESS_RE.match(text):
        await _run_prophecy(update, text)
    else:
        await update.message.reply_text(
            "🔮 <i>The oracle waits for a BSC wallet address...</i>\n\n"
            "Use <code>/prophecy 0x...</code> or paste an address directly.",
            parse_mode=ParseMode.HTML,
        )


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    global scanner, engine, limiter

    validate_config()

    from config import BSCSCAN_API_KEY
    scanner = ChainScanner(BSCSCAN_API_KEY)
    engine = ProphecyEngine()
    limiter = RateLimiter(RATE_LIMIT_SECONDS)

    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("prophecy", cmd_prophecy))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    logger.info("🔮 Paranormal Chain Oracle is awakening...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()