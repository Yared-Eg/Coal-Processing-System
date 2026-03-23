
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    coarse_loc = env.ref('coal_operations_community.location_fgq_grade_b_coarse', raise_if_not_found=False)
    if not coarse_loc:
        coarse_loc = env['stock.location'].search([('name', 'ilike', 'QC - Grade B Coarse')], limit=1)
    
    if coarse_loc:
        print(f"Searching moves to {coarse_loc.complete_name}")
        moves = env['stock.move'].search([
            ('location_dest_id', '=', coarse_loc.id),
            ('quantity', '=', 1.0)
        ])
        for m in moves:
            print(f"ID: {m.id} | Product: {m.product_id.display_name} | Qty: {m.quantity} | Origin: {m.origin} | State: {m.state}")
    else:
        print("Location 'QC - Grade B Coarse' not found.")
