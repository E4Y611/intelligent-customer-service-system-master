# 小型服装店智能客服系统（Django 版）
 python3.12

## 功能
- 智能问答（优先本地内容库，未命中再调用 AI）
- 商品管理（增删改查）
- 店铺信息（增删改查）
- 知识库（增删改查）
- 咨询记录（查询/刷新）
- 模型设置（API Key、模型、申请链接、购买 Token）

## 安装依赖
```bash
pip install -r requirements.txt
```

## 启动
```bash
python web/manage.py runserver
```

浏览器访问：`http://127.0.0.1:8000/`

## 说明
- Django 网页版直接复用根目录 `knowledge.db`。
- 项目启动时会自动执行数据库初始化与服装店种子数据校准。
- API Key 申请入口：`https://open.bigmodel.cn/usercenter/proj-mgmt/apikeys`
- Token 购买入口：`https://bigmodel.cn/special_area`
