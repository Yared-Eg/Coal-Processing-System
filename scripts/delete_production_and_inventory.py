import sys
import os

# Add Odoo server paths
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
sys.path.append(os.path.join(ODOO_PATH, 'odoo', 'addons'))

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

# Configuration
DB_NAME = 'Coal_pro'
CONFIG_PATH = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"

FINISHED_PRODUCT_CODES = [
    'GRADE-A-COARSE', 'GRADE-A-FINE', 
    'GRADE-B-COARSE', 'GRADE-B-FINE', 
    'REJECT', 'REJECT-WIP'
]

def table_exists(cr, table_name):
    cr.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = %s)", (table_name,))
    return cr.fetchone()[0]

def cleanup_data():
    odoo.tools.config.parse_config(['-c', CONFIG_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        has_valuation = table_exists(cr, 'stock_valuation_layer')
        has_legacy_fgr = table_exists(cr, 'coal_finished_receipt')
        has_legacy_fgr_line = table_exists(cr, 'coal_finished_receipt_line')
        
        print("--- Starting Comprehensive Data Cleanup (v5) ---")
        print(f"Valuation layer table exists: {has_valuation}")
        print(f"Legacy FGR table exists: {has_legacy_fgr}")

        # 1. IDENTIFY MOs
        mo_ids = []
        if table_exists(cr, 'mrp_production'):
            cr.execute("SELECT id FROM mrp_production")
            mo_ids = [r[0] for r in cr.fetchall()]
        print(f"Found {len(mo_ids)} MO IDs to process.")

        # 2. CLEAR LEGACY FGR DATA (SQL ONLY)
        if has_legacy_fgr:
            print("Cleaning up legacy coal_finished_receipt data...")
            if has_legacy_fgr_line:
                cr.execute("DELETE FROM coal_finished_receipt_line")
            cr.execute("DELETE FROM coal_finished_receipt")
            print("  -> Legacy FGR data cleared.")

        # 3. CLEAR PRODUCTION DATA (SQL FIRST)
        if mo_ids:
            print("Cleaning up production dependencies...")
            ids_tuple = tuple(mo_ids) if len(mo_ids) > 1 else f"({mo_ids[0]})"
            
            if has_valuation:
                cr.execute(f"DELETE FROM stock_valuation_layer WHERE stock_move_id IN (SELECT id FROM stock_move WHERE production_id IN {ids_tuple} OR raw_material_production_id IN {ids_tuple})")
            
            cr.execute(f"DELETE FROM stock_move_line WHERE production_id IN {ids_tuple} OR move_id IN (SELECT id FROM stock_move WHERE production_id IN {ids_tuple} OR raw_material_production_id IN {ids_tuple})")
            cr.execute(f"DELETE FROM stock_move WHERE production_id IN {ids_tuple} OR raw_material_production_id IN {ids_tuple}")
            cr.execute(f"DELETE FROM mrp_workorder WHERE production_id IN {ids_tuple}")
            
            cr.execute(f"DELETE FROM coal_lab_analysis WHERE sample_id IN (SELECT id FROM coal_sample WHERE mo_id IN {ids_tuple})")
            cr.execute(f"DELETE FROM coal_sample WHERE mo_id IN {ids_tuple}")
            
            cr.execute(f"DELETE FROM mrp_production WHERE id IN {ids_tuple}")
            print(f"  -> {len(mo_ids)} Manufacturing Orders deleted.")

        # 4. DELETE MODERN FGRs
        fgr_pickings = env['stock.picking'].search([('x_is_production_release', '=', True)])
        print(f"\nFound {len(fgr_pickings)} Modern FGR Pickings to delete.")
        for p in fgr_pickings:
            p_id = p.id
            name = p.name
            print(f"  Deleting FGR Picking {name}...")
            if has_valuation:
                cr.execute("DELETE FROM stock_valuation_layer WHERE stock_move_id IN (SELECT id FROM stock_move WHERE picking_id = %s)", (p_id,))
            cr.execute("DELETE FROM stock_move_line WHERE picking_id = %s", (p_id,))
            cr.execute("DELETE FROM stock_move WHERE picking_id = %s", (p_id,))
            cr.execute("DELETE FROM stock_picking WHERE id = %s", (p_id,))

        # 5. RESET FINISHED PRODUCT ON HAND QUANTITIES
        products = env['product.product'].search([('default_code', 'in', FINISHED_PRODUCT_CODES)])
        product_ids = products.ids
        
        if product_ids:
            print(f"\nCleaning inventory for {len(products)} finished products...")
            ids_tuple = tuple(product_ids) if len(product_ids) > 1 else f"({product_ids[0]})"
            
            cr.execute(f"SELECT count(*) FROM stock_quant WHERE product_id IN {ids_tuple}")
            count = cr.fetchone()[0]
            print(f"  Removing {count} stock quants...")
            cr.execute(f"DELETE FROM stock_quant WHERE product_id IN {ids_tuple}")
            
            cr.execute(f"SELECT count(*) FROM stock_lot WHERE product_id IN {ids_tuple}")
            lot_count = cr.fetchone()[0]
            print(f"  Removing {lot_count} stock lots...")
            cr.execute(f"DELETE FROM stock_lot WHERE product_id IN {ids_tuple}")

        cr.commit()
        print("\n--- Cleanup Complete! ---")

if __name__ == "__main__":
    cleanup_data()
