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

def fix_product_setup():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Routes
        m_route = env['stock.route'].search([('name', 'ilike', 'Manufacture')], limit=1)
        if not m_route:
             print("ERROR: Manufacture route not found!")
             return

        # 2. Target Products
        product_codes = ['GRADE-A-COARSE', 'GRADE-A-FINE', 'GRADE-B-COARSE', 'GRADE-B-FINE']
        products = env['product.product'].search([('default_code', 'in', product_codes)])
        
        print(f"--- Fixing {len(products)} Products ---")
        for p in products:
            t = p.product_tmpl_id
            
            # Set Manufacture route on Template
            if m_route.id not in t.route_ids.ids:
                t.write({'route_ids': [(4, m_route.id)]})
                print(f"  [{p.default_code}] Set Manufacture route on Template.")
            
            # Ensure UoM is Tonne
            mt_uom = env.ref('uom.product_uom_tonne', raise_if_not_found=False)
            if not mt_uom:
                 mt_uom = env['uom.uom'].search([('name', '=', 't')], limit=1)
            
            if mt_uom and t.uom_id != mt_uom:
                t.write({'uom_id': mt_uom.id, 'uom_po_id': mt_uom.id})
                print(f"  [{p.default_code}] Set UoM to {mt_uom.name}.")

            # Fill Description for Receipts with Location Info (on template)
            # Find the final stock location
            loc_search_name = p.name
            loc = env['stock.location'].search([
                ('name', 'ilike', loc_search_name), 
                ('complete_name', 'ilike', 'Stock'),
                ('usage', '=', 'internal')
            ], limit=1)
            
            if loc:
                t.write({'description_pickingin': f"Storage Location: {loc.complete_name}"})
                print(f"  [{p.default_code}] Set Receipt Description: {loc.complete_name}")

        cr.commit()
        print("\n--- Setup Fixed ---")

if __name__ == "__main__":
    fix_product_setup()
