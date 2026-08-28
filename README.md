# Jeomsin Fortune Reader Skill

`jeomsin-fortune-reader` 是一个以韩国四柱命理（사주）为核心的 Codex Skill，用于从公历出生信息或已经排好的四柱生成结构化运势解读。

它支持综合命理、今日运势、年度趋势、事业、财运、感情、身心状态与两人合盘。输出定位为传统文化、娱乐和自我反思内容，不替代医疗、法律、投资或心理专业意见。

## 目录

```text
future-project-20260828-01/
├── README.md
└── skills/
    └── jeomsin-fortune-reader/
        ├── SKILL.md
        ├── agents/
        │   └── openai.yaml
        ├── references/
        │   ├── reading-formats.md
        │   └── saju-method.md
        └── scripts/
            ├── analyze_pillars.py
            └── chart_from_gregorian.py
```

### 文件说明

| 路径 | 作用 |
|---|---|
| `skills/jeomsin-fortune-reader/SKILL.md` | Skill 触发条件、输入要求、排盘流程、解读步骤和安全边界 |
| `skills/jeomsin-fortune-reader/agents/openai.yaml` | Codex 中显示的 Skill 名称、简介和默认提示词 |
| `skills/jeomsin-fortune-reader/references/saju-method.md` | 日主、五行、十神、旺衰、合冲刑害和时间叠加方法 |
| `skills/jeomsin-fortune-reader/references/reading-formats.md` | 综合命理、今日运势、流年、单项主题和合盘输出模板 |
| `skills/jeomsin-fortune-reader/scripts/chart_from_gregorian.py` | 将 1900–2100 年的公历本地时间按节气近似转换为四柱 |
| `skills/jeomsin-fortune-reader/scripts/analyze_pillars.py` | 校验六十甲子组合，并派生日主、五行、十神和藏干数据 |

## 安装

把 Skill 目录复制到 Codex 的 Skills 目录：

```bash
cp -R skills/jeomsin-fortune-reader ~/.codex/skills/
```

重新打开 Codex 后，可通过 `$jeomsin-fortune-reader` 调用。

## 使用示例

```text
Use $jeomsin-fortune-reader

请给我做韩国四柱算命：
公历：1990年5月18日
时间：14:30
时区：Asia/Shanghai
主题：事业、财运和今年的发展
```

如果已经有四柱，可以直接输入：

```text
Use $jeomsin-fortune-reader

我的四柱是：甲子、丙寅、戊辰、庚申。
请重点解读事业、财运和感情。
```

## 本地排盘

从公历出生时间生成四柱：

```bash
python3 skills/jeomsin-fortune-reader/scripts/chart_from_gregorian.py \
  --datetime 1990-05-18T14:30 \
  --timezone Asia/Seoul \
  --day-boundary midnight \
  --pretty
```

脚本按立春换年、十二节换月，支持午夜或晚子时换日规则。它不支持农历日期直接输入，也不校正出生地经度对应的真太阳时；接近节气或换日边界时，应使用可靠万岁历复核。

## 四柱校验

```bash
python3 skills/jeomsin-fortune-reader/scripts/analyze_pillars.py \
  --year 甲子 \
  --month 丙寅 \
  --day 戊辰 \
  --hour 庚申 \
  --pretty
```

不知道时柱时可以省略 `--hour`。脚本不会仅凭元素数量自动判断旺衰、喜用神或吉凶。

## 运行要求

- Python 3.9 或更高版本。
- 仅使用 Python 标准库，无需安装第三方依赖。
- 时区名称采用 IANA 格式，例如 `Asia/Seoul`、`Asia/Shanghai`。

## 使用边界

- 不生成确定性的疾病、死亡、灾祸、怀孕、投资收益或关系成败结论。
- 不使用恐惧推动付费、转账、购买护身物或反复求测。
- 出生日期、时间和地点属于敏感个人信息，不应未经同意发送给第三方服务。
- 运势星级与幸运提示是叙事化和象征性内容，不是事件发生概率。

## 仓库状态

当前版本包含可运行的公历排盘、四柱校验脚本，以及完整的韩式四柱解读流程和输出模板。
