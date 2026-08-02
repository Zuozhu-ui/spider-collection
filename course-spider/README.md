# 📚 教务系统课表爬虫（course-spider）

针对**正方教务系统（URP）** 的课表爬虫。使用 Selenium 驱动浏览器，自动登录教务系统后抓取个人课程表，保存为 JSON 文件。

> 当前已适配：**西华师范大学**。如果你的学校也使用正方教务系统，只需要修改几处配置即可使用；否则需要参考下方教程自行适配。

## 工作原理

整个抓取流程分为两步，对应代码中的两个阶段：

1. **提取参数**：进入课表页面后，程序通过浏览器 JS 环境从页面中提取两个关键参数：
   - `lessonIds`：页面全局变量中保存的课程 ID 列表
   - `stdPersonId`：学生个人信息 ID（从 URL 或页面源码中提取）
2. **请求数据**：携带登录后的 Cookie（`SESSION`），向教务系统课表数据接口发送 POST 请求，拿到完整的课表 JSON 数据。

```
┌──────────────┐   登录    ┌──────────────────────┐
│ Edge/Chrome   │ ───────▶ │ 教务系统课表页面       │
│ (Selenium)    │          │ /student/for-std/     │
└──────────────┘          │   course-table        │
        │                            │
        │ 提取 lessonIds,             │
        │     stdPersonId            │
        ▼                            ▼
┌──────────────┐   POST    ┌──────────────────────┐
│ 课表数据接口   │ ────────▶ │ 教务系统服务端        │
│ /student/ws/ │  +Cookie  │                      │
│  schedule-   │           └──────────────────────┘
│  table/datum │
└──────────────┘
        │
        ▼
  courses.json（保存到桌面）
```

## 环境要求

- Python 3.x
- [Selenium](https://www.selenium.dev/)：`pip install selenium`
- Microsoft Edge 或 Google Chrome 浏览器（Selenium 会自动匹配已安装的浏览器驱动）

## 使用方法

1. **安装依赖**

   ```bash
   pip install selenium
   ```

2. **运行爬虫**

   ```bash
   python course_spider_standalone.py
   ```

3. **按提示操作**
   - 选择浏览器：输入 `1`（Edge）或 `2`（Chrome）
   - 程序自动打开学校首页，**手动登录教务系统**
   - 进入「我的课表」页面，等待课表加载完成
   - 回到终端窗口按 **Enter** 键

4. **获取结果**

   程序自动提取数据并保存到桌面：`~/Desktop/courses.json`

   文件内容为完整课表 JSON，包含课程名称、上课时间、星期、周次、教室、教师等信息。

## 适配自己的学校

不同学校的教务系统差异很大，需要根据自己学校的情况修改代码。代码中所有与学校相关的配置都集中在 `extract_schedule()` 函数中。

### 第一步：判断学校用的什么教务系统

| 特征 | 正方教务系统（本项目） | 其他系统 |
| --- | --- | --- |
| 课表页面 URL | `/student/for-std/course-table` | 各不相同 |
| 课表数据接口 | `/student/ws/schedule-table/datum` | 各不相同 |
| 页面存在变量 | `window.lessonIds` | 不一定存在 |

打开课表页面，按 `F12` → `Network`（网络）面板，刷新页面，观察课表数据是通过哪个接口请求的。如果符合左列特征，说明是**正方教务系统**，只需修改配置；否则需要自己适配（见第三步）。

### 第二步：正方教务系统（只需改配置）

如果学校是正方教务系统，修改 `course_spider_standalone.py` 中的以下几处：

| 配置项 | 默认值（西华师大） | 修改为 |
| --- | --- | --- |
| 学校首页 URL（`main()` 中 `driver.get(...)`） | `https://www.cwnu.edu.cn/` | 自己学校官网 |
| 教务系统直连域名（`extract_schedule()` 中） | `jwxt.cwnu.edu.cn` | 自己学校教务地址 |
| WebVPN 域名 | `webvpn.cwnu.edu.cn` | 自己学校的 VPN 地址 |
| Cookie 名称 | `SESSION` | 如果学校 Cookie 名称不同则修改 |

程序会自动检测当前页面是否为 WebVPN 环境并切换对应接口。

### 第三步：非正方系统（需自行适配）

如果学校不是正方教务系统，需要重写 `extract_schedule()` 的核心逻辑：

1. 登录教务系统并打开课表页面
2. 按 `F12` 打开开发者工具 → `Network` 面板
3. 刷新页面，找到返回课表数据的那个请求（通常是 XHR 类型的 JSON 请求）
4. 分析该请求：
   - **请求地址**（API URL）
   - **请求方法**（GET / POST）
   - **请求头**：Cookie、Referer、X-Requested-With 等
   - **请求参数**：通常包含学生 ID、周次等信息，需要观察从页面何处获取
5. 仿照本项目，将 `extract_schedule()` 中的 JS 提取逻辑和 POST 请求改为对应接口即可

**常见坑：**
- 部分教务系统的参数需要通过 `window.xxx` 变量获取，可用 `driver.execute_script()` 读取
- 部分系统对 `Referer` / `Origin` 校验严格，必须与浏览器请求保持一致
- 如果接口返回加密数据，需要另外分析解密逻辑

## 常见问题

**Q：提示「请先安装 Selenium」？**
运行 `pip install selenium` 安装依赖。

**Q：提示「未找到认证 Cookie」？**
登录状态丢失，关闭程序重新运行，重新登录教务系统。

**Q：提示「无法获取参数: lessonIds=0, stdPersonId=」？**
说明当前页面的参数提取失败。请确认：
1. 当前页面确实是课表页面（URL 包含 `/course-table`）
2. 课表已经完全加载
3. 如果使用了 WebVPN，请确认已通过 VPN 进入课表页

## License

仅供个人学习与交流使用。
