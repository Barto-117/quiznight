import pytest
from core.game import Game, GameError, State, compute_ranks
from core.models import Question

def make_q(correct=2, diff="easy"):
    return Question(question="Q?", choices=["a", "b", "c", "d"], correct_index=correct,
                    difficulty=diff, explanation="because", source_quote="quote")

def new_game(n=2):
    g = Game([make_q() for _ in range(n)], host="Ola", time_limit=20, reveal_duration=10)
    g.add_player("Marek"); g.add_player("Kasia")
    for p in ("Ola", "Marek", "Kasia"):
        g.set_connected(p, True)
    return g

def test_ranks_ties():
    assert compute_ranks({"a": 10, "b": 20, "c": 20, "d": 5}) == {"a": 3, "b": 1, "c": 1, "d": 4}

def test_three_players_scenario():
    g = new_game()
    g.start("Ola", now=100.0)
    assert "correct_index" not in g.public_question()
    g.submit_answer("Ola", 2, now=102.0)       # correct, 2 s
    g.submit_answer("Marek", 1, now=109.0)     # wrong
    assert not g.should_close(now=110.0)       # Kasia hasn't answered, time is still running
    with pytest.raises(GameError):
        g.submit_answer("Ola", 2, now=111.0)   # second answer from the same player
    with pytest.raises(GameError):
        g.submit_answer("Kasia", 2, now=121.0) # after the deadline
    assert g.should_close(now=120.0)
    r = g.close_question(now=120.0)
    by = {x.player: x for x in r.results}
    assert by["Ola"].gained == 145 and by["Ola"].rank == 1   # 100*(1+0.5*18/20)=145
    assert by["Marek"].gained == 0 and by["Marek"].choice == 1
    assert by["Kasia"].choice is None
    assert by["Marek"].rank == by["Kasia"].rank == 2
    assert g.state == State.REVEAL

def test_early_close_when_all_connected_answered():
    g = new_game()
    g.start("Ola", 0.0)
    for p in ("Ola", "Marek", "Kasia"):
        g.submit_answer(p, 2, 1.0)
    assert g.should_close(1.0)
    g.close_question(1.0)

def test_disconnected_does_not_block():
    g = new_game()
    g.set_connected("Kasia", False)
    g.start("Ola", 0.0)
    g.submit_answer("Ola", 2, 1.0); g.submit_answer("Marek", 2, 1.0)
    assert g.should_close(1.0)

def test_flow_to_finished_and_wrong_states():
    g = new_game(n=2)
    with pytest.raises(GameError): g.submit_answer("Ola", 1, 0.0)   # LOBBY
    with pytest.raises(GameError): g.start("Marek", 0.0)            # not the host
    g.start("Ola", 0.0)
    with pytest.raises(GameError): g.add_player("Nowy")             # after the game started
    with pytest.raises(GameError): g.close_question(5.0)            # question still open
    g.close_question(20.0)
    with pytest.raises(GameError): g.next_question(25.0)            # reveal still running
    assert g.next_question(30.0) == State.QUESTION
    g.close_question(50.0)
    assert g.next_question(50.0, by="Ola") == State.FINISHED        # host skips the reveal
    assert g.standings()[0]["rank"] == 1

def test_names():
    g = Game([make_q()], host="Ola")
    for bad in ("", "   ", "ola", "X" * 50, "a\x00b"):
        with pytest.raises(GameError): g.add_player(bad)
    assert g.add_player("  Jan   Kowalski ") == "Jan Kowalski"

def test_bad_choices():
    g = new_game(); g.start("Ola", 0.0)
    for bad in (7, -1, True, "2", 1.0):
        with pytest.raises(GameError): g.submit_answer("Ola", bad, 1.0)
    assert "Ola" not in g.answers      # the error did not change the state

def test_abort_and_empty_questions():
    g = new_game(); g.abort("Ola"); assert g.state == State.FINISHED
    with pytest.raises(GameError): new_game().abort("Marek")
    with pytest.raises(GameError): Game([], host="Ola")