
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def find_lab_fields():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Check LAB/00085 specifically
        lab = env['coal.lab.analysis'].search([('name', '=', 'LAB/00085')], limit=1)
        if not lab:
            print("Lab LAB/00085 not found.")
            return
            
        print(f"Details for {lab.name}:")
        # Try to find common quality fields
        fields_to_check = ['gcv_ar', 'gcv', 'total_moisture', 'tm', 'moisture', 'ash', 'volatile_matter', 'vm']
        for f in fields_to_check:
            if hasattr(lab, f):
                print(f"- {f}: {getattr(lab, f)}")
        
        # Check if there are line_ids (parameter lines)
        if hasattr(lab, 'line_ids'):
            print("- Parameter Lines:")
            for line in lab.line_ids:
                # Common fields for parameter lines: parameter_id, value, result
                param_name = line.parameter_id.name if hasattr(line, 'parameter_id') else '?'
                val = line.value if hasattr(line, 'value') else '?'
                print(f"  - {param_name}: {val}")

if __name__ == "__main__":
    find_lab_fields()
