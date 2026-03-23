
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    # Check for any references in coal_lab_analysis pointing to stock_picking
    cr.execute("SELECT id, name, fgr_id FROM coal_lab_analysis WHERE fgr_id IS NOT NULL")
    rows = cr.fetchall()
    if not rows:
        print("No analyses found with fgr_id populated in the database.")
    for row in rows:
        print(f"Analysis ID: {row[0]} | Name: {row[1]} | fgr_id: {row[2]}")
        
    # Also check the foreign key constraint definition in Postgres
    cr.execute("""
        SELECT
            conname AS constraint_name,
            confrelid::regclass AS referenced_table,
            af.attname AS referencing_column,
            tf.attname AS referenced_column,
            confupdtype,
            confdeltype
        FROM pg_constraint c
        JOIN pg_attribute af ON af.attrelid = c.conrelid AND af.attnum = ANY(c.conkey)
        JOIN pg_attribute tf ON tf.attrelid = c.confrelid AND tf.attnum = ANY(c.confkey)
        WHERE c.conrelid = 'coal_lab_analysis'::regclass 
        AND af.attname = 'fgr_id'
    """)
    constraints = cr.fetchall()
    for con in constraints:
        # confdeltype: 'a' = no action, 'r' = restrict, 'c' = cascade, 'n' = set null, 'd' = set default
        print(f"Constraint: {con[0]} | Logic: {con[5]} (r=restrict, n=set null)")
