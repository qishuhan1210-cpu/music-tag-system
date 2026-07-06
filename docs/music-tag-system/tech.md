# 音乐标签体系 - 技术方案文档

## 1. 整体架构

```
┌────────────────────────────────────────────────────────────────────────┐
│                        Query Layer（查询层）                           │
│  ┌─────────────┐    ┌─────────────────┐    ┌─────────────────┐       │
│  │ 自然语言输入  │───▶│  LLM解析        │───▶│  标签权重向量    │       │
│  │ "我想放松"   │    │  NL→Tag Weights │    │  {#calm:8,...}  │       │
│  └─────────────┘    └─────────────────┘    └────────┬────────┘       │
│                                                       │               │
│  ┌─────────────┐                                     ▼               │
│  │ 预设场景    │                            ┌─────────────────┐       │
│  │ 专注/放松/  │                            │  排序算法        │       │
│  │ 提神/助眠   │───────────────────────────▶│  加权匹配打分    │       │
│  └─────────────┘                            └────────┬────────┘       │
│                                                       │               │
│                                                       ▼               │
│  ┌─────────────────────────────────────────────────────────────┐     │
│  │  动态生成歌单（临时）                                         │     │
│  │  ncm-cli playlist create + batch add songs                  │     │
│  └─────────────────────────────────────────────────────────────┘     │
└────────────────────────────────────────────────────────────────────────┘
                              ▲
                              │ 查询
┌────────────────────────────────────────────────────────────────────────┐
│                        Asset Layer（资产层）                           │
│  ┌─────────────────────────────────────────────────────────────┐       │
│  │  SQLite 本地数据库 (music_tags.db)                          │       │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │       │
│  │  │   songs      │  │  song_tags   │  │   presets    │      │       │
│  │  │   artists    │  │   tag_dims   │  │              │      │       │
│  │  │   albums     │  │  song_artists│  │              │      │       │
│  │  └──────────────┘  └──────────────┘  └──────────────┘      │       │
│  │                                                              │       │
│  │  情绪维度基于 Russell 环形模型（valence-arousal 二维空间）     │       │
│  │  标签体系：7个正交维度（Mood/Energy/Vocal/Style/Language/    │       │
│  │        Time/Instrument）                                      │       │
│  └─────────────────────────────────────────────────────────────┘       │
└────────────────────────────────────────────────────────────────────────┘
```

## 2. 数据模型定义

### 2.1 SQLite 数据库表结构

```sql
CREATE TABLE songs (
    id TEXT PRIMARY KEY,
    original_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    album_id TEXT,
    duration INTEGER,
    pure_music BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (album_id) REFERENCES albums(id)
);

CREATE TABLE artists (
    id TEXT PRIMARY KEY,
    original_id INTEGER NOT NULL,
    name TEXT NOT NULL
);

CREATE TABLE song_artists (
    song_id TEXT,
    artist_id TEXT,
    PRIMARY KEY (song_id, artist_id),
    FOREIGN KEY (song_id) REFERENCES songs(id),
    FOREIGN KEY (artist_id) REFERENCES artists(id)
);

CREATE TABLE albums (
    id TEXT PRIMARY KEY,
    original_id INTEGER NOT NULL,
    name TEXT NOT NULL
);

CREATE TABLE tag_dimensions (
    dimension TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    candidates TEXT NOT NULL
);

CREATE TABLE song_tags (
    song_id TEXT,
    dimension TEXT NOT NULL,
    tag TEXT NOT NULL,
    confidence REAL NOT NULL DEFAULT 0.0,
    valence REAL,
    arousal REAL,
    layer INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (song_id, dimension, tag),
    FOREIGN KEY (song_id) REFERENCES songs(id),
    FOREIGN KEY (dimension) REFERENCES tag_dimensions(dimension)
);

CREATE TABLE presets (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE preset_weights (
    preset_id TEXT,
    dimension TEXT NOT NULL,
    tag TEXT NOT NULL,
    weight INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (preset_id, dimension, tag),
    FOREIGN KEY (preset_id) REFERENCES presets(id),
    FOREIGN KEY (dimension) REFERENCES tag_dimensions(dimension)
);
```

### 2.2 Russell 环形模型情绪标签映射

基于 Valence-Arousal 二维空间定义情绪标签：

| 标签 | Valence（效价） | Arousal（唤醒度） | 描述 |
|------|----------------|------------------|------|
| #happy | 高（0.8-1.0） | 中高（0.6-0.8） | 愉悦、开心 |
| #calm | 中高（0.6-0.8） | 低（0.2-0.4） | 平静、安宁 |
| #emo | 低（0.2-0.4） | 中高（0.6-0.8） | 伤感、忧郁 |
| #healing | 高（0.8-1.0） | 中低（0.4-0.6） | 治愈、温暖 |
| #energetic | 中高（0.6-0.8） | 高（0.8-1.0） | 充满活力、兴奋 |
| #focused | 中（0.5-0.6） | 中（0.4-0.6） | 专注、集中 |
| #lonely | 低（0.2-0.4） | 中低（0.4-0.6） | 孤独、寂寞 |

### 2.3 七维标签体系及操作性定义

| 维度 | 候选标签 | 操作性定义 |
|------|---------|-----------|
| **Mood** | #happy #calm #emo #energetic #healing #focused #lonely | 基于 Russell 环形模型（valence-arousal 二维空间），通过歌词情感色彩推断。valence: 高=愉悦，低=不愉快；arousal: 高=兴奋，低=平静 |
| **Energy** | #high-energy #medium-energy #low-energy #silent | 基于歌曲时长和节奏推断。时长<180秒→#high-energy；180-300秒→#medium-energy；>300秒→#low-energy；纯自然声音→#silent |
| **Vocal** | #no-vocal #minimal-vocal #with-vocal | 基于网易云 pureMusic 标记和歌名关键词推断。pureMusic=true或含"instrumental"→#no-vocal；轻音乐、白噪音→#minimal-vocal；其他→#with-vocal |
| **Style** | #pop #rap #folk #rock #light-music #electronic #jazz #classical #white-noise #chinese-style #anime | 基于艺人名称和歌名关键词推断。如"周杰伦"→#pop，"法老"→#rap，"久石让"→#classical，"白噪音"→#white-noise |
| **Language** | #chinese #english #japanese #korean #instrumental | 基于艺人名称语言和歌词内容推断。中文艺人名→#chinese；英文艺人名→#english；日文/韩文同理；纯音乐→#instrumental |
| **Time** | #morning #afternoon #late-night #all-day | 基于能量和情绪维度的综合推断。#high-energy+#happy→#morning/#afternoon；#low-energy+#calm→#late-night；中性→#all-day |
| **Instrument** | #piano #guitar #strings #electronic #synthesizer #flute #drum #bass | 基于歌名关键词和风格推断。如"钢琴"→#piano，"吉他"→#guitar，"弦乐"→#strings，#classical→#strings，#electronic→#synthesizer |

### 2.4 查询权重向量（QueryWeights）

```typescript
interface QueryWeights {
  mood: Record<string, number>       // { "#happy": 8, "#calm": 6, ... }
  energy: Record<string, number>
  vocal: Record<string, number>
  style: Record<string, number>
  language: Record<string, number>
  time: Record<string, number>
  instrument: Record<string, number>
}
```

### 2.5 预设场景（PresetScene）

```typescript
interface PresetScene {
  id: string                    // "focus", "relax", "energize", "sleep"
  name: string                  // "专注工作", "放松心情", "提神醒脑", "助眠入梦"
  description: string           // 使用场景描述
  weights: QueryWeights         // 该场景的标签权重向量
}
```

## 3. 详细执行步骤（分阶段）

### 阶段一：数据采集（准备期）

**目标**：拉取红心歌单所有歌曲数据，建立本地数据库

| 步骤 | 操作 | 输出 |
|------|------|------|
| 1.1 | `ncm-cli playlist tracks` 获取红心歌单（加密ID 8ACE8D53BE0FD92D717CD6EF3099AFAA），分批次拉取（每次30首，共约18次） | 535首歌曲的完整元数据（ID、歌名、艺人、专辑、时长） |
| 1.2 | 创建 SQLite 数据库 `data/music_tags.db`，初始化表结构 | 本地数据库 |
| 1.3 | 将歌曲、艺人、专辑数据写入数据库 | 本地数据库 |

### 阶段二：第一层自动打标（免费信号）

**目标**：使用免费信号对所有歌曲完成初步打标，输出统计看板

| 步骤 | 操作 | 输出 |
|------|------|------|
| 2.1 | 基于艺人名称推断风格标签（如"法老"→#rap，"久石让"→#classical #light-music） | 风格维度标签 |
| 2.2 | 基于歌名关键词推断标签（如"钢琴曲"→#classical #no-vocal） | 多维度标签 |
| 2.3 | 基于时长和风格联合推断能量标签：① 若 `pureMusic=true` 或 Style 已确定为 `#classical`/`#light-music`/`#white-noise`，则忽略时长规则，改用风格先验（`#low-energy` 或 `#medium-energy`）；② 否则按时长推断：<180秒→`#high-energy`，180-300秒→`#medium-energy`，>300秒→`#low-energy` | 能量维度标签 |
| 2.4 | 基于网易云 `pureMusic` 标记推断人声标签 | 人声维度标签 |
| 2.5 | 基于艺人地区推断语言标签（中文艺人→#chinese，英文艺人→#english） | 语言维度标签 |
| 2.6 | 标记置信度：自动推断的标签置信度设为 0.6-0.8 | 置信度数据 |
| 2.7 | 输出统计看板（标签分布、覆盖率、模糊歌曲占比） | `docs/music-tag-system/tag-statistics.md` |

### 阶段三：第二层 LLM+歌词打标（仅模糊歌曲）

**目标**：对第一层无法确定的歌曲，使用 LLM+歌词进行深度打标

| 步骤 | 操作 | 输出 |
|------|------|------|
| 3.1 | 筛选模糊歌曲（置信度 < 0.7 的维度或标签数量 < 3 的歌曲） | 模糊歌曲列表（约160-260首） |
| 3.2 | 调用 `ncm-cli song lyric` 获取歌词，去重处理（压缩副歌重复） | 去重后的歌词 |
| 3.3 | 将「歌名+艺人+歌词」喂给 LLM，输出完整七维标签+置信度（含 valence/arousal） | 精准标签数据 |
| 3.4 | 更新本地数据库，合并第一层和第二层标签 | 完整打标结果 |
| 3.5 | 人工抽查 20 首歌曲的标签准确性 | 质量验证报告 |

### 阶段四：查询引擎实现

**目标**：实现自然语言→标签权重→排序选歌的完整流程

| 步骤 | 操作 | 输出 |
|------|------|------|
| 4.1 | 实现 LLM 解析函数：接收自然语言输入，输出 QueryWeights | NL→权重解析器 |
| 4.2 | 实现排序算法：计算每首歌与查询权重的匹配度（加权余弦相似度） | 排序函数 |
| 4.3 | 实现场景预设：4个预设场景的权重配置 | 预设配置文件 |
| 4.4 | 实现歌单生成：调用 `ncm-cli playlist create` 创建临时歌单，调用 `ncm-cli playlist add` 添加歌曲 | 动态歌单生成器 |

### 阶段五：验收与优化

**目标**：验证系统功能，收集反馈，持续优化

| 步骤 | 操作 | 输出 |
|------|------|------|
| 5.1 | 测试 5 个不同的自然语言查询，验证排序结果质量 | 测试报告 |
| 5.2 | 测试 4 个预设场景，验证歌单生成正确性 | 测试报告 |
| 5.3 | 根据反馈调整标签权重和排序算法 | 优化后的配置 |
| 5.4 | 清理临时数据文件，整理最终输出 | 最终交付物 |

## 4. 关键技术决策

### 4.1 标签推断规则（第一层）

| 维度 | 推断依据 | 置信度 |
|------|---------|--------|
| Style | 艺人名称关键词匹配（如"周杰伦"→#pop，"GAI"→#rap） | 0.8 |
| Style | 歌名关键词匹配（如"钢琴"→#classical，"白噪音"→#white-noise） | 0.85 |
| Vocal | pureMusic=true → #no-vocal；歌名含"instrumental"→#no-vocal | 0.9 |
| Energy | **优先**：`pureMusic=true` 或 Style 为 `#classical`/`#light-music`/`#white-noise` → 忽略时长，改用风格先验（`#low-energy` 或 `#medium-energy`），置信度 0.75；**否则**：时长<180秒 → `#high-energy`，180-300秒 → `#medium-energy`，>300秒 → `#low-energy` | 0.6 |
| Language | 艺人名称中文 → #chinese；英文 → #english | 0.7 |
| Mood | 歌名关键词（如"快乐"→#happy，"孤独"→#lonely） | 0.65 |
| Instrument | 歌名关键词匹配（如"钢琴"→#piano，"吉他"→#guitar，"弦乐"→#strings） | 0.8 |

### 4.2 LLM 打标提示词设计

```
你是一个音乐标签专家。请根据以下歌曲信息，为其打上七维标签。

情绪维度基于 Russell 环形模型（valence-arousal 二维空间）：
- valence（效价）：高=愉悦，低=不愉快
- arousal（唤醒度）：高=兴奋，低=平静
- 情绪标签坐标映射：
  #happy: valence 0.8-1.0, arousal 0.6-0.8
  #calm: valence 0.6-0.8, arousal 0.2-0.4
  #emo: valence 0.2-0.4, arousal 0.6-0.8
  #healing: valence 0.8-1.0, arousal 0.4-0.6
  #energetic: valence 0.6-0.8, arousal 0.8-1.0
  #focused: valence 0.5-0.6, arousal 0.4-0.6
  #lonely: valence 0.2-0.4, arousal 0.4-0.6

歌曲信息：
歌名：{songName}
艺人：{artists}
歌词：{lyrics}

标签维度及候选值：
1. mood: #happy #calm #emo #energetic #healing #focused #lonely
2. energy: #high-energy #medium-energy #low-energy #silent
3. vocal: #no-vocal #minimal-vocal #with-vocal
4. style: #pop #rap #folk #rock #light-music #electronic #jazz #classical #white-noise #chinese-style #anime
5. language: #chinese #english #japanese #korean #instrumental
6. time: #morning #afternoon #late-night #all-day
7. instrument: #piano #guitar #strings #electronic #synthesizer #flute #drum #bass

请输出JSON格式，包含每个维度的标签数组、置信度，以及情绪维度的valence和arousal值：
{
  "tags": {
    "mood": ["#happy"],
    "energy": ["#high-energy"],
    "vocal": ["#with-vocal"],
    "style": ["#pop"],
    "language": ["#chinese"],
    "time": ["#all-day"],
    "instrument": ["#piano"]
  },
  "confidence": {
    "mood": 0.9,
    "energy": 0.85,
    "vocal": 0.95,
    "style": 0.8,
    "language": 0.95,
    "time": 0.7,
    "instrument": 0.8
  },
  "valence": 0.85,
  "arousal": 0.7
}
```

### 4.3 排序算法

采用**加权余弦相似度**作为排序依据，情绪维度特殊处理：

```
score(song, query) = Σ(dimension_weight × cosine_similarity(song_tags, query_weights))

其中：
- dimension_weight: 各维度的权重（可配置，默认为1）
- cosine_similarity: 歌曲标签向量与查询权重向量的余弦相似度
- 标签向量: 将标签转换为one-hot向量，权重标签转换为加权向量

情绪维度特殊处理（基于 Russell 模型）：
- 当查询中包含情绪标签时，额外计算 valence-arousal 空间的欧氏距离
- 距离越近，匹配度越高
- 情绪维度的综合得分 = 余弦相似度 × (1 - 距离归一化值)
```

### 4.4 歌词去重策略

```
1. 按行分割歌词
2. 使用有序字典保留首次出现的行，去除后续重复行
3. 保留前100行（避免超长歌词）
4. 去除纯时间戳行（如 "[00:00.00]"）
```

## 5. 风险与预案

### 5.1 API 限流风险

| 风险 | 影响 | 预案 |
|------|------|------|
| 歌词 API 调用频繁被限流 | Layer 2 打标中断 | 增加调用间隔（1-2秒/次），分批执行，失败重试 |
| LLM API 调用超时/限流 | 查询功能不可用 | 设置超时重试，缓存热门查询结果 |

### 5.2 打标准确性风险

| 风险 | 影响 | 预案 |
|------|------|------|
| 第一层自动打标错误率高 | 后续排序结果差 | 人工抽查验证，发现错误规则及时修正 |
| LLM 打标主观性强 | 同一首歌不同时间打标结果不同 | 设置置信度阈值，低置信度结果需人工确认 |

### 5.3 数据一致性风险

| 风险 | 影响 | 预案 |
|------|------|------|
| 网易云歌曲数据变更 | 本地数据过期 | 定期（每月）重新同步歌曲数据 |
| 本地 JSON 文件损坏 | 数据丢失 | 定期备份，使用 git 版本控制 |

### 5.4 性能风险

| 风险 | 影响 | 预案 |
|------|------|------|
| 535首歌曲排序耗时过长 | 查询响应慢 | 预计算标签向量，使用向量化计算加速 |
| 歌词数据占用存储空间大 | 本地存储压力 | 歌词按需获取，不永久存储，仅在打标时使用 |

## 6. 文件结构

```
网易云音乐/
├── docs/                              # For Human
│   └── music-tag-system/
│       ├── index.md                   # 项目索引文档
│       ├── prd.md                     # 需求文档
│       ├── tech.md                    # 技术文档
│       └── tag-statistics.md          # 标签统计报告（阶段二输出）
│
├── data/                              # 数据文件
│   └── music_tags.db                  # SQLite 数据库（歌曲、标签、预设）
│
├── .trae/specs/                       # For Agent
│   └── music-tag-system/
│       ├── spec.md                    # 需求定义
│       ├── tasks.md                   # 任务分解
│       └── checklist.md               # 验证检查点
│
└── scripts/                           # 脚本文件（可选）
    ├── fetch-songs.py                 # 拉取歌曲数据并写入数据库
    ├── tag-layer1.py                  # 第一层自动打标
    ├── tag-layer2.py                  # 第二层LLM打标
    ├── query-engine.py                # 查询引擎
    └── generate-playlist.py           # 生成歌单
```
