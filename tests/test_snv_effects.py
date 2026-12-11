"""梦殒春宵/黯月：涡流 / 诺-达鲺 / 卖花女孩 / 侍臣 / 莽夫。"""
from __future__ import annotations

import unittest

from botc_solver import (
    DEMON,
    MINION,
    OUTSIDER,
    TOWNSFOLK,
    Facts,
    Role,
    Script,
    World,
    check_world,
    empath_claim,
    flowergirl_claim,
    role_claim,
)


def make_script(counts):
    roles = (
        Role("卖花女孩", TOWNSFOLK),
        Role("侍臣", TOWNSFOLK),
        Role("莽夫", OUTSIDER),
        Role("共情者", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("男爵", MINION),
        Role("小恶魔", DEMON),
        Role("涡流", DEMON),
        Role("诺-达鲺", DEMON),
    )
    return Script(roles, counts)


def make_facts(players, claims, votes=None):
    return Facts(players=tuple(players), seating=tuple(players),
                 claims=tuple(claims), votes=votes or {})


def w(script, **role_of):
    return World(dict(role_of), script)


def claims_for(world, players):
    return [role_claim(p, world.role_of[p]) for p in players]


class TestVortox(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(self.script, p1="共情者", p2="厨师", p3="镇长", p4="涡流", p5="男爵")

    def check(self, extra):
        return check_world(self.world, make_facts(self.players, claims_for(self.world, self.players) + list(extra)))

    def test_true_info_rejected(self):
        # p1 邻座 p2 善良、p5 邪恶 -> 实际 1；涡流下不能报真信息
        self.assertIsNone(self.check([empath_claim("p1", 1)]))

    def test_false_info_allowed(self):
        self.assertIsNotNone(self.check([empath_claim("p1", 0)]))


class TestNoDashii(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]

    def check(self, world, extra):
        return check_world(world, make_facts(self.players, claims_for(world, self.players) + list(extra)))

    def test_neighbors_poison_budget(self):
        world = w(self.script, p1="共情者", p2="厨师", p3="镇长", p4="诺-达鲺", p5="男爵")
        self.assertIsNotNone(self.check(world, [empath_claim("p1", 0)]))

    def test_without_no_dashii_rejected(self):
        world = w(self.script, p1="共情者", p2="厨师", p3="镇长", p4="小恶魔", p5="男爵")
        self.assertIsNone(self.check(world, [empath_claim("p1", 0)]))


class TestFlowergirl(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(self.script, p1="卖花女孩", p2="厨师", p3="镇长", p4="小恶魔", p5="男爵")

    def check(self, voted, votes):
        return check_world(
            self.world,
            make_facts(self.players, claims_for(self.world, self.players) + [flowergirl_claim("p1", voted, day=1)], votes),
        )

    def test_demon_voted(self):
        self.assertIsNotNone(self.check(True, {1: ("p4",)}))

    def test_wrong_vote_rejected(self):
        self.assertIsNone(self.check(False, {1: ("p4",)}))


class TestCourtierAndGoon(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]

    def check(self, world):
        return check_world(world, make_facts(self.players, claims_for(world, self.players) + [empath_claim("p2", 1)]))

    def test_courtier_budget(self):
        world = w(self.script, p1="侍臣", p2="共情者", p3="镇长", p4="小恶魔", p5="男爵")
        self.assertIsNotNone(self.check(world))

    def test_goon_budget(self):
        world = w(self.script, p1="莽夫", p2="共情者", p3="镇长", p4="小恶魔", p5="男爵")
        self.assertIsNotNone(self.check(world))

    def test_without_budget_rejected(self):
        world = w(self.script, p1="厨师", p2="共情者", p3="镇长", p4="小恶魔", p5="男爵")
        self.assertIsNone(self.check(world))


if __name__ == "__main__":
    unittest.main()
