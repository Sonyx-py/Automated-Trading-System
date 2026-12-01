from iqoptionapi.stable_api import IQ_Option
from iqoptionapi.constants import ACTIVES
from typing import Optional
from .technicals import do_technical
from .notification import send_custom_email
import json


def query_instruments(id_inst:int)->Optional[str]:
	'''
		This helps get the name of the instrument we are trying to look for
	'''
	for key, value in ACTIVES.items():
		if value == id_inst:
			return key
	return None

def close_a_postion(iq:IQ_Option, position:dict):
    '''
        This is meant to help close a trade regardless of the conditions
    '''
    position_id = position['raw_event'][f'{position["instrument_type"].replace("-", "_")}_position_changed1']["id"]
    return iq.close_position(position_id, position['instrument_type'])

def savedata(data, filename):
    '''
        This saves data to a json file for later use
    '''

    with open(f'{filename}.json','w') as js:
        json.dump(data,js, indent=4)

def closing_conditionality(iq:IQ_Option, position:dict,instrument_str:str, percentage_net:float, position_changed:bool=False):
    '''
        This is meant to just refactor the code for get_positions_and report
    '''
    position_on_trade = position['raw_event'][f'{position["instrument_type"].replace("-", "_")}_position_changed1']['type']
    data_list,ema = do_technical(iq,instrument_str)
    if position_on_trade=="short" and position["current_price"]>ema and percentage_net>0:# This is to ensure we didnt just enter trade
        # Meaning that it has crossed
        print(f"We are closing a position for {instrument_str}")
        close_a_postion(iq,position)
        position_changed = True
        send_custom_email(
                    "CONGRATULATIONS!!! You made a great trade",
                    f"Hey Yaseer,\n\nWe just closed a trade on the instrument {instrument_str}, You had a wonderful profit of {percentage_net}% at the time.\n\nREVEL IN THE MOMENT!!!"
        )
    elif position_on_trade=="long" and position["current_price"]<ema and percentage_net>0:
        close_a_postion(iq,position)
        position_changed = True
        send_custom_email(
                    "CONGRATULATIONS!!! You made a great trade",
                    f"Hey Yaseer,\n\nWe just closed a trade on the instrument {instrument_str}, You had a wonderful profit of {percentage_net}% at the time.\n\nREVEL IN THE MOMENT!!!"
        )
    del data_list
    del ema
    return position_changed


def cond_25_per(iq:IQ_Option, position:dict, position_changed:bool, instrument_str:str, percentage_net:float):
    if close_a_postion(iq, position):
                    # Inform me that a position has been closed
        position_changed =True
        send_custom_email(
                    "We just closed this trade",
                    f"Hey Yaseer,\n\nWe just closed a trade on the instrument {instrument_str}. You had a loss of {percentage_net}%"
        )
    else:
        #Inform me that I need to close the position ASAP
        send_custom_email(
                    "WARNING!!! You NEED to close this trade",
                    f"Hey Yaseer,\n\nWe just tried closing a trade on the instrument {instrument_str} but didnt go through, You had a loss of {percentage_net}% at the time.\n\nGO AND CLOSE THE TRADE!!!"
        )
    return position_changed

def cond_45_per(iq:IQ_Option, position:dict, instrument_str:str, percentage_net:float):
    '''
        This is meant to just refactor the code for get_positions_and report
    '''
    closing = close_a_postion(iq, position)
    if closing: send_custom_email(
                                "We just closed a huge loss in this trade",
                                f"Hey Yaseer,\n\nWe just closed a trade on the instrument {instrument_str}. You had a loss of {percentage_net}%"
                    )
    else:
        send_custom_email(
                    f"DANGER!!! You NEED to close {instrument_str} trade at loss of {percentage_net}%",
                    f"Hey Yaseer,\n\nWe just tried closing a trade on the instrument {instrument_str} but didnt go through, You had a loss of {percentage_net}% at the time.\n\nGO AND CLOSE THE TRADE!!!"
                )

def get_positions_and_report(iq:IQ_Option):
    '''
		This expects that you are in the right account that you want to check for and it checks current trades and ensure we are following trade patterns
    '''
    position_changed = False # This is to monitor if changes were made to our positions
    _, data = iq.get_positions('')
    savedata(data, 'positions')
    for position in data['positions']:
        instrument_str = query_instruments(position['active_id'])
        percentage_net = (position['pnl_net']/ position['invest'])*100
        percentage_net = round(percentage_net, 2)
        print(percentage_net)
        if percentage_net<-45:
            cond_45_per(iq, position, instrument_str, percentage_net)
            position_changed = True
        elif percentage_net<-25 and int(position["raw_event"][f'{position["source"].replace("-", "_")}_position_changed1']['leverage'])<=100:
            position_changed = cond_25_per(iq, position, position_changed, instrument_str, percentage_net)
        elif percentage_net<-10:
            # This is meant to tell me to look at the instument
            send_custom_email(
                            "WARNING! You need to look at this trade",
                            f"Hey Yaseer,\n\nThe position  on {instrument_str} is bad right now. You are currently at a {percentage_net}% loss. Kindly have a look")
        else: # We want to check if the instrument has crossed over the technical ema we are using
            position_changed = closing_conditionality(iq,position,instrument_str,percentage_net, position_changed)


    if position_changed: # we want to save current positions
        _, data = iq.get_positions('')
        savedata(data, 'positions')

