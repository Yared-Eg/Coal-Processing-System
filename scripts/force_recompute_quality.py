
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def force_recompute_quality():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Trigger recompute for all FGR lines
        lines = env['coal.finished.receipt.line'].search([])
        print(f"Recomputing quality for {len(lines)} lines...")
        lines._compute_quality_specs()
        
        # Check FGR/26/0001
        fgr = env['coal.finished.receipt'].search([('name', '=', 'FGR/26/0001')], limit=1)
        if fgr:
            print(f"Results for {fgr.name}:")
            for line in fgr.line_ids:
                print(f"  - {line.product_id.name} | GCV: {line.gcv_ar} | TM: {line.total_moisture}")
                
        cr.commit()

if __name__ == "__main__":
    force_recompute_quality()
