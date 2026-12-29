#!/usr/bin/env python3
"""Visual styling metadata for the mnemonic pictures.

Every mnemonic emoji is placed in a soft, category-specific colour badge so that
related vocabulary shares a visual colour cue (e.g. food = warm amber, nature = green,
people = sky blue). ``emoji_category`` also supplies a short Chinese cue word from the
CLDR annotations (``scripts/visual_cues.json``), shown in the picture tooltip and on
the back of flash cards to strengthen the word -> picture -> meaning link.

The data is embedded into ``window.CET4_VISUAL_INFO`` during the build; the web page
needs no network access to render badges or cues.
"""
from __future__ import annotations

import json
from pathlib import Path

# Ordered from most specific to most general; the first group containing an emoji wins.
_GROUPS: list[tuple[str, str]] = [
    ("animal", """
🐂 🐄 🐅 🐉 🐊 🐍 🐎 🐐 🐑 🐒 🐔 🐕 🐘 🐚 🐛 🐜 🐝 🐟 🐢 🐣 🐦 🐪 🐬 🐭 🐮 🐯 🐰 🐱 🐳 🐴 🐶 🐷 🐸 🐺 🐻 🐼 🐾
🦀 🦁 🦃 🦅 🦆 🦇 🦉 🦊 🦋 🦌 🦐 🦒 🦓 🦘 🦭 🦮 🕊 🦠
"""),
    ("food", """
🌭 🌰 🍅 🍆 🍇 🍈 🍋 🍌 🍎 🍐 🍓 🍔 🍕 🍖 🍚 🍜 🍞 🍦 🍪 🍫 🍬 🍯 🍰 🍱 🍲 🍳 🍴 🍵 🍷 🍺 ☕ 🍽
🥂 🥃 🥄 🥒 🥔 🥕 🥗 🥚 🥛 🥜 🥣 🥤 🥩 🥫 🥬 🧀 🧂 🧅 🧈 🧊 🫗 🫘 🍼 🍼 🥛
"""),
    ("person", """
👤 👥 👦 👧 👨 👩 👶 👴 👵 👱 👷 👸 👮 👯 👰 👪 👫 👑
👨‍🎓 👨‍👩‍👧 👩‍🏫 🧑 🧒 🧓 🧔 🧙 🕴 🕵 💂 🦹 🤴 🤵 🤰 🧑‍⚕️ 🧑‍⚖️ 🧑‍✈️ 🧑‍🌾 🧑‍🍳 🧑‍🎓 🧑‍🎨 🧑‍🏫 🧑‍🏭 🧑‍💻 🧑‍💼 🧑‍🔬 🧑‍🚀 🧑‍🤝‍🧑 🧍
"""),
    ("body", """
👀 👁 👂 👃 👄 👅 👆 👇 👉 👋 ✍ 👣 🦴 🦵 🦶 🦷 🦻 🧠 🫀 🫁 🩸 🩹 🩺 💉 💊 🏥 ♿ 💪
"""),
    ("mood", """
😀 😁 😂 😄 😅 😇 😈 😊 😋 😌 😍 😐 😒 😓 😔 😕 😖 😞 😟 😠 😡 😢 😣 😤 😨 😩 😬 😭 😮 😰 😱 😲 😳 😴 😵 🙂
🙅 🙇 🙈 🙋 🤏 🤒 🤔 🤕 🤗 🤝 🤡 🤢 🤤 🤥 🤧 🤨 🤩 🤪 🤫 🤬 🤲 🤷 🤸 💔 ❤ 💚 💞 💭 🥰 🥱 🥵 🥶
☝ ✊ ✋ 🖐 👊 👌 👍 👎 👏 💃 🕺 🫶
"""),
    ("travel", """
✈ 🚀 🚁 🚆 🚇 🚉 🚌 🚐 🚑 🚔 🚕 🚗 🚙 🚚 🚜 🚢 🚤 🚦 🚧 🚨 🚩 🚲 🚶 🚸 🛂 🛣 🛤 🛫 🛬 🛰 ⛵ ⚓
🗺 🧭 📍 🏁 🏳 🏴‍☠️ 🛞 🛟 🧳 🦯
"""),
    ("tech", """
⚙ 🔧 🔨 🔩 🛠 ⛏ 🧲 🔗 🖥 💻 ⌨ 🖱 🖨 💾 💿 📱 ☎ 📞 📡 🔌 🔋 🔦 🔬 🔭 🧪 🧫 🧬 ⚛ 🔢 📐 📏 🧮
🧰 🛢 🏭 ♻ 🔫 🗡 🪓 🪚 🪝 🪡 🪢 🪣 🪤 🧱 🧵 🧶 🕯 🗄 🗂 📁 📎 📋 📑 📓 📔 📖 📚 📜 📝 ✏
🖊 🖋 🖌 🔍 🔎 🔔 🔘 🕐 🕑 🕒 🕛 ⏰ ⏱ ⏳ ⌛ ⏸ ⏹ ⏭ ⏮ ⏩ ▶ 〰 ℹ 🔤 📠 📼 🗑 🪒 🪟 🪞 🪑
"""),
    ("money", """
💰 💳 💵 💸 💹 📈 📉 📊 💼 🏦 🪙 💎 🎁 🏷 📦 📤 📥 💌 ✉ 📧 📨 📩 📮 📰 📢 📣 🧾 🛒 💴 💶 💷
"""),
    ("law", """
⚖ 🏛 🗳 🛡 ⛔ 🚫 🔒 🔓 🔑 ⛓ 🛑 📜 🏅 🎖 🎗 🪧 🛐 ⛪ ⚔ ⚰ ⚠ 🔐 🚪
"""),
    ("art", """
🎨 🎭 🎬 📷 📺 📻 🎛 🎞 🎤 🎙 🎵 🎶 🎸 🎹 🎻 🎼 🎲 🎯 🎮 🎊 🎉 🎈 🎂 🎄 🎋 🎠 🎢 🎣 🎩 🎪 🎫
🏆 🥇 🥈 🥉 ⚽ ⚾ 🏀 🏐 🎾 🏹 ⛷ ⛸ 🏊 🏋 🏟 🏁 🧸 🪁 🃏 🎓 🎒 🖼
📅 📆 🗓 ⏱ ⏳ ⏭ ⏮ ⏩ ⏸ ⏹ ▶ 🕰 🕐 🕑 🕒 🕛 🔟 0️⃣ 1️⃣ 2️⃣ 3️⃣ 4️⃣ 5️⃣ 6️⃣ 7️⃣ 8️⃣ 9️⃣
"""),
    ("home", """
🏠 🏡 🏘 🏚 🏢 🏗 🏙 🏰 🏫 🏨 🏪 🏥 🏮 🗼 🛋 🛏 🛁 🚿 🚰 🚽 🧹 🧺 🧼 🧽 🧴 🧻 🛎 🛖 🕳
👔 👕 👖 👗 👛 👞 🥾 🧢 🧣 🧤 🧥 🧦 🩱 🩲 🩳 🩴 👓 💍 💒 🪞 🪟 🪑
"""),
    ("action", """
↔ ↩ ➡ ⬅ ⬆ ⬇ ⏩ 🔀 🔁 🔄 ✂ ➕ ➖ ➗ 🟰 ⚡ 💥 👆 👇 👉 ✍ ✏ 💪 🤝 🙏 🤲 🏃 🚶 🧘 💆 💇 🩰 🤿
"""),
    ("nature", """
☀ ☁ ☂ ❄ ⛰ 🏔 🏜 🏝 🏞 🌊 🌋 🌌 🌍 🌏 🌐 🌑 🌗 🌙 🌞 🌡 🌤 🌦 🌧 🌪 🌫 🌬 🌈 🌱 🌲 🌳 🌴 🌵
🌷 🌸 🌹 🌺 🌽 🌾 🌿 🍀 🍂 🍃 🍄 🪨 🪵 🪶 🏕 🪐 🗿 🌅 🌆 🌇 🌃 ⛲ 💧 💦 🚿 🕊 🥀
"""),
    ("symbol", """
✅ ❌ ☑ ✖ ❓ ❗ 💡 🧩 🔤 ℹ ⭕ ⚪ ⚫ 🔴 🔵 🟠 🟡 🟢 🟣 🟤 🟫 🔹 🔼 🔽 🔙 🔚 🔝 🆕 🈵 🅿
💯 🌀 ♻ ✨ ⭐ 🌟 🔮 🟰
"""),
]

CATEGORY_COLORS: dict[str, tuple[str, str, str]] = {
    # category: (background start, background end, border)
    "nature": ("#e6f7ec", "#c6ebd4", "#a9dcbf"),
    "animal": ("#eaf6e1", "#d1ebbc", "#b7dd9b"),
    "food": ("#fff0e2", "#ffd9b8", "#f7c496"),
    "person": ("#e8f1ff", "#c9ddff", "#acc9f5"),
    "mood": ("#ffeaf1", "#ffd0e0", "#f5b3cb"),
    "body": ("#ffece8", "#ffd2c8", "#f2b5a8"),
    "travel": ("#e3f6ff", "#bfe9fb", "#9ed8f2"),
    "tech": ("#ebeaff", "#d5d2ff", "#bdb8f7"),
    "money": ("#fff6dc", "#ffe8aa", "#f4d785"),
    "law": ("#edf0f5", "#d7dee9", "#bcc7d8"),
    "art": ("#f6eaff", "#e6d2ff", "#d3b8f5"),
    "home": ("#f7ece4", "#ead5c5", "#dbbda8"),
    "action": ("#e4faf4", "#c3f0e4", "#a2e0d0"),
    "symbol": ("#f1f3f7", "#e0e5ee", "#cbd3e0"),
}

_EMOJI_CATEGORY: dict[str, str] = {}
for _cat, _group in _GROUPS:
    for _em in _group.split():
        _EMOJI_CATEGORY.setdefault(_em, _cat)


def emoji_category(emoji: str) -> str:
    """Return one of CATEGORY_COLORS for the given emoji."""
    if emoji in _EMOJI_CATEGORY:
        return _EMOJI_CATEGORY[emoji]
    cp = ord(emoji[0])
    if 0x1F300 <= cp <= 0x1F3FF or 0x1F900 <= cp <= 0x1F9FF:
        return "nature"
    if 0x1F400 <= cp <= 0x1F4FF:
        return "food"
    if 0x1F600 <= cp <= 0x1F63F:
        return "mood"
    if 0x1F680 <= cp <= 0x1F6FF:
        return "travel"
    return "symbol"


_CUES: dict[str, str] | None = None


def cues() -> dict[str, str]:
    """CLDR Chinese names keyed by Twemoji code-point key (e.g. '1f34e' -> '红苹果')."""
    global _CUES
    if _CUES is None:
        path = Path(__file__).resolve().parent / "visual_cues.json"
        _CUES = json.loads(path.read_text(encoding="utf-8"))
        for _k, _v in (("1f468-200d-1f469-200d-1f467", "家庭"), ("1f51f", "十")):
            if not _CUES.get(_k):
                _CUES[_k] = _v
        _CUES = {k: v.replace("按钮", "").strip() for k, v in _CUES.items()}
    return _CUES


def emoji_key(emoji: str) -> str:
    return "-".join(f"{ord(ch):x}" for ch in emoji if ord(ch) != 0xFE0F)
