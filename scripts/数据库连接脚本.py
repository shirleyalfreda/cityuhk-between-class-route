"""PostgreSQL connection settings shared by the import and benchmark scripts."""

import os
import ssl

import pg8000.dbapi


def connect():
    database = os.environ.get("PGDATABASE")
    user = os.environ.get("PGUSER")
    if not database or not user:
        raise ValueError("Set PGDATABASE and PGUSER before connecting.")
    host = os.environ.get("PGHOST", "127.0.0.1")
    port = int(os.environ.get("PGPORT", "5432"))
    mode = os.environ.get(
        "PGSSLMODE",
        "disable" if host in ("127.0.0.1", "localhost", "::1") else "verify-full",
    )
    if mode == "disable":
        if host not in ("127.0.0.1", "localhost", "::1"):
            raise ValueError("PGSSLMODE=disable is allowed only for a loopback host.")
        context = False
    elif mode == "verify-full":
        context = ssl.create_default_context(cafile=os.environ.get("PGSSLROOTCERT"))
    elif mode == "verify-ca":
        context = ssl.create_default_context(cafile=os.environ.get("PGSSLROOTCERT"))
        context.check_hostname = False
    elif mode == "require":
        context = True
    else:
        raise ValueError("PGSSLMODE must be disable, require, verify-ca, or verify-full.")
    return pg8000.dbapi.connect(
        user=user,
        host=host,
        port=port,
        database=database,
        password=os.environ.get("PGPASSWORD"),
        ssl_context=context,
        timeout=30,
        application_name="cityu-m3",
    )
