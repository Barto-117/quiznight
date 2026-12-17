TOOLS = [
    {
        "name": "award_points",
        "description": "Add points to a player's score. Use only after a player answered correctly.",
        "parameters": {
            "type": "object",
            "properties": {
                "player": {"type": "string", "description": "Exact player name"},
                "points": {"type": "integer", "description": "Points to add, e.g. 10"},
            },
            "required": ["player", "points"],
        },
    },
    {
        "name": "get_scoreboard",
        "description": "Get all players and their points, highest first.",
        "parameters": {"type": "object", "properties": {}},
    },
]


def run_tool(name, args, scoreboard):
    try:
        if name == "award_points":
            points = args["points"]
            if isinstance(points, str) and points.strip().lstrip("-").isdigit():
                points = int(points)
            scoreboard.award_points(args["player"], points)
            return {"ok": True}
        if name == "get_scoreboard":
            return {"standings": scoreboard.standings()}
        return {"error": f"Unknown tool '{name}'"}
    except KeyError as e:
        return {"error": f"Missing argument {e}"}
    except (ValueError, TypeError) as e:
        return {"error": str(e)}