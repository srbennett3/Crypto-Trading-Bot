import os
import time
import streamlit as st
import requests

DEFAULT_API_URL = os.environ.get('API_URL', 'http://localhost:8000')

st.set_page_config(page_title='Crypto Trading Bot', layout='wide')

st.title('Crypto Trading Bot')

# Sidebar configuration
with st.sidebar:
	st.header('Run Configuration')
	api_url = st.text_input('API URL', value=DEFAULT_API_URL)
	mode = st.selectbox('Mode', ['paper', 'live'])
	symbols = st.text_input('Symbols (CSV)', value='DOGE/USD:kraken')
	timeframe = st.selectbox('Timeframe', ['1m', '5m', '15m', '1h', '4h', '1d'])
	strategy = st.selectbox('Strategy', ['rsi_mean_reversion', 'ema_crossover', 'breakout', 'bar_flip'])
	starting_equity = st.number_input('Starting Funds (USD)', min_value=100.0, step=100.0, value=10000.0)
	start_clicked = st.button('Start Strategy')
	auto_refresh = st.checkbox('Auto-refresh panels', value=True)
	refresh_interval = st.slider('Refresh interval (sec)', 1, 60, 5)

# Handle start action
if start_clicked:
	payload = {
		'mode': mode,
		'symbols': [s.strip() for s in symbols.split(',') if s.strip()],
		'timeframe': timeframe,
		'strategy': strategy,
		'starting_equity': float(starting_equity),
	}
	try:
		resp = requests.post(f'{api_url}/run', json=payload, timeout=30)
		resp.raise_for_status()
		st.session_state['last_run'] = resp.json()
		# Clear panels
		st.session_state['fills'] = []
		st.session_state['decisions'] = []
		st.toast('Strategy start request sent', icon='✅')
	except Exception as e:
		st.session_state['last_run'] = {'error': str(e)}
		st.toast('Failed to start strategy', icon='❌')

# Funds controls
st.subheader('Funds')
funds_col1, funds_col2 = st.columns([1, 3])
with funds_col1:
	add_amount = st.number_input('Add Funds (USD)', min_value=0.0, step=100.0, value=0.0)
	if st.button('Add Funds') and add_amount > 0:
		try:
			resp = requests.post(f'{api_url}/add_funds', json={'amount': float(add_amount)}, timeout=10)
			resp.raise_for_status()
			st.toast('Funds added', icon='💵')
		except Exception as e:
			st.error(f'Failed to add funds: {e}')

# Health and portfolio/prices/fills/decisions
col1, col2 = st.columns(2)
with col1:
	st.subheader('API Health')
	try:
		h = requests.get(f'{api_url}/health', timeout=5).json()
		st.success(h)
	except Exception as e:
		st.error(f'API not reachable at {api_url}: {e}')

	st.subheader('Portfolio')
	try:
		p = requests.get(f'{api_url}/portfolio', timeout=5).json()
		st.metric('Total Funds (Equity)', f"${p.get('equity', 0):,.2f}")
		st.metric('Cash', f"${p.get('cash', 0):,.2f}")
		st.metric('Invested', f"${p.get('invested', 0):,.2f}")
		st.metric('Profit', f"${p.get('profit', 0):,.2f}")
	except Exception as e:
		st.error(f'Error loading portfolio: {e}')

	st.subheader('Live Prices (USD)')
	try:
		prices = requests.get(f'{api_url}/prices', timeout=5).json()
		if isinstance(prices, dict) and prices:
			rows = [{'symbol': k, 'price_usd': v} for k, v in prices.items()]
			st.table(rows)
		else:
			st.info('Waiting for prices... start a run first.')
	except Exception as e:
		st.error(f'Error loading prices: {e}')

with col2:
	st.subheader('Recent Fills')
	try:
		fills = requests.get(f'{api_url}/fills?limit=100', timeout=5).json()
		st.session_state['fills'] = fills
		st.dataframe(fills, height=200)
	except Exception as e:
		st.error(f'Error loading fills: {e}')

	st.subheader('Live Decisions (last 5)')
	try:
		decisions = requests.get(f'{api_url}/decisions?limit=5', timeout=5).json()
		st.session_state['decisions'] = decisions
		st.table(decisions)
	except Exception as e:
		st.error(f'Error loading decisions: {e}')

# Auto-refresh
if auto_refresh:
	import time as _t
	_t.sleep(refresh_interval)
	st.rerun()
