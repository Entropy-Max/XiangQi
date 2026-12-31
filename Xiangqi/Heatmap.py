from Xiangqi import *

def heatmap_onestep(engine,BASE_FEN_0,BASE_FEN_1,piece,NNUE=None):

    if NNUE:
        base_eval = engine._nnue_eval_fen(BASE_FEN_0)
    else:
        base_eval = engine._eval_fen(BASE_FEN_0)

    if base_eval is None:
        raise ValueError("Base FEN not evaluable by NNUE")

    # heatmap[rank][file] # rank 0..9, file 0..8

    heatmap_data = [[0.0 for _ in range(9)] for _ in range(10)]

    for rank in range(10):
        for file in range(9):
            fen=FEN(BASE_FEN_1)
            fen._to_matrix()

            r = 9 - rank

            if fen.board[r][file]== '.':
                fen.board[r][file]=piece

                fen._from_matrix()

                if NNUE:
                    v = engine._nnue_eval_fen(fen.fen)
                else:
                    v = engine._eval_fen(fen.fen)
                    
                if v is None:
                    #raise ValueError("Dynamic FEN not evaluable")
                    print(f"NNUE rejected: {fen.fen}")
                    v = - engine._eval_fen(BASE_FEN_1)
                else:
                    v = v - base_eval
            else:
                v = 0

            heatmap_data[rank][file] = v
          
    return heatmap_data

def heatmap(engine,BASE_FEN,piece):

    import pyffish
    # heatmap[rank][file] # rank 0..9, file 0..8

    heatmap_data = [[0.0 for _ in range(9)] for _ in range(10)]

    for rank in range(10):
        for file in range(9):
            fen=FEN(BASE_FEN)
            fen._to_matrix()

            r = 9 - rank

            if fen.board[r][file]== '.':
                fen.board[r][file]=piece

                fen._from_matrix()
                # consider best move as moves
                moves = engine.bestmove(fen.fen,100)
                v = pyffish.game_result('Xiangqi', fen.fen,moves['pv'])

            else:
                v = 0

            heatmap_data[rank][file] = v
          
    return heatmap_data

def mobility(piece):

    # heatmap[rank][file] # rank 0..9, file 0..8

    heatmap_data = [[0.0 for _ in range(9)] for _ in range(10)]

    for rank in range(10):
        for file in range(9):
            fen_string='3k5/9/9/4p4/9/9/9/9/9/5K3'
            fen=FEN(fen_string)
            #fen._to_matrix()

            #r = 9 - rank
            if piece == 'k':
                fen.board[0][3]='.'
                fen.board[9][5]='.'
                fen.board[9][4]='K'
            elif piece == 'K':
                fen.board[9][5]='.'
                fen.board[0][3]='.'
                fen.board[0][4]='k'
            else:
                if fen.board[rank][file]== 'k':
                    fen.board[rank][file+1]='k'
                elif fen.board[rank][file]== 'K':
                    fen.board[rank][file-1]='K'

            fen.board[rank][file]=piece

            fen.piece_counts={}
            fen.init_piece_counts()

            errors = fen.validate()
            #print(errors)

            if errors:
                heatmap_data[rank][file] = 1
            else:
                heatmap_data[rank][file] = -1
            
    return heatmap_data
