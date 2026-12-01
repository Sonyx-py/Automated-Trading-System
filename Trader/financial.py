from iqoptionapi.stable_api import IQ_Option
import json
import math

def get_amount_to_trade(amount:float, current_price:float, leverage:int) -> float:
    '''
        This is meant to help us calculate the count necessary to trade a token based on the `amount` provided

        Args:
            amount (float): This is the amount of money you actually want to trade
            current_price (float): This is the current price of the token you want to trade
            leverage (int): This is the leverage for the coin on iq option

        Returns:
            float: This is the final value for trading the asset

        Example:
            >>> amount_btc = get_amount_to_trade(amount=50, current_price=61_000, leverage=20)
    '''
    return math.floor(((amount*leverage)/current_price)*100)/100

def get_active_portfolio(data: dict):
    '''
        Helps us get how much in total we invested
    '''
    total = 0
    for position in data['positions']:
        total+=position['invest']
    return total

def get_iq_amount_to_spend(iq:IQ_Option, leverage:int)->float:
    '''
        This gets my balance and returns it to me for trading
    '''
    balance = iq.get_balance()
    with open('positions.json', 'r') as jfile:
        data = json.load(jfile)
    total_invested = get_active_portfolio(data)
    complete_asset_balance = balance # Total everything
    balance -= total_invested
    if leverage<100:
        amount_to_spend = complete_asset_balance*0.011# 4% of my assets
    else:
        amount_to_spend = complete_asset_balance*0.006
    amount_to_spend = math.floor(amount_to_spend*100)/100
    if amount_to_spend>balance and balance>=1: # meaning most of my asset is in the market
        return balance
    elif amount_to_spend<1:
        return 0
    return amount_to_spend


def get_stop_loss_price(amount:float, current_price:float, leverage:int, risk_pct:float=18.00, direction:str='buy')->float:
    """
    Calculate stop loss price based on leverage, amount, and risk percentage.

    Args:
        amount (float): Margin you put in (your actual money).
        current_price (float): Current price of the instrument.
        leverage (int): Leverage multiplier.
        risk_pct (float): Percentage of margin you're willing to lose (e.g. 148.1 for 148.1%).
        direction (str): "buy" or "sell".

    Returns:
        float: Stop loss price.
    """
    units = (amount * leverage) / current_price
    loss_amount = amount * (risk_pct / 100)
    price_change = loss_amount / units

    if direction == "buy":
        return round(current_price - price_change, 5)
    else:  # short
        return round(current_price + price_change, 5)



