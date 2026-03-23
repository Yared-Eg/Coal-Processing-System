
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Check ALL columns on MO 171 that contain a quantity
    cr.execute("""
        SELECT column_name, data_type FROM information_schema.columns 
        WHERE table_name = 'mrp_production' 
        AND (column_name LIKE '%qty%' OR column_name LIKE '%quantity%')
        ORDER BY column_name
    """)
    cols = cr.fetchall()
    
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00171')], limit=1)
    mo_id = mo.id
    
    print(f"MO {mo.name} (id={mo_id}) - All quantity columns:")
    for col_name, col_type in cols:
        cr.execute(f"SELECT {col_name} FROM mrp_production WHERE id = %s", (mo_id,))
        val = cr.fetchone()[0]
        print(f"  {col_name}: {val}")
    
    # Also check product_qty and product_uom_qty 
    cr.execute("SELECT product_qty, product_uom_qty FROM mrp_production WHERE id = %s", (mo_id,))
    row = cr.fetchone()
    print(f"\n  product_qty: {row[0]}")
    print(f"  product_uom_qty: {row[1]}")
