import sqlite3
from typing import Any

DB_PATH = "knowledge.db"
FASHION_DATA_VERSION = "fashion_store_seed_v7"

DEFAULT_CONFIGS = {
    "model_name": "glm-4-flash",
    "api_apply_url": "https://open.bigmodel.cn/usercenter/proj-mgmt/apikeys",
    "api_docs_quickstart_url": "https://docs.bigmodel.cn/cn/guide/start/quick-start",
    "token_purchase_url": "https://bigmodel.cn/special_area",
}

FASHION_KNOWLEDGE = [
    ("营业时间", "门店营业时间为每天 10:00-22:00，节假日正常营业。", "门店信息"),
    ("门店地址", "门店位于上海市静安区南京西路 188 号 1-2 楼。", "门店信息"),
    ("退换货规则", "支持签收后 7 天内退换货，商品需保持吊牌完整且不影响二次销售。", "售后服务"),
    ("多久发货", "现货通常 24 小时内发出，大促期间可能延长至 48 小时内。", "物流配送"),
    ("支持到店自提吗", "支持到店自提，下单时选择自提方式即可。", "物流配送"),
    ("有大码吗", "有，常规尺码覆盖 S-3XL，部分款式支持 4XL。", "尺码服务"),
    ("尺码不合适怎么办", "签收后 7 天内可申请换码，首单换码可享一次免邮。", "尺码服务"),
    ("如何选尺码", "可参考商品详情页尺码表，不确定时可咨询客服。", "尺码服务"),
    ("衣服怎么洗", "建议按洗标护理：深浅色分开、30 度以下轻柔洗涤、避免长时间暴晒。", "洗护建议"),
    ("有会员吗", "会员可享积分抵扣、生日券与专属折扣。", "会员服务"),
    ("支持哪些支付方式", "支持微信、支付宝、银行卡和云闪付。", "支付发票"),
    ("可以开发票吗", "支持电子发票，下单时填写发票抬头与税号即可。", "支付发票"),
    ("有折扣活动吗", "常态活动包含满减和会员折扣，具体以当期活动页为准。", "门店活动"),
    ("快递损坏怎么办", "签收后 24 小时内提交破损照片，我们将优先处理补发或退款。", "售后服务"),
]

FASHION_CATEGORIES = [
    ("基础纯棉T恤", "日常百搭，透气柔软，适合通勤与休闲。", "S-3XL", "79-129 元"),
    ("高腰直筒牛仔裤", "修饰腿型，面料有弹力，四季可穿。", "S-XL", "169-259 元"),
    ("轻薄防晒外套", "UPF 防晒，轻量防风，适合春夏出行。", "M-2XL", "199-299 元"),
    ("针织开衫", "柔软亲肤，适合空调房和早晚温差场景。", "S-XL", "189-289 元"),
    ("休闲连帽卫衣", "落肩版型，亲肤抓绒，秋冬基础款。", "S-3XL", "199-339 元"),
    ("商务衬衫", "免烫面料，版型利落，适配通勤与面试场景。", "M-3XL", "159-269 元"),
    ("百褶半身裙", "垂感面料，不易起皱，搭配通勤鞋装更显气质。", "S-L", "149-239 元"),
    ("运动束脚裤", "弹力面料，吸湿速干，适合日常运动。", "M-3XL", "129-219 元"),
]

EXTRA_FASHION_CATEGORIES = [
    ("羊毛混纺大衣", "保暖挺括，经典廓形，秋冬主推外套。", "S-XL", "499-899 元"),
    ("工装风夹克", "多口袋设计，耐磨面料，风格硬朗。", "M-3XL", "269-429 元"),
    ("亲肤打底衫", "弹力贴身不紧绷，适合叠穿。", "S-XL", "89-169 元"),
    ("轻便帆布鞋", "鞋底柔软，通勤舒适，百搭基础鞋款。", "35-45", "129-259 元"),
]

FASHION_STAFF = [
    (
        "品牌官方信息",
        "官网：https://www.example-fashion.com；公众号：小型服装店；客服电话：400-820-6600",
        "该条用于统一维护对外公开联系方式与官方入口，问答优先参考此信息。",
        "-",
        "-",
    ),
]

EXTRA_FASHION_STAFF = []


class DatabaseManager:
    def __init__(self, db_path: str = DB_PATH) -> None:
        self.db_path = db_path

    def connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def init_database(self) -> None:
        with self.connect() as conn:
            c = conn.cursor()
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS knowledge_base (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    category TEXT NOT NULL
                )
                """
            )
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS consultation_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT,
                    question TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS product_categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL,
                    size_range TEXT NOT NULL,
                    price_range TEXT NOT NULL
                )
                """
            )
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS staff_members (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    specialty TEXT NOT NULL,
                    schedule TEXT NOT NULL,
                    contact TEXT NOT NULL
                )
                """
            )
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS app_config (
                    config_key TEXT PRIMARY KEY,
                    config_value TEXT
                )
                """
            )

            for key, value in DEFAULT_CONFIGS.items():
                c.execute(
                    """
                    INSERT INTO app_config (config_key, config_value)
                    VALUES (?, ?)
                    ON CONFLICT(config_key) DO UPDATE SET config_value = excluded.config_value
                    """,
                    (key, value),
                )

            c.execute("DROP TABLE IF EXISTS departments")
            c.execute("DROP TABLE IF EXISTS doctors")

            self._reset_fashion_data_if_needed(c)
            conn.commit()

    def _reset_fashion_data_if_needed(self, cursor: sqlite3.Cursor) -> None:
        cursor.execute("SELECT config_value FROM app_config WHERE config_key = 'data_seed_version'")
        row = cursor.fetchone()
        current_version = row[0] if row else ""

        if current_version == FASHION_DATA_VERSION:
            return

        cursor.execute("DELETE FROM consultation_records")
        cursor.execute("DELETE FROM knowledge_base")
        cursor.execute("DELETE FROM product_categories")
        cursor.execute("DELETE FROM staff_members")

        cursor.executemany(
            "INSERT INTO knowledge_base (question, answer, category) VALUES (?, ?, ?)",
            FASHION_KNOWLEDGE,
        )
        cursor.executemany(
            "INSERT INTO product_categories (name, description, size_range, price_range) VALUES (?, ?, ?, ?)",
            FASHION_CATEGORIES,
        )
        cursor.executemany(
            "INSERT INTO product_categories (name, description, size_range, price_range) VALUES (?, ?, ?, ?)",
            EXTRA_FASHION_CATEGORIES,
        )
        cursor.executemany(
            "INSERT INTO staff_members (name, role, specialty, schedule, contact) VALUES (?, ?, ?, ?, ?)",
            FASHION_STAFF,
        )
        cursor.executemany(
            "INSERT INTO staff_members (name, role, specialty, schedule, contact) VALUES (?, ?, ?, ?, ?)",
            EXTRA_FASHION_STAFF,
        )
        cursor.execute(
            """
            INSERT INTO app_config (config_key, config_value)
            VALUES ('data_seed_version', ?)
            ON CONFLICT(config_key) DO UPDATE SET config_value = excluded.config_value
            """,
            (FASHION_DATA_VERSION,),
        )

    def fetchall(self, sql: str, params: tuple[Any, ...] = ()) -> list[tuple[Any, ...]]:
        with self.connect() as conn:
            c = conn.cursor()
            c.execute(sql, params)
            return c.fetchall()

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> None:
        with self.connect() as conn:
            c = conn.cursor()
            c.execute(sql, params)
            conn.commit()

    def match_knowledge(self, question: str) -> str | None:
        rows = self.fetchall(
            """
            SELECT answer FROM knowledge_base
            WHERE question LIKE ? OR ? LIKE '%' || question || '%'
            ORDER BY LENGTH(question) DESC
            LIMIT 1
            """,
            (f"%{question}%", question),
        )
        return rows[0][0] if rows else None

    def add_record(self, user_id: str, question: str, answer: str) -> None:
        self.execute(
            "INSERT INTO consultation_records (user_id, question, answer) VALUES (?, ?, ?)",
            (user_id, question, answer),
        )

    def get_config(self, key: str, default: str = "") -> str:
        rows = self.fetchall("SELECT config_value FROM app_config WHERE config_key = ?", (key,))
        if not rows or rows[0][0] is None:
            return default
        return str(rows[0][0])

    def set_config(self, key: str, value: str) -> None:
        self.execute(
            """
            INSERT INTO app_config (config_key, config_value)
            VALUES (?, ?)
            ON CONFLICT(config_key) DO UPDATE SET config_value = excluded.config_value
            """,
            (key, value),
        )
