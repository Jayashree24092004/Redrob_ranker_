"""
Stage 8 — Explanation Generator. No LLM (matches compute constraints and the
spec's explicit penalty for hallucinated/templated reasoning). Every field
below is pulled only from data actually present on the candidate, so the
reasoning can't mention a skill or number the candidate doesn't have.

Format: compact, semicolon-delimited, matching the structural style of the
official sample_submission.csv reference — BUT with real, risk-aware scoring
underneath, not the keyword-stuffing-friendly pattern that sample
demonstrates (see README for why sample_submission.csv's own rankings should
NOT be replicated). The "N AI core skills" figure is deliberately counted
from the candidate's structured skills[] list (ai_core_skill_count), not from
free-text mentions, specifically so it can't be inflated by prose alone —
and a caution suffix is appended whenever risk flags exist, so a high skill
count on a mismatched profile still reads as a red flag rather than a win.
"""
from .features import ai_core_skill_count
from .jd_blueprint import TIER1_INDIAN_LOCATIONS


def generate_reasoning(cand, text_lower, features, risk_flags, honeypot_excluded=False):
    if honeypot_excluded:
        return "EXCLUDED: " + " ".join(risk_flags)

    p = cand["profile"]
    sig = cand.get("redrob_signals", {})

    yoe = p.get("years_of_experience") or 0
    title = p.get("current_title", "Unknown title")
    n_ai_skills, matched_names = ai_core_skill_count(cand)
    resp_rate = sig.get("recruiter_response_rate")
    resp_rate_str = f"{resp_rate:.2f}" if resp_rate is not None else "n/a"

    parts = [
        f"{title} with {yoe:.1f} yrs",
        f"{n_ai_skills} AI core skills",
        f"response rate {resp_rate_str}",
    ]

    notice = sig.get("notice_period_days")
    if notice is not None:
        parts.append(f"notice {notice}d")

    loc = (p.get("location") or "")
    if any(c in loc.lower() for c in TIER1_INDIAN_LOCATIONS):
        parts.append("preferred city")
    elif sig.get("willing_to_relocate"):
        parts.append("open to relocate")
    elif (sig.get("preferred_work_mode") or "").lower() == "remote":
        parts.append("remote-only pref")

    reasoning = "; ".join(parts) + "."

    if risk_flags:
        # Keep it to the single most decision-relevant flag so the line
        # stays scannable — full detail is in the risk_score/risk_flags
        # data, this text is a summary, not the full audit trail.
        reasoning += " Caution: " + risk_flags[0] + "."
    elif n_ai_skills >= 5 and features["skills"] < 0.25:
        # Explicit tripwire: lots of AI-labeled skills but low real fit
        # score usually means the trust multiplier discounted them (short
        # duration / no endorsements) — worth flagging even without a
        # separate risk-detection hit, since this is the exact pattern
        # sample_submission.csv's bad ranking failed to catch.
        reasoning += " Caution: many AI-labeled skills but low endorsement/duration trust."

    return reasoning
