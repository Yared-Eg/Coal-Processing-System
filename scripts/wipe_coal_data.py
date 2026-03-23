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

def total_wipe_coal_data():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Identify Coal Products
        categories = env['product.category'].search([('name', 'ilike', 'Coal')])
        products = env['product.product'].search([('categ_id', 'child_of', categories.ids)])
        product_ids = products.ids
        print(f"Targeting {len(product_ids)} coal products for total wipe...")

        # 2. Find associated records
        # MOs
        mos = env['mrp.production'].search(['|', ('product_id', 'in', product_ids), ('move_finished_ids.product_id', 'in', product_ids)])
        mo_ids = mos.ids
        
        # Pickings (FGRs)
        pickings = env['stock.picking'].search([('x_is_production_release', '=', True)])
        picking_ids = pickings.ids
        
        # Lots
        lots = env['stock.lot'].search([('product_id', 'in', product_ids)])
        lot_ids = lots.ids

        print(f"  MOs to delete: {len(mo_ids)}")
        print(f"  FGR Pickings to delete: {len(picking_ids)}")
        print(f"  Lots to delete: {len(lot_ids)}")

        # 3. SQL DELETION (Bypassing ORM restrictions for 'done' records)
        # Note: We do this in a specific order to satisfy FKs
        
        print("  Executing SQL deletions...")
        
        # Delete Move Lines
        cr.execute("DELETE FROM stock_move_line WHERE product_id = ANY(%s)", (product_ids,))
        
        # Delete Quants
        cr.execute("DELETE FROM stock_quant WHERE product_id = ANY(%s)", (product_ids,))
        
        # Delete Moves
        cr.execute("DELETE FROM stock_move WHERE product_id = ANY(%s)", (product_ids,))
        
        # Delete MO Production links
        if mo_ids:
            cr.execute("DELETE FROM mrp_production WHERE id = ANY(%s)", (mo_ids,))
            
        # Delete Pickings
        if picking_ids:
            cr.execute("DELETE FROM stock_picking WHERE id = ANY(%s)", (picking_ids,))
            
        # Delete Lots
        if lot_ids:
            cr.execute("DELETE FROM stock_lot WHERE id = ANY(%s)", (lot_ids,))

        cr.commit()
        print("\nSUCCESS: All finished coal data, MOs, FGRs, and Stock History have been DELETED.")

if __name__ == "__main__":
    total_wipe_coal_data()
