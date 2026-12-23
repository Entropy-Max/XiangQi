import requests
import pandas as pd
from Xiangqi import PGN
from Xiangqi.PGN import PGN

def query_cdb(fen_string):

    # fen set red bottom

    url = "https://www.chessdb.cn/chessdb.php"

    params = {
        "action": "queryall",
        "board": fen_string,
        "learn": 0
    }

    response = requests.get(url, params=params, timeout=30)

    if response.status_code==200:

        #print(response.text)
        df=parser(response)
        #display(df)

        # select best move

        df['score'] = pd.to_numeric(df['score'],errors='coerce')

        parts=fen_string.split(' ')
        if parts[1]=='w':
            best_move = df[df['score']>0]
        else:
            best_move = df[df['score']<0]
        return best_move

def query_egtb(fen_string):

    url = "https://www.chessdb.cn/chessdb.php"

    params = {
        "action": "queryall",
        "board": fen_string,
        "endgame": 1,
        "egtbmetric": "dtm",
        "learn": 0
    }

    response = requests.get(url, params=params, timeout=30)

    if response.status_code==200:

        df=parser(response)
        #display(df)

        # select best move

        df['score'] = pd.to_numeric(df['score'],errors='coerce')

        parts=fen_string.split(' ')
        if parts[1]=='w':
            best_move = df.loc[[df['score'].idxmax()]]
        else:
            best_move = df.loc[[df['score'].idxmin()]]
        return best_move

def parser(response):
    data = [
        dict(field.split(':', 1) for field in item.split(','))
        for item in response.text.split('|')
        if item.strip()
    ]
    df = pd.DataFrame(data)

    return df

def explore_cdb(fen_string, depth):
    if depth == 0:
        return

    best_move = query_cdb(fen_string)
    #display(best_move)

    for move in best_move['move']:
        mo=PGN(fen_string, [move],9)
        mo.apply_moves()

        print(depth)
        print(" ".join(mo.movesCHN))

        next_fen=mo.fen
        #print(next_fen)

        # need to check whether no legal moves

        explore_cdb(next_fen, depth - 1)

def explore_egtb(fen_string, depth):
    if depth == 0:
        return

    best_move = query_egtb(fen_string)
    #display(best_move)

    for move in best_move['move']:
        mo=PGN(fen_string, [move],9)
        mo.apply_moves()

        #print(depth)
        print(" ".join(mo.movesCHN))

        next_fen=mo.fen
        #print(next_fen)

        # need to check whether no legal moves

        explore_egtb(next_fen, depth - 1)
