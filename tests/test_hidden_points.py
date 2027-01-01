from collections import Counter
from random import Random

import pytest

from vericoding.hidden_points import Clue, allocations, faulty
from vericoding.hidden_points.correct import at_least
from vericoding.hidden_points.game import Game


def test_allocation_minimum_and_known_cards() -> None:
    # 山が空なら 3 人に最大 2、1、0 枚を配り、番の人に 2 枚が残る。
    people = (Clue(7, 7, 4), Clue(8, 8, 3), Clue(4, 4, 0))
    assert len(allocations.WORLDS) == 126
    cases = allocations.cases(people, playing=False, use_now=False)
    assert [case.minimum for case in cases] == [2, 1, 0, 0, 0, 0, 0, 0]
    assert cases[0].weight == 4  # 番の人の伏せ札が 2、3、4、5 枚
    assert at_least(people, 0, 0) == 2

    own = allocations.cases(people, playing=True, use_now=False)
    assert [(case.known, case.minimum) for case in own if case.deck == 0] == [
        (0, 4),
        (1, 3),
        (2, 2),
    ]
    assert at_least(people[1:], 0, 1) == 3


def test_current_points_can_rule_out_every_allocation() -> None:
    people = (Clue(8, 10, 1), Clue(9, 9, 2), Clue(9, 9, 0))
    for playing in (False, True):
        assert not allocations.cases(people, playing=playing, use_now=True)
    assert allocations.cases(people, playing=False, use_now=False)[0].minimum == 4
    assert at_least(people, 0, 0) == 4
    assert faulty.use_now(people, 0, 0) == 5


def test_losing_the_road_does_not_change_the_previous_turn() -> None:
    people = (Clue(9, 7, 2), Clue(4, 4, 0), Clue(4, 4, 0))
    assert allocations.cases(people, playing=False, use_now=False)[0].minimum == 5
    assert allocations.cases(people, playing=False, use_now=True)[0].minimum == 3
    assert at_least(people, 0, 0) == 5
    assert faulty.use_now(people, 0, 0) == 3


def test_road_threshold_ties_and_cuts() -> None:
    game = Game(Random(0))
    a, b, c, _ = game.players
    a.road = 4
    game.update_road()
    assert game.longest is None
    a.road = 5
    game.update_road()
    assert game.visible(0) == 4
    b.road = 5
    game.update_road()
    assert game.longest == 0
    b.road = 6
    game.update_road()
    assert game.visible(0) == 2
    assert game.visible(1) == 4
    c.road = 5
    b.road = 3
    game.update_road()
    assert game.longest is None
    a.road = 7
    game.update_road()
    assert game.longest == 0
    a.road = 4
    game.update_road()
    assert game.longest == 2
    c.road = 4
    game.update_road()
    assert game.longest is None


def test_knights_must_exceed_the_holders_count() -> None:
    game = Game(Random(0))
    game.players[0].hand = ["騎士"] * 3
    game.players[1].hand = ["騎士"] * 4 + ["その他"]
    game.play("騎士")
    game.play("騎士")
    assert game.army is None
    game.play("騎士")
    assert game.visible(0) == 4
    game.turn = 1
    for card in ("騎士", "その他", "騎士", "騎士"):
        game.play(card)
    assert game.army == 0
    game.play("騎士")
    assert game.visible(0) == 2
    assert game.visible(1) == 4


def test_point_cards_stay_hidden() -> None:
    game = Game(Random(0))
    game.players[0].hand.append("得点")
    with pytest.raises(ValueError):
        game.play("得点")
    assert game.players[0].hand == ["得点"]


def test_ten_only_wins_on_own_turn_before_any_move() -> None:
    game = Game(Random(0))
    game.players[1].building = 9
    game.players[1].hand.append("得点")
    assert not game.won()
    scenes = game.scenes()
    next(scenes)
    assert game.turn == 0
    next(scenes)
    assert game.turn == 1
    assert game.won()
    with pytest.raises(StopIteration):
        next(scenes)


def test_winning_move_is_the_last_scene() -> None:
    game = Game(Random(0))
    game.deck.clear()
    game.players[0].building = 9
    game.players[0].road = 15
    scenes = list(game.scenes())
    assert len(scenes) == 1
    assert scenes[0][0].now == 10
    assert game.turn == 0
    assert game.won()


def test_whole_game_keeps_every_card_and_records_turn_ends() -> None:
    game = Game(Random(29))
    expected = Counter({"騎士": 14, "得点": 5, "その他": 6})
    previous = game.clues()
    for i, clues in enumerate(game.scenes()):
        cards = Counter(game.deck)
        for player in game.players:
            cards.update(player.hand)
            cards.update(player.played)
            assert "得点" not in player.played
        assert cards == expected
        assert game.turn == ((i + 1) // 2) % 4
        if i % 2:
            last = (game.turn - 1) % 4
            assert clues[last].at_end == previous[last].now
        previous = clues
    assert game.won()
