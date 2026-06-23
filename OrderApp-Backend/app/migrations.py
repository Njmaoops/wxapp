from sqlalchemy import inspect, text


def ensure_user_nickname_column(engine):
    """Keep existing deployments compatible when SQLAlchemy create_all cannot alter tables."""
    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return

    columns = {column["name"] for column in inspector.get_columns("users")}
    with engine.begin() as connection:
        if "nickname" not in columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN nickname VARCHAR(50)"))
        if "avatar" not in columns:
            connection.execute(text("ALTER TABLE users ADD COLUMN avatar VARCHAR(200)"))

        rows = connection.execute(
            text("SELECT id, nickname FROM users")
        ).mappings()
        for row in rows:
            nickname = (row["nickname"] or "").strip()
            old_default = f"微信用户 #{row['id']}"
            if not nickname or nickname in {"微信用户", old_default}:
                connection.execute(
                    text("UPDATE users SET nickname = :nickname WHERE id = :user_id"),
                    {
                        "nickname": f"微信用户#{row['id']}",
                        "user_id": row["id"],
                    },
                )
