import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID

def diag_all_open():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        # Search for ALL pickings that are NOT done/cancel
        pickings = env['stock.picking'].search([('state', 'not in', ['done', 'cancel'])])
        print(f"Total Open Pickings: {len(pickings)}")
        for p in pickings:
            print(f"Name: {p.name}, Type: {p.picking_type_id.name}, State: {p.state}, Quality: {p.quality_status}")

if __name__ == "__main__":
    diag_all_open()
