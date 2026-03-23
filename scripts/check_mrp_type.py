import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID

def check_mrp_type():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        mrp_type = env['stock.picking.type'].search([('code', '=', 'mrp_operation')], limit=1)
        if mrp_type:
            print(f"MRP Type: {mrp_type.name}")
            print(f"  Default Src: {mrp_type.default_location_src_id.complete_name}")
            print(f"  Default Dest: {mrp_type.default_location_dest_id.complete_name}")
        else:
            print("Manufacturing operation type not found.")

if __name__ == "__main__":
    check_mrp_type()
