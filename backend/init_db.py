import sys; import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sqlalchemy import text
from decimal import Decimal
from app.database import engine, SessionLocal, Base
from app.models import Conversation, Message, Symbol, SystemConfig, DataFeed, UserDocument, DocumentChunk


def init_db():
    print("Initializing database...")

    with engine.connect() as conn:
        conn.execute(text("CREATE DATABASE IF NOT EXISTS trading_simulator"))
        conn.commit()

        # Prevent SQLAlchemy from auto-creating suggestions table
        # (FK types incompatible: messages.message_id is INT UNSIGNED from raw SQL)
        from app.models import Suggestion
        Base.metadata.remove(Suggestion.__table__)

        Base.metadata.create_all(bind=engine)

    # Fallback: raw SQL for conversations/messages tables
    # Needed when existing users table uses int unsigned, which
    # conflicts with SQLAlchemy's generated INTEGER type for new FKs.
    _chat_tables_sql = [
        """
        CREATE TABLE IF NOT EXISTS conversations (
            conversation_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
            user_id INT UNSIGNED NOT NULL,
            title VARCHAR(255),
            is_deleted TINYINT NOT NULL DEFAULT 0,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            PRIMARY KEY (conversation_id),
            FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """,
        """
        CREATE TABLE IF NOT EXISTS messages (
            message_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
            conversation_id INT UNSIGNED NOT NULL,
            role ENUM("user", "assistant", "system") NOT NULL,
            content TEXT NOT NULL,
            meta JSON,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (message_id),
        FOREIGN KEY (conversation_id) REFERENCES conversations (conversation_id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    ]
    with engine.connect() as _conn:
        for _sql in _chat_tables_sql:
            _conn.execute(text(_sql))
            _conn.commit()

    # US 5.5: suggestions table + orders/transactions extension columns
    _suggestions_tables_sql = [
        """
        CREATE TABLE IF NOT EXISTS suggestions (
            suggestion_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
            message_id INT UNSIGNED NOT NULL,
            user_id INT UNSIGNED NOT NULL,
            trigger_type ENUM('user_command','ai_proactive') NOT NULL,
            status ENUM('pending','executing','confirmed','ignored','expired') NOT NULL DEFAULT 'pending',
            action ENUM('open','close') NOT NULL,
            symbol_code VARCHAR(20) NOT NULL,
            side ENUM('BUY','SELL') NULL,
            quantity DECIMAL(20,8) NOT NULL,
            order_type ENUM('MARKET','LIMIT') NULL,
            price DECIMAL(20,8) NULL,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            PRIMARY KEY (suggestion_id),
            UNIQUE KEY uk_message_id (message_id),
            INDEX idx_user_id (user_id),
            INDEX idx_status_created (status, created_at),
            FOREIGN KEY (message_id) REFERENCES messages (message_id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """
    ]
    with engine.connect() as _conn:
        for _sql in _suggestions_tables_sql:
            _conn.execute(text(_sql))
            _conn.commit()

    # US 5.5: Add ai_assisted + suggestion_id columns to orders and transactions
    _alter_tables_sql = [
        "ALTER TABLE orders ADD COLUMN ai_assisted TINYINT NOT NULL DEFAULT 0",
        "ALTER TABLE orders ADD COLUMN suggestion_id INT UNSIGNED NULL",
        "ALTER TABLE orders ADD CONSTRAINT fk_orders_suggestion FOREIGN KEY (suggestion_id) REFERENCES suggestions (suggestion_id) ON DELETE SET NULL",
        "ALTER TABLE transactions ADD COLUMN ai_assisted TINYINT NOT NULL DEFAULT 0",
        "ALTER TABLE transactions ADD COLUMN suggestion_id INT UNSIGNED NULL",
        "ALTER TABLE transactions ADD CONSTRAINT fk_transactions_suggestion FOREIGN KEY (suggestion_id) REFERENCES suggestions (suggestion_id) ON DELETE SET NULL",
    ]
    with engine.connect() as _conn:
        for _sql in _alter_tables_sql:
            try:
                _conn.execute(text(_sql))
                _conn.commit()
            except Exception:
                pass  # Column/constraint already exists

    db = SessionLocal()
    try:
        existing_symbols = db.query(Symbol).count()
        if existing_symbols == 0:
            symbols = [
                Symbol(
                    symbol_code="BTCUSD",
                    name="Bitcoin / US Dollar",
                    description="Bitcoin cryptocurrency pair",
                    current_price=Decimal("65000.00"),
                    price_precision=2,
                    quantity_precision=4,
                    min_quantity=Decimal("0.0001"),
                    is_active=1
                ),
                Symbol(
                    symbol_code="ETHUSD",
                    name="Ethereum / US Dollar",
                    description="Ethereum cryptocurrency pair",
                    current_price=Decimal("3500.00"),
                    price_precision=2,
                    quantity_precision=4,
                    min_quantity=Decimal("0.001"),
                    is_active=1
                ),
                Symbol(
                    symbol_code="AAPL",
                    name="Apple Inc.",
                    description="Apple stock",
                    current_price=Decimal("180.00"),
                    price_precision=2,
                    quantity_precision=2,
                    min_quantity=Decimal("1"),
                    is_active=1
                ),
                Symbol(
                    symbol_code="GOOGL",
                    name="Alphabet Inc.",
                    description="Google stock",
                    current_price=Decimal("140.00"),
                    price_precision=2,
                    quantity_precision=2,
                    min_quantity=Decimal("1"),
                    is_active=1
                ),
                Symbol(
                    symbol_code="TSLA",
                    name="Tesla Inc.",
                    description="Tesla stock",
                    current_price=Decimal("250.00"),
                    price_precision=2,
                    quantity_precision=2,
                    min_quantity=Decimal("1"),
                    is_active=1
                ),
            ]
            for symbol in symbols:
                db.add(symbol)
            db.commit()
            print(f"Added {len(symbols)} sample symbols")
        else:
            print(f"Database already has {existing_symbols} symbols")

        existing_configs = db.query(SystemConfig).count()
        if existing_configs == 0:
            configs = [
                SystemConfig(
                    config_key="initial_balance",
                    config_value="10000.00",
                    description="New user default balance"
                ),
                SystemConfig(
                    config_key="trade_fee_rate",
                    config_value="0.001",
                    description="Trading fee rate (0.1%)"
                ),
                SystemConfig(
                    config_key="leverage_limit",
                    config_value="5",
                    description="Maximum leverage"
                ),
            ]
            for config in configs:
                db.add(config)
            db.commit()
            print(f"Added {len(configs)} system configs")
        else:
            print(f"Database already has {existing_configs} configs")


        # --- Phase 2.0 System Config Seeds ---
        phase2_configs = [
            SystemConfig(
                config_key='tavily_api_key',
                config_value='',
                description='Tavily Search API Key'
            ),
            SystemConfig(
                config_key='dashscope_api_key',
                config_value='',
                description='Ali DashScope Embedding API Key'
            ),
            SystemConfig(
                config_key='dashscope_embedding_model',
                config_value='text-embedding-v3',
                description='DashScope embedding model name'
            ),
            SystemConfig(
                config_key='qdrant_url',
                config_value='http://localhost:6333',
                description='Qdrant service URL'
            ),
            SystemConfig(
                config_key='qdrant_api_key',
                config_value='',
                description='Qdrant API Key'
            ),
            SystemConfig(
                config_key='neo4j_uri',
                config_value='',
                description='Neo4j Aura connection URI (e.g. neo4j+s://xxx.databases.neo4j.io)'
            ),
            SystemConfig(
                config_key='neo4j_username',
                config_value='',
                description='Neo4j database user'
            ),
            SystemConfig(
                config_key='neo4j_password',
                config_value='',
                description='Neo4j database password'
            ),
        ]
        for config in phase2_configs:
            existing = db.query(SystemConfig).filter(
                SystemConfig.config_key == config.config_key
            ).first()
            if not existing:
                db.add(config)
        db.commit()

        print('Added Phase 2.0 config seeds')

        print("Database initialization completed!")

        # --- Seed Data Feeds ---
        existing_feeds = db.query(DataFeed).count()
        if existing_feeds == 0:
            # Map symbol_code -> symbol_id
            symbol_map = {}
            for sym in db.query(Symbol).all():
                symbol_map[sym.symbol_code] = sym.symbol_id

            feeds = []

            # CoinGecko feeds (no API key needed)
            if "BTCUSD" in symbol_map:
                feeds.append(DataFeed(
                    symbol_id=symbol_map["BTCUSD"],
                    name="CoinGecko — BTC/USD",
                    url="https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd",
                    json_path="bitcoin.usd",
                    fetch_interval=120,
                    is_active=1
                ))
            if "ETHUSD" in symbol_map:
                feeds.append(DataFeed(
                    symbol_id=symbol_map["ETHUSD"],
                    name="CoinGecko — ETH/USD",
                    url="https://api.coingecko.com/api/v3/simple/price?ids=ethereum&vs_currencies=usd",
                    json_path="ethereum.usd",
                    fetch_interval=60,
                    is_active=1
                ))
            if "USDTUSD" in symbol_map:
                feeds.append(DataFeed(
                    symbol_id=symbol_map["USDTUSD"],
                    name="CoinGecko — USDT/USD",
                    url="https://api.coingecko.com/api/v3/simple/price?ids=tether&vs_currencies=usd",
                    json_path="tether.usd",
                    fetch_interval=60,
                    is_active=1
                ))

            # Finnhub feeds (requires API token — set YOUR_FINNHUB_TOKEN or use sandbox)
            finnhub_token = "YOUR_FINNHUB_TOKEN"
            finnhub_base = f"https://finnhub.io/api/v1/quote?token={finnhub_token}&symbol="
            finnhub_symbols = {
                "AAPL": 60,
                "GOOGL": 60,
                "TSLA": 60,
            }
            for code, interval in finnhub_symbols.items():
                if code in symbol_map:
                    feeds.append(DataFeed(
                        symbol_id=symbol_map[code],
                        name=f"Finnhub — {code}",
                        url=f"{finnhub_base}{code}",
                        json_path="c",
                        fetch_interval=interval,
                        is_active=0  # disabled by default (requires token)
                    ))

            # Finnhub commodity feeds (GLD/SLV/CPER -> XAU/XAG/HG)
            finnhub_commodity = {
                "XAU": ("GLD", 60),
                "XAG": ("SLV", 60),
                "HG": ("CPER", 60),
            }
            for ours, (finnhub_code, interval) in finnhub_commodity.items():
                if ours in symbol_map:
                    feeds.append(DataFeed(
                        symbol_id=symbol_map[ours],
                        name=f"Finnhub — {finnhub_code} -> {ours}",
                        url=f"{finnhub_base}{finnhub_code}",
                        json_path="c",
                        fetch_interval=interval,
                        is_active=0  # disabled by default (requires token)
                    ))

            for feed in feeds:
                db.add(feed)
            db.commit()
            print(f"Added {len(feeds)} data feeds (CoinGecko active, Finnhub needs token)")
        else:
            print(f"Database already has {existing_feeds} data feeds")

    except Exception as e:
        print(f"Error initializing database: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
