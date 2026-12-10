from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app import modelos
from app.db import DATABASE_URL, _enable_foreign_keys

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = modelos.Base.metadata
database_url = DATABASE_URL.render_as_string(hide_password=False)
config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))


def run_migrations_offline() -> None:
    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine_options = config.get_section(config.config_ini_section, {})
    engine_options["sqlalchemy.url"] = database_url
    if DATABASE_URL.get_backend_name() == "sqlite":
        engine_options["sqlalchemy.connect_args"] = {"check_same_thread": False}
    connectable = engine_from_config(
        engine_options,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    if DATABASE_URL.get_backend_name() == "sqlite":
        from sqlalchemy import event

        event.listen(connectable, "connect", _enable_foreign_keys)
    with connectable.connect() as connection:
        sqlite = DATABASE_URL.get_backend_name() == "sqlite"
        if sqlite:
            connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
            connection.commit()
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()
            if sqlite:
                violations = connection.exec_driver_sql(
                    "PRAGMA foreign_key_check"
                ).all()
                if violations:
                    raise RuntimeError(
                        f"La migración dejó referencias foráneas inválidas: "
                        f"{violations[:5]}"
                    )
        if sqlite:
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            connection.commit()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
