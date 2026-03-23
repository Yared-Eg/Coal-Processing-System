import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID

def find_failed_analyses():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        failed = env['coal.lab.analysis'].search([('result', '=', 'FAIL')])
        print(f"Total Failed Analyses: {len(failed)}")
        for a in failed:
            print(f"Analysis: {a.name}, Sample: {a.sample_id.name if a.sample_id else 'None'}, Lot: {a.lot_id.name if a.lot_id else 'None'}")
            # Check for linked pickings
            pickings = env['stock.picking'].search([('origin', 'like', a.name)])
            for p in pickings:
                 print(f"  - Linked Picking: {p.name}, State: {p.state}")

if __name__ == "__main__":
    find_failed_analyses()
