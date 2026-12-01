import os
import time
import json
import datetime
import schedule
from iqoptionapi.stable_api import IQ_Option
from Trader.checker_n_notify import get_positions_and_report
from Trader.find_and_activate import find_trades, get_portfolio
from Trader.coins import Crypto_Instruments
from Trader.asian import Asian_Instruments
from Trader.italiano import GermanItaliano_Instruments
from Trader.trumpinstruments import Trump_Instruments


def create_iq():

    email = os.getenv('IQ_EMAIL')
    password = os.getenv('IQ_PASSWORD')
    iq=IQ_Option(email,password)

    while True:
        try:
            iq.connect()#connect to iqoption # It returns bool
        except (json.decoder.JSONDecodeError, AttributeError): # Using a tuple makes the code work better instead of using or keyword to differentiate
            print('still trying')
            continue
        else:
            print('CONNECTED SUCCESSFULLY')
            break
    iq.change_balance("REAL") # PRACTICE also can be used
    return iq


def is_weekday():
    '''
        Basically tells us if its a weekday or not true means its a weekday, false means its not a weekday
    '''
    # Get today's date
    today = datetime.date.today()
    # weekday() returns 0 for Monday, 6 for Sunday
    if today.weekday() < 5:
        return True   # Monday–Friday
    else:
        return False  # Saturday–Sunday


def runner():
    '''
        This basically runs the whole thing to work
    '''
    starttime = time.time()
    # Example usage:
    iq = create_iq()
    # lets know current situation of open trades
    get_positions_and_report(iq)

    # We need to know if its a weekday or not
    portfolio = get_portfolio(iq)
    if is_weekday():
        find_trades(iq,GermanItaliano_Instruments,portfolio)
        find_trades(iq,Asian_Instruments,portfolio)
        find_trades(iq,Trump_Instruments,portfolio)

    find_trades(iq,Crypto_Instruments,portfolio)
    iq.logout() # closes the stream officially
    print(f'\n\nTrade took {round((time.time()-starttime),2)}s')

def schedule_daily_task(task_func):
    '''
        This is what schedules my tasks by 1500 and 2030 nigerian time. since python anywhere runs at a different timeframe,
        we use set it back by an hr
    '''
    schedule.every().day.at("02:30").do(task_func)
    schedule.every().day.at("10:20").do(task_func)
    schedule.every().day.at("14:00").do(task_func) # 3pm nigeria time
    schedule.every().day.at("19:30").do(task_func) # 8:30 nigerian time


def run_scheduler_loop():
    while True:
        schedule.run_pending()
        time.sleep(1)



# runner()
if __name__ == "__main__":
    schedule_daily_task(runner)
    run_scheduler_loop()
