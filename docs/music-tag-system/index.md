# 音乐标签体系 - 项目索引文档

> **入口**：参见项目根目录 [README.md](../../README.md)

## 项目定位

构建歌曲级多维标签体系，实现自然语言查询→动态歌单生成的完整流程，解决网易云音乐用户音乐库分类混乱的问题。

## 资产清单

### 需求文档（For Human）

| 文件 | 路径 | 职责 | 当前状态 |
|------|------|------|---------|
| PRD | [prd.md](./prd.md) | 产品需求定义，包含问题陈述、用户故事、设计决策、测试策略 | ✅ 已完成 |
| 技术方案 | [tech.md](./tech.md) | 技术架构设计，包含数据模型、执行步骤、关键决策、风险预案 | ✅ 已完成 |
| 标签统计报告 | [tag-statistics.md](./tag-statistics.md) | 标签分布统计、置信度分析、模糊歌曲占比（阶段二输出） | ⏳ 待生成 |

### 执行文档（For Agent）

| 文件 | 路径 | 职责 | 当前状态 |
|------|------|------|---------|
| Spec | [spec.md](../.trae/specs/music-tag-system/spec.md) | 需求定义与变更说明 | ✅ 已完成 |
| Tasks | [tasks.md](../.trae/specs/music-tag-system/tasks.md) | 7个任务分解，含优先级、依赖、验收标准 | ✅ 已完成 |
| Checklist | [checklist.md](../.trae/specs/music-tag-system/checklist.md) | 验证检查点，覆盖所有任务和标签体系定义 | ✅ 已完成 |

### 数据资产

| 文件 | 路径 | 职责 | 当前状态 |
|------|------|------|---------|
| 数据库 | `data/music_tags.db` | SQLite 数据库，存储歌曲、标签、预设等数据 | ⏳ 待创建 |

### 脚本文件（可选）

| 文件 | 路径 | 职责 | 当前状态 |
|------|------|------|---------|
| 拉取歌曲 | `scripts/fetch-songs.py` | 调用 ncm-cli 拉取歌曲数据并写入数据库 | ⏳ 待创建 |
| 第一层打标 | `scripts/tag-layer1.py` | 基于免费信号自动打标（7维） | ⏳ 待创建 |
| 第二层打标 | `scripts/tag-layer2.py` | LLM+歌词深度打标（仅模糊歌曲） | ⏳ 待创建 |
| 查询引擎 | `scripts/query-engine.py` | 自然语言→标签权重→排序 | ⏳ 待创建 |
| 歌单生成 | `scripts/generate-playlist.py` | 创建临时歌单并添加歌曲 | ⏳ 待创建 |

## 核心设计决策

### 标签体系

- **7 个正交维度**：Mood（情绪）、Energy（能量）、Vocal（人声）、Style（风格）、Language（语言）、Time（时段）、Instrument（配器）
- **Mood 维度**：基于 Russell 环形模型（valence-arousal 二维空间），每个标签映射到具体坐标值
- **已移除维度**：Era（年代）—— API 返回数据中不包含专辑发行年份，无法自动推断

### 打标策略

- **第一层（自动）**：使用艺人名称、歌名关键词、时长、网易云原生元数据进行打标，置信度 0.6-0.8
- **第二层（LLM+歌词）**：仅用于第一层无法确定的模糊歌曲，置信度 0.8-0.95，含 valence/arousal 值
- **歌词去重**：发送给 LLM 前去除重复副歌段落，减少 token 消耗

### 数据存储

- 使用 **SQLite 数据库**（`data/music_tags.db`），而非 JSON 文件
- 表结构：`songs`、`artists`、`song_artists`、`albums`、`tag_dimensions`、`song_tags`、`presets`、`preset_weights`

### 查询引擎

- **自然语言 → 标签权重**：LLM 解析自然语言输入，输出 7 维权重向量
- **排序算法**：加权余弦相似度，情绪维度基于 Russell 模型特殊处理（valence-arousal 空间欧氏距离）
- **预设场景**：4 个（Focus/Relax/Energize/Sleep）

## 任务进度

| 任务 | 状态 | 优先级 | 依赖 |
|------|------|--------|------|
| Task 1: 数据采集（拉取红心歌单） | ❌ 未开始 | high | 无 |
| Task 2: 第一层自动打标 | ❌ 未开始 | high | Task 1 |
| Task 3: 输出标签统计看板 | ❌ 未开始 | medium | Task 2 |
| Task 4: 第二层 LLM+歌词打标 | ❌ 未开始 | high | Task 2, Task 3 |
| Task 5: 实现查询引擎 | ❌ 未开始 | high | Task 4 |
| Task 6: 实现动态歌单生成 | ❌ 未开始 | medium | Task 5 |
| Task 7: 验收与优化 | ❌ 未开始 | medium | Task 6 |

## 关键上下文

### ncm-cli 使用说明

```bash
# 获取歌单歌曲列表
ncm-cli playlist tracks --playlistId <加密ID> --limit 30 --offset 0 --output json

# 获取歌曲歌词
ncm-cli song lyric --songId <加密ID> --output json
```

### 红心歌单信息

- **加密ID**：`8ACE8D53BE0FD92D717CD6EF3099AFAA`
- **歌曲数量**：535 首
- **分页策略**：每次拉取 30 首，共约 18 次

### API 返回字段

ncm-cli playlist tracks API 返回字段包含：
- `id`（加密ID）、`originalId`、`name`、`artists`、`album`、`duration`、`pureMusic` 等
- **不包含**：专辑发行年份（因此无法自动推断 Era 维度）

### 风险提示

1. **API 限流**：歌词 API 调用需控制频率（1-2秒/次），分批执行
2. **LLM 调用成本**：仅用于模糊歌曲，避免浪费 token
3. **数据一致性**：定期（每月）重新同步歌曲数据

## 介入建议

### 新 Session 介入步骤

1. **阅读本索引文档**：了解项目全貌和资产清单
2. **阅读 PRD**：理解产品需求和设计决策
3. **阅读技术方案**：了解架构设计和执行步骤
4. **查看任务列表**：确认当前进度和待执行任务
5. **从 Task 1 开始执行**：按顺序逐步推进，或根据需求选择特定任务

### 快速启动

```bash
# 创建 data 目录（若不存在）
mkdir -p data

# 开始拉取歌曲数据（Task 1）
# 需要实现 scripts/fetch-songs.py 或直接调用 ncm-cli
ncm-cli playlist tracks --playlistId 8ACE8D53BE0FD92D717CD6EF3099AFAA --limit 30 --offset 0 --output json
```

---

**文档版本**：v1.0  
**更新时间**：2026-07-05  
**关联文档**：[prd.md](./prd.md) | [tech.md](./tech.md)