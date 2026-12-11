"""最小验证集：五个机制的语义测试。

覆盖：
1. 共情者：计数 + 邻座（含死亡邻座、越界即聊爆）
2. 洗衣妇：世界相关的可生产性（角色必须在场）+ 登记
3. 投毒者：每期 1 条假信息的预算
4. 陌客：单向放行（只放邪恶侧，不放镇民侧）
5. 数学家：区间计数 [lo, hi]
外加：枚举与边际概率的基本健全性。
"""
from __future__ import annotations

import unittest

from botc_solver import (
    DEMON,
    EVIL,
    GOOD,
    MINION,
    OUTSIDER,
    TOWNSFOLK,
    Facts,
    Role,
    Script,
    World,
    check_world,
    empath_claim,
    mathematician_claim,
    role_claim,
    solve,
    washerwoman_claim,
)
from botc_solver.registration import registration_options


def make_script(counts):
    roles = (
        Role("共情者", TOWNSFOLK),
        Role("洗衣妇", TOWNSFOLK),
        Role("数学家", TOWNSFOLK),
        Role("厨师", TOWNSFOLK),
        Role("镇长", TOWNSFOLK),
        Role("陌客", OUTSIDER),
        Role("酒鬼", OUTSIDER),
        Role("投毒者", MINION),
        Role("间谍", MINION),
        Role("男爵", MINION),
        Role("小恶魔", DEMON),
    )
    return Script(roles, counts)


def make_facts(players, claims, alive=None):
    return Facts(
        players=tuple(players),
        seating=tuple(players),
        claims=tuple(claims),
        alive=frozenset(alive) if alive is not None else None,
    )


def w(script, **role_of):
    return World(dict(role_of), script)


# ======================================================================
# 1. 共情者
# ======================================================================

class TestEmpath(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.roles = [
            role_claim("p1", "共情者"),
            role_claim("p2", "洗衣妇"),
            role_claim("p3", "数学家"),
            role_claim("p4", "投毒者"),
            role_claim("p5", "小恶魔"),
        ]
        self.world = w(
            self.script,
            p1="共情者", p2="洗衣妇", p3="数学家", p4="投毒者", p5="小恶魔",
        )

    def check(self, *extra, world=None, alive=None):
        return check_world(
            world or self.world,
            make_facts(self.players, self.roles + list(extra), alive=alive),
        )

    def test_true(self):
        # 邻座 p2(善) 与 p5(恶) -> 1
        self.assertIsNotNone(self.check(empath_claim("p1", 1)))

    def test_false_but_poisoned(self):
        # 实际 1，报 0：假声明，但投毒者在场 -> 花预算
        sol = self.check(empath_claim("p1", 0))
        self.assertIsNotNone(sol)
        self.assertEqual((sol.malfunctions_lo, sol.malfunctions_hi), (1, 1))

    def test_false_without_poisoner(self):
        # 换掉投毒者 -> 没有预算，假声明必须被拒
        world = w(self.script, p1="共情者", p2="洗衣妇", p3="数学家", p4="男爵", p5="小恶魔")
        self.assertIsNone(self.check(empath_claim("p1", 0), world=world))

    def test_out_of_range_is_impossible(self):
        # 共情者最多报 2；3 是聊爆，连毒都救不了
        self.assertIsNone(self.check(empath_claim("p1", 3)))

    def test_dead_neighbor(self):
        # 只剩 p5 一个存活邻座 -> 报 2 不可能；报 1 正确
        self.assertIsNotNone(self.check(empath_claim("p1", 1), alive={"p1", "p5"}))
        self.assertIsNone(self.check(empath_claim("p1", 2), alive={"p1", "p5"}))


# ======================================================================
# 2. 洗衣妇
# ======================================================================

class TestWasherwoman(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.roles = [
            role_claim("p1", "洗衣妇"),
            role_claim("p2", "共情者"),
            role_claim("p3", "数学家"),
            role_claim("p4", "间谍"),
            role_claim("p5", "小恶魔"),
        ]
        self.world = w(
            self.script,
            p1="洗衣妇", p2="共情者", p3="数学家", p4="间谍", p5="小恶魔",
        )

    def check(self, *extra):
        return check_world(self.world, make_facts(self.players, self.roles + list(extra)))

    def test_true(self):
        self.assertIsNotNone(self.check(washerwoman_claim("p1", "p2", "p4", "共情者")))

    def test_registration(self):
        # p4 是间谍，可被当作镇民 -> 借登记成立；登记不是 malfunction
        sol = self.check(washerwoman_claim("p1", "p4", "p5", "共情者"))
        self.assertIsNotNone(sol)
        self.assertEqual((sol.malfunctions_lo, sol.malfunctions_hi), (0, 0))

    def test_role_not_in_play(self):
        # 厨师在剧本里但不在场 -> 世界相关可生产性失败（聊爆）
        self.assertIsNone(self.check(washerwoman_claim("p1", "p4", "p5", "厨师")))

    def test_same_player(self):
        self.assertIsNone(self.check(washerwoman_claim("p1", "p2", "p2", "共情者")))


# ======================================================================
# 3. 投毒者预算
# ======================================================================

class TestPoisonerBudget(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 5, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6", "p7"]
        self.roles = [
            role_claim("p1", "共情者"),
            role_claim("p2", "洗衣妇"),
            role_claim("p3", "数学家"),
            role_claim("p4", "厨师"),
            role_claim("p5", "镇长"),
            role_claim("p6", "投毒者"),
            role_claim("p7", "小恶魔"),
        ]
        self.world = w(
            self.script,
            p1="共情者", p2="洗衣妇", p3="数学家", p4="厨师",
            p5="镇长", p6="投毒者", p7="小恶魔",
        )

    def check(self, *extra, world=None):
        return check_world(
            world or self.world,
            make_facts(self.players, self.roles + list(extra)),
        )

    def test_one_false_claim_allowed(self):
        # p1 邻座 p2(善)、p7(恶) -> 实际 1；报 0 可用毒解释
        self.assertIsNotNone(self.check(empath_claim("p1", 0)))

    def test_two_false_claims_rejected(self):
        # p1 报 0（假）+ p2 报"p6 或 p7 是厨师"（假）-> 超出 1 个预算
        self.assertIsNone(
            self.check(
                empath_claim("p1", 0),
                washerwoman_claim("p2", "p6", "p7", "厨师"),
            )
        )

    def test_no_poisoner_no_budget(self):
        world = w(
            self.script,
            p1="共情者", p2="洗衣妇", p3="数学家", p4="厨师",
            p5="镇长", p6="男爵", p7="小恶魔",
        )
        self.assertIsNone(self.check(empath_claim("p1", 0), world=world))

    def test_budget_is_per_day(self):
        # 同一条假声明分两天 -> 每天各 1 个预算，成立
        self.assertIsNotNone(
            self.check(
                empath_claim("p1", 0, day=1),
                empath_claim("p1", 0, day=2),
            )
        )
        # 第 1 天有两个不同玩家的假声明 -> 当天超预算
        self.assertIsNone(
            self.check(
                empath_claim("p1", 0, day=1),
                washerwoman_claim("p2", "p6", "p7", "厨师", day=1),
                empath_claim("p1", 0, day=2),
            )
        )


# ======================================================================
# 4. 陌客：单向放行
# ======================================================================

class TestRecluse(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.roles = [
            role_claim("p1", "共情者"),
            role_claim("p2", "陌客"),
            role_claim("p3", "洗衣妇"),
            role_claim("p4", "数学家"),
            role_claim("p5", "男爵"),
            role_claim("p6", "小恶魔"),
        ]
        self.world = w(
            self.script,
            p1="共情者", p2="陌客", p3="洗衣妇",
            p4="数学家", p5="男爵", p6="小恶魔",
        )

    def check(self, *extra):
        return check_world(self.world, make_facts(self.players, self.roles + list(extra)))

    def test_empath_can_count_recluse_as_evil(self):
        # 实际：p2(善) + p6(恶) -> 1；报 2 借陌客登记成立；登记不是 malfunction
        sol = self.check(empath_claim("p1", 2))
        self.assertIsNotNone(sol)
        self.assertEqual((sol.malfunctions_lo, sol.malfunctions_hi), (0, 0))

    def test_empath_true_needs_no_registration(self):
        sol = self.check(empath_claim("p1", 1))
        self.assertIsNotNone(sol)
        self.assertEqual((sol.malfunctions_lo, sol.malfunctions_hi), (0, 0))

    def test_empath_zero_rejected_without_budget(self):
        # 报 0：登记做不到（实际已是 1），又没有投毒者 -> 拒绝
        self.assertIsNone(self.check(empath_claim("p1", 0)))

    def test_recluse_cannot_register_as_townsfolk(self):
        # p3 洗衣妇说"p2 或 p4 是共情者"：陌客不能被当作镇民 -> 假且无预算
        self.assertIsNone(
            self.check(washerwoman_claim("p3", "p2", "p4", "共情者"))
        )

    def test_registration_does_not_consume_poison_budget(self):
        # p1 报 2：借陌客登记（代价 1，不花毒预算）
        # p3 报"p4/p5 是共情者"：假声明（花 1 个毒预算）
        claims = self.roles + [
            empath_claim("p1", 2),
            # p5 在剧本里的角色声明是男爵，但世界是投毒者；邪恶声明自由，不影响
            washerwoman_claim("p3", "p4", "p5", "共情者"),
        ]
        world = w(
            self.script,
            p1="共情者", p2="陌客", p3="洗衣妇",
            p4="数学家", p5="投毒者", p6="小恶魔",
        )
        self.assertIsNotNone(check_world(world, make_facts(self.players, claims)))

        # 没有投毒者 -> p3 的假声明无处解释
        world2 = w(
            self.script,
            p1="共情者", p2="陌客", p3="洗衣妇",
            p4="数学家", p5="男爵", p6="小恶魔",
        )
        self.assertIsNone(check_world(world2, make_facts(self.players, claims)))

    def test_registration_is_one_directional(self):
        recluse = self.script.role("陌客")
        opts = registration_options(recluse, self.script)
        self.assertIn("投毒者", opts["roles"])
        self.assertIn("小恶魔", opts["roles"])
        self.assertNotIn("共情者", opts["roles"])
        self.assertIn(EVIL, opts["team"])

        spy = self.script.role("间谍")
        sopts = registration_options(spy, self.script)
        self.assertIn("共情者", sopts["roles"])
        self.assertNotIn("小恶魔", sopts["roles"])
        self.assertIn(GOOD, sopts["team"])


# ======================================================================
# 5. 数学家：区间计数
# ======================================================================

class TestMathematician(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 1, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5", "p6"]
        self.roles = [
            role_claim("p1", "共情者"),
            role_claim("p2", "陌客"),
            role_claim("p3", "数学家"),
            role_claim("p4", "洗衣妇"),
            role_claim("p5", "男爵"),
            role_claim("p6", "小恶魔"),
        ]
        self.world = w(
            self.script,
            p1="共情者", p2="陌客", p3="数学家",
            p4="洗衣妇", p5="男爵", p6="小恶魔",
        )

    def check(self, n, world=None):
        return check_world(
            world or self.world,
            make_facts(self.players, self.roles + [
                empath_claim("p1", 2),          # 需要陌客登记 -> 1 次 malfunction
                mathematician_claim("p3", n),
            ]),
        )

    def test_exact_interval(self):
        # 登记的 Empath 2 不是 malfunction；没有毒醉源 -> 数学家只能是 0
        self.assertIsNotNone(self.check(0))
        self.assertIsNone(self.check(1))
        self.assertIsNone(self.check(2))

    def test_interval_with_poisoner(self):
        # 有投毒者：0 或 1（可能毒了一个人），不可能是 2
        world = w(
            self.script,
            p1="共情者", p2="陌客", p3="数学家",
            p4="洗衣妇", p5="投毒者", p6="小恶魔",
        )
        self.assertIsNotNone(self.check(0, world=world))
        self.assertIsNotNone(self.check(1, world=world))
        self.assertIsNone(self.check(2, world=world))

    def test_zero_without_malfunction(self):
        # 没有登记、没有投毒者：lo = hi = 0
        world = w(
            self.script,
            p1="共情者", p2="数学家", p3="洗衣妇",
            p4="陌客", p5="男爵", p6="小恶魔",
        )
        roles = [
            role_claim("p1", "共情者"),
            role_claim("p2", "数学家"),
            role_claim("p3", "洗衣妇"),
            role_claim("p4", "陌客"),
            role_claim("p5", "男爵"),
            role_claim("p6", "小恶魔"),
        ]
        facts = make_facts(self.players, roles + [
            empath_claim("p1", 1),
            mathematician_claim("p2", 0),
        ])
        self.assertIsNotNone(check_world(world, facts))

    def test_out_of_interval_even_with_poisoner(self):
        world = w(
            self.script,
            p1="共情者", p2="陌客", p3="数学家",
            p4="洗衣妇", p5="投毒者", p6="小恶魔",
        )
        # 区间是 [1, 2]，3 落在区间外 -> 即使有投毒者也不能自洽
        self.assertIsNone(self.check(3, world=world))


# ======================================================================
# 6. 枚举 / 边际
# ======================================================================

class TestEnumeration(unittest.TestCase):
    def setUp(self):
        self.script = make_script({TOWNSFOLK: 3, OUTSIDER: 0, MINION: 1, DEMON: 1})
        self.players = ["p1", "p2", "p3", "p4", "p5"]
        self.claims = [
            role_claim("p1", "共情者"),
            role_claim("p2", "洗衣妇"),
            role_claim("p3", "数学家"),
            role_claim("p4", "厨师"),
            role_claim("p5", "镇长"),
            empath_claim("p1", 1),
            mathematician_claim("p3", 0),
        ]

    def test_empath_invariant(self):
        sols = solve(self.script, make_facts(self.players, self.claims))
        self.assertTrue(sols)
        for s in sols:
            if s.world.team_of("p1") != GOOD:
                continue
            evil_neighbors = sum(
                1 for q in ("p2", "p5") if s.world.team_of(q) == EVIL
            )
            if evil_neighbors == 1:
                continue
            # 邻座数量不是 1 时，可能是 p1 被毒，也可能是邻座的间谍/陌客登记
            self.assertIn(evil_neighbors, (0, 2))
            self.assertTrue(
                s.world.has_role("投毒者")
                or any(s.world.role_of[q] in ("间谍", "陌客") for q in ("p2", "p5"))
            )

    def test_marginals(self):
        sols = solve(self.script, make_facts(self.players, self.claims))
        from botc_solver.engine import marginals
        m = marginals(sols, tuple(self.players))
        self.assertEqual(set(m), set(self.players))
        self.assertTrue(all(0.0 <= v <= 1.0 for v in m.values()))
        # p1 可以是邪恶的（此时他的声明自由），所以概率不应是 0 或 1
        self.assertGreater(m["p1"], 0.0)
        self.assertLess(m["p1"], 1.0)

    def test_chat_blow_implies_evil(self):
        # p1 声称共情者却报 3：聊爆。
        # 所有"p1 为善"的世界都会被 check_world 拒绝 -> p1 在所有解里必为恶。
        claims = [
            role_claim("p1", "共情者"),
            role_claim("p2", "洗衣妇"),
            role_claim("p3", "数学家"),
            role_claim("p4", "厨师"),
            role_claim("p5", "镇长"),
            empath_claim("p1", 3),
        ]
        sols = solve(self.script, make_facts(self.players, claims))
        self.assertTrue(sols)
        self.assertTrue(all(s.world.team_of("p1") == EVIL for s in sols))


if __name__ == "__main__":
    unittest.main()
