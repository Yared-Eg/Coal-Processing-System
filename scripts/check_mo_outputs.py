
import os
import sys
# Path to Odoo server
sys.path.append(r'c:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

db_name = 'Coal_pro'
odoo.tools.config['config_file'] = r'c:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
reg = Registry(db_name)

with reg.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    mo = env['mrp.production'].search([('state', '!=', 'cancel')], order='id desc', limit=1)
    if mo:
        print(f"MO: {mo.name} | Product: {mo.product_id.display_name}")
        print("Finished Product Moves:")
        for m in mo.move_finished_ids:
            print(f"  - {m.product_id.display_name}")
            print(f"    Qty: {m.product_uom_qty} | Done: {m.quantity}")
            print(f"    Location: {m.location_dest_id.complete_name}")
    else:
        print("No MO found.")
