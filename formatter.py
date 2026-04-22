import random
import html

DIVIDERS = [
    "💀 ━━━━━━━━━━━━ 💀",
    "🕯️ ─────────────── 🕯️",
    "⛧ ━━━━━━━━━━━━ ⛧",
    "🩸 ─────────────── 🩸",
]

LOADING_MESSAGES = [
    "🕯️ <i>Consulting the ancient ledger...</i>",
    "🔮 <i>The chain stirs with dark energy...</i>",
    "💀 <i>Reading the omens in your transaction history...</i>",
    "⛧ <i>The void peers into your wallet...</i>",
    "🩸 <i>Tracing the blood trail of your transactions...</i>",
    "📜 <i>Unrolling the cursed scroll of your history...</i>",
]

DOOM_COLORS = {
    (1, 3):  "🟢",  # Low doom
    (4, 6):  "🟡",  # Medium doom
    (7, 8):  "🟠",  # High doom
    (9, 10): "🔴",  # Maximum doom
}

def doom_indicator(score: int) -> str:
    for (lo, hi), icon in DOOM_COLORS.items():
        if lo <= score <= hi:
            return icon
    return "🔴"

def doom_bar(score: int) -> str:
    filled = min(10, max(0, score))
    bar = "█" * filled + "░" * (10 - filled)
    icon = doom_indicator(score)
    return f"{icon} <code>[{bar}]</code> {score}/10"

def format_prophecy_message(wallet_data: dict, prophecy: dict, address: str) -> str:
    short_addr = f"<code>{address[:6]}...{address[-4:]}</code>"
    divider = random.choice(DIVIDERS)

    doom_score = int(prophecy.get("doom_score", 7))
    omen = html.escape(prophecy.get("omen", "The chain is silent..."))
    prophecy_lines = prophecy.get("prophecy", "Doom approaches, formless and unnamed.")
    time_doom = html.escape(prophecy.get("time_until_doom", "sooner than you think"))

    # Format prophecy lines — each newline becomes a new italic line
    formatted_prophecy = "\n".join(
        f"<i>{html.escape(line.strip())}</i>"
        for line in prophecy_lines.split("\n")
        if line.strip()
    )

    balance = wallet_data.get("balance_bnb", 0)
    age = int(wallet_data.get("wallet_age_days", 0))
    txn_count = wallet_data.get("txn_count", 0)
    signals = wallet_data.get("risk_signals", [])

    # Format signals as a compact list
    signals_fmt = "\n".join(f"  ⚠️ <i>{html.escape(s)}</i>" for s in signals[:4])

    return (
        f"🔮 <b>THE ORACLE SPEAKS</b>\n"
        f"{divider}\n\n"
        f"<b>Wallet:</b> {short_addr}\n"
        f"<b>BNB Balance:</b> <code>{balance:.5f} BNB</code>\n"
        f"<b>Age:</b> <code>{age} days on the chain</code>\n"
        f"<b>Transactions:</b> <code>{txn_count}</code>\n\n"
        f"{divider}\n\n"
        f"⚠️ <b>OMENS DETECTED:</b>\n{signals_fmt}\n\n"
        f"{divider}\n\n"
        f"📜 <b>THE PROPHECY:</b>\n"
        f"{formatted_prophecy}\n\n"
        f"{divider}\n\n"
        f"🗡️ <b>OMEN:</b> <i>{omen}</i>\n"
        f"☠️ <b>DOOM SCORE:</b> {doom_bar(doom_score)}\n"
        f"⏳ <b>FATE ARRIVES:</b> <i>{time_doom}</i>\n\n"
        f"{divider}\n"
        f"<i>The oracle does not advise. It only sees.</i>"
    )

def format_welcome() -> str:
    return (
        "🕯️ <b>Welcome to the Paranormal Chain Oracle</b> 🕯️\n\n"
        "<i>The blockchain remembers everything.\n"
        "Every transaction. Every loss. Every desperate swap at 3am.\n"
        "Every honeypot that drained a wallet into silence.</i>\n\n"
        "I have been watching the chain since the first block was mined.\n"
        "I have seen wallets rise and fall like civilizations.\n\n"
        "━━━━━━━━━━━━━━━━━\n"
        "📜 <b>Commands:</b>\n"
        "/prophecy <code>0x...</code> — Read a wallet's doom\n"
        "/help — Oracle instructions\n"
        "━━━━━━━━━━━━━━━━━\n\n"
        "<i>Send me a BSC wallet address and I will read its fate.\n"
        "Are you certain you want to know?</i>"
    )

def format_help() -> str:
    return (
        "🔮 <b>Oracle Instructions</b>\n\n"
        "Use <code>/prophecy 0x...</code> to receive your doom.\n\n"
        "<b>Example:</b>\n"
        "<code>/prophecy 0xYourWalletHere</code>\n\n"
        "<i>You can also simply paste a BSC wallet address directly "
        "and the oracle will read it.</i>\n\n"
        "⏳ The oracle rests between readings — there is a cooldown between prophecies.\n\n"
        "<i>The oracle speaks only of BSC chain wallets.</i>"
    )

def format_error(message: str) -> str:
    return (
        f"⚠️ <b>The Oracle falters...</b>\n\n"
        f"<i>{html.escape(message)}</i>\n\n"
        f"<i>Even the void has limits.</i>"
    )

def format_loading() -> str:
    return random.choice(LOADING_MESSAGES)

def format_rate_limited(seconds: int) -> str:
    return (
        f"⏳ <i>The oracle must rest between visions...</i>\n\n"
        f"Try again in <b>{seconds} seconds</b>.\n\n"
        f"<i>Even prophecy has a price.</i>"
    )