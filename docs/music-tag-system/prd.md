# 音乐标签体系 - 产品需求文档（PRD）

## Problem Statement

作为网易云音乐用户，我拥有 535 首红心歌曲和多个歌单，但歌单分类混乱、命名不清（如 `temp`、`素`、`铃声`），导致无法在特定场景下快速找到合适的音乐。每次想找适合「路上听」「专注工作」或「放松心情」的歌单时，都需要手动浏览多个歌单，体验低效且不准确。

## Solution

构建一套**歌曲级多维标签体系**，将每首歌打标为 7 个维度的属性（情绪、能量、人声、风格、语言、时段、配器）。情绪维度基于 Russell 环形模型（valence-arousal 二维空间）建立科学的打分基點。用户收藏歌曲后，系统自动完成标签化并沉淀为本地数据库资产。当用户需要听歌时，只需用自然语言描述当前心情和场景（如「我想放松一下」），系统将解析为标签权重向量，从歌曲资产中智能排序选歌，动态生成适配当前场景的临时歌单。

## User Stories

1. 作为音乐听众，我希望收藏歌曲时自动打标，这样就不用手动整理音乐库
2. 作为音乐听众，我希望用自然语言描述当前心情/场景，这样系统能为我生成个性化歌单
3. 作为音乐听众，我希望歌曲按相关性排序而非简单筛选，这样能获得最适合的歌曲
4. 作为音乐听众，我希望看到歌曲的标签，这样能理解为什么推荐这首歌
5. 作为音乐听众，我希望有快捷预设场景（focus/relax/energize/sleep），这样一键就能获取歌单
6. 作为音乐听众，我希望系统打标准确度不断提升，这样推荐效果越来越好
7. 作为音乐听众，我希望可以手动修改标签，这样能掌控自己的音乐库
8. 作为音乐听众，我希望歌单动态生成，这样不用维护静态歌单
9. 作为音乐听众，我希望系统高效处理 500+ 首歌曲，这样可以构建大型音乐库而不受性能影响
10. 作为音乐听众，我希望看到音乐库的统计信息（标签分布、语言占比），这样能了解自己的听歌偏好

## Implementation Decisions

### Architecture

- **两层架构**：资产层（打标歌曲，持久化）+ 查询层（自然语言 → 标签权重 → 排序歌单，临时）
- **标签是核心资产**：标签存储在歌曲级别，而非歌单级别。歌单由标签查询派生而来。

### Tag Dimensions（7 个正交维度）

- **Mood（情绪）**：#happy #calm #emo #energetic #healing #focused #lonely  
  基于 Russell 环形模型（valence-arousal 二维空间），每个标签映射到具体坐标值，具有科学的相对关系
- **Energy（能量）**：#high-energy #medium-energy #low-energy #silent
- **Vocal（人声）**：#no-vocal #minimal-vocal #with-vocal
- **Style（风格）**：#pop #rap #folk #rock #light-music #electronic #jazz #classical #white-noise #chinese-style #anime
- **Language（语言）**：#chinese #english #japanese #korean #instrumental
- **Time（时段）**：#morning #afternoon #late-night #all-day
- **Instrument（配器）**：#piano #guitar #strings #electronic #synthesizer #flute #drum #bass

### Tagging Strategy

- **第一层（自动，免费信号）**：使用艺人名称、歌名关键词、时长、网易云原生元数据（pureMusic 标记）进行打标
- **第二层（LLM + 歌词，仅模糊歌曲）**：使用 LLM 分析歌词判断情绪，仅用于第一层无法确定标签的歌曲
- **歌词去重**：发送给 LLM 前去除重复的副歌段落，减少 token 消耗

### Query Processing

- **自然语言 → 标签权重**：用户输入（如「我想放松」）经 LLM 解析，输出跨 7 个维度的权重向量
- **排序算法**：基于标签权重匹配度计算每首歌的相关度分数，排序后选取前 N 首（默认 20 首）
- **动态歌单生成**：在网易云音乐上创建临时歌单，加入排序后的歌曲

### Preset Scenarios（4 个快捷预设）

- **Focus（专注）**：高权重标签：#no-vocal、#low-energy、#focused、#instrumental
- **Relax（放松）**：高权重标签：#medium-energy、#calm、#healing、#jazz/light-music/folk
- **Energize（提神）**：高权重标签：#high-energy、#energetic、#with-vocal、#chinese/english
- **Sleep（助眠）**：高权重标签：#silent、#low-energy、#calm、#white-noise

## Testing Decisions

- **好的测试 = 测试外部行为**：验证给定用户输入后，系统生成的歌单是否匹配请求的心情/场景
- **测试模块**：打标准确性（人工抽查）、查询→标签权重转换、排序质量（人工评估）、歌单生成（验证歌曲添加正确）
- **测试方法**：
  - 抽样 20 首歌曲，验证第一层自动打标的准确性是否符合人工判断
  - 比对模糊歌曲的第二层 LLM 打标与第一层结果，验证提升效果
  - 测试 5 种不同自然语言输入，验证标签权重输出是否合理
  - 检查查询结果中排名靠前的歌曲是否主观合适

## Out of Scope

- 与网易云音乐账号实时同步（仅支持手动导入/导出）
- 社交功能（分享歌单、协作打标）
- 移动端开发（仅 CLI 方式）
- 实时流式推荐（仅批量处理）
- 音频指纹识别或声学分析（仅使用元数据和歌词）
- 多用户支持（仅单用户音乐库）

## Further Notes

- 系统应设计为增量改进模式：先实现第一层打标，后续添加第二层
- 标签权重应支持用户调整，用于微调推荐效果
- 第二层需要调用歌词 API，可能存在限流问题
- 排序算法初期应简单（标签向量点积），后续可优化
- 数据应存储为本地 SQLite 数据库，便于查询、更新和增量维护
