import argparse
import shutil
from pathlib import Path

import chess
import chess.engine
import chess.pgn

from analysis_engine import analyze


def load_game(path):
    with path.open(encoding="utf-8-sig") as file:
        game = chess.pgn.read_game(file)
    if game is None or game.errors or not game.variations:
        raise ValueError("Проверьте PGN: нужны корректные ходы одной партии.")
    if type(game.board()) is not chess.Board or not game.board().is_valid():
        raise ValueError("Нужна корректная позиция обычных шахмат.")
    board = game.board()
    for move in game.mainline_moves():
        if not move or board.is_game_over():
            raise ValueError("Недопустимый ход в записи.")
        board.push(move)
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
    parser.add_argument("--engine", help="Путь к Stockfish или сборке .js для Node")
    parser.add_argument("--depth", type=int, default=10, help="Глубина поиска (1–30)")
    parser.add_argument("--basic", action="store_true", help="Без движка")
    parser.add_argument("-o", "--output", type=Path, help="Сохранить отчёт в новый TXT")
    args = parser.parse_args()
    if not 1 <= args.depth <= 30:
        parser.error("Глубина должна быть от 1 до 30.")
    try:
        game = load_game(args.pgn)
        lines = summary(game)
        path = args.engine or shutil.which("stockfish")
        if path and not args.basic:
            command = ["node", path] if path.endswith(".js") else path
            with chess.engine.SimpleEngine.popen_uci(command) as engine:
                lines.extend(analyze(game, engine, args.depth))
        else:
            lines.append("Без движка. Оценка ошибок и точность недоступны.")
            lines.append("Совет: перед каждым шахом найдите все ответы защищающейся стороны.")
        report = "\n".join(lines)
        print(report)
        if args.output:
            with args.output.open("x", encoding="utf-8") as file:
                print(report, file=file)
    except (OSError, ValueError, chess.engine.EngineError, TimeoutError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
