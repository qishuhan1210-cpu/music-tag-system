# 网易云音乐标签体系

为网易云音乐歌曲建立多维标签体系，实现自然语言查询→动态歌单生成的完整流程。

## 项目结构

```
网易云音乐/
├── README.md                    # 项目入口，目录结构与导航指引
├── todo.md                      # [临时] 原始需求记录（待清理）
├── my_music_list.md             # [临时] 音乐库全景快照（待清理）
│
├── docs/                        # 文档目录（For Human）
│   ├── ncm-cli-guide.md         # ncm-cli 命令速查手册（固定）
│   └── music-tag-system/        # 项目文档目录
│       ├── index.md             # $index_doc - 项目索引与资产清单
│       ├── prd.md               # $prd_doc - 产品需求文档
│       ├── tech.md              # $tech_doc - 技术方案文档
│       └── *.md                 # $ext_docs - 阶段输出报告、统计分析等
│
├── .trae/specs/                 # 执行文档（For Agent）
│   └── music-tag-system/
│       ├── spec.md              # $spec_doc - 需求定义与变更说明
│       ├── tasks.md             # $tasks_doc - 任务分解与验收标准
│       └── checklist.md         # $checklist_doc - 验证检查点
│
├── data/                        # 数据目录
│   └── *.db / *.json            # 数据文件（SQLite、中间数据等）
│
└── scripts/                     # 脚本目录
    └── *.py / *.sh              # 自动化脚本
```

## 文件说明

### 根目录

| 文件 | 性质 | 说明 |
|------|------|------|
| `README.md` | 固定 | 项目入口，目录结构与导航指引 |
| `todo.md` | 临时 | 原始需求记录，后续清理 |
| `my_music_list.md` | 临时 | 音乐库全景快照，后续清理 |

### docs/ 目录

| 文件/目录 | 性质 | 说明 |
|-----------|------|------|
| `ncm-cli-guide.md` | 固定 | ncm-cli 命令速查手册，包含真实 API 返回结构和实战示例 |
| `music-tag-system/` | 项目文档 | 音乐标签体系项目文档集合 |

**项目文档规范**：

| 规范占位符 | 实际文件 | 说明 |
|-----------|---------|------|
| `$index_doc` | `index.md` | 项目索引：资产清单、设计决策、任务进度 |
| `$prd_doc` | `prd.md` | 产品需求文档：问题陈述、用户故事、设计决策 |
| `$tech_doc` | `tech.md` | 技术方案文档：架构设计、数据模型、执行步骤 |
| `$ext_docs` | `*.md` | 阶段输出：统计报告、验证报告等 |

### .trae/specs/ 目录

| 规范占位符 | 实际文件 | 说明 |
|-----------|---------|------|
| `$spec_doc` | `spec.md` | 需求定义与变更说明 |
| `$tasks_doc` | `tasks.md` | 任务分解、优先级、依赖、验收标准 |
| `$checklist_doc` | `checklist.md` | 验证检查点，覆盖所有任务和定义 |

### data/ 目录

存放项目运行过程中产生的数据文件，如 SQLite 数据库、中间 JSON 数据等。

### scripts/ 目录

存放自动化脚本，用于数据采集、打标、查询、歌单生成等任务。

## 阅读路线

```
README.md → docs/ncm-cli-guide.md（执行参考）
    ↓
docs/music-tag-system/index.md → prd.md / tech.md → .trae/specs/
```

## 核心目标

1. **构建 7 维标签体系**：Mood（情绪）、Energy（能量）、Vocal（人声）、Style（风格）、Language（语言）、Time（时段）、Instrument（配器）
2. **分层打标策略**：第一层自动（免费信号），第二层 LLM+歌词（仅模糊歌曲）
3. **自然语言查询**：输入"我想放松"→自动匹配标签→返回推荐歌曲
4. **动态歌单生成**：基于查询结果自动创建网易云歌单

## 快速开始

```bash
# 验证登录状态
ncm-cli user info --output json

# 获取红心歌单
ncm-cli user favorite --output json

# 开始数据采集（详情见 ncm-cli-guide.md）
ncm-cli playlist tracks --playlistId <歌单ID> --limit 30 --offset 0 --output json
```