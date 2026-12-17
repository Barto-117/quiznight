BASE_POINTS = 100
TIME_BONUS_SHARE = 0.5
DIFFICULTY_MULTIPLIER = {"easy": 1, "medium": 1.5, "hard": 2}

def score(difficulty, time_limit, elapsed, is_correct):
    if time_limit <= 0:
        raise ValueError("time_limit must be positive")
    if not is_correct or elapsed > time_limit:
        return 0

    remaining = max(0, time_limit - max(0, elapsed)) / time_limit   # od 0 do 1
    points = BASE_POINTS * (1 + TIME_BONUS_SHARE * remaining)
    return round(points * DIFFICULTY_MULTIPLIER[difficulty])