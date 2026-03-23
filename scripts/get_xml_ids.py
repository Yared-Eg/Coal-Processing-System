import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID

def get_xml_ids():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        ids = [238, 239, 243, 244, 247]
        for lid in ids:
            l = env['stock.location'].browse(lid)
            ext_id = l.get_external_id().get(lid)
            print(f"ID {lid}: {l.complete_name} -> {ext_id}")

if __name__ == "__main__":
    get_xml_ids()
