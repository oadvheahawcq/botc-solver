"""梦殒收尾：博学者 / 艺术家 / 畸形秀演员 / 洗脑师 / 哲学家。"""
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
    artist_claim,
    check_world,
    empath_claim,
    madness_claim,
    philosopher_claim,
    role_claim,
    savant_claim,
)


def make_script(counts):
    roles = (
        Role("哲学家", TOWNSFOLK),
        Role("博学者", TOWNSFOLK),
        Role("艺术家", TOWNSFOLK),
        Role("共情者", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("畸形秀演员", OUTSIDER),
        Role("洗脑师", MINION),
        Role("男爵", MINION),
        Role("小恶魔", DEMON),
    )
    return Script(roles, counts)


def make_facts(players, claims):
    return Facts(players=tuple(players), seating=tuple(players), claims=tuple(claims))


def w(script, **role_of):
    return World(dict(role_of), script)


def claims_for(world, players):
    return [role_claim(p, world.role_of[p]) for p in players]


class TestSocialRoles(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]

    def check(self, world, extra):
        return check_world(world, make_facts(self.players, claims_for(world, self.players) + list(extra)))

    def test_savant_free_info(self):
        world = w(self.script, p1="博学者", p2="厨师", p3="镇长", p4="小恶魔", p5="男爵")
        self.assertIsNotNone(self.check(world, [savant_claim("p1", "两条陈述一真一假")]))

    def test_savant_claim_requires_savant(self):
        world = w(self.script, p1="厨师", p2="镇长", p3="厨师", p4="小恶魔", p5="男爵")
        world = w(self.script, p1="厨师", p2="镇长", p3="共情者", p4="小恶魔", p5="男爵")
        self.assertIsNone(self.check(world, [savant_claim("p1", "伪造")]))

    def test_artist_free_info(self):
        world = w(self.script, p1="艺术家", p2="厨师", p3="镇长", p4="小恶魔", p5="男爵")
        self.assertIsNotNone(self.check(world, [artist_claim("p1", "是/否问题")]))

    def test_mutant_madness(self):
        world = w(self.script, p1="畸形秀演员", p2="厨师", p3="镇长", p4="小恶魔", p5="男爵")
        self.assertIsNotNone(self.check(world, [madness_claim("p1", "镇长")]))

    def test_madness_without_source_rejected(self):
        world = w(self.script, p1="厨师", p2="镇长", p3="共情者", p4="小恶魔", p5="男爵")
        self.assertIsNone(self.check(world, [madness_claim("p1", "镇长")]))

    def test_cerenovus_enables_madness(self):
        world = w(self.script, p1="洗脑师", p2="厨师", p3="镇长", p4="小恶魔", p5="男爵")
        self.assertIsNotNone(self.check(world, [madness_claim("p2", "镇长")]))

    def test_philosopher_gains_info_ability(self):
        world = w(self.script, p1="哲学家", p2="厨师", p3="镇长", p4="小恶魔", p5="男爵")
        self.assertIsNotNone(self.check(world, [
            philosopher_claim("p1", "共情者"),
            empath_claim("p1", 1),
        ]))

    def test_philosopher_without_claim_rejected(self):
        world = w(self.script, p1="哲学家", p2="厨师", p3="镇长", p4="小恶魔", p5="男爵")
        self.assertIsNone(self.check(world, [empath_claim("p1", 1)]))


if __name__ == "__main__":
    unittest.main()
