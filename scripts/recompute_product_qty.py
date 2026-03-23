
import sys
odoo_path = r'c:\Program Files\Odoo 19.0.20260201\server'
sys.path.append(odoo_path)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

config_file = r'c:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
odoo.tools.config.parse_config(['-c', config_file])

db_name = 'Coal_pro'
registry = Registry(db_name)

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    product = env['product.product'].search([('default_code', '=', 'GRADE-A-COARSE')], limit=1)
    if product:
        # Force recompute of stored fields if any
        qty_available = product.qty_available
        print(f"Current qty_available according to ORM: {qty_available}")
        
        # Trigger recompute
        product.invalidate_recordset(['qty_available', 'virtual_available', 'incoming_qty', 'outgoing_qty'])
        qty_available_new = product.qty_available
        print(f"Recalculated qty_available: {qty_available_new}")

        # Check for any reservations
        quants = env['stock.quant'].search([('product_id', '=', product.id), ('quantity', '!=', 0)])
        for q in quants:
            print(f"Quant: {q.location_id.complete_name} ({q.location_id.usage}) = {q.quantity}")

