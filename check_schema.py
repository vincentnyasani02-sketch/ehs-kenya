import oracledb

conn = oracledb.connect(user='system', password='viin2026', dsn='localhost:1521/XEPDB1')
cur = conn.cursor()

tables = ['SYSTEMUSERS','ROLES','AGENCIES','PILOTDETAILS','PILOTQUALIFICATIONS',
          'HELICOPTERDETAILS','HELITYPES','HEALTHFACILITYDETAILS','LANDINGAREADETAILS',
          'LOCATIONS','EMERGENCY_CALL','DISPATCH','DISPATCHASSIGNMENTS','BILL','AUDITLOG','PERMISSIONS']

for tbl in tables:
    try:
        cur.execute(f"SELECT column_name, data_type, data_length, nullable FROM user_tab_columns WHERE table_name='{tbl}' ORDER BY column_id")
        rows = cur.fetchall()
        if rows:
            print(f"\n=== {tbl} ({len(rows)} cols) ===")
            for r in rows:
                print(f"  {r[0]}: {r[1]}({r[2]}) {'NULL' if r[3]=='Y' else 'NOT NULL'}")
            # Row count
            cur.execute(f"SELECT COUNT(*) FROM {tbl}")
            cnt = cur.fetchone()[0]
            print(f"  --> {cnt} rows")
    except:
        print(f"\n=== {tbl}: TABLE NOT FOUND ===")

conn.close()
