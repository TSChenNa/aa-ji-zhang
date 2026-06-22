AA 记账工具（命令行）

快速开始：

1. 初始化数据文件：

```bash
python app.py init
```

2. 创建项目：

```bash
python app.py create-project --name "北京游" --date "2026-06-22" --place "北京" --participants "张三,李四,王五"
```

3. 添加支出：

```bash
python app.py add-expense --project 1 --purpose "吃" --amount 120 --payer 张三 --note "晚餐"
```

4. 查看项目并计算AA：

```bash
python app.py show-project --project 1
```

说明：
- 支出用途可选：单程车票/机票、住宿、吃、纪念品、市内交通、其他
- 系统会根据参与人均摊总金额，计算每人应收/应付，并给出谁向谁付款的结算建议

Web 前端与后端

1. 启动 Flask 后端（API）：

```bash
python backend/app.py
```

后端监听 `http://localhost:5000`，并提供 REST API 接口，同时会在根路径提供前端静态文件（如果存在）。

2. 打开前端：

- 直接在浏览器中打开 [frontend/index.html](frontend/index.html)，或在后端运行时访问 `http://localhost:5000/` 来使用内置静态文件服务。

前端使用 React（通过 CDN）实现，允许创建项目、添加支出并查看 AA 结算建议。

前端（本地构建）

如果你想使用本地构建（Vite + React）：

1. 进入前端目录并安装依赖：

```bash
cd frontend
npm install
```

2. 启动开发服务器：

```bash
npm run dev
```

3. 构建生产包并由后端提供：

```bash
npm run build
# 启动后端
python backend/app.py
# 访问 http://localhost:5000/
```

说明：构建结果会输出到 `frontend/dist`，`backend/app.py` 会优先从该目录提供静态文件。
