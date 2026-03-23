
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    # 1. Total records with ANY fgr_id
    cr.execute("SELECT count(*) FROM coal_lab_analysis WHERE fgr_id IS NOT NULL")
    print(f"Total analyses with fgr_id: {cr.fetchone()[0]}")
    
    # 2. Foreign Key Details
    cr.execute("""
        SELECT
            conname AS constraint_name,
            confrelid::regclass AS referenced_table,
            confdeltype
        FROM pg_constraint c
        WHERE c.conrelid = 'coal_lab_analysis'::regclass 
        AND conname LIKE '%fgr_id%'
    """)
    constraints = cr.fetchall()
    for con in constraints:
        print(f"Constraint: {con[0]} | Points to: {con[1]} | OnDelete: {con[2]}")
        
    # 3. Check for specific records pointing to ANY picking
    cr.execute("SELECT id, name, fgr_id FROM coal_lab_analysis WHERE fgr_id IS NOT NULL LIMIT 10")
    for row in cr.fetchall():
        print(f"Record {row[1]} (ID {row[0]}) points to ID {row[2]}")
