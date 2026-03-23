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

def check_putaway_and_routes():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Routes
        routes = env['stock.route'].search([])
        print("--- Available Routes ---")
        for r in routes:
            print(f"ID: {r.id} | Name: {r.name}")
            
        # 2. Putaway Rules
        putaway = env['stock.putaway.rule'].search([])
        print("\n--- Putaway Rules ---")
        for p in putaway:
            print(f"Product: {p.product_id.name if p.product_id else 'All'} | Category: {p.category_id.name if p.category_id else 'All'} | From: {p.location_in_id.complete_name} | To: {p.location_out_id.complete_name}")

        # 3. Product routes for Grade A Coase
        p = env['product.product'].browse(173)
        print(f"\nProduct {p.name} (Code: {p.default_code})")
        print(f"  Existing Routes IDs: {p.route_ids.ids}")
        
        # Check if Manufacture route exists
        m_route = env['stock.route'].search([('name', 'ilike', 'Manufacture')], limit=1)
        if m_route:
            print(f"  Manufacture Route ID: {m_route.id}")
            if m_route.id not in p.route_ids.ids:
                print("  -> ALERT: Manufacture route NOT set on product.")
        
if __name__ == "__main__":
    check_putaway_and_routes()
