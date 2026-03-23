import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID

def fix_negatives():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Search for negative internal quants
        quants = env['stock.quant'].search([
            ('location_id.usage', '=', 'internal'),
            ('quantity', '<', 0)
        ])
        
        if not quants:
            print("No negative quants found.")
            return

        print(f"Found {len(quants)} negative quants. Zeroing them out...")
        
        for q in quants:
            product = q.product_id.display_name
            loc = q.location_id.complete_name
            lot = q.lot_id.name if q.lot_id else "No Lot"
            print(f"  Fixing: {product} at {loc} (Lot: {lot}) | Current Qty: {q.quantity}")
            
            # Use inventory mode to set quantity to 0
            q.with_context(inventory_mode=True).write({'inventory_quantity': 0})
            q.action_apply_inventory()

        print("Cleanup complete.")

if __name__ == "__main__":
    fix_negatives()
