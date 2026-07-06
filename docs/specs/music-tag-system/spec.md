# 音乐标签体系 Spec

## Why

作为一个网易云音乐用户，拥有 535 首红心歌曲和多个歌单，但歌单分类混乱、命名不清，导致无法在特定场景下快速找到合适的音乐。每次想找适合"路上听"、"专注工作"或"放松心情"的歌单时，都需要手动浏览多个歌单，体验低效且不准确。

## What Changes

- 构建歌曲级多维标签体系（7个正交维度，含 Instrument），情绪维度基于 Russell 环形模型
- 实现分层打标策略：第一层自动（免费信号），第二层 LLM+歌词（仅模糊歌曲）
- 实现自然语言→标签权重→排序选歌的查询引擎
- 实现动态歌单生成（基于标签权重从歌曲库中排序选歌）
- 提供 4 个场景预设快捷方式（专注/放松/提神/助眠）
- 数据沉淀为本地 SQLite 数据库（music_tags.db），便于查询、更新和增量维护

## Impact

- Affected specs: None (new system)
- Affected code: None (纯数据处理和配置，不涉及代码修改)
- Output files:
  - `data/music_tags.db` - SQLite 数据库（歌曲、标签、预设）
  - `docs/music-tag-system/tag-statistics.md` - 标签统计报告
  - `docs/music-tag-system/prd.md` - 需求文档
  - `docs/music-tag-system/tech.md` - 技术文档
  - `docs/music-tag-system/index.md` - 项目索引文档

## ADDED Requirements

### Requirement: 歌曲级多维标签体系

系统 SHALL 为每首歌曲打上 6 个维度的标签：Mood（情绪）、Energy（能量）、Vocal（人声）、Style（风格）、Language（语言）、Time（时段）。

#### Scenario: 自动打标
- **WHEN** 歌曲数据被拉取到本地
- **THEN** 系统自动使用免费信号（艺人名称、歌名关键词、时长）完成第一层打标，置信度 0.6-0.8

#### Scenario: LLM深度打标
- **WHEN** 第一层打标置信度 < 0.7
- **THEN** 系统调用 LLM+歌词完成第二层深度打标，置信度 0.8-0.95

### Requirement: 自然语言查询引擎

系统 SHALL 支持自然语言输入，解析为标签权重向量，从歌曲库中排序选歌。

#### Scenario: 自然语言查询
- **WHEN** 用户输入"我想放松一下"
- **THEN** 系统解析为标签权重（如 #calm:8, #healing:6），返回匹配度最高的 20 首歌曲

#### Scenario: 预设场景查询
- **WHEN** 用户选择"专注工作"预设
- **THEN** 系统使用预设权重（#no-vocal:9, #low-energy:8, #focused:9），返回匹配歌曲

### Requirement: 动态歌单生成

系统 SHALL 支持基于查询结果动态生成网易云歌单。

#### Scenario: 生成临时歌单
- **WHEN** 查询完成，用户确认生成歌单
- **THEN** 系统调用 ncm-cli 创建歌单并批量添加歌曲

## MODIFIED Requirements

None

## REMOVED Requirements

None
