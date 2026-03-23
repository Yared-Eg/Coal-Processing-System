import sys
import os

# Add Odoo server paths
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

# Configuration
DB_NAME = 'Coal_pro'
CONFIG_PATH = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"

def verify_stock_on_hand():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Check Quants in Quarantine
        quarantine_locs = env['stock.location'].search([('name', 'ilike', 'Quarantine')])
        print(f"Checking Stock in {len(quarantine_locs)} Quarantine locations...")
        
        quants = env['stock.quant'].search([('location_id', 'in', quarantine_locs.ids)])
        if not quants:
            print("[SUCCESS] No stock found in Quarantine locations.")
        else:
            for q in quants:
                print(f"[WARNING] {q.product_id.display_name} still has {q.quantity} MT in {q.location_id.display_name}")

        # Check Reject Stock (Should have value)
        reject_locs = env['stock.location'].search([('name', 'ilike', 'Reject')])
        print(f"\nChecking Stock in {len(reject_locs)} Reject locations...")
        reject_quants = env['stock.quant'].search([('location_id', 'in', reject_locs.ids)])
        for q in reject_quants:
            print(f"[OK] {q.product_id.display_name}: {q.quantity} MT in {q.location_id.display_name}")

if __name__ == "__main__":
    verify_stock_on_hand()
