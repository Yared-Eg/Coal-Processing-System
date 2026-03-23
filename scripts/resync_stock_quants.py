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

def resync_quants():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        print("Starting Deep Stock Quant Resync...")
        
        # 1. Identify all products and locations that was touched by our coal logic.
        # We target categories: Coal, Coal (Finished Goods), Coal (WIP)
        categories = env['product.category'].search([('name', 'ilike', 'Coal')])
        product_ids = env['product.product'].search([('categ_id', 'child_of', categories.ids)]).ids
        
        # 2. CLEAR ALL QUANTS for these products (We will rebuild from validated moves)
        # This is the safest way to ensure "Ghost Stock" is gone.
        print(f"  Clearing existing quants for {len(product_ids)} coal-related products...")
        cr.execute("DELETE FROM stock_quant WHERE product_id = ANY(%s)", (product_ids,))

        # 3. REBUILD QUANTS FROM MOVE LINES
        # Formula: Sum(Incoming) - Sum(Outgoing) for each Product + Location + Lot
        # location_dest_id = incoming
        # location_id = outgoing
        
        print("  Rebuilding quantities from Move History (Truth)...")
        
        # Get incoming sums
        cr.execute("""
            SELECT product_id, location_dest_id, lot_id, SUM(quantity) as qty
            FROM stock_move_line 
            WHERE state = 'done' AND product_id = ANY(%s)
            GROUP BY product_id, location_dest_id, lot_id
        """, (product_ids,))
        incoming_data = cr.fetchall()

        # Get outgoing sums
        cr.execute("""
            SELECT product_id, location_id, lot_id, SUM(quantity) as qty
            FROM stock_move_line 
            WHERE state = 'done' AND product_id = ANY(%s)
            GROUP BY product_id, location_id, lot_id
        """, (product_ids,))
        outgoing_data = cr.fetchall()

        # Aggregate totals
        # Key: (product_id, location_id, lot_id) -> total_qty
        stock_map = {}
        for p_id, loc_id, lot_id, qty in incoming_data:
            if not loc_id: continue
            key = (p_id, loc_id, lot_id)
            stock_map[key] = stock_map.get(key, 0.0) + float(qty or 0.0)
            
        for p_id, loc_id, lot_id, qty in outgoing_data:
            if not loc_id: continue
            key = (p_id, loc_id, lot_id)
            stock_map[key] = stock_map.get(key, 0.0) - float(qty or 0.0)

        # 4. INSERT NEW CLEAN QUANTS
        inserted_count = 0
        for (p_id, loc_id, lot_id), qty in stock_map.items():
            if round(qty, 4) == 0:
                continue
            
            # Find company for location
            loc = env['stock.location'].browse(loc_id)
            company_id = loc.company_id.id if loc.company_id else env.company.id
            
            cr.execute("""
                INSERT INTO stock_quant (product_id, location_id, lot_id, quantity, reserved_quantity, in_date, company_id)
                VALUES (%s, %s, %s, %s, 0.0, NOW(), %s)
            """, (p_id, loc_id, lot_id or None, qty, company_id))
            inserted_count += 1

        cr.commit()
        print(f"\nSUCCESS: Stock on Hand updated. {inserted_count} Quant records synchronized to Move History.")

if __name__ == "__main__":
    resync_quants()
