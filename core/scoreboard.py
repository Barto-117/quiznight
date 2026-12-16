# core/scoreboard.py  (shape, not final code)
class Scoreboard:
    def __init__(self):
        self.points = {}                  # name -> points

    def add_player(self, name):
        if name not in self.points:
            self.points[name] = 0

    def award_points(self, name, points):
        if name not in self.points:
            raise ValueError(f"Unknown player '{name}'")
        if self.points[name] + points <= 0:
            raise ValueError(f"Points must be a non-negative integer. Current: {self.points[name]}, Awarding: {points}")
        self.points[name] += points

    def standings(self):
        return sorted([{"player": name, "points": points} for name, points in self.points.items()], key=lambda x: x["points"], reverse=True)