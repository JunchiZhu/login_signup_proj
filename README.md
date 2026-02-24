# Login Demo（Flask + MySQL + Vue3）

企业级风格的登录/注册 Demo，并 **1:1 复刻原 `login_demo.html` 的动效展示区**（漂浮幅度/延迟/层级/阴影/blur/scale/瞳孔跟随/随机眨眼/害羞模式一致），同时将表单区升级为深色科技风 UI。

## 技术栈
- **DB**：MySQL
- **Backend**：Flask（Session Cookie 登录态）
- **Frontend**：Vue3 + Vite（开发期通过代理直连 `/api`）

## 项目结构
```text
login_signup_proj/
  backend/
    app/
      routes/
      utils/
      __init__.py
      config.py
      extensions.py
      models.py
    sql/
      init.sql
    .env.example
    requirements.txt
    run.py
  frontend/
    src/
      components/
        auth/
        stage/
        ui/
      lib/
      styles/
      App.vue
      env.d.ts
      main.ts
    index.html
    package.json
    tsconfig.json
    tsconfig.app.json
    vite.config.ts
  README.md
```

## 数据库初始化（MySQL）
1) 创建数据库与表

```bash
mysql -u root -p < backend/sql/init.sql
```

如果你是在已有数据库上升级（新增忘记密码功能），也可以**再次执行** `backend/sql/init.sql`，其中的 `CREATE TABLE IF NOT EXISTS` 会自动补齐 `password_reset_codes` 表。

2) 创建应用账号（示例）

```sql
CREATE USER 'app_user'@'%' IDENTIFIED BY 'app_password';
GRANT ALL PRIVILEGES ON login_demo.* TO 'app_user'@'%';
FLUSH PRIVILEGES;
```

也可以直接执行项目自带的开发脚本：

```bash
mysql -h 127.0.0.1 -P 3306 -u root -p < backend/sql/dev_user.sql
```

## 后端运行（Flask）
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# 编辑 .env：配置 DATABASE_URL
# 如需“忘记密码（邮箱验证码）”，还需要配置邮件投递服务：
# - 推荐（国内）：腾讯云 SES（EMAIL_PROVIDER=tencent_ses + TENCENT_*）
# - 推荐（海外）：SendGrid（EMAIL_PROVIDER=sendgrid + SENDGRID_*）
# - 备选：SMTP（EMAIL_PROVIDER=smtp + SMTP_*）

python run.py
```

## 生产部署建议（最小可用）
- **不要**用 `python run.py` 对公网跑（开发服务器 + debug 风险）。
- 使用 gunicorn（示例）：

```bash
cd backend
export FLASK_ENV=production
export FLASK_DEBUG=0
export FLASK_SECRET_KEY='your-strong-random-secret'
export DATABASE_URL='...'
export FRONTEND_ORIGIN='https://your-domain.com'
export RATELIMIT_STORAGE_URI='redis://:password@127.0.0.1:6379/0'

gunicorn -w 2 -b 127.0.0.1:5001 wsgi:app
```

- 建议在 Nginx 反代后对外提供服务，并强制 HTTPS。

## 方案 A（推荐-国内）：腾讯云 SES 发验证码
1) 在腾讯云控制台开通 SES，并完成 **发件域名/发件地址验证**
2) 创建云 API 密钥（SecretId/SecretKey）：CAM -> 访问管理 -> API 密钥
3) 在 `backend/.env` 填入：

```env
EMAIL_PROVIDER=tencent_ses
TENCENT_SECRET_ID=你的SecretId
TENCENT_SECRET_KEY=你的SecretKey
TENCENT_REGION=ap-guangzhou
TENCENT_SES_ENDPOINT=ses.tencentcloudapi.com
TENCENT_SES_FROM=你的已验证发件地址
TENCENT_SES_FROM_NAME=鸿观

# 推荐配置模板（部分账号仅允许模板发送）
TENCENT_SES_TEMPLATE_ID=你的模板ID
```

说明：
- 如果你不填 `TENCENT_SES_TEMPLATE_ID`，系统会尝试走 `Simple(Text)` 发送；若腾讯云返回 `WithOutPermission`，请改为模板发送。
- 当前模板变量为：`{{code}}`、`{{ttl_min}}`（后端会传 `{"code":"123456","ttl_min":10}`）。

## 方案 A（推荐-海外）：SendGrid 发验证码
1) 在 SendGrid 后台创建 **API Key**（Settings -> API Keys）
2) 配置发件人（Single Sender Verification）或配置域名认证（Domain Authentication，投递率更好）
3) 在 `backend/.env` 填入：

```env
EMAIL_PROVIDER=sendgrid
SENDGRID_API_KEY=你的key
SENDGRID_FROM=你的已验证发件地址
SENDGRID_FROM_NAME=鸿观
```

完成后，前端点击“忘记密码”即可给任意邮箱发送验证码。

后端默认端口：`5001`（开发期避免 Mac 上 5000 端口被系统服务占用）

后端健康检查：`GET /api/health`

## 前端运行（Vue3）
```bash
cd frontend
npm install
npm run dev
```

默认访问：`http://localhost:5173`

## 关键实现位置
- **动效参数配置文件**：`frontend/src/components/stage/stageConfig.ts`
- **动效组件源码**：`frontend/src/components/stage/Stage.vue`
- **认证 UI（登录/注册切换）**：`frontend/src/components/auth/AuthCard.vue`
- **API 调用封装**：`frontend/src/lib/api.ts`
- **后端 Auth API**：`backend/app/routes/auth.py`
