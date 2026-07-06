# ncm-cli 轻量级命令指南

> 为音乐标签体系项目量身定制的命令速查手册

---

## 基础信息

```bash
# 版本信息
ncm-cli -V

# 输出格式（所有命令通用）
--output json    # 默认，适合编程处理
--output human   # 人类可读格式
--output table   # 表格格式
```

---

## 一、登录与配置

```bash
# 登录（首次使用必做）
ncm-cli login

# 退出登录
ncm-cli logout

# 交互式配置向导（设置 API 凭证和播放器）
ncm-cli configure

# 配置管理
ncm-cli config set <key> <value>
ncm-cli config get <key>
ncm-cli config list

# 升级
ncm-cli upgrade
```

---

## 二、用户数据

### 2.1 基本信息

```bash
# 获取当前用户信息（验证登录状态）
ncm-cli user info --output json
```

**返回结构**：
```json
{
  "code": 200,
  "data": {
    "originalId": 321324345,
    "id": "799439E0703C33F09EBA4F6790A9B447",
    "nickname": "huang-xingbiao",
    "avatarUrl": "http://p2.music.126.net/...",
    "vipDetail": [...]
  }
}
```

### 2.2 红心歌单（核心）

```bash
# 获取我的红心歌单（返回歌单对象，含 playlistId）
ncm-cli user favorite --output json
```

**返回结构**：
```json
{
  "code": 200,
  "data": {
    "originalId": 447173684,
    "id": "8ACE8D53BE0FD92D717CD6EF3099AFAA",
    "name": "huang-xingbiao喜欢的音乐",
    "playCount": 1645
  }
}
```

### 2.3 播放历史

```bash
# 最近播放歌曲列表
ncm-cli user history --output json

# 听歌排行榜
ncm-cli user listen-ranking --output json
```

---

## 三、歌单操作

### 3.1 歌单列表

```bash
# 获取我创建的歌单
ncm-cli playlist created --output json

# 获取我收藏的歌单
ncm-cli playlist collected --output json
```

### 3.2 歌单详情

```bash
# 获取歌单详情
ncm-cli playlist get --playlistId <歌单ID> --output json

# 获取歌单歌曲列表（核心，分页获取）
ncm-cli playlist tracks --playlistId <歌单ID> --limit 30 --offset 0 --output json
```

**参数说明**：
- `--playlistId`: 加密歌单 ID（必需）
- `--limit`: 每次获取数量，最大 500，建议 30
- `--offset`: 偏移量，用于分页

**返回结构**（playlist tracks）：
```json
{
  "code": 200,
  "data": [
    {
      "originalId": 2103764064,
      "id": "32289EFA4390C4530BB0BBCC0DF009A9",
      "name": "阳光男孩阳光女孩2023",
      "duration": 277996,
      "artists": [
        {
          "originalId": 865007,
          "id": "4479F1B58A26E8B1237BADB500413997",
          "name": "法老"
        }
      ],
      "fullArtists": [/* 完整艺人列表 */],
      "album": {
        "originalId": 179971618,
        "id": "01CCD376C7F58AD4A1F3A2E64D84742B",
        "name": "阳光男孩阳光女孩2023"
      },
      "liked": true,
      "coverImgUrl": "http://p1.music.126.net/...",
      "vocalFlag": null,
      "emotionTag": null,
      "extMap": {
        "addTime": 1777264001238
      },
      "playFlag": true,
      "downloadFlag": true,
      "vipFlag": false
    }
  ]
}
```

**关键字段说明**：
| 字段 | 说明 |
|------|------|
| `id` | 加密歌曲 ID（用于后续 API 调用） |
| `originalId` | 原始数字 ID |
| `name` | 歌曲名称 |
| `duration` | 时长（毫秒） |
| `artists` | 主要艺人列表 |
| `fullArtists` | 完整艺人列表 |
| `album` | 专辑信息（含加密 ID） |
| `liked` | 是否已红心 |
| `coverImgUrl` | 封面图片 URL |
| `vocalFlag` | 人声标记（部分歌曲有值） |
| `extMap.addTime` | 添加到歌单的时间戳 |

### 3.3 歌单管理

```bash
# 创建歌单
ncm-cli playlist create --name <歌单名称> --desc <描述>

# 批量添加歌曲
ncm-cli playlist add --playlistId <歌单ID> --trackIds <歌曲ID1,歌曲ID2>

# 批量删除歌曲
ncm-cli playlist remove --playlistId <歌单ID> --trackIds <歌曲ID1,歌曲ID2>

# 更新歌单信息
ncm-cli playlist updateName --playlistId <歌单ID> --name <新名称>
ncm-cli playlist updateDesc --playlistId <歌单ID> --desc <新描述>
```

---

## 四、歌曲操作

### 4.1 获取歌词（核心）

```bash
# 获取歌曲歌词（必须使用加密 songId）
ncm-cli song lyric --songId <加密歌曲ID> --output json
```

**返回结构**（有歌词歌曲）：
```json
{
  "code": 200,
  "data": {
    "originalId": 2103764064,
    "songId": "32289EFA4390C4530BB0BBCC0DF009A9",
    "lyric": "[00:00.00] 作词 : ...\n[00:30.18]法老：...",
    "noLyric": false,
    "transLyric": null,
    "txtLyric": "作词：...\n法老：...",
    "romalrc": null,
    "pureMusic": null
  }
}
```

**返回结构**（纯音乐歌曲）：
```json
{
  "code": 200,
  "data": {
    "originalId": 1423158948,
    "songId": "ECC5D52F2A45A7DAAD80B35093D50312",
    "lyric": null,
    "noLyric": true,
    "transLyric": null,
    "txtLyric": null,
    "romalrc": null,
    "pureMusic": true
  }
}
```

**字段说明**：
| 字段 | 说明 |
|------|------|
| `songId` | 加密歌曲 ID |
| `lyric` | 带时间戳的逐行歌词（纯音乐为 null） |
| `txtLyric` | 纯文本歌词（无时间戳，纯音乐为 null） |
| `transLyric` | 翻译歌词（如有） |
| `noLyric` | 是否无歌词（纯音乐为 true） |
| `pureMusic` | 是否纯音乐（纯音乐歌曲为 true） |

**关键发现**：`pureMusic` 字段在 `song lyric` 端点中准确返回纯音乐标记，可用于第一层自动打标的 Vocal 维度推断

### 4.2 红心/取消红心

```bash
ncm-cli song like --songId <加密歌曲ID>
ncm-cli song dislike --songId <加密歌曲ID>
```

---

## 五、专辑操作

```bash
# 获取专辑详情
ncm-cli album get --albumId <加密专辑ID> --output json

# 获取专辑歌曲列表
ncm-cli album tracks --albumId <加密专辑ID> --output json

# 获取我收藏的专辑列表
ncm-cli album collected --output json
```

---

## 六、艺人操作

```bash
# 获取艺人歌曲列表
ncm-cli artist songs --artistId <加密艺人ID> --limit 30 --offset 0 --output json
```

---

## 七、搜索

```bash
# 搜索歌曲
ncm-cli search song --keyword <关键词> --limit 30 --offset 0 --output json

# 搜索专辑
ncm-cli search album --keyword <关键词> --limit 30 --output json

# 搜索歌单
ncm-cli search playlist --keyword <关键词> --limit 30 --output json

# 综合搜索
ncm-cli search all --keyword <关键词> --limit 30 --output json
```

---

## 八、常用命令速查表

| 用途 | 命令 |
|------|------|
| 获取红心歌单 | `ncm-cli user favorite --output json` |
| 获取歌单歌曲列表 | `ncm-cli playlist tracks --playlistId <ID> --limit 30 --offset 0 --output json` |
| 获取歌曲歌词 | `ncm-cli song lyric --songId <加密ID> --output json` |
| 获取专辑详情 | `ncm-cli album get --albumId <加密ID> --output json` |
| 获取艺人歌曲 | `ncm-cli artist songs --artistId <加密ID> --output json` |
| 搜索歌曲 | `ncm-cli search song --keyword <词> --output json` |
| 创建歌单 | `ncm-cli playlist create --name <名称>` |
| 添加歌曲到歌单 | `ncm-cli playlist add --playlistId <ID> --trackIds <IDs>` |

---

## 九、JSON 数据提取示例

### 提取红心歌单 ID

```bash
ncm-cli user favorite --output json | jq '.data.id'
```

### 提取歌单中所有歌曲信息

```bash
ncm-cli playlist tracks --playlistId <ID> --limit 500 --output json | jq '.data'
```

### 提取歌曲 ID 列表

```bash
ncm-cli playlist tracks --playlistId <ID> --limit 500 --output json | jq '.data[].id'
```

### 提取歌词文本（去时间戳）

```bash
ncm-cli song lyric --songId <ID> --output json | jq '.data.txtLyric'
```

### 提取艺人名称列表

```bash
ncm-cli playlist tracks --playlistId <ID> --limit 30 --output json | jq '.data[].artists[].name'
```

---

## 十、项目实战流程

### 阶段一：数据采集

```bash
# 1. 获取红心歌单 ID
ncm-cli user favorite --output json | jq '.data.id'

# 2. 分页获取所有歌曲（假设红心歌单ID为 8ACE8D53BE0FD92D717CD6EF3099AFAA）
ncm-cli playlist tracks --playlistId 8ACE8D53BE0FD92D717CD6EF3099AFAA --limit 30 --offset 0 --output json
ncm-cli playlist tracks --playlistId 8ACE8D53BE0FD92D717CD6EF3099AFAA --limit 30 --offset 30 --output json
# ... 直到 offset 覆盖所有歌曲
```

### 阶段二：获取歌词

```bash
# 对每首模糊歌曲获取歌词（使用加密 songId）
ncm-cli song lyric --songId 32289EFA4390C4530BB0BBCC0DF009A9 --output json
```

### 阶段四：生成歌单

```bash
# 创建歌单
ncm-cli playlist create --name "专注工作" --desc "适合专注工作时听的音乐"

# 批量添加歌曲（逗号分隔）
ncm-cli playlist add --playlistId <新歌单ID> --trackIds "ID1,ID2,ID3,ID4,ID5"
```

---

## 十一、注意事项

1. **加密 ID**：所有 ID 参数均为网易云音乐加密 ID（如 `8ACE8D53BE0FD92D717CD6EF3099AFAA`），不能使用原始数字 ID
2. **分页限制**：`playlist tracks` 最大每次 500 条，超过需分页
3. **速率限制**：避免短时间大量请求，建议间隔 1-2 秒
4. **歌词返回**：`lyric` 字段带时间戳，`txtLyric` 为纯文本；`pureMusic` 可能为 null
5. **登录状态**：首次使用需 `ncm-cli login` 或 `ncm-cli configure` 完成登录
6. **红心歌单**：红心歌单 ID 固定为 `8ACE8D53BE0FD92D717CD6EF3099AFAA`（当前用户）