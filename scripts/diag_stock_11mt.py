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

def check_stock_detail():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Search for Grade A Coarse
        product = env['product.product'].search([('default_code', '=', 'GRADE-A-COARSE')], limit=1)
        if not product:
            print("Product GRADE-A-COARSE not found.")
            return

        print(f"--- Stock Analysis for {product.display_name} ---")
        
        # 1. On Hand Quants
        quants = env['stock.quant'].search([('product_id', '=', product.id)])
        print(f"Active Quants Found: {len(quants)}")
        for q in quants:
            print(f"  Location: {q.location_id.complete_name} | Qty: {q.quantity} | Reserved: {q.reserved_quantity} | Lot: {q.lot_id.name if q.lot_id else 'No Lot'}")

        # 2. Open Picking / Moves
        moves = env['stock.move'].search([
            ('product_id', '=', product.id),
            ('state', 'not in', ['done', 'cancel'])
        ])
        print(f"\nOpen Stock Moves: {len(moves)}")
        for m in moves:
            print(f"  Picking: {m.picking_id.name or 'No Picking'} | From: {m.location_id.complete_name} | To: {m.location_dest_id.complete_name} | Demand: {m.product_uom_qty} | State: {m.state}")

        # 3. MO status
        mos = env['mrp.production'].search([
            ('product_id', '=', product.id),
            ('state', 'not in', ['done', 'cancel'])
        ])
        print(f"\nOpen MOs: {len(mos)}")
        for mo in mos:
            print(f"  MO: {mo.name} | Qty: {mo.product_qty} | State: {mo.state}")

if __name__ == "__main__":
    check_stock_detail()
