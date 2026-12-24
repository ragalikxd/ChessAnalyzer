import chess
import chess.engine


def checking_mate(board, moves_left=3):
    for move in board.generate_legal_moves():
        if not board.gives_check(move):
            continue
        board.push(move)
        wins = board.is_checkmate()
        if not wins and moves_left > 1:
            wins = True
            for reply in board.generate_legal_moves():
                board.push(reply)
                continuation = checking_mate(board, moves_left - 1)
                board.pop()
                if continuation is None:
                    wins = False
                    break
        board.pop()
        if wins:
            return move
    return None


def evaluate(board, engine, depth, exclude=None):
    if board.is_checkmate():
        return (-1200 if board.turn else 1200), None
    if board.is_game_over():
        return 0, None
    if exclude is None:
        mate = checking_mate(board)
        if mate:
            return (1200 if board.turn else -1200), mate
    choices = [m for m in board.legal_moves if m != exclude]
    info = engine.analyse(board, chess.engine.Limit(depth=depth), root_moves=choices)
    score = info["score"].white()
    if score.is_mate():
        value = 1200 if score.mate() > 0 else -1200
    else:
        value = max(-1000, min(1000, score.score()))
    return value, info["pv"][0]


def loss(before, after, color):
    return max(0, before - after if color == chess.WHITE else after - before)


def analyze(game, engine, depth):
    board = game.board()
    before, best = evaluate(board, engine, depth)
    points = {True: [], False: []}
    moments = []
    for move in game.mainline_moves():
        color = board.turn
        label = board.fullmove_number
        notation = str(label) + ("." if color else "...") + board.san(move)
        alternative = board.san(best)
        board.push(move)
        after, next_best = evaluate(board, engine, depth)
        if move == best and abs(after) == 1200 and after * (1 if color else -1) < 0:
            board.pop()
            if board.legal_moves.count() > 1:
                before, best = evaluate(board, engine, depth, exclude=move)
                alternative = board.san(best)
            board.push(move)
        delta = 0 if move == best else loss(before, after, color)
        points[color].append(max(0, 100 - delta / 3))
        if delta >= 100:
            grade = "грубая ошибка" if delta >= 300 else "ошибка"
            note = f"{notation} — {grade}, потеря {delta} ед., лучше {alternative}."
            if abs(after) == 1200 and after * (1 if color else -1) < 0:
                note += " Соперник может поставить мат."
            moments.append((delta, note))
        before, best = after, next_best

    lines = [f"Движок: {engine.id['name']}, глубина {depth}"]
    for color, name in [(True, "Белые"), (False, "Чёрные")]:
        values = points[color]
        accuracy = f"{sum(values) / len(values):.1f}%" if values else "нет ходов"
        lines.append(f"{name} — учебная точность: {accuracy}")
    lines.append(f"Ключевые моменты: {len(moments)} (до пяти крупнейших потерь)")
    moments.sort(key=lambda item: -item[0])
    lines.extend(note for _, note in moments[:5])
    if moments:
        worst = moments[0][1].split()[0]
        lines.append(f"Совет: вернитесь к позиции перед {worst} и сравните оба хода.")
        lines.append("Сначала проверьте все шахи соперника, затем взятия и угрозы.")
    else:
        lines.append("Совет: повторите анализ глубже и проверьте спорные размены.")
    return lines
