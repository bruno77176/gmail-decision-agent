from __future__ import annotations

from .memory import MemoryStore


def seed() -> None:
    store = MemoryStore("data/memory.sqlite")

    # 1) staffing = P0 action
    store.add_rule(
        rule_type="sender",
        pattern="staffing@example.com",
        category="action",
        priority="P0",
        note="Les demandes staffing sont toujours prioritaires et requièrent réponse rapide.",
    )

    # 2) westwing newsletters = ignore
    store.add_rule(
        rule_type="domain",
        pattern="westwing.com",
        category="ignore",
        priority="P2",
        note="Newsletters Westwing: ignorer (sauf demande explicite).",
    )

    print("✅ Seed terminé (2 règles ajoutées).")


if __name__ == "__main__":
    seed()
