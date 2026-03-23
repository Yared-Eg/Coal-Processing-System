import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID

def hard_reset_negatives():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # We target ONLY quants with negative quantity
        neg_quants = env['stock.quant'].search([
            ('location_id.usage', '=', 'internal'),
            ('quantity', '<', 0)
        ])
        
        if not neg_quants:
            print("No negative quants found.")
            return

        print(f"Hard-resetting {len(neg_quants)} negative quants to zero...")
        
        for q in neg_quants:
            product = q.product_id.display_name
            loc = q.location_id.complete_name
            qty = q.quantity
            print(f"  Resetting: {product} in {loc} | Qty: {qty} -> 0.0")
            
            # Using direct SQL to bypass all Odoo constraints/automations 
            # that cause the NotNullViolation in Odoo 19 during adjustments.
            cr.execute("UPDATE stock_quant SET quantity = 0, reserved_quantity = 0 WHERE id = %s", (q.id,))

        print("Finished hard reset.")

if __name__ == "__main__":
    hard_reset_negatives()
