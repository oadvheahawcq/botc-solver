# 最小验证集：BOTC 逻辑求解器（五种机制）

这是把前面讨论的语义落成可运行代码的**最小验证集**。目标不是完整求解器，而是验证五类机制能被统一建模、且互不打架：

| # | 机制 | 角色 | 验证点 |
|---|---|---|---|
| 1 | 计数 + 邻座 | 共情者 | 邻座人数、死亡邻座、越界即聊爆 |
| 2 | 世界相关的可生产性 | 洗衣妇 | 报的角色必须**在场**；两名玩家必须不同 |
| 3 | 预算 | 投毒者 | 每个毒期至多 1 条假信息 |
| 4 | 单向登记 | 陌客 | 角色/类型只放邪恶侧；阵营真值为善、可登记为恶 |
| 5 | 区间计数 | 数学家 | `[lo, hi]`，声明落在区间内才自洽 |

> 数学家的官方口径（`raw/char_数学家.wiki`）：登记被当作邪恶也算 malfunction；但"中毒的共情者恰好给出了正确信息"不算。本模型按"是否真的出错"计数，与之一致；同一玩家一天最多算 1 次（用 set 归并）。

## 目录

```
solver/
├── botc_solver/
│   ├── model.py          # 玩家/角色/剧本/声明/世界/死亡账本
│   ├── registration.py   # 陌客、间谍的登记范围（单向）
│   ├── claims.py         # 声明求值：true / false / impossible + 代价
│   ├── death.py          # D1+D2 生死：账本、死因分配、处决、胜负
│   └── engine.py         # 枚举、检查、预算、区间、角色分配输出
├── tests/test_minimal.py # 26 个基础语义测试
├── tests/test_death.py   # 14 个 D1 生死测试
├── tests/test_death_d2.py# 11 个 D2 生死测试
├── tests/test_death_d3.py# 6 个 D3a（珀）测试
├── tests/test_death_pukka.py # 8 个 D3b（普卡）测试
├── tests/test_death_professor.py # 7 个 D3c（教授）测试
├── tests/test_death_zombuul.py # 8 个 D3d（僵怖）测试
├── tests/test_death_triggers.py # 12 个 D3e（死亡触发）测试
├── tests/test_death_d3f.py # 7 个 D3f（月之子/心上人）测试
├── tests/test_dark_script.py # 32 个 D4（暗流）测试
├── tests/test_snv_info.py # 11 个 D5（梦殒信息）测试
├── tests/test_bmr_effects.py # 12 个 D6（黯月效果）测试
├── tests/test_bmr_effects2.py # 12 个 D6b/D6c（黯月）测试
├── tests/test_snv_lunatic.py # 2 个 D6c（疯子）测试
├── tests/test_snv_effects.py # 9 个 D6d（涡流/诺-达鲺/卖花女孩等）测试
├── tests/test_snv_more.py # 8 个 D6e（公告员/杂耍/亡骨魔/镜像双子）测试
├── tests/test_snv_dreamer.py # 6 个 D6f（筑梦师/吟游诗人）测试
├── tests/test_bmr_final.py # 6 个 D6g（女巫/侍女）测试
├── tests/test_bmr_grandmother.py # 3 个 D6h（祖母连带）测试
├── tests/test_role_timeline.py # 3 个 D7a（角色变化时间轴）测试
├── tests/test_barber.py # 2 个 D7b（理发师）测试
├── tests/test_snake_charmer.py # 2 个 D7c（舞蛇人）测试
├── tests/test_fang_gu.py # 2 个 D7d（方古）测试
├── tests/test_pit_hag.py # 2 个 D7e（麻脸巫婆）测试
├── tests/test_snv_social.py # 8 个 D8（博学者/艺术家/畸形秀演员/洗脑师/哲学家）测试
├── tests/test_coverage.py # 1 个 D9（72 角色覆盖）测试
├── tests/test_puzzle_snv.py # 1 个 D10（12 人梦殒谜题回归）测试
├── tests/test_role_changes_module.py # 6 个 D11（角色/阵营分离、角色变化模块）测试
├── tests/test_pit_hag_good_witch.py # 1 个 D11（善良女巫）测试
├── demo.py               # 5 人局演示
├── demo_death.py         # 生死演示（只输出初始角色）
└── README.md
```

## 运行

```bash
# 在 solver/ 目录下
python -m unittest discover -s tests -t . -v
python demo.py
python demo_death.py
```

## 核心语义

### 三值求值 + 代价

```python
evaluate_info(claim, world, facts) -> ClaimEval(status, cost)
```

| status | 含义 | 求解器动作 |
|---|---|---|
| `true` | 该角色的合法信息 | `cost=0` 无需解释；`cost=1` 必须借登记 |
| `false` | 合法但为假 | 需要"借口"：被毒 / 被醉 |
| `impossible` | 该角色**说不出**这句话（聊爆） | 直接否定该世界，**任何借口都救不了** |

这条区分是关键：中毒只能让信息**在合法域内**出错。共情者被毒也报不出 3，洗衣妇被毒也报不了不在场的角色。

### 预算（投毒者）

每个毒期（`Claim.day`）至多让 1 名善良玩家的能力失效：

```
len(需要借口的善良玩家) <= 1   # 投毒者在场时
```

假声明按**玩家**归并（同一玩家同一天的多条声明算一次毒），不是按条数。

### 登记（陌客 / 间谍）

单向范围：

| 角色 | 阵营 | 类型 | 角色（具体） |
|---|---|---|---|
| 陌客 | 善(真) / 恶(登记) | 外来者(真) / 爪牙 / 恶魔 | 陌客(真) / 任意爪牙或恶魔（**不含镇民**） |
| 间谍 | 恶(真) / 善(登记) | 爪牙(真) / 镇民 / 外来者 | 间谍(真) / 任意镇民或外来者（**不含恶魔**） |

声明断言的值落在范围内 → 可成立；否则就是假。登记是**逐条声明**的，不是"这个玩家整体自由"。

### 数学家：区间

```
lo = 必须被解释的 malfunction 数（假声明 + 需登记才为真的声明）
hi = lo + (投毒者在场且没有被用来解释假声明 ? 1 : 0)
```

`lo..hi` 是"可能发生的 malfunction 数"的区间；数学家报的数落在区间内即可自洽。毒口是匿名的，所以只能给区间，不能给点值——这正是"单一视角善良玩家能认知到的信息"。

## 生死模型（D1 + D2，只输出初始角色）

求解目标是**所有自洽的初始角色分配**，不是概率、也不是完整历史。拿到初始角色后，死因/保护/替死这些世界线细节由玩家自行还原——所以求解器只需要判定"是否存在一条自洽世界线"，不需要把历史打印出来。

```python
from botc_solver import solve_roles

worlds = solve_roles(script, facts)
# [{'p1': '共情者', 'p2': '洗衣妇', ...}, ...]
```

> `Claim.day` 视为**信息所属的夜晚/白天**（例如第 2 夜的信息填 `day=2`）。如果玩家延迟到第 3 天才报告，仍填 `day=2`，否则会被"死后不能再获得新信息"误拒。

### 账本

```python
DeathLedger(
    night_deaths={1: ("p3",)},        # N1：p3 死亡（黎明宣布）
    executions={2: ("p4", True)},     # D2：p4 被处决并死亡
)
```

`executions` 的第二项是"是否真的死亡"——当前只支持 `True`；"处决成功但存活"留给后续（魔鬼代言人/和平主义者/弄臣）。

### D1 规则

| 机制 | D1 行为 |
|---|---|
| 夜晚死亡 | 只能由小恶魔造成，每夜至多 1 刀 |
| 士兵 | 免疫恶魔；但被投毒者毒了就可以死（官方例子） |
| 0 死亡 | 士兵免疫 / 僧侣保护 / 镇长替死（替给已死玩家）/ 无解释则拒绝 |
| 处决 | 一律致死；士兵也不能免疫处决 |
| 声明 | 玩家在 N_d 死亡仍算"当夜行动过"；死在 N_d 之前则第 d 天不可能有该信息 |
| 胜负 | 所有恶魔真的死亡 / 只剩 2 人 / 镇长 3 人且当天无人被处决 |

### D1 假设（已知边界）

- **账本完整**：缺省的夜晚 = 无人死亡；缺省的天 = 无人被处决。
- **信息角色在恶魔之前行动**：当夜被杀仍拿到当夜信息。
- **小恶魔不自杀传位、不刀已死玩家**；珀/普卡/Zombuul/复活/假死留待后续。
- **不建模**角色变化、处决免死、醉酒。
- 0 死亡的"镇长替死"只在**已有一名死亡玩家**时可解释（替给死者 → 无人死亡）。

### D1 测试

| 测试 | 验证 |
|---|---|
| `test_night_death_ok` | 小恶魔夜杀成立 |
| `test_soldier_cannot_die_to_demon` | 士兵免疫恶魔 |
| `test_poisoned_soldier_can_die` | 被毒的士兵可以死 |
| `test_mayor_can_die_if_storyteller_does_not_redirect` | 镇长可以不被替死 |
| `test_zero_death_requires_explanation` | 无人死亡必须有解释 |
| `test_zero_death_with_monk/soldier` | 僧侣/士兵解释 0 死亡 |
| `test_execution_kills_soldier` | 处决穿透士兵免疫 |
| `test_execution_of_demon_ends_game` | 恶魔被处决后账本不能继续 |
| `test_evil_win_at_two_alive` | 只剩 2 人时游戏已结束 |
| `test_claim_after_death_is_impossible` | 死后不能再获得新信息 |
| `test_claim_on_death_night_is_allowed` | 死亡当夜的信息仍有效 |
| `test_empath_neighbors_skip_dead` | 共情者的邻座按死亡账本跳过死者 |
| `test_role_assignments_only` | 输出只有初始角色 |

### D2：额外击杀与双杀

| 机制 | 行为 |
|---|---|
| 刺客 | 每局一次，夜间额外一刀；无视士兵/僧侣 |
| 教父 | 前一个白天有外来者死于处决 → 夜间额外一刀 |
| 造谣者 | 在场且存活 → 夜间可额外一刀（假定当天声明为真） |
| 沙巴洛斯 | 每夜 2 刀 |
| 死因分配 | 每晚把死者分配给恶魔/刺客/教父/造谣者，受容量与保护约束 |
| 0 死亡 | 恶魔刀数必须全部被挡：士兵/僧侣/镇长替死 |

D2 测试：

| 测试 | 验证 |
|---|---|
| `test_two_kills_ok` | 沙巴洛斯双杀 |
| `test_one_death_needs_block` | 双杀夜只死一个需要保护 |
| `test_zero_deaths_needs_two_blocks` | 双杀夜 0 死亡需要两次保护 |
| `test_zero_deaths_with_one_block_rejected` | 一次保护不够 |
| `test_soldier_death_needs_non_demon_source` | 士兵死亡需要非恶魔来源 |
| `test_assassin_kills_soldier` | 刺客无视士兵免疫 |
| `test_no_assassin_means_no_soldier_death` | 没有刺客时士兵不能死于恶魔 |
| `test_outsider_execution_enables_extra_kill` | 教父条件 |
| `test_town_execution_does_not_enable` | 镇民处决不触发教父 |
| `test_gossip_extra_kill` | 造谣者额外击杀 |
| `test_no_gossip_two_deaths_rejected` | 没有造谣者时 2 死不成立 |

### D3a：珀的蓄力

| 规则 | 行为 |
|---|---|
| N1 | 不行动，0 刀，且不算"没有选择" |
| 前一夜 0 刀 | 本夜必须 3 刀 |
| 否则 | 本夜 0 或 1 刀；选 0 会让下一夜变成 3 刀 |

实现：`po_sequences(nights)` 生成合法刀数序列，`deaths_ok` 对每个序列调用 `night_ok(demon_capacity=...)`。

测试：`tests/test_death_d3.py`（6 个）：

| 测试 | 验证 |
|---|---|
| `test_sequences` | 三夜的合法刀数序列 |
| `test_skip_n2` | N2 可以不杀 |
| `test_three_on_n2_rejected` | N2 不可能直接 3 刀 |
| `test_three_after_zero` | N2 不杀 → N3 三刀 |
| `test_three_after_one_rejected` | N2 杀 1 → N3 不能 3 刀 |
| `test_one_kill` | 常规 1 刀 |

### D3b：普卡的延迟死亡

| 规则 | 行为 |
|---|---|
| N1 | 只下毒，不造成死亡 |
| N_i（i≥2） | 上一夜被下毒者死亡；今夜的新目标留到下一夜 |
| 士兵 | 免疫普卡的毒；除非前一夜被投毒者毒了 |
| 0 死亡 | 需要解释：士兵/僧侣/镇长替死，或上一夜的目标已经提前死亡 |

实现：`demon_kills(world, day)` 对普卡返回 `N1=0 / 之后=1`；`allowed()` 检查死者在上一夜是否在场；`block_capacity()` 增加“目标提前死亡”这一种落空方式。

测试：`tests/test_death_pukka.py`（8 个）：

| 测试 | 验证 |
|---|---|
| `test_delayed_death` | N1 下毒、N2 死 |
| `test_n1_cannot_kill` | N1 不造成死亡 |
| `test_n2_zero_death_needs_block` | 无保护时 N2 必有人死 |
| `test_n2_zero_death_with_soldier/monk` | 士兵/僧侣解释 0 死 |
| `test_soldier_needs_poisoner` | 士兵免疫普卡 |
| `test_soldier_dies_if_poisoned` | 被毒士兵可以死 |
| `test_delayed_death_target_died_early` | 目标提前死亡 -> 延迟死亡落空 |

### D3c：教授复活

| 规则 | 行为 |
|---|---|
| 触发 | 教授在场、当夜活着；目标已死且是**镇民** |
| 次数 | 每局一次 |
| 效果 | 目标在黎明复活；可以再次获得信息、再次死亡、再次被处决 |
| 非法 | 没有教授 / 目标不是镇民 / 目标还活着 / 复活两次 |

实现：`DeathLedger.revivals` + `build_life()` 生成每个玩家的生命时间轴；`validate_revivals()` 校验教授条件。所有存活判断（夜晚死亡、处决、共情者邻座、胜负）都改走 `Life`，不再假设“一人只死一次”。

测试：`tests/test_death_professor.py`（7 个）：

| 测试 | 验证 |
|---|---|
| `test_revive_townsfolk` | 教授复活镇民成立 |
| `test_revived_player_can_get_info_again` | 复活后仍能获得信息 |
| `test_no_professor_rejected` | 没有教授不能复活 |
| `test_revive_outsider_rejected` | 外来者不能复活 |
| `test_revive_living_rejected` | 活人不能复活 |
| `test_revived_player_can_die_again` | 复活后可以再死 |
| `test_two_revivals_rejected` | 一局只能复活一次 |

### D3d：僵怖假死

| 规则 | 行为 |
|---|---|
| 首次死亡 | 仍存活，但被当作死亡（`actual=true, appears=false`） |
| 第二次死亡 | 真死；善良胜 |
| 攻击 | 前一个白天有人死（含僵怖自己的假死）→ 不攻击；否则攻击 |
| 处决 | 假死后不能再被处决致死；已死玩家可以被处决（`died=false`，无死亡） |
| 胜负 | 善良胜看 `actual`；邪恶胜/镇长看 `appears` |

实现：`Life` 拆成 `actual` / `appears`；`build_life()` 对僵怖的首次死亡做假死；`demon_kills()` 的僵怖分支检查前一日处决。

测试：`tests/test_death_zombuul.py`（8 个）：

| 测试 | 验证 |
|---|---|
| `test_first_death_is_fake` | 首次死亡假死，游戏继续 |
| `test_fake_dead_cannot_be_executed_again` | 假死后不能再被处决致死 |
| `test_second_death_needs_extra_source` | 第二次死亡需要额外击杀来源 |
| `test_second_death_by_assassin` | 刺客可以真杀假死僵怖 |
| `test_no_attack_after_day_death` | 白天有人死 -> 当夜不攻击 |
| `test_attacks_when_no_day_death` | 白天无人死 -> 当夜攻击 |
| `test_dead_player_execution_lets_it_attack` | 处决已死玩家（无死亡）-> 当夜攻击 |
| `test_fake_dead_zombuul_not_a_neighbor` | 假死僵怖不算共情者邻座 |

### D3e：死亡触发

| 角色 | 触发 | 实现 |
|---|---|---|
| **守鸦人** | 夜间死亡 → 得知一名玩家的角色 | `ravenkeeper` 声明；要求真的在该夜死亡 |
| **贤者** | 被恶魔杀死 → 得知两名玩家，其中一名是恶魔 | `sage` 声明；`deaths_ok` 强制该死亡由恶魔造成 |
| **圣徒** | 死于处决 → 阵营落败 | `check_triggers`：账本不能在处决之后继续 |
| **呆瓜** | 得知死讯后指到邪恶 → 阵营落败 | `klutz` 声明；`check_triggers` 检查游戏是否在该天结束 |

测试：`tests/test_death_triggers.py`（12 个）：

| 测试 | 验证 |
|---|---|
| `TestRavenkeeper.test_true` | 守鸦人夜间死亡后的角色信息成立 |
| `test_false_claim_rejected` | 假信息被拒 |
| `test_must_have_died_at_night` | 没死不能说自己是守鸦人 |
| `test_recluse_registration` | 陌客可被登记成恶魔 |
| `TestSage.test_true` | 贤者的两人含恶魔 |
| `test_false_claim_rejected` | 两人都不含恶魔 |
| `TestSaint.test_saint_execution_ends_game` | 圣徒被处决后游戏结束 |
| `test_no_phases_after_saint_loss` | 圣徒死后账本不能继续 |
| `TestKlutz.test_klutz_hits_evil_ends_game` | 呆瓜指到邪恶 |
| `test_no_phases_after_klutz_loss` | 呆瓜败北后账本不能继续 |
| `test_klutz_hits_good_no_loss` | 呆瓜指到善良无事 |
| `test_klutz_must_be_dead` | 没得知死讯不能指人 |

### D3f：月之子 / 心上人

| 角色 | 触发 | 实现 |
|---|---|---|
| **月之子** | 得知死讯 → 公开选一名存活玩家；若善良，下一夜死亡 | `moonchild` 声明；`night_ok` 增加 `moonchild` 死亡来源 |
| **心上人** | 死亡 → 一名玩家永久醉酒 | 死亡后每天 +1 条"可假信息"预算 |

测试：`tests/test_death_d3f.py`（7 个）：

| 测试 | 验证 |
|---|---|
| `test_good_target_dies_next_night` | 月之子选中善良人 -> 下一夜死 |
| `test_good_target_must_die` | 善良目标没死 -> 不自洽 |
| `test_evil_target_no_death` | 选中邪恶 -> 不需要死亡 |
| `test_moonchild_must_learn_death` | 没得知死讯不能指人 |
| `test_sweetheart_death_gives_drunk_budget` | 心上人死后多一条假信息预算 |
| `test_no_sweetheart_no_budget` | 没有心上人 -> 假信息被拒 |
| `test_alive_sweetheart_no_budget` | 心上人还活着 -> 没有醉酒预算 |

### D4：暗流涌动信息角色（第一批）

| 角色 | 能力 | 实现 |
|---|---|---|
| **厨师** | 首夜得知邻座邪恶对数量 | `chef` 声明；圆环 DP 处理陌客/间谍登记 |
| **调查员** | 首夜得知两名玩家之一是一名爪牙 | `investigator` 声明；复用“两玩家 + 类型角色”求值 |
| **图书管理员** | 首夜得知两名玩家之一是一名外来者，或“0 外来者” | `librarian` 声明；支持 `(None,None,None)` |
| **男爵** | 设置调整 `[+2 外来者]` | `effective_counts()`：在场男爵 -> 镇民 -2、外来者 +2 |

测试：`tests/test_dark_script.py`（10 个）：

| 测试 | 验证 |
|---|---|
| `TestChef.test_true` | 厨师邻座邪恶对数 |
| `test_false_rejected` | 假对数被拒 |
| `test_registration_can_change_pairs` | 陌客登记改变对数 |
| `TestInvestigator.test_true` | 调查员指出爪牙 |
| `test_false_rejected` | 两人都不是该爪牙 |
| `TestLibrarian.test_true` | 图书管理员指出外来者 |
| `test_false_rejected` | 两人都不是该外来者 |
| `test_zero_outsiders` | “0 外来者”成立 |
| `TestBaronSetup.test_baron_creates_two_outsiders` | 男爵把 3 镇民变 1 镇民 + 2 外来者 |
| `test_no_baron_keeps_three_townsfolk` | 无男爵保持 3 镇民 |

### D4b：占卜师 / 送葬者

| 角色 | 能力 | 实现 |
|---|---|---|
| **占卜师** | 每夜选两名玩家，得知其中是否有恶魔 | `fortuneteller` 声明；干扰项全局一致性；陌客可被登记为恶魔 |
| **送葬者** | 每夜得知当天被处决者的角色 | `undertaker` 声明；检查前一天的处决记录；支持登记 |

测试：新增 8 个：

| 测试 | 验证 |
|---|---|
| `TestFortuneteller.test_demon_in_pair` | 恶魔在配对中 -> 是 |
| `test_no_demon_pair` | 两人都不是恶魔 -> 否 |
| `test_red_herring_yes` | 干扰项解释“是” |
| `test_no_but_demon_in_pair_rejected` | 恶魔在配对却答否 -> 拒绝 |
| `test_red_herring_must_be_consistent` | 两个不相交的“是”无法共享同一个干扰项 |
| `TestUndertaker.test_true` | 送葬者得知被处决者角色 |
| `test_false_rejected` | 错误角色被拒 |
| `test_no_execution` | 前一天没有处决 -> 不能报角色 |

### D4c：猎手 / 贞洁者

| 角色 | 能力 | 实现 |
|---|---|---|
| **猎手** | 每局一次，白天公开射击；若目标是恶魔则其死亡 | `slayer` 声明；新增 `day_deaths` 记录白天非处决死亡；命中恶魔/陌客登记 |
| **贞洁者** | 首次被提名时，若提名者是镇民，提名者立刻被处决 | `virgin` 声明；检查当天处决记录 |

测试：新增 7 个：

| 测试 | 验证 |
|---|---|
| `TestSlayer.test_hit_demon` | 猎手命中恶魔 |
| `test_hit_non_demon_rejected` | 命中非恶魔/陌客 -> 拒绝 |
| `test_miss_non_demon` | 打空成立 |
| `test_game_should_end_after_demon_shot` | 恶魔被射死后账本不能继续 |
| `TestVirgin.test_townsfolk_nominator_executed` | 镇民提名者被处决 |
| `test_townsfolk_nominator_without_execution_rejected` | 镇民提名却没被处决 -> 拒绝 |
| `test_minion_nominator_no_trigger` | 爪牙提名不触发 |

### D4d：酒鬼 / 管家

| 角色 | 能力 | 实现 |
|---|---|---|
| **酒鬼** | 以为自己是镇民，实际是外来者 | 枚举时允许一名善良玩家的声明是一个“不在场镇民”假角色；他的信息不约束世界 |
| **管家** | 只有主人投票时才能投票 | `Facts.votes` 按天记录；管家投票当天必须有另一名投票者 |

测试：新增 4 个：

| 测试 | 验证 |
|---|---|
| `TestDrunk.test_drunk_identified` | 假角色+假信息指向酒鬼 |
| `test_drunk_info_must_match_fake_role` | 假角色的信息类型必须匹配 |
| `TestButlerVote.test_butler_vote_needs_another_voter` | 管家单独投票 -> 拒绝 |
| `test_butler_vote_with_master` | 有另一名投票者 -> 成立 |

> 红唇女郎需要“恶魔传位/角色变化”，放到 D5 角色变化引擎一起做。

### D4e：红唇女郎（恶魔传位）

| 条件 | 行为 |
|---|---|
| 恶魔真的死亡，且死后仍有 **4 名或更多**存活 | 红唇女郎变成恶魔，游戏继续 |
| 不足 4 人 | 不传位，善良胜 |

实现：`scarlet_succession()` + `current_demon()`；`night_ok()`（新恶魔继续杀人）和 `check_win()`（新恶魔死才算善良胜）都改用“当前恶魔”。

测试：新增 3 个：

| 测试 | 验证 |
|---|---|
| `test_demon_succession` | 恶魔被处决后红唇女郎接位，N2 继续杀人 |
| `test_too_few_alive_no_succession` | 存活不足 4 人不传位 |
| `test_game_ends_when_new_demon_dies` | 新恶魔死后账本不能继续 |

> 已知边界：传位后的占卜师/贤者“当前恶魔”判定仍用初版恶魔，留待角色变化引擎统一处理。

### D5：梦殒春宵信息角色（第一批）

| 角色 | 能力 | 实现 |
|---|---|---|
| **女裁缝** | 每局一次，选除自己外两人，得知是否同阵营 | `seamstress` 声明；支持陌客/间谍登记 |
| **钟表匠** | 首夜，得知恶魔与最近爪牙之间隔了几个玩家 | `clockmaker` 声明；圆环距离；陌客登记为爪牙 |
| **神谕者** | 每夜，得知死亡玩家中有几个邪恶 | `oracle` 声明；用生命时间轴取死者集合；支持登记 |

测试：`tests/test_snv_info.py`（11 个）：

| 测试 | 验证 |
|---|---|
| `TestSeamstress.test_same_team/different_team` | 同/不同阵营 |
| `test_wrong_relation_rejected` | 错误关系被拒 |
| `test_cannot_choose_self` | 不能选自己 |
| `test_registration_can_flip` | 陌客登记翻转关系 |
| `TestClockmaker.test_adjacent_minion` | 相邻距离 0 |
| `test_distance_one` | 距离 1 |
| `test_wrong_distance_rejected` | 错误距离被拒 |
| `TestOracle.test_dead_good_count` | 死者中邪恶数 |
| `test_wrong_count_rejected` | 错误数量被拒 |
| `test_recluse_registration` | 死陌客登记为邪恶 |

### D6：黯月初升效果角色（第一批）

| 角色 | 能力 | 实现 |
|---|---|---|
| **水手** | 每夜让一名玩家醉酒 | 当天 +1 条假信息预算 |
| **驱魔人** | 可以让恶魔当夜不行动 | 恶魔击杀格挡 +1 |
| **旅店老板** | 保护一人、毒一人 | 格挡 +1、假信息预算 +1 |
| **茶艺师** | 两个存活邻座都善良时，他们不会死 | 格挡 +1 |
| **魔鬼代言人** | 处决免死 | 允许活人 `died=False` |
| **和平主义者** | 善良玩家被处决可能不死 | 允许善良活人 `died=False` |

测试：`tests/test_bmr_effects.py`（12 个）：

| 测试 | 验证 |
|---|---|
| `TestSailorDrunk.test_sailor_gives_drunk_budget` | 水手提供假信息预算 |
| `test_without_sailor_rejected` | 无水手 -> 假信息被拒 |
| `TestExorcist.test_exorcist_blocks_night` | 驱魔人解释 0 死亡夜 |
| `test_without_exorcist_rejected` | 无驱魔人 -> 必有人死 |
| `TestInnkeeper.test_innkeeper_poison_budget` | 旅店老板毒预算 |
| `test_without_innkeeper_rejected` | 无旅店老板 -> 被拒 |
| `TestTeaLady.test_neighbors_good` | 两个邻居善良 -> 格挡 |
| `test_neighbor_evil_rejected` | 邻居有邪恶 -> 不格挡 |
| `TestExecutionSaves.test_devils_advocate` | 魔鬼代言人处决免死 |
| `test_no_advocate_rejected` | 无免死角色 -> 活人不死被拒 |
| `test_pacifist_saves_good` | 和平主义者救善良 |
| `test_pacifist_does_not_save_evil` | 和平主义者不救邪恶 |

### D6b：黯月初升（第二批）

| 角色 | 能力 | 实现 |
|---|---|---|
| **修补匠** | 说书人可让其在夜晚死亡 | 新增 `tinker` 死亡来源，只能指向修补匠 |
| **赌徒** | 猜错角色会死 | 新增 `gambler` 死亡来源，只能指向赌徒 |
| **弄臣** | 首次死亡免疫 | 恶魔击杀格挡 +1；被处决时可 `died=False` |
| **祖母** | 首夜得知一名善良玩家及其角色 | `grandmother` 声明；死亡连带暂未建模 |

测试：`tests/test_bmr_effects2.py`（9 个）：

| 测试 | 验证 |
|---|---|
| `test_tinker_extra_death` | 沙巴洛斯 2 刀 + 修补匠 1 死 |
| `test_without_tinker_three_deaths_rejected` | 无修补匠 3 死不成立 |
| `test_gambler_extra_death` | 赌徒额外死亡 |
| `test_first_death_blocked` | 弄臣挡首次死亡 |
| `test_without_fool_no_block` | 无弄臣 0 死亡夜被拒 |
| `test_fool_execution_survives` | 弄臣处决存活 |
| `TestGrandmother.test_true` | 祖母得知善良角色 |
| `test_wrong_role_rejected` | 错误角色被拒 |
| `test_evil_role_impossible` | 不能得知邪恶角色 |

### D6c：主谋 / 疯子

| 角色 | 能力 | 实现 |
|---|---|---|
| **主谋** | 恶魔被处决后，若主谋活着，游戏加时一晚一白天 | `mastermind_extra()`；`check_win()` 在加时结束前不判善良胜；`night_ok()` 允许“无恶魔的加时夜” |
| **疯子** | 以为自己是恶魔 | 枚举允许一名善良玩家的声明是“不在场的恶魔假角色”；实际角色为疯子；信息不约束世界 |

测试：新增 5 个（`test_bmr_effects2.py` 3 + `test_snv_lunatic.py` 2）：

| 测试 | 验证 |
|---|---|
| `TestMastermind.test_mastermind_extra_round` | 恶魔处决后加时一晚一白天 |
| `test_without_mastermind_rejected` | 无主谋 -> 恶魔处决即结束 |
| `test_no_phase_after_extra_day` | 加时白天后不能再有阶段 |
| `TestLunatic.test_lunatic_identified` | 假恶魔声明指向疯子 |
| `test_lunatic_has_no_real_info` | 疯子不能提供真实信息 |

> 疯子“以为自己在刀人”的假击杀仍未建模。

### D6d：涡流 / 诺-达鲺 / 卖花女孩 / 侍臣 / 莽夫

| 角色 | 能力 | 实现 |
|---|---|---|
| **涡流** | 所有善良信息都是假的 | 有涡流时，信息为真反而判不可能；假信息不需要毒预算 |
| **诺-达鲺** | 两个存活邻座中毒 | 每天 +2 假信息预算 |
| **卖花女孩** | 今天恶魔是否投票 | `flowergirl` 声明；读 `Facts.votes` |
| **侍臣** | 限次醉酒 | 每天 +1 假信息预算（近似） |
| **莽夫** | 被选择者醉酒 | 每天 +1 假信息预算（近似） |

测试：`tests/test_snv_effects.py`（9 个）：

| 测试 | 验证 |
|---|---|
| `TestVortox.test_true_info_rejected` | 涡流下真信息被拒 |
| `test_false_info_allowed` | 涡流下假信息成立 |
| `TestNoDashii.test_neighbors_poison_budget` | 诺-达鲺 +2 预算 |
| `test_without_no_dashii_rejected` | 无诺-达鲺被拒 |
| `TestFlowergirl.test_demon_voted` | 恶魔投票 -> 是 |
| `test_wrong_vote_rejected` | 投票行为对不上 |
| `TestCourtierAndGoon.test_courtier_budget` | 侍臣预算 |
| `test_goon_budget` | 莽夫预算 |
| `test_without_budget_rejected` | 无预算被拒 |

### D6e：城镇公告员 / 杂耍艺人 / 亡骨魔 / 镜像双子

| 角色 | 能力 | 实现 |
|---|---|---|
| **城镇公告员** | 今天是否有爪牙提名 | `towncrier` 声明；新增 `Facts.nominations`；支持登记 |
| **杂耍艺人** | 首日猜角色，得知猜对几个 | `juggler` 声明；猜测列表 + 猜对数；支持登记 |
| **亡骨魔** | 爪牙死亡后其邻座中毒 | 有死亡爪牙时 +2 假信息预算 |
| **镜像双子** | 双子活着时善良无法获胜 | `check_win()` 拦截善良胜；`night_ok()` 允许“无恶魔的续局夜” |

测试：`tests/test_snv_more.py`（8 个）：

| 测试 | 验证 |
|---|---|
| `test_minion_nominated` | 爪牙提名 -> 是 |
| `test_wrong_answer_rejected` | 否回答被拒 |
| `test_one_correct` | 杂耍猜对 1 个 |
| `test_two_correct_rejected` | 猜对 2 个被拒 |
| `test_dead_minion_poisons_neighbors` | 亡骨魔爪牙死亡 +2 预算 |
| `test_without_vigormortis_rejected` | 无亡骨魔被拒 |
| `test_twin_blocks_good_win` | 镜像双子拦截善良胜 |
| `test_without_twin_game_ends` | 无双子则游戏结束 |

### D6f：筑梦师 / 吟游诗人

| 角色 | 能力 | 实现 |
|---|---|---|
| **筑梦师** | 选择一名玩家，得知一个善良角色和一个邪恶角色，其中一个是其真实角色 | `dreamer` 声明；两个角色类型必须一善一恶；真实角色命中即真 |
| **吟游诗人** | 爪牙被处决并死亡后，除吟游诗人外全员醉酒直到次日黄昏 | `minstrel_drunk_nights()`；该夜恶魔击杀为 0；该夜信息不约束世界 |

测试：`tests/test_snv_dreamer.py`（6 个）：

| 测试 | 验证 |
|---|---|
| `test_good_target` | 善良目标的真实角色命中 |
| `test_evil_target` | 邪恶目标的真实角色命中 |
| `test_wrong_good_role_rejected` | 两个角色都不匹配 -> 拒绝 |
| `test_wrong_types_impossible` | 两个角色类型不对 -> 不可能 |
| `test_minstrel_drunk_day` | 爪牙处决后下一夜全员醉酒 |
| `test_without_minstrel_rejected` | 无吟游诗人 -> 假信息被拒 |

### D6g：女巫 / 侍女

| 角色 | 能力 | 实现 |
|---|---|---|
| **女巫** | 诅咒一名玩家：他明天提名则死亡 | 白天非处决死亡校验：只允许猎手目标或女巫诅咒的提名者 |
| **侍女** | 得知两名存活玩家中当夜因自身能力被唤醒的人数 | `chambermaid` 声明；用“夜间唤醒角色集合”近似 |

测试：`tests/test_bmr_final.py`（6 个）：

| 测试 | 验证 |
|---|---|
| `test_cursed_nominator_dies` | 被诅咒者提名后死亡 |
| `test_without_witch_rejected` | 无女巫/猎手来源 -> 拒绝 |
| `TestChambermaid.test_one_woke` | 一人在夜间被唤醒 |
| `test_wrong_count_rejected` | 错误人数被拒 |
| `test_cannot_choose_self` | 不能选自己 |

### D6h：祖母死亡连带

| 角色 | 能力 | 实现 |
|---|---|---|
| **祖母** | 孙子被恶魔杀死时，祖母同夜死亡 | 新增 `grandmother` 死亡来源；`check_world()` 强制连带；刺客/教父/造谣者/修补匠/赌徒/月之子等非恶魔来源可豁免 |

测试：`tests/test_bmr_grandmother.py`（3 个）：

| 测试 | 验证 |
|---|---|
| `test_grandmother_dies_with_grandchild` | 孙子死 -> 祖母同夜死 |
| `test_grandmother_survives_grandchild_death_rejected` | 孙子死但祖母活着 -> 拒绝 |
| `test_non_demon_source_allows_survival` | 刺客在场 -> 祖母可活 |

### D7a：角色变化时间轴（基础）

- `World.changes`：`(phase, {player: new_role})`，phase 之后玩家变为新角色；
- `World.role_at(p, phase)` / `team_at(p, phase)` / `roles_in_play(phase)`；
- 角色声明按 **声明当天** 的阶段求值（`phase_index(day, False)`）；
- 酒鬼/疯子的假角色检查也改为按阶段。

测试：`tests/test_role_timeline.py`（3 个）：

| 测试 | 验证 |
|---|---|
| `test_role_changes_at_phase` | 换角色前后 `role_at` 不同 |
| `test_claim_after_swap` | 交换后的角色声明成立 |
| `test_claim_before_swap_rejected` | 未交换时同一组声明被拒 |

> 当前只有“角色声明”按阶段求值；信息求值、死亡来源、胜负仍读初始/静态角色，下一轮继续迁移。

### D7b：阶段快照 + 理发师

- `World.at(phase)`：返回该阶段的静态快照；信息声明求值改为“按声明夜的快照”；
- 占卜师干扰项校验也按每条声明所在夜取快照；
- **理发师**：死亡后，恶魔可交换两名存活玩家角色；`check_world()` 枚举交换对，递归检查交换后的世界。

测试：`tests/test_barber.py`（2 个）：

| 测试 | 验证 |
|---|---|
| `test_barber_swap_enables_later_claim` | 理发师死后交换，第二天的角色声明成立 |
| `test_without_barber_same_claims_rejected` | 没有理发师时同一组声明被拒 |

> 输出仍是初始角色；交换是隐藏世界线。死亡来源/胜负目前仍读初始角色，部分角色变化场景会偏松。

### D7c：舞蛇人

- `current_demon()` 改为按阶段查“当前持有恶魔角色的人”；
- **舞蛇人**：每夜可选择一名玩家；若目标是恶魔，交换双方角色与阵营；
- `check_world()` 在舞蛇人存活时逐夜尝试“与恶魔换位”的隐藏世界线；
- 换位后，新恶魔继续刀人、旧恶魔变成善良的舞蛇人，胜负按新恶魔判定。

测试：`tests/test_snake_charmer.py`（2 个）：

| 测试 | 验证 |
|---|---|
| `test_swaps_with_demon` | 舞蛇人换位后恶魔被处决，游戏仍继续 |
| `test_dead_snake_charmer_cannot_swap` | 舞蛇人已死 -> 不能换位，恶魔处决即结束 |

> 当前只有“恶魔身份/刀数/胜负”按阶段；士兵/僧侣等保护角色仍读初始角色。

### D7d：方古

- **方古**：首次杀死外来者时，外来者变成方古，旧方古死亡；
- `check_world()` 在方古存活时逐夜尝试“选一名外来者传位”的隐藏世界线；
- 新增 `fang_gu` 死亡来源：旧方古的死亡由传位解释，当夜没有恶魔刀；
- `current_demon()` 优先取“还活着的另一个恶魔”，支持旧方古尸体仍保留角色。

测试：`tests/test_fang_gu.py`（2 个）：

| 测试 | 验证 |
|---|---|
| `test_outsider_becomes_new_fang_gu` | 外来者变成新方古，游戏继续 |
| `test_without_transform_rejected` | 没有外来者可传位 -> 旧方古夜死无解 |

> 输出仍是初始角色；新方古后续“再次传位”未建模（只做第一次）。

### D7e：麻脸巫婆

- **麻脸巫婆**：每夜选择一名玩家和一个**不在场**的角色，使其变成该角色；
- `check_world()` 逐夜、逐目标、逐“不在场角色”尝试隐藏世界线；
- 角色变化仍走 `World.changes`，信息/角色声明按阶段快照求值。

测试：`tests/test_pit_hag.py`（2 个）：

| 测试 | 验证 |
|---|---|
| `test_pit_hag_changes_role` | 麻脸巫婆把不在场角色塞给玩家，后续声明成立 |
| `test_without_pit_hag_rejected` | 没有麻脸巫婆时同一组声明被拒 |

> 只建模“角色不在场 -> 变成该角色”；“角色在场 -> 目标死亡”那一支未建模。

### D8：梦殒最后 5 个

| 角色 | 能力 | 实现 |
|---|---|---|
| **博学者** | 每天两条陈述一真一假 | `savant` 自由信息声明；不约束世界 |
| **艺术家** | 每局一次向说书人提问 | `artist` 自由信息声明；不约束世界 |
| **畸形秀演员** | 疯狂 | `madness` 声明；只有本角色可直接使用 |
| **洗脑师** | 使他人疯狂 | 有洗脑师在场时，任意善良玩家的 `madness` 声明成立 |
| **哲学家** | 每局一次获得一个角色能力 | `philosopher` 声明 + 被选角色的信息类型；信息用被选角色的求值器 |

测试：`tests/test_snv_social.py`（8 个）：

| 测试 | 验证 |
|---|---|
| `test_savant_free_info` | 博学者自由信息成立 |
| `test_savant_claim_requires_savant` | 非博学者 -> 拒绝 |
| `test_artist_free_info` | 艺术家自由信息成立 |
| `test_mutant_madness` | 畸形秀演员疯狂成立 |
| `test_madness_without_source_rejected` | 无来源的疯狂 -> 拒绝 |
| `test_cerenovus_enables_madness` | 洗脑师让疯狂成立 |
| `test_philosopher_gains_info_ability` | 哲学家获得共情者信息 |
| `test_philosopher_without_claim_rejected` | 无哲学家声明 -> 拒绝 |

> 博学者/艺术家/疯狂是“社会信息”，求解器只验证角色是否说得出，不用它约束世界。

### D9：收尾

- 麻脸巫婆补上“角色在场 -> 目标死亡”分支（`pit_hag` 死亡来源）；
- `tests/test_coverage.py` 从 `raw/03_暗流涌动.wiki`、`raw/script_黯月初升.wiki`、`raw/script_梦殒春宵.wiki` 解析四个基础分区，确认 **72 个基础角色**与 `botc_solver/coverage.py` 的 `MODELED_ROLES` 完全一致；
- 旅行者不在清单内。

> 72 个角色都有对应的声明/求值或状态/胜负钩子与测试；其中少数边界仍是近似，见“已知边界”。

### D10：12 人梦殒谜题回归

- 新增 `Facts.allow_empty_demon`：允许恶魔空刀（刀到死人/不产生死亡）；
- 哲学家获得**非信息能力**：`philosopher_claim` 选择“女巫”时，白天死亡校验认可“哲学家-女巫”的自咒；
- 卖花女孩/占卜师/贤者改为取**当夜结束后的当前恶魔**；神谕者改为取**当夜结束后的死者集合**，修复方古传位后“旧方古尸体仍占恶魔位”的误判；
- 方古只传一次：旧方古 11 在 N2 杀 5 后死亡，5 成为最终方古；`tests/test_puzzle_snv.py` 用完整账本/投票/真声明回归。

谜题唯一解（最终恶魔 **5**）：

| 玩家 | 真角色 | 说明 |
|---|---|---|
| 1 | 洗脑师 | 假城镇公告员；D4 处决 |
| 2 | 钟表匠 | 善良双子；N6 被 5 杀 |
| 3 | 筑梦师 | N4 被 5 杀 |
| 4 | 卖花女孩 | 你 |
| 5 | 弄臣 → 方古 | D1 处决免死；N2 接位；最终恶魔 |
| 6 | 神谕者 | 死亡邪恶 1,1,1,2,3 |
| 7 | 镜像双子 | D5 处决；5 仍为恶魔，入夜继续 |
| 8 | 呆瓜 | N3 死亡；点 3（好人），无事 |
| 9 | 数学家 | 0,1,1,1,0,0（当前 Math 近似，未放入回归硬约束） |
| 10 | 哲学家 → 女巫 | 自咒；D3 日死 |
| 11 | 方古 | N2 杀 5（外来者）传位，自己死亡 |
| 12 | 女裁缝 | 裁 2/9 同阵营；D2 处决 |

### D11：角色/阵营分离 + 角色变化模块

- `World.teams` / `World.team_changes`：每名玩家的**阵营**与**角色**分开；
- 角色变化不会自动改阵营；只有舞蛇人/方古等明确换阵营的能力才写 `team_changes`；
- **善良女巫**：角色是女巫（爪牙类型），阵营仍是善良；城镇公告员按角色类型报“有”，神谕者/胜负按阵营；
- 新模块 `role_changes.py`：`CharacterChange` / `TeamChange` / `character_at` / `team_at` / `barber_swap_changes` / `pit_hag_change`；
- 理发师/麻脸巫婆的候选统一走模块；
- 白天“女巫能力死亡”按**当天角色**判定，支持“哲学家→女巫”这类真实换角色。

测试：`tests/test_role_changes_module.py`（6）+ `tests/test_pit_hag_good_witch.py`（1）：

| 测试 | 验证 |
|---|---|
| `test_good_witch_keeps_good_team` | 善良女巫：爪牙角色、善良阵营 |
| `test_towncrier_detects_minion_character_not_team` | 公告员按角色类型报“有” |
| `test_character_at` | 角色变化按阶段生效 |
| `test_barber_candidates` | 理发师交换候选 |
| `test_pit_hag_change` | 麻脸巫婆换角色 |
| `test_change_only_character_not_team` | 换角色不改阵营 |
| `test_good_witch_day_death` | 麻脸巫婆把好人改成女巫，女巫白天自咒 |

## 关键简化（明确写出来，避免误用）

1. **所有善良玩家都声明了真实角色**（谜题模式）。真实对局中善良玩家会诈身份，需要另开 `allow_good_bluff` 模式。
2. **每个玩家每天至多一条信息声明**。多人多条时，预算应按"玩家"而非"条数"归并（代码已按玩家归并，但同一玩家多条假声明会被当成一次毒）。
3. **暗流 22/22、黯月 25/25、梦殒 25/25，共 72/72 覆盖**；旅行者不建模；`tests/test_coverage.py` 对照 raw 剧本校验。少数角色的边界仍是近似（见“已知边界”）。
4. **数学家的声明视为观测**，不参与预算（避免"数学家的能力 malfunction 了自己"的自指）。副作用：被毒的数学家若报了一个区间外的数，会被误拒；这是本验证集的已知边界。
5. **登记总是可用**，即使陌客/间谍被毒。这与"毒了陌客就关掉登记"的精确模型有差异；方向是**松弛**（世界更多），不会冤判，但概率会略偏"无辜"。
6. 世界相关可生产性（"角色是否在场"）放在 `claims.py`，不放在解析层——解析层只负责把文本变成 `Claim` 的形状，是否需要世界信息由求值器决定。

## 测试覆盖

| 测试类 | 验证内容 |
|---|---|
| `TestEmpath` | 真值、被毒、无投毒者被拒、报 3 聊爆、死亡邻座 |
| `TestWasherwoman` | 真值、借间谍登记、角色不在场即聊爆、同一玩家非法 |
| `TestPoisonerBudget` | 1 条假信息可解释、2 条被拒、无投毒者无预算 |
| `TestRecluse` | 把陌客算作邪恶、无需登记的真相、报 0 被拒、陌客不能登记成镇民、单向范围 |
| `TestMathematician` | 精确区间、投毒者放宽、越界即使有毒也被拒、无 malfunction 时为 0 |
| `TestEnumeration` | 枚举 + 边际概率；共情者不变量（邻座不为 1 时只能是"被毒"） |
| `tests/test_death.py` | 14 个 D1 生死测试（见上） |
| `tests/test_death_d2.py` | 11 个 D2 生死测试（见上） |

## 下一步（不在本验证集内）

- **D4b（暗流）**：占卜师（含干扰项）、送葬者；
- **D9（收紧近似）**：麻脸巫婆“角色在场 -> 死亡”分支、理发师/舞蛇人换掉保护角色、方古再次传位、疯狂处决、哲学家非信息能力、侍女精确唤醒表；
- 输出层：在 `role_assignments` 之上加"可选的死因集合"，但仍以初始角色为主；
- 把 `check_world` 的"生成-测试"换成回溯 + 前向检查（当前世界数在 10²–10³，还不需要）；
- 接入解析层：口语 → `Claim`。
