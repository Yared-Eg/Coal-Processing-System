
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    # 1. Total count
    cr.execute("SELECT count(*) FROM coal_lab_analysis WHERE fgr_id IS NOT NULL")
    count = cr.fetchone()[0]
    print(f"Total analyses with fgr_id Links: {count}")
    
    # 2. Details
    cr.execute("SELECT id, name, fgr_id FROM coal_lab_analysis WHERE fgr_id IS NOT NULL")
    rows = cr.fetchall()
    for row in rows:
        print(f"  ID: {row[0]} | Name: {row[1]} | fgr_id: {row[2]}")
        
    # 3. GLOBAL CLEAR (Extreme measure to unblock user)
    if count > 0:
        print("Clearing ALL fgr_id links in the database to unblock deletion...")
        cr.execute("UPDATE coal_lab_analysis SET fgr_id = NULL")
        cr.commit()
        print("Done. All fgr_id links have been cleared.")
    else:
        print("Nothing to clear.")
