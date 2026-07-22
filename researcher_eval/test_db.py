import asyncio
import asyncpg

async def test():
    configs = [
        # ap-northeast-1 pooler (user provided region)
        {
            "host": "aws-0-ap-northeast-1.pooler.supabase.com",
            "port": 6543,
            "database": "postgres",
            "user": "postgres.vunxmuacaxyimfmpevwm",
            "password": "ZSkFq6OFnkQzWUU6"
        },
        # ap-northeast-1 port 5432
        {
            "host": "aws-0-ap-northeast-1.pooler.supabase.com",
            "port": 5432,
            "database": "postgres",
            "user": "postgres.vunxmuacaxyimfmpevwm",
            "password": "ZSkFq6OFnkQzWUU6"
        },
        # Direct db host
        {
            "host": "db.vunxmuacaxyimfmpevwm.supabase.co",
            "port": 5432,
            "database": "postgres",
            "user": "postgres",
            "password": "ZSkFq6OFnkQzWUU6"
        },
    ]
    for cfg in configs:
        label = f"{cfg['host']}:{cfg['port']} (user={cfg['user']})"
        try:
            conn = await asyncpg.connect(**cfg, timeout=10)
            result = await conn.fetchval("SELECT version()")
            print(f"SUCCESS ({label}): {result[:60]}")
            print(f"\nWORKING CONNECTION STRING:")
            print(f"postgresql+asyncpg://{cfg['user']}:{cfg['password']}@{cfg['host']}:{cfg['port']}/{cfg['database']}")
            await conn.close()
            return cfg
        except Exception as e:
            print(f"FAIL ({label}): {type(e).__name__}: {str(e)[:100]}")
    return None

asyncio.run(test())
