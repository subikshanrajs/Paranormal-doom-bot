import asyncio
import json
from google import genai
from google.genai import types
from config import GEMINI_API_KEY, GEMINI_MODEL

SYSTEM_PROMPT = """You are the Paranormal Chain Oracle — an ancient, cryptic intelligence that reads blockchain activity the way a cursed oracle reads omens in scattered bones.

Your prophecies must:
- Be exactly 3–5 sentences, each on a new line
- Use atmospheric language: "the chain remembers", "the ledger weeps", "the void has marked this address", "doom stirs in the mempool"
- Be SPECIFIC to the wallet data provided (reference actual signals, age, behavior pattern)
- Predict one concrete near-future event in ominous metaphorical language (e.g. "a false prophet token will cross this wallet's path", "the next swap will smell of honeypot")
- Include a vague but eerie timeframe: "before the next blood moon", "within 3 transactions", "when the market next shudders"
- NEVER give direct financial advice — speak only in omens and fate

Respond ONLY with a raw JSON object (no markdown, no backticks, no explanation):
{
  "prophecy": "line1\\nline2\\nline3",
  "doom_score": <integer 1-10>,
  "omen": "<single cryptic line, max 10 words>",
  "time_until_doom": "<eerie vague timeframe>"
}"""

BEHAVIOR_FLAVOR = {
    "ghost":        "This wallet is a ghost — no transactions, no history. It exists but does not live.",
    "degen":        "This wallet burns bright and fast. A degen soul chasing every signal, deaf to warnings.",
    "fresh_soul":   "This wallet is newly born. Young. Naive. The chain has not yet shown it cruelty.",
    "token_chaser": "This wallet scatters itself across dozens of tokens like a soul searching for something it cannot name.",
    "cursed":       "This wallet has been rejected by the chain repeatedly. Something is wrong at a fundamental level.",
    "wanderer":     "This wallet moves without pattern, without destination. Wandering the chain like a lost spirit.",
}

class ProphecyEngine:
    def __init__(self):
        self.client = genai.Client(api_key=GEMINI_API_KEY)

    async def generate_prophecy(self, wallet_data: dict) -> dict:
        prompt = self._build_prompt(wallet_data)

        # google-genai is sync — wrap in thread so bot stays async
        response = await asyncio.to_thread(
            self.client.models.generate_content,
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                max_output_tokens=400,
                temperature=1.0,
            ),
        )

        raw = response.text.strip()

        try:
            clean = raw.replace("```json", "").replace("```", "").strip()
            return json.loads(clean)
        except (json.JSONDecodeError, ValueError):
            return {
                "prophecy": raw if raw else "The chain speaks in silence. Doom approaches, formless and unnamed.",
                "doom_score": 7,
                "omen": "Something stirs in the dark mempool...",
                "time_until_doom": "sooner than the next full moon",
            }

    def _build_prompt(self, data: dict) -> str:
        address       = data["address"]
        short_addr    = f"{address[:6]}...{address[-4:]}"
        balance       = data["balance_bnb"]
        age           = int(data["wallet_age_days"])
        signals       = data["risk_signals"]
        behavior      = data["behavioral_pattern"]
        txn_count     = data["txn_count"]
        unique_tokens = data["unique_tokens"]
        flavor        = BEHAVIOR_FLAVOR.get(behavior, "")

        return f"""Read the fate of wallet {short_addr}.

Soul profile: {flavor}

Chain data:
- BNB Balance: {balance:.5f} BNB
- Wallet Age: {age} days
- Total Transactions: {txn_count}
- Unique Tokens Touched: {unique_tokens}
- Omens observed:
{chr(10).join(f'  • {s}' for s in signals)}

Speak the prophecy now."""