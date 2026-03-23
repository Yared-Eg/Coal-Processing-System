import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID

def diag():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        pickings = env['stock.picking'].search([('name', 'like', 'FGR')], limit=20)
        for p in pickings:
            # Check computed quality status
            print(f"Name: {p.name}, State: {p.state}, Quality: {p.quality_status}")
            for line in p.move_line_ids:
                 print(f"  - Lot: {line.lot_id.name if line.lot_id else 'None'}, Lot Quality: {line.lot_id.quality_state if line.lot_id else 'None'}")

if __name__ == "__main__":
    diag()
