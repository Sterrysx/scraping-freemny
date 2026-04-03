from __future__ import annotations


def estimate_margin(reference_price: float, buy_price: float, sell_fee_pct: float) -> dict:
	"""Compute a simple margin snapshot for placeholder analysis."""
	fee = buy_price * sell_fee_pct
	margin_eur = reference_price - buy_price - fee
	margin_pct = (margin_eur / reference_price * 100.0) if reference_price else 0.0
	return {
		"reference_price": reference_price,
		"buy_price": buy_price,
		"fee": fee,
		"margin_eur": margin_eur,
		"margin_pct": margin_pct,
	}


def rank_opportunities(rows: list[dict]) -> list[dict]:
	"""Sort rows descending by margin_eur if present."""
	return sorted(rows, key=lambda row: row.get("margin_eur", 0.0), reverse=True)
