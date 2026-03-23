import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID

def check_locs():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        search_terms = ['Grade A Coarse Stock', 'Grade A Fine Stock', 'QC – Grade A Coarse', 'QC – Grade A Fine', 'QC – Reject']
        for term in search_terms:
            loc = env['stock.location'].search([('name', '=', term)], limit=1)
            if loc:
                print(f"FOUND: {term} -> {loc.complete_name} (ID: {loc.id})")
            else:
                print(f"NOT FOUND: {term}")

if __name__ == "__main__":
    check_locs()
