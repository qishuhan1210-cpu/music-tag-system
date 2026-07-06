# Tasks

## [ ] Task 1: 数据采集 - 拉取红心歌单歌曲数据
- **Priority**: high
- **Depends On**: None
- **Description**: 
  - 通过 ncm-cli playlist tracks 分批次拉取红心歌单（加密ID: 8ACE8D53BE0FD92D717CD6EF3099AFAA）的所有歌曲数据
  - 每次拉取 30 首，共约 18 次，获取完整的歌曲元数据（ID、歌名、艺人、专辑、时长）
  - 创建 SQLite 数据库 data/music_tags.db，初始化表结构
  - 将歌曲、艺人、专辑数据写入数据库
- **Acceptance Criteria Addressed**: Requirement: 歌曲级多维标签体系
- **Test Requirements**:
  - `programmatic` TR-1.1: data/music_tags.db 文件存在，包含 535 首歌曲数据
  - `programmatic` TR-1.2: 每首歌曲包含 id、original_id、name、artists、album、duration 字段
  - `programmatic` TR-1.3: 数据库表结构完整（songs、artists、song_artists、albums、tag_dimensions、song_tags、presets）
- **Notes**: 需要处理分页逻辑，offset 从 0 开始，每次 +30

## [ ] Task 2: 第一层自动打标 - 免费信号打标
- **Priority**: high
- **Depends On**: Task 1
- **Description**: 
  - 基于艺人名称推断风格标签（如"法老"→#rap，"久石让"→#classical #light-music）
  - 基于歌名关键词推断标签（如"钢琴曲"→#classical #no-vocal #piano）
  - 基于时长推断能量标签（<180秒→#high-energy，>300秒→#low-energy）
  - 基于纯音乐标记推断人声标签
  - 基于艺人地区推断语言标签
  - 基于歌名关键词推断配器标签（如"钢琴"→#piano，"吉他"→#guitar）
  - 标记置信度（自动推断 0.6-0.8）
  - 更新数据库 song_tags 表，添加 7 维标签及置信度
- **Acceptance Criteria Addressed**: Requirement: 歌曲级多维标签体系
- **Test Requirements**:
  - `programmatic` TR-2.1: song_tags 表中每首歌曲都有 7 个维度的标签记录
  - `human-judgement` TR-2.2: 抽样检查 20 首歌曲，标签准确性 > 70%
- **Notes**: 需要建立艺人名称→风格的映射表

## [ ] Task 3: 输出标签统计看板
- **Priority**: medium
- **Depends On**: Task 2
- **Description**: 
  - 统计各维度标签分布（数量、占比）
  - 统计各维度置信度分布
  - 统计模糊歌曲数量（置信度 < 0.7 的歌曲）
  - 生成 docs/music-tag-system/tag-statistics.md 报告
- **Acceptance Criteria Addressed**: Requirement: 歌曲级多维标签体系
- **Test Requirements**:
  - `programmatic` TR-3.1: docs/music-tag-system/tag-statistics.md 文件存在
  - `human-judgement` TR-3.2: 报告包含完整的统计图表和分析

## [ ] Task 4: 第二层 LLM+歌词打标 - 深度打标
- **Priority**: high
- **Depends On**: Task 2, Task 3
- **Description**: 
  - 筛选模糊歌曲（约 160-260 首）
  - 调用 ncm-cli song lyric 获取歌词，去重处理
  - 将「歌名+艺人+歌词」喂给 LLM，输出完整七维标签+置信度（含 valence/arousal）
  - 更新数据库 song_tags 表，合并第一层和第二层标签
- **Acceptance Criteria Addressed**: Requirement: 歌曲级多维标签体系
- **Test Requirements**:
  - `programmatic` TR-4.1: 模糊歌曲的标签置信度提升至 0.8 以上
  - `human-judgement` TR-4.2: 抽样检查 20 首歌曲，标签准确性 > 85%
- **Notes**: 需要控制 API 调用频率，避免限流

## [ ] Task 5: 实现查询引擎 - 自然语言→标签权重→排序
- **Priority**: high
- **Depends On**: Task 4
- **Description**: 
  - 实现 LLM 解析函数：接收自然语言输入，输出 7 维 QueryWeights
  - 实现排序算法：加权余弦相似度匹配（情绪维度基于 Russell 模型特殊处理）
  - 定义 4 个预设场景的权重配置（专注/放松/提神/助眠）
  - 将预设配置保存到数据库 presets 表
- **Acceptance Criteria Addressed**: Requirement: 自然语言查询引擎
- **Test Requirements**:
  - `human-judgement` TR-5.1: 测试 5 个不同自然语言输入，标签权重输出合理
  - `human-judgement` TR-5.2: 测试排序结果，前 10 首歌曲匹配度高
- **Notes**: 排序算法采用加权余弦相似度，维度权重可配置

## [ ] Task 6: 实现动态歌单生成
- **Priority**: medium
- **Depends On**: Task 5
- **Description**: 
  - 实现歌单生成脚本：调用 ncm-cli playlist create 创建临时歌单
  - 调用 ncm-cli playlist add 批量添加排序后的歌曲
  - 支持自定义歌单名称和歌曲数量
- **Acceptance Criteria Addressed**: Requirement: 动态歌单生成
- **Test Requirements**:
  - `programmatic` TR-6.1: 成功创建歌单并添加 20 首歌曲
  - `human-judgement` TR-6.2: 在网易云音乐中验证歌单内容正确
- **Notes**: ncm-cli playlist add 支持批量添加，但单次最多添加 30 首

## [ ] Task 7: 验收与优化
- **Priority**: medium
- **Depends On**: Task 6
- **Description**: 
  - 测试 5 个自然语言查询，验证排序结果质量
  - 测试 4 个预设场景，验证歌单生成正确性
  - 根据反馈调整标签权重和排序算法
  - 整理最终交付物
- **Acceptance Criteria Addressed**: 所有需求
- **Test Requirements**:
  - `human-judgement` TR-7.1: 整体体验流畅，推荐结果符合预期
  - `human-judgement` TR-7.2: 文档完整，可追溯，可评审

---

# Task Dependencies

- Task 2 依赖 Task 1（需要歌曲数据）
- Task 3 依赖 Task 2（需要打标结果）
- Task 4 依赖 Task 2 / Task 3（需要打标结果和模糊歌曲列表）
- Task 5 依赖 Task 4（需要完整打标数据）
- Task 6 依赖 Task 5（需要查询引擎）
- Task 7 依赖 Task 6（需要完整功能）
