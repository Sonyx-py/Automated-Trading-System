from iqoptionapi.stable_api import IQ_Option
from iqoptionapi.constants import ACTIVES
from .checker_n_notify import query_instruments
import pandas as pd
from .technicals import do_technical, detect_consolidation_and_breakout
from typing import List
from iqoptionapi.constants import CFD
from .financial import get_iq_amount_to_spend
from .notification import send_custom_email
from datetime import datetime, time
import json

TRADED_INST_FILE = 'traded.json'
def get_portfolio(iq:IQ_Option)->list:
    '''
        This is meant to return the open items `active_id` on my portfolio
    '''
    _, data = iq.get_positions('')
    portfolio = []
    for position in data['positions']:
        instrument_str = position['active_id'] # We can easily query the id with the string using active
        portfolio.append(instrument_str)
    return portfolio

def check_to_buy(list_of_candle_data:List[list], ema:float)->bool:
    '''
        This basically helps us to check if we can buy the instrument or not
    '''
    open_data = list_of_candle_data[0]
    close_data= list_of_candle_data[1]
    low_data  = list_of_candle_data[2]
    high_data = list_of_candle_data[3]
    
    if not (len(open_data)==len(close_data)==len(low_data)==len(high_data)):
        return False
    df = pd.DataFrame({
                'Open': open_data,
                'High': high_data,
                'Low': low_data,
                'Close': close_data
    })
    if close_data[-1]>ema and (open_data[-1]<ema or low_data[-1]<ema or close_data[-2]<ema or open_data[-2]<ema or low_data[-2]<ema) and (not detect_consolidation_and_breakout(df)):
        return True
    
    return False

def check_to_sell(list_of_candle_data:List[list], ema:float)->bool:
    '''
        This basically helps us to check if we can sell the instrument or not
    '''
    open_data = list_of_candle_data[0]
    close_data= list_of_candle_data[1]
    low_data  = list_of_candle_data[2]
    high_data = list_of_candle_data[3]
    try:
        df = pd.DataFrame({
                        'Open': open_data,
                        'High': high_data,
                        'Low': low_data,
                        'Close': close_data
            })
    except ValueError:
        return False # cause we don't necessarily know why we are having that error
    

    if close_data[-1]<ema and (open_data[-1]>ema or high_data[-1]>ema or close_data[-2]>ema or open_data[-2]>ema or high_data[-2]>ema) and (not detect_consolidation_and_breakout(df)):
        return True
    
    return False

def _find_active_in_portforlio(iq:IQ_Option,active:str)->bool:
    '''
        Since the apis function for checking the portfolio isnt active, We will have to create ours to check if the trade executed
    '''
    portfolio = get_portfolio(iq) # get current portfolio
    print(f'Current portfolio is {portfolio}\nACTIVES - {ACTIVES[active]}')
    if ACTIVES[active] in portfolio:
        return True
    return False


def purchase(iq:IQ_Option, active:str, direction:str, leverage:int, balance_to_trade:int):
    '''
        This is meant to either buy or sell the underlying instrument

        Args:
            active (str): The iqoption data we need
            direction (str): This is to either 'buy' or 'sell'
            leverage (int): This is the leverage for the coin on iq option
            current_price (float): This is the current price of the instrument we want to trade. This is important for calculating stoploss
            balance_to_trade (int): This is the amount in terms of the instrument we want to trade.

        Example:
            >>> amount_btc = get_amount_to_trade(amount=50, current_price=61_000, leverage=20)
    '''
    # current close
    # since we are buying we subtract to get the stop loss but if we are selling, we add on the current price
    # We dont need this anymore since the backend can compute our percentage automatically -- stop_loss = get_stop_loss_price(amount=balance_to_trade, current_price=current_price, leverage=leverage, direction=direction)
    stop_loss = 40 # 40%
    
    # we want to trade $400 worth of each of the instruments
    
    # This is also not needed as we can use original amounts available, hence balance to trade. amount = get_amount_to_trade(balance_to_trade,current_price,leverage)
    if balance_to_trade>=1:
        _, message = iq.buy_order(active,direction, amount=balance_to_trade, leverage=leverage,stop_lose_kind='pnl', stop_lose_value=str(stop_loss))
        condition = _find_active_in_portforlio(iq, active)
        if condition:
                send_custom_email(
                        "NOTICE!!! You made a trade!", 
                        f"Hey Yaseer,\n\nWe just opened a trade. {direction.capitalize()}ing {balance_to_trade} of {active}. A stop loss price was set to {stop_loss}.\n\nWe would be monitoring the trade on a daily basis to keep you posted"
            )
        else:
            send_custom_email(
                        "NOTICE!!! You werent able to make a trade!", 
                        f"Hey Yaseer,\n\nWe wanted to open a trade for you but your current balance is too low.\n\nHopefully your current trades are performing. {direction.capitalize()}ing {balance_to_trade} of {active}. A stop loss price was set to {stop_loss}.\n\nYou could weigh your options and decide to add more funds to your account or wait for your current trades to perform better or close bad prospects.\n \
                            This was the error message gotten {message}"
            )
    else:
        condition = False
        send_custom_email(
                    "NOTICE!!! You werent able to make a trade!", 
                    f"Hey Yaseer,\n\nWe wanted to open a trade for you but your current balance is too low.\n\nHopefully your current trades are performing. {direction.capitalize()}ing {balance_to_trade} of {active}. A stop loss price was set to {stop_loss}.\n\nYou could weigh your options and decide to add more funds to your account or wait for your current trades to perform better or close bad prospects."
        )
    return condition

def _writer(data:dict, filename:str):
    '''
        This is just an helper function for add_to_traded to reduce redundancy
    '''
    with open(filename, 'w') as f:
        json.dump(data, f)
def add_to_traded(instrument:str):
    '''
        The high leveraged instruments always get traded too frequently we want to limit their trade number to once a day
    '''
    # We have two main consideration
    # 1. If its the first trading time of the day, clear the yesterdays json and start adding
    # 2. If the item already exists then we dont need to add it
    now = datetime.now().time()
    traded_json = TRADED_INST_FILE
    start_time = time(2,30)
    end_time = time(2, 32)
    if start_time <= now <= end_time:
        # the allowed period to reset things
        traded_instr = {'traded':[instrument]}
        _writer(traded_instr,traded_json)
    else:
        # we just add to the list
        with open(traded_json, 'r') as traded:
            traded_data = json.load(traded)

        if instrument not in traded_data['traded']:
            # this wasnt added to the list then we add it
            traded_data['traded'].append(instrument)
            _writer(traded_data, traded_json)

def _conditionality_trades(important_data, ema, iq, active,leverage,balance_to_trade):
    '''
        This function is just to help make find_trades modular
    '''
    if_purchased = False
    if check_to_buy(important_data, ema):
                    # since we are buying we subtract to get the stop loss but if we are selling, we add on the current price
        if_purchased = purchase(iq,active,'buy',leverage,balance_to_trade)

    if (active not in CFD) and check_to_sell(important_data,ema): # to know if its a crypto currency we are looking at
        if_purchased = purchase(iq,active,'sell',leverage,balance_to_trade)
    return if_purchased

def find_trades(iq:IQ_Option, instruments:dict, portfolio:list):
    '''
        This function simply finds instrument to trade based on my conditions
    '''
    for inst in instruments:
        active = instruments[inst]['IQ']['name']
        leverage = instruments[inst]['IQ']['leverage']
        print('looking at active:', active)

        # find the active id using the string name in ACTIVES
        if ACTIVES[active] in portfolio: # Meaning we already have an open position for it or we have opened a position for it today
            continue
        else:
            # meaning there isnt any open position for it
            # lets see if we can open one
            important_data, ema = do_technical(iq, active)
            balance_to_trade = get_iq_amount_to_spend(iq, leverage)
            # We dont need this anymore balance_to_trade = int(str(balance_to_trade).split('.')[0])
            # current_price = important_data[1][-1]
            if_purchased = _conditionality_trades(important_data, ema, iq, active,leverage,balance_to_trade)
            print(f'The condition for buying {active} was {if_purchased}')
