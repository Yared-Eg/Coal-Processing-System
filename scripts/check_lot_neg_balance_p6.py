import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID

def check_lot_history_p6():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        lot = env['stock.lot'].search([('name', '=', 'P00006-20260217')], limit=1)
        if not lot:
            print("Lot P00006-20260217 not found.")
            return

        print(f"History for Lot: {lot.name} (Product: {lot.product_id.display_name})")
        print(f"{'Date':<20} | {'From':<30} | {'To':<30} | {'Qty':>10} | {'Origin'}")
        print("-" * 110)

        moves = env['stock.move.line'].search([
            ('lot_id', '=', lot.id),
            ('state', '=', 'done')
        ], order='date asc')

        for m in moves:
            print(f"{str(m.date):<20} | {m.location_id.display_name[:30]:<30} | {m.location_dest_id.display_name[:30]:<30} | {m.quantity:>10.2f} | {m.origin or ''}")

if __name__ == "__main__":
    check_lot_history_p6()
