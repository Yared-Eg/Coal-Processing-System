import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID

def cleanup():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. coal.finished.receipt
        fgrs = env['coal.finished.receipt'].search([('qc_state', 'not in', ['passed', 'override'])])
        print(f"Cleaning {len(fgrs)} records in coal.finished.receipt...")
        for r in fgrs:
            print(f"Deleting FGR: {r.name}")
            r.unlink()

        # 2. stock.picking (FGR types)
        # We look for all pickings with FGR in the name that are NOT done and have failed quality or no quality
        pickings = env['stock.picking'].search([
            ('name', 'like', 'FGR'),
            ('state', 'not in', ['done', 'cancel'])
        ])
        
        print(f"Found {len(pickings)} candidate pickings to check quality...")
        for p in pickings:
            # Check lot quality
            lots = p.move_line_ids.mapped('lot_id')
            should_delete = False
            if not lots:
                should_delete = True # No lot assigned = invalid FGR
            else:
                if all(l.quality_state not in ['passed', 'override'] for l in lots):
                    should_delete = True
            
            if should_delete:
                print(f"Deleting Picking: {p.name} (Lot status: {[l.quality_state for l in lots] if lots else 'None'})")
                try:
                    p.action_cancel()
                    p.unlink()
                except Exception as e:
                    print(f"  Error deleting {p.name}: {e}")
        
        cr.commit()
        print("Cleanup completed.")

if __name__ == "__main__":
    cleanup()
