
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def repair_missing_fgrs():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Find all approved production lab analyses
        labs = env['coal.lab.analysis'].search([
            ('state', '=', 'approved'),
            ('analysis_category', '=', 'production')
        ])
        
        print(f"Checking {len(labs)} approved production labs...")
        
        count_created = 0
        count_updated = 0
        
        for lab in labs:
            if not lab.sample_id or not lab.sample_id.mo_id:
                continue
            
            mo = lab.sample_id.mo_id
            
            # Check for existing FGR
            fgr = env['coal.finished.receipt'].search([
                ('production_id', '=', mo.id)
            ], limit=1)
            
            if not fgr:
                print(f"Creating missing FGR for {mo.name} (from {lab.name})")
                fgr = env['coal.finished.receipt'].create({
                    'production_id': mo.id,
                    'qc_state': 'override' if lab.is_override else 'passed',
                    'state': 'confirmed',
                    'notes': f"Repair: Auto-generated from {lab.name} history.",
                })
                fgr._onchange_production_id()
                count_created += 1
            else:
                # Update existing FGR lines if lot is missing
                updated = False
                for line in fgr.line_ids:
                    if line.product_id == lab.product_id and not line.lot_id and lab.lot_id:
                        line.lot_id = lab.lot_id.id
                        updated = True
                if updated:
                    count_updated += 1
                    
        cr.commit()
        print(f"REPAIR COMPLETE:")
        print(f"- FGRs Created: {count_created}")
        print(f"- FGRs Updated: {count_updated}")

if __name__ == "__main__":
    repair_missing_fgrs()
