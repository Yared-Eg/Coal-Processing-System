import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID

def list_all_locations():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        locations = env['stock.location'].search([], order='parent_path')
        print(f"\n{'Name':<40} | {'Usage':<15} | {'Active'}")
        print("-" * 65)
        for loc in locations:
            # Using complete_name for better hierarchy visibility
            print(f"{loc.complete_name:<40} | {loc.usage:<15} | {loc.active}")

if __name__ == "__main__":
    list_all_locations()
