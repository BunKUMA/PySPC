# STATEC 数据分析系统

这是一个用于分析STATEC格式CSV文件的Web应用程序，支持数据可视化、规格控制和趋势分析。

## 功能特性

- 📁 支持STATEC格式CSV文件上传
- 📊 数据可视化图表显示
- 📈 趋势分析和控制图
- 🎯 规格上限/下限显示
- 🔍 多参数数据对比
- 📱 响应式Web界面

## 系统架构

- **后端**: FastAPI + Python
- **前端**: Vue 3 + Element Plus + ECharts
- **数据处理**: Pandas + STATEC解析器

## 安装和运行

### 环境要求

- Python 3.8+
- Node.js 16+
- npm 或 yarn

### 后端设置

1. 进入后端目录：
```bash
cd backend
```

2. 安装Python依赖：
```bash
pip install -r requirements.txt
```

3. 启动后端服务：
```bash
python main.py
```

后端服务将在 http://localhost:8000 启动

### 前端设置

1. 进入前端目录：
```bash
cd frontend
```

2. 安装Node.js依赖：
```bash
npm install
```

3. 启动开发服务器：
```bash
npm run dev
```

前端服务将在 http://localhost:5173 启动

### 快速启动（Windows）

使用提供的启动脚本：
```bash
start.bat
```

## 使用方法

1. **上传文件**: 在Web界面中拖拽或选择STATEC格式的CSV文件
2. **查看数据**: 系统自动解析并显示测试数据概览
3. **选择参数**: 从下拉菜单中选择要分析的测试参数
4. **查看图表**: 系统显示选中参数的趋势图，包含上限和下限
5. **规格信息**: 查看每个参数的规格要求

## 数据格式

系统支持以下STATEC测试类型：
- **DC**: 直流测试
- **EAS**: 电气特性测试
- **DVDS**: 数字视频测试
- **RG**: 射频测试

### 数据结构

- `tag`: 测试类型标识
- `info`: 测试信息
- `spec`: 规格参数（包含HL上限和LL下限）
- `data`: 测试数据（数值型数据）

## API接口

### 上传STATEC文件
```
POST /api/upload-statec
Content-Type: multipart/form-data
```

### 获取测试数据
```
GET /api/statec-data
```

## 开发说明

### 后端开发

- 主要文件：`backend/main.py`
- STATEC解析器：`backend/fileLoader/statec_loader.py`
- 基础解析类：`backend/fileLoader/base.py`

### 前端开发

- 主页面：`frontend/src/views/Home.vue`
- 路由配置：`frontend/src/router/index.js`
- 主应用：`frontend/src/App.vue`

## 技术栈

- **后端**: FastAPI, Pandas, SQLite
- **前端**: Vue 3, Element Plus, ECharts
- **构建工具**: Vite
- **样式**: CSS3, Element Plus组件库

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request来改进这个项目。
