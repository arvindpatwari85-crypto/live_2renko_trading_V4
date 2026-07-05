import pandas as pd
import datetime as dt
import json
import time
import os
from kiteconnect import KiteConnect

# =====================================================
#  CONFIG
# =====================================================
API_KEY = "zissgep4simdhzj9"

ACCESS_TOKEN_FILE = "access_token.json"

SYMBOL = "DENTA"

EXCHANGE = "NSE"

INTERVAL = "5minute"

# FIXED RENKO BRICK SIZE
BRICK_SIZE = 0.1

# NSE Tick Size

# LIVE POSITION SIZE
TRADE_CAPITAL = 500
# FILES
STATE_FILE = f"{SYMBOL}_live_renko_state.json"

TRADE_LOG_FILE = f"{SYMBOL}_live_trade_log.csv"

def round_to_tick(price, tick_size):

    return round(

        round(price / tick_size) * tick_size,

        2

    )

# =====================================================
#  LOAD ACCESS TOKEN
# =====================================================
def load_access_token():

    with open(ACCESS_TOKEN_FILE, "r") as f:

       return json.load(f)["access_token"]
# =====================================================
#  CONNECT ZERODHA
# =====================================================
def connect_kite():

    kite = KiteConnect(api_key=API_KEY)

    kite.set_access_token(load_access_token())

    kite.profile()

    print("Connected to Zerodha")

    return kite
# =====================================================
# GET INSTRUMENT TOKEN
# =====================================================
def get_instrument_token(kite, symbol):

    instruments = kite.instruments(EXCHANGE)

    for ins in instruments:

        if ins["tradingsymbol"] == symbol:

           return ins["instrument_token"], ins["tick_size"]

    return None,None
# =====================================================
# FETCH INITIAL DATA
# =====================================================
def fetch_initial_data(kite, token):

    to_date = dt.datetime.now()

    from_date = to_date - dt.timedelta(days=5)

    data = kite.historical_data(

         token,

         from_date,

         to_date,

         INTERVAL

    )

    return pd.DataFrame(data)
# =====================================================
# FETCH LATEST CANDLE
# =====================================================
def fetch_latest_candle(kite, token):

    to_date = dt.datetime.now()

    from_date = to_date - dt.timedelta(hours=2)

    data = kite.historical_data(

         token,

         from_date,

         to_date,

         INTERVAL

    )

    df = pd.DataFrame(data)

    if len(df) == 0:

       return None

    if len(df) < 2:
       return None

    return df.iloc[-2]
# =====================================================
# BUILD INITIAL RENKO
# =====================================================
def build_initial_renko(df):

    closes = df["close"].tolist()

    renko_bricks = []

    last_brick_price = closes[0]

    for price in closes:

        diff = price - last_brick_price

        while abs(diff) >= BRICK_SIZE:

           if diff > 0:

              last_brick_price += BRICK_SIZE

              brick_type = "GREEN"

           else:

              last_brick_price -= BRICK_SIZE

              brick_type = "RED"

           renko_bricks.append({

                "type": brick_type,

                "price": round(last_brick_price, 2)

           })

           diff = price - last_brick_price

    return renko_bricks, last_brick_price
# =====================================================
# UPDATE LIVE RENKO
# ====================================================
def update_renko(
    current_price,
    last_brick_price,
    renko_bricks
):

    diff = current_price - last_brick_price

    new_bricks = []

    while abs(diff) >= BRICK_SIZE:

        if diff > 0:

            last_brick_price += BRICK_SIZE

            brick_type = "GREEN"

        else:

            last_brick_price -= BRICK_SIZE

            brick_type = "RED"

        last_brick_price = round(
            last_brick_price,
            2
        )

        brick = {

            "type": brick_type,

            "price": round(
                last_brick_price,
                2
            )

        }

        renko_bricks.append(
            brick
        )

        new_bricks.append(
            brick
        )

        diff = (
            current_price
            - last_brick_price
        )

    return (

        renko_bricks,

        last_brick_price,

        new_bricks

    )          
# =====================================================
# SAVE STATE
# =====================================================
def save_state(

    in_position,

    entry_price,
 
    qty,

    renko_bricks,

    last_brick_price,

    trade_log
):

    state = {

          "in_position": in_position,

          "entry_price": entry_price,

          "qty": qty,

          "last_brick_price": last_brick_price,

          "renko_bricks": renko_bricks[-100:],

          "trade_log": trade_log

    }

    with open(STATE_FILE, "w") as f:

       json.dump(state, f)
# =====================================================
# LOAD STATE
# =====================================================
def load_state():
 
       if not os.path.exists(STATE_FILE):

          return None
 
       with open(STATE_FILE, "r") as f:

            return json.load(f)
# =====================================================
# SAVE TRADE LOG
# =====================================================
def save_trade_log(trade_log):

    if len(trade_log) == 0:

       return

    df = pd.DataFrame(trade_log)

    df.to_csv(

       TRADE_LOG_FILE,

       index=False

    )
# =====================================================
# ORDER STATUS CHECK
# =====================================================
def verify_order_status(
    kite,
    order_id,
    timeout_seconds=60 
):

    start_time = time.time()

    while True:

        try:

            history = kite.order_history(
                order_id
            )

            if len(history) > 0:

                status = history[-1]["status"]

                print(
                    f"Order {order_id} Status : {status}"
                )

                if status == "COMPLETE":
                   return True

                if status in [
                    "REJECTED",
                    "CANCELLED"
                ]:
                    return False

            if (
                time.time() - start_time
            ) >= timeout_seconds:

                print(
                    f"Order {order_id} timed out"
                )

                return False

            time.sleep(2)

        except Exception as e:

            print(
                "Order Status Check Error:",
                e
            )

            time.sleep(2)

# =====================================================
# CANCEL ORDER
# =====================================================
def cancel_order(kite, order_id):

    try:

        kite.cancel_order(

            variety=kite.VARIETY_REGULAR,

            order_id=order_id

        )

        print(
            f"Order Cancelled : {order_id}"
        )
 
    except Exception as e:

        print(
            "Cancel Failed:",
             e
        )


# =====================================================
# LIVE BUY ORDER
# =====================================================
def live_buy(

    kite,
    
    symbol,

    qty,

    ltp
):

    try:

        price = round_to_tick(

            ltp + TICK_SIZE,

            TICK_SIZE 
        )  

        print(f"LTP         : {ltp}")

        print(f"Limit Price : {price}")
        
        order_id = kite.place_order(

             variety=kite.VARIETY_REGULAR,

             exchange=EXCHANGE,

             tradingsymbol=symbol,

             transaction_type=kite.TRANSACTION_TYPE_BUY,

             quantity=qty,

             product=kite.PRODUCT_CNC,

             price=price,
                         
                    
             order_type=kite.ORDER_TYPE_LIMIT
        
        )

        print(
            f"\nLIVE BUY ORDER : {order_id}"
        )

        filled = wait_for_fill_or_modify(
            kite,
            order_id,
            symbol,
            kite.TRANSACTION_TYPE_BUY,
            timeout_seconds=120
        )

        if filled:

           print("BUY ORDER FILLED")
                  
                       
           return True

        else:

            cancel_order(

                kite,

                order_id

            )

            print("BUY ORDER NOT FILLED")

                   
            return False

    except Exception as e:

         print(
             "BUY ORDER FAILED :",
              e
         )

         return False

# =====================================================
# MODIFY ORDER TO LATEST BID/ASK
# =====================================================
def wait_for_fill_or_modify(
    kite,
    order_id,
    symbol,
    transaction_type,
    timeout_seconds=60
):

    start = time.time()

    while time.time() - start < timeout_seconds:

        history = kite.order_history(order_id)
        status = history[-1]["status"]

        print(f"Order {order_id} Status : {status}")

        if status == "COMPLETE":
            return True

        if status in ["REJECTED", "CANCELLED"]:
            return False

        best_bid, best_ask = get_bid_ask(kite, symbol)

        if transaction_type == kite.TRANSACTION_TYPE_BUY:
            new_price = round_to_tick(best_ask, TICK_SIZE)
        else:
            new_price = round_to_tick(best_bid, TICK_SIZE)

        try:
            kite.modify_order(
                variety=kite.VARIETY_REGULAR,
                order_id=order_id,
                price=new_price,
                order_type=kite.ORDER_TYPE_LIMIT
            )
            print(f"Modified Order Price : {new_price}")
        except Exception as e:
            print("Modify failed:", e)

        time.sleep(3)

    cancel_order(kite, order_id)
    return False

# =====================================================
# DUPLICATE ORDER CHECK
#  =====================================================
def duplicate_order_exists(
    kite,
    symbol,
    transaction_type
):

    try:

        orders = kite.orders()

        for order in orders:

            if (
                order["tradingsymbol"] == symbol
                and
                order["transaction_type"] == transaction_type
            ):

                status = order["status"]

                if status in [
                    "OPEN",
                    "TRIGGER PENDING",
                    "VALIDATION PENDING"
                ]:

                    print(
                        f"Duplicate {transaction_type} "
                        f"Order Found"
                    )

                    return True

        return False

    except Exception as e:

        print(
            "Duplicate Check Error:",
            e
        )

        return True
# =====================================================
# MARKET HOURS CHECK
# =====================================================
def trading_allowed():

    now = dt.datetime.now()

    if now.weekday() >= 5:
        return False

    return (
        dt.time(9, 15)
        <= now.time()
        <= dt.time(15, 25)
    )    
# =====================================================
# live sell order
# =====================================================
def live_sell(
    kite,
    symbol,
    qty,
    ltp
):
    try:

        price=round_to_tick(ltp - TICK_SIZE,TICK_SIZE)
 
        print(f"LTP         : {ltp}")

        print(f"Limit Price : {price}")
            
        order_id = kite.place_order(

            variety=kite.VARIETY_REGULAR,

            exchange=EXCHANGE,

            tradingsymbol=symbol,

            transaction_type=kite.TRANSACTION_TYPE_SELL,

            quantity=qty,

            product=kite.PRODUCT_CNC,

            price=price,

            order_type=kite.ORDER_TYPE_LIMIT,         
         
          

        )

        print(
            f"\nLIVE SELL ORDER : {order_id}"
        )

        filled = wait_for_fill_or_modify(
            kite,
            order_id,
            symbol,
            kite.TRANSACTION_TYPE_SELL,
            timeout_seconds=60
        )

        if filled:

            print(
                "SELL ORDER FILLED"
            )

            return True

        else:

            cancel_order(

                kite,

                order_id

            )

            print(
                "SELL ORDER NOT FILLED"
            )

            return False

    except Exception as e:

        print(
            "SELL ORDER FAILED :",
            e
        )

        return False
# =====================================================
# CHECK EXISTING POSITION
# =====================================================
def check_existing_position(kite):

    try:

        positions = kite.positions()["net"]

        for pos in positions:

            if (

                pos["tradingsymbol"] == SYMBOL

                and

                pos["quantity"] > 0

            ):

                return True

        return False

    except Exception as e:

        print(
            "Position Check Error:",
            e
        )

        return False 
# =====================================================
# MAIN LIVE POSITIONAL TRADING LOOP
# =====================================================

def run_live_trading():

    global TICK_SIZE

    kite = connect_kite()

    token,TICK_SIZE = get_instrument_token(
        kite,
        SYMBOL
    )

    print(f"Tick Size : {TICK_SIZE}")

    if token is None:
        print("Instrument not found")
        return

    state = load_state()

    if state:

        print("\nLoading Previous Day State")

        in_position = state["in_position"]
        entry_price = state["entry_price"]
        qty = state["qty"]
        renko_bricks = state["renko_bricks"]
        last_brick_price = state["last_brick_price"]
        trade_log = state["trade_log"]

    else:

        print("\nBuilding Fresh Renko")

        df = fetch_initial_data(kite, token)

        renko_bricks, last_brick_price = build_initial_renko(df)

        in_position = False
        entry_price = 0
        qty = 0
        trade_log = []

    actual_position = check_existing_position(kite)

    if actual_position:
        print("\nExisting Zerodha Position Found")
        in_position = True
    else:
        print("\nNo Existing Zerodha Position")
        in_position = False

    while True:

        try:

            if not trading_allowed():
                print("Outside Trading Hours")
                time.sleep(60)
                continue

            candle = fetch_latest_candle(kite, token)

            if candle is None:
                time.sleep(60)
                continue

            current_price = candle["close"]
            current_time = candle["date"]

            (
                renko_bricks,
                last_brick_price,
                new_bricks
            ) = update_renko(
                current_price,
                last_brick_price,
                renko_bricks
            )

            if len(new_bricks) == 0:

                time.sleep(60)
                continue

            green_count = 0
            red_count = 0

            for brick in new_bricks:

                print(
                    f"{current_time} | "
                    f"{brick['type']} | "
                    f"{brick['price']}"
                )

                if brick["type"] == "GREEN":
                    green_count += 1
                    red_count = 0
                else:
                    red_count += 1
                    green_count = 0

                if green_count == 2 and not in_position:

                    if dt.datetime.now().time() >= dt.time(15,20):
                        print("No New Entries After 3:20 PM")
                        break

                    if duplicate_order_exists(kite,SYMBOL,kite.TRANSACTION_TYPE_BUY):
                        print("BUY Order Already Pending")
                        break

                    print("\nBUY SIGNAL")

                    qty=max(int(TRADE_CAPITAL/brick["price"]),1)

                    success=live_buy(kite,SYMBOL,qty,brick["price"])

                    if success:
                        entry_price=brick["price"]
                        in_position=True
                        print("BUY CONFIRMED")
                    else:
                        print("BUY FAILED")
                    break

                if red_count == 2 and in_position:

                    if duplicate_order_exists(kite,SYMBOL,kite.TRANSACTION_TYPE_SELL):
                        print("SELL ORDER PENDING")
                        break

                    print("\nSELL SIGNAL")

                    pnl=(brick["price"]-entry_price)*qty

                    success=live_sell(kite,SYMBOL,qty,brick["price"])

                    if success:
                        trade_log.append({
                            "Entry Price":entry_price,
                            "Exit Price":brick["price"],
                            "qty":qty,
                            "PnL":round(pnl,2),
                            "Exit Time":str(current_time)
                        })
                        save_trade_log(trade_log)
                        in_position=False
                        qty=0
                        print(f"PnL : ₹{round(pnl,2)}")
                        print("SELL CONFIRMED")
                    else:
                        print("SELL FAILED")
                    break

            save_state(
                in_position,
                entry_price,
                qty,
                renko_bricks,
                last_brick_price,
                trade_log
            )

            time.sleep(60)

        except Exception as e:

            print("ERROR :", e)
            time.sleep(5)

# =====================================================
# MAIN
# =====================================================
if __name__ == "__main__":

    run_live_trading()