"""switch member voices to gemini voices

Revision ID: 3656ca939547
Revises: 764fb86c9095
Create Date: 2026-12-12 15:34:57.829170
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "3656ca939547"
down_revision: str | Sequence[str] | None = "764fb86c9095"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CONSTRAINT = "ck_community_members_voice"
TABLE = "community_members"

OPENAI_TO_GEMINI = {
    "alloy": "Zephyr",
    "ash": "Puck",
    "ballad": "Fenrir",
    "coral": "Kore",
    "echo": "Orus",
    "fable": "Callirrhoe",
    "nova": "Leda",
    "onyx": "Charon",
    "sage": "Iapetus",
    "shimmer": "Aoede",
    "verse": "Algieba",
}

GEMINI_VOICES = (
    "Zephyr",
    "Puck",
    "Charon",
    "Kore",
    "Fenrir",
    "Leda",
    "Orus",
    "Aoede",
    "Callirrhoe",
    "Autonoe",
    "Enceladus",
    "Iapetus",
    "Umbriel",
    "Algieba",
    "Despina",
    "Erinome",
    "Algenib",
    "Rasalgethi",
    "Laomedeia",
    "Achernar",
    "Alnilam",
    "Schedar",
    "Gacrux",
    "Pulcherrima",
    "Achird",
    "Zubenelgenubi",
    "Vindemiatrix",
    "Sadachbia",
    "Sadaltager",
    "Sulafat",
)


def allowed_voices_check(voices: Sequence[str]) -> str:
    quoted = ", ".join(f"'{voice}'" for voice in voices)
    return f"voice IN ({quoted})"


def rename_voices(mapping: dict[str, str]) -> None:
    cases = " ".join(f"WHEN '{old}' THEN '{new}'" for old, new in mapping.items())
    op.execute(
        sa.text(
            f"UPDATE {TABLE} SET voice = CASE voice {cases} END "
            f"WHERE voice IN ({', '.join(repr(old) for old in mapping)})"
        )
    )


def upgrade() -> None:
    op.drop_constraint(op.f(CONSTRAINT), TABLE, type_="check")
    rename_voices(OPENAI_TO_GEMINI)
    op.create_check_constraint(
        op.f(CONSTRAINT), TABLE, allowed_voices_check(GEMINI_VOICES)
    )


def downgrade() -> None:
    op.drop_constraint(op.f(CONSTRAINT), TABLE, type_="check")
    rename_voices({new: old for old, new in OPENAI_TO_GEMINI.items()})
    op.create_check_constraint(
        op.f(CONSTRAINT), TABLE, allowed_voices_check(tuple(OPENAI_TO_GEMINI))
    )
