import json
import os

from sqlalchemy import URL, event, make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


def read_secret_credentials() -> dict:
    import boto3

    secret_arn = os.environ["DB_SECRET_ARN"]
    region = secret_arn.split(":")[3]
    client = boto3.client("secretsmanager", region_name=region)
    secret = json.loads(client.get_secret_value(SecretId=secret_arn)["SecretString"])
    return {"user": secret["username"], "password": secret["password"]}


def database_url() -> URL:
    """로컬은 DATABASE_URL, AWS는 DB_HOST + DB_SECRET_ARN(Secrets Manager)."""
    if url := os.environ.get("DATABASE_URL"):
        return make_url(url)
    creds = read_secret_credentials()
    return URL.create(
        "postgresql+psycopg",
        username=creds["user"],
        password=creds["password"],
        host=os.environ["DB_HOST"],
        port=int(os.environ.get("DB_PORT", "5432")),
        database=os.environ.get("DB_NAME", "app"),
        query={"sslmode": os.environ.get("DB_SSLMODE", "require")},
    )


# 인스턴스 수 × 워커 수 × (pool_size + max_overflow)가 RDS max_connections를 넘지 않게 조절
engine = create_async_engine(
    database_url(),
    pool_size=int(os.environ.get("DB_POOL_SIZE", "5")),
    max_overflow=int(os.environ.get("DB_MAX_OVERFLOW", "5")),
    pool_pre_ping=True,
)

if "DATABASE_URL" not in os.environ:
    # RDS 관리 비밀번호는 주기적으로 교체되므로 새 커넥션마다 최신 값을 읽는다
    @event.listens_for(engine.sync_engine, "do_connect")
    def refresh_credentials(dialect, conn_rec, cargs, cparams):
        cparams.update(read_secret_credentials())


Session = async_sessionmaker(engine, expire_on_commit=False)
