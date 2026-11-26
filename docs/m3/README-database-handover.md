# M3：课程、场地和路网数据库

> 原始交接说明，目录路径为打包前布局。当前仓库的可运行命令见 [`README.md`](README.md)。

本目录包含 PostgreSQL 迁移、原样保留的课程工作簿、可重复导入器、约束验证以及两张可直接打开的 PNG ER 图。M2 交接数据位于同级目录 `m2数据文件（用于导入）`。**不要把本样本描述为已逐条独立核实的官方课表。**

## 数据来源和边界

- `data\课程节次.xlsx` 是原文件，SHA-256 为 `b07564ccd525b03cf7b0b0314a9d5707c7bebd15aed94c0095ce57f43384ee12`：25 门课、40 个 section、47 条每周上课安排、30 个假设赶课案例；案例不是个人课表。导入器保留原始工作表及行号。
- 工作簿未记录学期、逐条官方查询 URL 和原始查询日期；M2 的 2026-11-24 是工作簿核对日期，不能代替原始课表查询日期。`sections.term_id` 因此为 `NULL`。尚需由数据提供者补充原始证据，才能完成逐条真实性验收。详见 `data\数据来源.json`。
- `..\m2数据文件（用于导入）` 包含 M2 场地、路网、来源、缺口、模型和案例资料，原作者说明与文件校验值见其中的 `README.md`、`field_dictionary.md` 和 `validation_report.json`。它们是依赖材料，不是本次新采集的数据。
- M021 的 `ICP / UG-101 / UG` 不在 M2 核心目录：保留原文，`venue_id = NULL`，不构造假场地或连接。`has_steps = NULL` 表示未知，不是无台阶。M2 的时间为未校准模型假设，路网不是实地验证的无障碍导航。
- 周期仅由日期范围和星期组成，未列节假日、临时调课和取消；示例查询结果不是某天课程实际开课的证明。

## 文件

- `database\1.sql`：事务式建表、主外键、检查约束和视图。
- `scripts\写入数据脚本.py`、`scripts\数据库连接脚本.py`：从工作簿及 M2 文件导入。
- `docs\ER_课程与课表.png`、`docs\ER_场地路网与证据.png`：高清 ER 图；同名 SVG 适合放大。
- `tests\verify_database.py`：无效输入、回滚、场地映射和二次导入一致性检查。
- `docs\database-validation.txt`、`docs\fresh-database-validation.txt`：解析、约束、回滚、重导及从空库重现的实际输出。

## 在空 PostgreSQL 数据库运行

需要 PostgreSQL 14 或更高版本（含 `psql`）、Python 3.9 或更高版本和创建数据库的权限。以下为 Windows PowerShell 示例；先按本机实际情况设置已存在的数据库角色。密码只应注入当前进程环境，**不要写入仓库、终端记录或命令行参数**。远程连接请配置 `PGSSLMODE=verify-full` 及必要的 `PGSSLROOTCERT`；下面的 `disable` 仅用于本机回环连接。

在本目录运行。示例将虚拟环境放在交付文件夹之外；如该路径已被占用，请选择另一个位置，并在任务 2 中使用同一个 Python：

```powershell
$venvRoot = Join-Path $env:LOCALAPPDATA 'cityu-m3-venv'
py -3 -m venv $venvRoot
if ($LASTEXITCODE -ne 0) { throw '创建 Python 虚拟环境失败。' }
$python = Join-Path $venvRoot 'Scripts\python.exe'
& $python -m pip install 'openpyxl==3.1.5' 'pg8000==1.31.6'
if ($LASTEXITCODE -ne 0) { throw '安装 Python 依赖失败。' }
$env:PGHOST = '127.0.0.1'
$env:PGPORT = '5432'
$env:PGUSER = 'your_database_role'
$env:PGSSLMODE = 'disable'
# 如果需要密码，通过安全方式设置当前进程的 PGPASSWORD；不要提交它。
# 如果 M2 数据已放在仓库的其他位置，设置该目录的绝对路径：
# $env:M3_M2_DIR = 'C:\实际路径\M2数据目录'
$env:PGDATABASE = 'postgres'
createdb cityu_m3_real
if ($LASTEXITCODE -ne 0) { throw '创建真实样本数据库失败；请检查权限和数据库是否已存在。' }
$env:PGDATABASE = 'cityu_m3_real'
psql -X -v ON_ERROR_STOP=1 -f .\database\1.sql
if ($LASTEXITCODE -ne 0) { throw '数据库建表失败。' }
& $python -B .\scripts\写入数据脚本.py
if ($LASTEXITCODE -ne 0) { throw '首次导入失败。' }
& $python -B .\scripts\写入数据脚本.py
if ($LASTEXITCODE -ne 0) { throw '重复导入失败。' }
& $python -B -m unittest discover -s .\tests -p "test_*.py" -v
if ($LASTEXITCODE -ne 0) { throw '输入解析测试失败。' }
& $python -B .\tests\verify_database.py
if ($LASTEXITCODE -ne 0) { throw '数据库验证失败。' }
Remove-Item Env:\PGPASSWORD -ErrorAction SilentlyContinue
```

`createdb` 和 `1.sql` 仅对新数据库执行一次；迁移不会在已有 `cityu` schema 上覆盖数据。导入器第一次运行要求目标 schema 的业务表为空，随后可对**完全相同的输入**重复运行。它在同一事务内加锁、按稳定主键 upsert；输入文件的组合指纹变化时会明确拒绝，而不是悄悄残留旧记录。要更新数据，请建立新数据库并审阅数据迁移，勿直接更改指纹。一次失败全部回滚；不删除应用创建的课表。

导入器默认读取本目录的 `data\课程节次.xlsx` 和同级的 `m2数据文件（用于导入）`。M2 目录必须同时包含 `sources.yaml`、`venues.csv`、`venue_aliases.csv`、`route_nodes.csv`、`route_edges.csv`、`coverage_gaps.csv`、`time_model.json` 和 `demo_cases.json`。如果仓库已有相同版本的 M2 文件，可设置 `M3_M2_DIR` 指向其实际目录，无须重复上传；工作簿改放其他位置时可设置 `M3_WORKBOOK`。这两个环境变量也供测试使用；导入命令的 `--workbook`、`--m2-dir` 参数可覆盖相应默认值。

导入器核验工作簿 SHA-256、表头、课程与案例引用、场地和楼层、M2 案例路径及模型时间。不存在映射时显式报告并保留原始地点，不猜测连接。默认连接参数为 `PGHOST`、`PGPORT`、`PGDATABASE`、`PGUSER`、`PGPASSWORD`；`PGSSLMODE` 支持 `disable`、`require`、`verify-ca`、`verify-full`，其中 `require` 加密但不验证证书。远程默认使用 `verify-full`。

同级 M2 目录中的 `generate_er.py` 可重新绘制两张 ER 图，输出到本目录 `docs` 并覆盖同名 PNG/SVG；如需使用，先在上述虚拟环境中安装 `Pillow`，再从本目录运行 `& $python -B '..\m2数据文件（用于导入）\generate_er.py'`。

## 设计要点

课程、section、课程时间模式、专业、场地、楼层、节点、边和来源分别成表；section–专业及多来源关系使用关联表。核心关系以主键、唯一键和外键保持第三范式；`sources.metadata` 保留原始来源记录、`test_scenarios.expected_result` 保存 M2 的演示结果快照，是有意保留的原文/快照，不作为规范化事实源。

CRN 按文本保存，`(batch_id, crn)` 唯一；已知学期时 `(term_id, crn)` 也唯一。时间必须同日且结束晚于开始，日期范围内必须至少有一个指定星期；地点外键同时校验楼宇、规范房号和楼层。房号只去掉首尾空格并将开头 `LT-` 规范为 `LT`，不去掉 `UG-101` 或 `15-231` 的连字符。楼层仅转换输入中已有的明确记法，不为符号楼层猜测数字次序。路网边有方向、来源、证据状态和可空台阶状态；估计上下界必须成对且有效。

工作簿和源表均无个人身份数据；数据库结构允许应用以后创建演示课表，但仓库不应包含实际学生的个人课表或任何登录凭据。
