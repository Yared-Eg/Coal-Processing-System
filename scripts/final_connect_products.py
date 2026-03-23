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

def final_cleanup_and_fix():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Identify Duplicates (Active with same code)
        cr.execute("""
            SELECT default_code, count(*) 
            FROM product_product 
            WHERE active=true AND default_code IS NOT NULL AND default_code != ''
            GROUP BY default_code 
            HAVING count(*) > 1
        """)
        dupes = cr.fetchall()
        
        for code, count in dupes:
            print(f"Fixing duplicate code: {code} ({count} found)")
            products = env['product.product'].search([('default_code', '=', code)], order='id asc')
            # Keep the one with the lowest ID (usually the original)
            primary = products[0]
            to_delete = products[1:]
            
            for p in to_delete:
                print(f"  Deleting duplicate ID {p.id}...")
                t = p.product_tmpl_id
                p.unlink()
                if t.exists():
                    t.unlink()
        
        # 2. Fix Primary Products
        target_codes = ['GRADE-A-COARSE', 'GRADE-A-FINE', 'GRADE-B-COARSE', 'GRADE-B-FINE', 'REJECT', 'DISPOSE']
        m_route = env['stock.route'].search([('name', 'ilike', 'Manufacture')], limit=1)
        mt_uom = env.ref('uom.product_uom_tonne', raise_if_not_found=False) or \
                 env['uom.uom'].search([('name', '=', 't')], limit=1)

        print("\n--- Final Product Connection Check ---")
        for code in target_codes:
            p = env['product.product'].search([('default_code', '=', code)], limit=1)
            if p:
                t = p.product_tmpl_id
                print(f"Product: {p.name} ({code})")
                
                # Routes
                if m_route and m_route.id not in t.route_ids.ids:
                    t.write({'route_ids': [(4, m_route.id)]})
                    print(f"  -> Set Manufacture route.")
                
                # UoM
                if mt_uom and t.uom_id != mt_uom:
                    t.write({'uom_id': mt_uom.id, 'uom_po_id': mt_uom.id})
                    print(f"  -> Set UoM to {mt_uom.name}.")
                
                # Description for Receipts (Connecting the location name)
                # Map product names to Stock location names
                loc_map = {
                    'GRADE-A-COARSE': 'WH/Stock/Finished Goods/Grade A Coarse (Stock)',
                    'GRADE-A-FINE': 'WH/Stock/Finished Goods/Grade A Fine (Stock)',
                    'GRADE-B-COARSE': 'WH/Stock/Finished Goods/Grade B Coarse (Stock)',
                    'GRADE-B-FINE': 'WH/Stock/Finished Goods/Grade B Fine (Stock)',
                    'REJECT': 'WH/Stock/Primary Reject Stock',
                    'DISPOSE': 'WH/Stock/Disposal Area',
                }
                note = loc_map.get(code)
                if note:
                    t.write({'description_pickingin': f"Connected Stock Location: {note}"})
                    print(f"  -> Connected to Location: {note}")

        cr.commit()
        print("\n--- All Done ---")

if __name__ == "__main__":
    final_cleanup_and_fix()
