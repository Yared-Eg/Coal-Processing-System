import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID

def list_product_stock():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Get all quants with positive quantity, ordered by product then location
        quants = env['stock.quant'].search([
            ('location_id.usage', '=', 'internal'),
            ('quantity', '!=', 0)
        ], order='product_id, location_id')

        print(f"\n{'Product':<50} | {'Location':<40} | {'Qty':>10} | {'Lot/Serial'}")
        print("-" * 120)
        
        for q in quants:
            product_name = q.product_id.display_name
            location_name = q.location_id.complete_name
            qty = q.quantity
            lot = q.lot_id.name if q.lot_id else "No Lot"
            
            print(f"{product_name[:50]:<50} | {location_name[:40]:<40} | {qty:>10.2f} | {lot}")

if __name__ == "__main__":
    list_product_stock()
