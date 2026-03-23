import sys, os
os.chdir(r"C:\Program Files\Odoo 19.0.20260201\server")
sys.path.insert(0, os.getcwd())
import odoo
from odoo.modules.registry import Registry
odoo.tools.config.parse_config(['-c', 'odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = odoo.api.Environment(cr, odoo.SUPERUSER_ID, {})
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00356')], limit=1)
    if mo:
        print(mo.name, mo.state)
        for m in mo.move_finished_ids:
            print(f"Move: {m.id} Product: {m.product_id.default_code} qty_done: {m.quantity} uom_qty: {m.product_uom_qty} state: {m.state}")
            for ml in m.move_line_ids:
                print(f"  ML: {ml.id} qty: {ml.quantity}")
