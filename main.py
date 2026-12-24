"""Консольный анализ одной шахматной партии."""
import argparse
from pathlib import Path

import chess
import chess.pgn


def load_game(path):
    with path.open(encoding="utf-8-sig") as file:
        game = chess.pgn.read_game(file)
    if game is None or game.errors or not game.variations:
        raise ValueError("Проверьте PGN: нужны корректные ходы одной партии.")
    if type(game.board()) is not chess.Board or not game.board().is_valid():
        raise ValueError("Нужна корректная позиция обычных шахмат.")
    return game


def material(board, color):
    values = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
              chess.ROOK: 5, chess.QUEEN: 9}
    return sum(len(board.pieces(piece, color)) * value
               for piece, value in values.items())


def summary(game):
    board = game.board()
    checks = {chess.WHITE: 0, chess.BLACK: 0}
    moves = list(game.mainline_moves())
    for move in moves:
        color = board.turn
        board.push(move)
        if board.is_check():
            checks[color] += 1
    result = board.result() if board.is_game_over() else game.headers["Result"]
    return [
        f'{game.headers["White"]} — {game.headers["Black"]} | {result}',
        f"Полуходов: {len(moves)}. Последний ход: {game.end().san()}",
        f"Шахи (белые / чёрные): {checks[True]} / {checks[False]}",
        f"Материал в конце: {material(board, True)} / {material(board, False)}",
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pgn", type=Path, help="Файл партии в UTF-8")
    args = parser.parse_args()
    try:
        game = load_game(args.pgn)
        print("\n".join(summary(game)))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
