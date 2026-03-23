import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID

def check_7_qty():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        p = env['stock.picking'].search([('name', '=', 'WH/FGR/00007')])
        if p:
            print(f"Name: {p.name}, State: {p.state}, Qty: {sum(p.move_ids.mapped('quantity'))}")
            for m in p.move_ids:
                 print(f"  - Product: {m.product_id.name}, Qty: {m.quantity}")

if __name__ == "__main__":
    check_7_qty()
