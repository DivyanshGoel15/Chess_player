import chess, random
import time
import numpy as np
from ServoControl import move_arm, piece_remove
from art import tprint
import json

#Program introduction
tprint("Welcome   to   ACR")

board = chess.Board()
programMoveCtr = 0

#Algorithm Presets: will change behavior of program
depth = 4 #Number of future turn predictions made
timedKingDefensiveVal = 0.05 #Increases program bias toward defending king after n moves


def evaluate(board, programColor, programMoveCtr):
    whiteScore, blackScore = 0, 0

    def getKingDefenceScore(board, programMoveCtr):
        bScore, wScore = 0, 0

        scores = {
            'p': 1,
            'n': 2,
            'b': 3,
            'r': 4,
            'q': 5
        }

        strBoard = list(str(board))
        arr = list(filter(lambda x: x != ' ' and x != '\n', strBoard))

        matrixBoard = [arr[i:i + 8] for i in range(0, 64, 8)]
        npMatrixBoard = np.asarray(matrixBoard)
        blackKingPos, whiteKingPos = np.argwhere(npMatrixBoard == 'k'), np.argwhere(npMatrixBoard == 'K')

        #Check surrounding pieces of kings both black and white
        def sp(row, col, npMatrixBoard):
            pieces = []
            for dr in [-1, 0, 1]:
                for dc in [-1, 0, 1]:
                    if dr == 0 and dc == 0:
                        continue
                    new_row, new_col = row + dr, col + dc
                    if 0 <= new_row < 8 and 0 <= new_col < 8:
                        pieces.append(str(npMatrixBoard[new_row, new_col]))
            return pieces

        spWhite = sp(whiteKingPos[0][0], whiteKingPos[0][1], npMatrixBoard)
        spBlack = sp(blackKingPos[0][0], blackKingPos[0][1], npMatrixBoard)

        for p in spWhite:
            if p.lower() in scores.keys():
                wScore += scores[p.lower()]
        for p in spBlack:
            if p.lower() in scores.keys():
                bScore += scores[p.lower()]

        return round((1 / 5) * (wScore ** 2) * programMoveCtr), round((1 / 5) * (bScore ** 2) * programMoveCtr)


    #Scoring based on number of chess pieces
    for c in str(board):
        if c == 'p':
            blackScore += 10
        elif c == 'r':
            blackScore += 50
        elif c == 'n' or c == 'b':
            blackScore += 30
        elif c == 'q':
            blackScore += 90
        elif c == 'P':
            whiteScore += 10
        elif c == 'R':
            whiteScore += 50
        elif c == 'N' or c == 'B':
            whiteScore += 30
        elif c == 'Q':
            whiteScore += 90

    #king safety analysis
    w, b = getKingDefenceScore(board, programMoveCtr)
    whiteScore += w
    blackScore += b

    if programColor == 'white':
        return whiteScore - blackScore
    else:
        return blackScore - whiteScore


def minimax(board, depth, alpha, beta, maxPlayer, programColor, programMoveCtr):
    global instanceCTR
    instanceCTR += 1

    if depth == 0 or board.is_game_over():
        return evaluate(board, programColor, programMoveCtr), None

    moves = list(board.generate_legal_moves())
    best_move = random.choice(moves) if moves else None

    if maxPlayer:
        maxEval = float('-inf')

        for m in moves:
            board.push(m) #indicates to the chess library next players turn
            curEval, _ = minimax(board, depth - 1, alpha, beta, False, programColor, programMoveCtr)
            board.pop()

            if curEval > maxEval:
                maxEval = curEval
                best_move = m

            alpha = max(alpha, curEval)
            if beta <= alpha:
                break
        return maxEval, best_move
    else:
        minEval = float('inf')

        for m in moves:
            board.push(m)
            curEval, _ = minimax(board, depth - 1, alpha, beta, True, programColor, programMoveCtr)
            board.pop()

            #lowest score on eval function yields optimal move for minimizing player
            if curEval < minEval:
                minEval = curEval
                best_move = m

            beta = min(beta, curEval)
            if beta <= alpha:
                break

        return minEval, best_move


while not board.is_game_over():
    # indicates whether human/computer gets the first turn
    if board.turn == chess.WHITE:
        print("\nWaiting for your move...")
        move = None
        
        # Wait for user input
        while not move:
            try:
                with open('save_move.txt', 'r') as file:
                    fl = file.readline().strip()
                
                if fl:  # Only process if there's input
                    # Validate the move
                    move_obj = board.parse_san(fl) if len(fl) <= 3 else None
                    if not move_obj:
                        # Try UCI format (e.g., "e2e4")
                        if len(fl) == 4:
                            move_obj = chess.Move.from_uci(fl)
                    
                    if move_obj and move_obj in board.legal_moves:
                        move = fl
                        print(f"Your move: {move}")
                        
                        # Check if capture
                        checkSqInp = chess.parse_square(fl[2] + fl[3])
                        pieceExistEnemy = board.piece_at(checkSqInp)
                        
                        # Execute the move physically
                        if pieceExistEnemy:
                            piece_remove(fl, False)  # False = human player
                        move_arm(fl)
                        
                        # Update board
                        board.push_uci(fl)
                        
                        # Clear the file for next move
                        with open('save_move.txt', 'w') as f:
                            f.write('')
                    else:
                        print(f"Invalid move: {fl}. Please try again.")
                        with open('save_move.txt', 'w') as f:
                            f.write('')
            except ValueError as e:
                print(f"Move parsing error: {e}")
                with open('save_move.txt', 'w') as f:
                    f.write('')
            except Exception as e:
                print(f"Error: {e}")
            
            time.sleep(0.5)  # Small delay to avoid busy waiting
    
    else:
        # AI's turn
        instanceCTR = 0
        startTimer = time.perf_counter()
        print("\nProgram analysing next {} moves...".format(depth))

        _, best_move = minimax(board, depth, float('-inf'), float('inf'), False, 'white', programMoveCtr)
        strBestMove = str(best_move)

        if best_move:
            stopTimer = time.perf_counter()
            programMoveCtr += timedKingDefensiveVal

            print(f"Engine plays: {best_move}; Number of Instances: {instanceCTR}; time taken: {stopTimer - startTimer:0.2f} sec")
            
            # Check if capture
            checkSqInpProg = chess.parse_square(strBestMove[2] + strBestMove[3])
            pieceExistPlayer = board.piece_at(checkSqInpProg)
            
            # Execute the move physically
            if pieceExistPlayer:
                piece_remove(strBestMove, True)  # True = AI player
            move_arm(strBestMove)
            
            # Update board
            board.push(best_move)
            time.sleep(1)  # Delay before next turn

tprint("Game   over")
