"""暗流涌动剩余信息角色 + 男爵设置调整。"""
from __future__ import annotations

import unittest

from botc_solver import (
    DEMON,
    MINION,
    OUTSIDER,
    TOWNSFOLK,
    DeathLedger,
    Facts,
    Role,
    Script,
    World,
    check_world,
    chef_claim,
    empath_claim,
    fortuneteller_claim,
    investigator_claim,
    librarian_claim,
    role_claim,
    slayer_claim,
    solve,
    undertaker_claim,
    virgin_nomination_claim,
)


def make_script(counts):
    roles = (
        Role("洗衣妇", TOWNSFOLK),
        Role("图书管理员", TOWNSFOLK),
        Role("调查员", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("共情者", TOWNSFOLK),
        Role("占卜师", TOWNSFOLK),
        Role("送葬者", TOWNSFOLK),
        Role("僧侣", TOWNSFOLK),
        Role("守鸦人", TOWNSFOLK),
        Role("贞洁者", TOWNSFOLK),
        Role("猎手", TOWNSFOLK),
        Role("士兵", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("管家", OUTSIDER),
        Role("酒鬼", OUTSIDER),
        Role("陌客", OUTSIDER),
        Role("圣徒", OUTSIDER),
        Role("投毒者", MINION),
        Role("间谍", MINION),
        Role("红唇女郎", MINION),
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


class TestChef(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]

    def test_true(self):
        world = w(self.script, p1="厨师", p2="共情者", p3="镇长", p4="小恶魔", p5="男爵")
        facts = make_facts(self.players, claims_for(world, self.players) + [chef_claim("p1", 1)])
        self.assertIsNotNone(check_world(world, facts))

    def test_false_rejected(self):
        world = w(self.script, p1="厨师", p2="共情者", p3="镇长", p4="小恶魔", p5="男爵")
        facts = make_facts(self.players, claims_for(world, self.players) + [chef_claim("p1", 0)])
        self.assertIsNone(check_world(world, facts))

    def test_registration_can_change_pairs(self):
        # p5 是陌客；实际 0 对，但陌客可被当作邪恶 -> 1 对
        world = w(self.script, p1="厨师", p2="共情者", p3="镇长", p4="小恶魔", p5="陌客")
        facts = make_facts(self.players, claims_for(world, self.players) + [chef_claim("p1", 1)])
        self.assertIsNotNone(check_world(world, facts))


class TestInvestigator(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(
            self.script,
            p1="调查员", p2="共情者", p3="镇长", p4="间谍", p5="小恶魔",
        )

    def test_true(self):
        facts = make_facts(
            self.players,
            claims_for(self.world, self.players)
            + [investigator_claim("p1", "p4", "p2", "间谍")],
        )
        self.assertIsNotNone(check_world(self.world, facts))

    def test_false_rejected(self):
        facts = make_facts(
            self.players,
            claims_for(self.world, self.players)
            + [investigator_claim("p1", "p2", "p3", "间谍")],
        )
        self.assertIsNone(check_world(self.world, facts))


class TestLibrarian(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.world = w(
            self.script,
            p1="图书管理员", p2="共情者", p3="镇长",
            p4="陌客", p5="男爵", p6="小恶魔",
        )

    def test_true(self):
        facts = make_facts(
            self.players,
            claims_for(self.world, self.players)
            + [librarian_claim("p1", "p4", "p2", "陌客")],
        )
        self.assertIsNotNone(check_world(self.world, facts))

    def test_false_rejected(self):
        facts = make_facts(
            self.players,
            claims_for(self.world, self.players)
            + [librarian_claim("p1", "p2", "p3", "陌客")],
        )
        self.assertIsNone(check_world(self.world, facts))

    def test_zero_outsiders(self):
        script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        players = ["p1", "p2", "p3", "p4", "p5"]
        world = w(script, p1="图书管理员", p2="共情者", p3="镇长", p4="小恶魔", p5="男爵")
        facts = make_facts(players, claims_for(world, players) + [librarian_claim("p1")])
        self.assertIsNotNone(check_world(world, facts))


class TestBaronSetup(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]

    def test_baron_creates_two_outsiders(self):
        world_claims = [
            role_claim("p1", "厨师"),
            role_claim("p2", "陌客"),
            role_claim("p3", "圣徒"),
            role_claim("p4", "男爵"),
            role_claim("p5", "小恶魔"),
        ]
        sols = solve(self.script, make_facts(self.players, world_claims))
        self.assertTrue(sols)
        self.assertTrue(all("男爵" in s.world.role_of.values() for s in sols))

    def test_no_baron_keeps_three_townsfolk(self):
        claims = [
            role_claim("p1", "厨师"),
            role_claim("p2", "共情者"),
            role_claim("p3", "镇长"),
            role_claim("p4", "红唇女郎"),
            role_claim("p5", "小恶魔"),
        ]
        sols = solve(self.script, make_facts(self.players, claims))
        self.assertTrue(sols)
        self.assertTrue(all("男爵" not in s.world.role_of.values() for s in sols))


class TestFortuneteller(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(
            self.script,
            p1="占卜师", p2="共情者", p3="镇长", p4="小恶魔", p5="男爵",
        )

    def check(self, extra, world=None, players=None):
        world = world or self.world
        players = players or self.players
        return check_world(
            world,
            Facts(players=tuple(players), seating=tuple(players),
                  claims=tuple(claims_for(world, players) + list(extra))),
        )

    def test_demon_in_pair(self):
        self.assertIsNotNone(self.check([fortuneteller_claim("p1", "p4", "p2", True)]))

    def test_no_demon_pair(self):
        # 两人都不是恶魔；干扰项可以在 p1，答案"否"
        self.assertIsNotNone(self.check([fortuneteller_claim("p1", "p2", "p3", False)]))

    def test_red_herring_yes(self):
        self.assertIsNotNone(self.check([fortuneteller_claim("p1", "p2", "p3", True)]))

    def test_no_but_demon_in_pair_rejected(self):
        self.assertIsNone(self.check([fortuneteller_claim("p1", "p4", "p2", False)]))

    def test_red_herring_must_be_consistent(self):
        # 两个"是"的配对不相交 -> 同一个干扰项不可能同时在两对里
        script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        world = w(
            script,
            p1="占卜师", p2="共情者", p3="镇长",
            p4="洗衣妇", p5="男爵", p6="小恶魔",
        )
        self.assertIsNone(self.check(
            [
                fortuneteller_claim("p1", "p2", "p3", True),
                fortuneteller_claim("p1", "p4", "p1", True),
            ],
            world=world, players=players,
        ))


class TestUndertaker(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(
            self.script,
            p1="送葬者", p2="厨师", p3="僧侣", p4="小恶魔", p5="男爵",
        )

    def check(self, ledger, extra):
        return check_world(
            self.world,
            Facts(players=tuple(self.players), seating=tuple(self.players),
                  claims=tuple(claims_for(self.world, self.players) + list(extra)),
                  ledger=ledger),
        )

    def test_true(self):
        ledger = DeathLedger(executions={1: ("p2", True)})
        self.assertIsNotNone(self.check(ledger, [undertaker_claim("p1", "厨师", day=2)]))

    def test_false_rejected(self):
        ledger = DeathLedger(executions={1: ("p2", True)})
        self.assertIsNone(self.check(ledger, [undertaker_claim("p1", "镇长", day=2)]))

    def test_no_execution(self):
        ledger = DeathLedger(night_deaths={1: ("p2",)})
        self.assertIsNone(self.check(ledger, [undertaker_claim("p1", "厨师", day=2)]))


class TestSlayer(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(
            self.script,
            p1="猎手", p2="厨师", p3="僧侣", p4="小恶魔", p5="男爵",
        )

    def check(self, ledger, extra):
        return check_world(
            self.world,
            Facts(players=tuple(self.players), seating=tuple(self.players),
                  claims=tuple(claims_for(self.world, self.players) + list(extra)),
                  ledger=ledger),
        )

    def test_hit_demon(self):
        ledger = DeathLedger(day_deaths={1: ("p4",)})
        self.assertIsNotNone(self.check(ledger, [slayer_claim("p1", "p4", True, day=1)]))

    def test_hit_non_demon_rejected(self):
        ledger = DeathLedger(day_deaths={1: ("p2",)})
        self.assertIsNone(self.check(ledger, [slayer_claim("p1", "p2", True, day=1)]))

    def test_miss_non_demon(self):
        self.assertIsNotNone(self.check(DeathLedger(), [slayer_claim("p1", "p2", False, day=1)]))

    def test_game_should_end_after_demon_shot(self):
        ledger = DeathLedger(day_deaths={1: ("p4",)}, night_deaths={2: ("p1",)})
        self.assertIsNone(self.check(ledger, [slayer_claim("p1", "p4", True, day=1)]))


class TestVirgin(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(
            self.script,
            p1="贞洁者", p2="厨师", p3="僧侣", p4="小恶魔", p5="男爵",
        )

    def check(self, ledger, extra):
        return check_world(
            self.world,
            Facts(players=tuple(self.players), seating=tuple(self.players),
                  claims=tuple(claims_for(self.world, self.players) + list(extra)),
                  ledger=ledger),
        )

    def test_townsfolk_nominator_executed(self):
        ledger = DeathLedger(executions={1: ("p2", True)})
        self.assertIsNotNone(
            self.check(ledger, [virgin_nomination_claim("p1", "p2", day=1)])
        )

    def test_townsfolk_nominator_without_execution_rejected(self):
        self.assertIsNone(
            self.check(DeathLedger(), [virgin_nomination_claim("p1", "p2", day=1)])
        )

    def test_minion_nominator_no_trigger(self):
        self.assertIsNotNone(
            self.check(DeathLedger(), [virgin_nomination_claim("p1", "p5", day=1)])
        )


class TestDrunk(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.claims = [
            role_claim("p1", "共情者"),
            role_claim("p2", "厨师"),
            role_claim("p3", "洗衣妇"),
            role_claim("p4", "镇长"),
            role_claim("p5", "小恶魔"),
            role_claim("p6", "男爵"),
        ]

    def test_drunk_identified(self):
        # 只有 p1 是酒鬼时，p1 的“共情者报 0”才可以不约束世界
        claims = self.claims + [empath_claim("p1", 0)]
        sols = solve(self.script, make_facts(self.players, claims))
        self.assertTrue(sols)
        self.assertTrue(any(s.world.role_of["p1"] == "酒鬼" for s in sols))

    def test_drunk_info_must_match_fake_role(self):
        claims = self.claims + [undertaker_claim("p1", "小恶魔", day=1)]
        sols = solve(self.script, make_facts(self.players, claims))
        self.assertFalse(sols)


class TestButlerVote(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.world = w(
            self.script,
            p1="管家", p2="厨师", p3="僧侣", p4="小恶魔", p5="男爵",
        )

    def test_butler_vote_needs_another_voter(self):
        facts = Facts(
            players=tuple(self.players), seating=tuple(self.players),
            claims=tuple(claims_for(self.world, self.players)),
            votes={1: ("p1",)},
        )
        self.assertIsNone(check_world(self.world, facts))

    def test_butler_vote_with_master(self):
        facts = Facts(
            players=tuple(self.players), seating=tuple(self.players),
            claims=tuple(claims_for(self.world, self.players)),
            votes={1: ("p1", "p2")},
        )
        self.assertIsNotNone(check_world(self.world, facts))


class TestScarletWoman(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.world = w(
            self.script,
            p1="红唇女郎", p2="厨师", p3="洗衣妇",
            p4="僧侣", p5="小恶魔", p6="陌客",
        )

    def check(self, ledger):
        return check_world(
            self.world,
            Facts(players=tuple(self.players), seating=tuple(self.players),
                  claims=tuple(claims_for(self.world, self.players)), ledger=ledger),
        )

    def test_demon_succession(self):
        # D1 恶魔被处决；5 人存活 -> 红唇女郎变成恶魔，N2 继续杀人
        ledger = DeathLedger(
            executions={1: ("p5", True)},
            night_deaths={2: ("p2",)},
        )
        self.assertIsNotNone(self.check(ledger))

    def test_too_few_alive_no_succession(self):
        script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        players = ["p1", "p2", "p3", "p4", "p5"]
        world = w(
            script,
            p1="红唇女郎", p2="厨师", p3="僧侣", p4="小恶魔", p5="男爵",
        )
        ledger = DeathLedger(
            night_deaths={1: ("p2",), 2: ("p3",)},
            executions={1: ("p4", True)},
        )
        facts = Facts(players=tuple(players), seating=tuple(players),
                      claims=tuple(claims_for(world, players)), ledger=ledger)
        self.assertIsNone(check_world(world, facts))

    def test_game_ends_when_new_demon_dies(self):
        ledger = DeathLedger(
            executions={1: ("p5", True), 2: ("p1", True)},
            night_deaths={2: ("p2",), 3: ("p3",)},
        )
        self.assertIsNone(self.check(ledger))


if __name__ == "__main__":
    unittest.main()
