import oracledb
from core.config import Config
from core.logger import log


class CaseInsensitiveDict(dict):
    """A dictionary subclass that allows case-insensitive key access.

    Oracle returns column names in UPPERCASE by default, but our templates
    and route code use the original mixed-case names (e.g. 'DispatchID',
    'Caller_name').  This wrapper keeps a lowercase lookup index internally
    so that ``row['Caller_name']`` and ``row['CALLER_NAME']`` both work,
    while only storing each key once (under the Oracle-returned name).

    It also supports *attribute-style* access (``row.Caller_name``).
    """

    def __init__(self, mapping=None, **kwargs):
        super().__init__()
        # Internal lowercase -> actual-key mapping
        object.__setattr__(self, '_lower_map', {})
        if mapping:
            for k, v in (mapping.items() if hasattr(mapping, 'items') else mapping):
                self[k] = v
        for k, v in kwargs.items():
            self[k] = v

    def __setitem__(self, key, value):
        super().__setitem__(key, value)
        self._lower_map[key.lower()] = key

    def __getitem__(self, key):
        try:
            return super().__getitem__(key)
        except KeyError:
            # Fall back to case-insensitive lookup
            actual_key = self._lower_map.get(key.lower())
            if actual_key is not None:
                return super().__getitem__(actual_key)
            raise

    def __contains__(self, key):
        return super().__contains__(key) or key.lower() in self._lower_map

    def get(self, key, default=None):
        try:
            return self[key]
        except KeyError:
            return default

    def __getattr__(self, key):
        try:
            return self[key]
        except KeyError:
            raise AttributeError(key)


def get_db():
    """Open a new Oracle database connection (thin mode — no Oracle Client needed)."""
    try:
        dsn = f"{Config.ORACLE_HOST}:{Config.ORACLE_PORT}/{Config.ORACLE_SERVICE}"
        return oracledb.connect(
            user=Config.ORACLE_USER,
            password=Config.ORACLE_PASS,
            dsn=dsn,
        )
    except Exception as e:
        log.error(f"Failed to connect to Oracle DB: {e}")
        raise


def query(sql, params=None):
    """Executes a SELECT query and returns a list of CaseInsensitiveDicts.
    Uses context managers to guarantee connection cleanup.

    Parameters should be passed as a list.  They are converted to a dict
    with positional keys (:1, :2, …) that must match the placeholders
    already present in the SQL string.
    """
    conn = None
    try:
        conn = get_db()
        cur = conn.cursor()
        if params:
            bind = {str(i + 1): v for i, v in enumerate(params)}
            cur.execute(sql, bind)
        else:
            cur.execute(sql)
        cols = [c[0] for c in cur.description]
        rows = [CaseInsensitiveDict(zip(cols, r)) for r in cur.fetchall()]
        return rows
    except Exception as e:
        log.error(f"DB ERROR in query: {e} | SQL: {sql}")
        return []
    finally:
        if conn:
            try:
                conn.close()
            except Exception:
                pass


def execute(sql, params=None):
    """Executes an INSERT/UPDATE/DELETE query and commits.
    Uses context managers to guarantee connection cleanup.

    Parameters should be passed as a list.  They are converted to a dict
    with positional keys (:1, :2, …) that must match the placeholders
    already present in the SQL string.
    """
    conn = None
    try:
        conn = get_db()
        cur = conn.cursor()
        if params:
            bind = {str(i + 1): v for i, v in enumerate(params)}
            cur.execute(sql, bind)
        else:
            cur.execute(sql)
        conn.commit()
        return True
    except Exception as e:
        log.error(f"DB ERROR in execute: {e} | SQL: {sql}")
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
        return False
    finally:
        if conn:
            try:
                conn.close()
            except Exception:
                pass
