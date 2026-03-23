import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID

def force_cleanup():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        print("\n--- FORCED CLEANUP OF UNPASSED FGRs ---")
        
        # 1. CLEAN UP Custom Model: coal.finished.receipt
        fgr_recs = env['coal.finished.receipt'].search([('qc_state', 'not in', ['passed', 'override'])])
        print(f"Found {len(fgr_recs)} custom FGR records to delete.")
        for r in fgr_recs:
            print(f"Deleting custom FGR: {r.name}")
            r.unlink()
            
        # 2. CLEAN UP Stock Pickings: WH/FGR/XXXXX
        # We target ALL FGR pickings that are NOT linked to a passing lab analysis.
        pickings = env['stock.picking'].search([('name', 'like', 'FGR')])
        
        for p in pickings:
            # Check lot quality state
            lots = p.move_line_ids.mapped('lot_id')
            is_valid = False
            if lots:
                # If any lot is passed/override, we keep it
                if any(l.quality_state in ['passed', 'override'] for l in lots):
                    is_valid = True
            
            # Special case for FGR 00007 as requested by user (it has no lot)
            if p.name == 'WH/FGR/00007':
                is_valid = False
            
            if not is_valid:
                print(f"Processing target picking: {p.name} (State: {p.state})")
                
                if p.state == 'done':
                    print(f"  Forcing state change for {p.name} to allow deletion...")
                    # Force moves to cancel
                    for move in p.move_ids:
                        cr.execute("UPDATE stock_move SET state='cancel' WHERE id=%s", (move.id,))
                        cr.execute("UPDATE stock_move_line SET state='cancel' WHERE move_id=%s", (move.id,))
                    # Force picking to cancel
                    cr.execute("UPDATE stock_picking SET state='cancel' WHERE id=%s", (p.id,))
                    cr.commit() # Commit SQL changes to allow next steps
                    
                    # Refresh record from DB
                    p.invalidate_recordset()
                
                try:
                    p.unlink()
                    print(f"  Successfully deleted {p.name}")
                except Exception as e:
                    print(f"  Error unlinking {p.name}: {e}. At least it is now canceled.")
        
        cr.commit()
        print("\n--- Cleanup Finished ---")

if __name__ == "__main__":
    force_cleanup()
