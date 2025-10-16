from typing import List, Dict
import pandas as pd
import numpy as np


def compute_metrics(trades: List[Dict], initial_equity: float, final_equity: float) -> Dict:
	pnl = final_equity - initial_equity
	ret = pnl / initial_equity
	wins = 0
	losses = 0
	for i in range(1, len(trades), 2):
		entry = trades[i - 1]
		exit_ = trades[i]
		wins += 1 if exit_['price'] > entry['price'] else 0
		losses += 0 if exit_['price'] > entry['price'] else 1
	win_rate = wins / max(wins + losses, 1)
	return {
		'pnl': pnl,
		'return': ret,
		'win_rate': win_rate,
	}
