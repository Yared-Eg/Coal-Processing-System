import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID

def check():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        m = env['stock.move']
        fields = [f for f in m._fields if 'name' in f or 'desc' in f]
        print(f"Fields containing 'name' or 'desc': {fields}")
        # Also check standard fields
        print(f"Has 'name'? {'name' in m._fields}")
        print(f"Has 'description_picking'? {'description_picking' in m._fields}")

if __name__ == "__main__":
    check()
