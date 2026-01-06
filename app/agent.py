from __future__ import annotations

from typing import List

from .models import EmailCategory, Priority, TriageItem, EmailMessage


class GmailDecisionAgentV1:
    """
    V1: deterministic triage using simple heuristics.
    In V2 we'll replace heuristics with an LLM planner + executor.
    """

    IMPORTANT_SENDERS = {
        "staffing@example.com": Priority.P0,
    }

    KEYWORDS_P0 = ("failed", "urgent", "asap", "confirmer", "confirm", "erreur", "incident")
    KEYWORDS_ACTION = ("peux-tu", "merci de", "valider", "confirmer", "need", "besoin", "action")

    NEWSLETTER_HINTS = ("newsletter", "promo", "promotions", "offres", "noreply", "no-reply")

    def triage(self, messages: List[EmailMessage]) -> List[TriageItem]:
        items: List[TriageItem] = []
        for m in messages:
            items.append(self._triage_one(m))

        # Sort by priority, then recency could be added later
        prio_rank = {Priority.P0: 0, Priority.P1: 1, Priority.P2: 2}
        items.sort(key=lambda x: prio_rank[x.priority])
        return items

    def _triage_one(self, m: EmailMessage) -> TriageItem:
        text = f"{m.subject}\n{m.snippet}\n{m.body}".lower()

        # Ignore newsletters / promos
        if any(h in m.from_email.lower() for h in ("newsletter", "noreply", "no-reply")) or any(
            h in text for h in self.NEWSLETTER_HINTS
        ):
            return TriageItem(
                email_id=m.id,
                category=EmailCategory.IGNORE,
                priority=Priority.P2,
                reason="Ressemble à une newsletter/promo automatique.",
                suggested_next_action="Ignorer ou se désabonner si répétitif.",
            )

        # Important sender overrides
        if m.from_email in self.IMPORTANT_SENDERS:
            prio = self.IMPORTANT_SENDERS[m.from_email]
            return TriageItem(
                email_id=m.id,
                category=EmailCategory.ACTION,
                priority=prio,
                reason="Expéditeur marqué important (workflow pro).",
                suggested_next_action="Répondre aujourd’hui et proposer un créneau si nécessaire.",
                draft_reply=self._draft_reply(m),
            )

        # Pipeline / system failures
        if "pipeline failed" in text or "deploy failed" in text or "permission denied" in text:
            return TriageItem(
                email_id=m.id,
                category=EmailCategory.ACTION,
                priority=Priority.P0,
                reason="Alerte technique (échec pipeline/déploiement).",
                suggested_next_action="Vérifier logs CI/CD, permissions, puis relancer.",
                draft_reply=None,
            )

        # Keyword-based urgency/action detection
        if any(k in text for k in self.KEYWORDS_P0):
            return TriageItem(
                email_id=m.id,
                category=EmailCategory.ACTION,
                priority=Priority.P0,
                reason="Contient un signal d’urgence / action requise.",
                suggested_next_action="Traiter en priorité et répondre.",
                draft_reply=self._draft_reply(m),
            )

        if any(k in text for k in self.KEYWORDS_ACTION):
            return TriageItem(
                email_id=m.id,
                category=EmailCategory.ACTION,
                priority=Priority.P1,
                reason="Demande explicite ou implicite d’action.",
                suggested_next_action="Répondre / faire l’action, idéalement aujourd’hui.",
                draft_reply=self._draft_reply(m),
            )

        return TriageItem(
            email_id=m.id,
            category=EmailCategory.INFO,
            priority=Priority.P2,
            reason="Information sans action claire détectée.",
            suggested_next_action="Lire plus tard, archiver si non utile.",
        )

    def _draft_reply(self, m: EmailMessage) -> str:
        # Simple template; V2 will generate via LLM and tone/style memory
        return (
            f"Bonjour {m.from_name},\n\n"
            "Bien reçu, merci. Je regarde et je reviens vers toi rapidement.\n\n"
            "Bonne journée,\nBruno"
        )
